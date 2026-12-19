"""
search.py
=========
Formulasi masalah pencarian rute angkot dan tiga algoritma searching:
Breadth-First Search (BFS), Uniform Cost Search (UCS), dan A*.

State   : (simpul, trayek_aktif) -> posisi penumpang dan angkot yang sedang dinaiki.
          trayek_aktif = None berarti penumpang belum naik angkot (state awal).
Aksi    : menaiki sisi (u, v) dengan salah satu trayek yang melewati sisi tersebut.
          Berganti trayek hanya boleh di simpul transit/hub (aturan R20).
Biaya   : jarak sisi (km) + penalti_transit setiap kali berganti trayek.
          Besar penalti ditentukan oleh mesin inferensi (aturan R15/R16).
Goal    : simpul == titik tujuan (trayek apa pun).
"""
from __future__ import annotations

import heapq
import itertools
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Iterator, Optional

from .data import GrafAngkot, Sisi


@dataclass(frozen=True)
class State:
    simpul: str
    trayek: Optional[str]


@dataclass(frozen=True)
class Aksi:
    sisi: Sisi
    trayek: str


@dataclass
class NodeCari:
    """Simpul pada pohon pencarian (berbeda dengan simpul graf)."""
    state: State
    induk: Optional["NodeCari"] = None
    aksi: Optional[Aksi] = None
    g: float = 0.0          # biaya lintasan dari state awal
    jarak: float = 0.0      # total jarak murni (km), untuk dilaporkan

    def lintasan(self) -> list["NodeCari"]:
        node, hasil = self, []
        while node is not None:
            hasil.append(node)
            node = node.induk
        return hasil[::-1]


class MasalahRute:
    def __init__(self, graf: GrafAngkot, awal: str, tujuan: str,
                 penalti_transit: float = 0.0, ruas_ditutup: set[str] | None = None,
                 alpha: float | None = None):
        self.graf = graf
        self.awal = State(awal, None)
        self.tujuan = tujuan
        self.penalti = penalti_transit
        self.ditutup = ruas_ditutup or set()
        # alpha = 1 -> Haversine murni; alpha < 1 -> Haversine terkoreksi (admissible)
        self.alpha = graf.faktor_alpha() if alpha is None else alpha

    def is_goal(self, s: State) -> bool:
        return s.simpul == self.tujuan

    def actions(self, s: State) -> Iterator[Aksi]:
        boleh_ganti = s.trayek is None or self.graf.adalah_transit(s.simpul)
        for sisi in self.graf.keluar[s.simpul]:
            if sisi.kode in self.ditutup:          # ruas dihapus oleh aturan R17
                continue
            for t in sisi.trayek:
                if t == s.trayek or boleh_ganti:
                    yield Aksi(sisi, t)

    def result(self, s: State, a: Aksi) -> State:
        return State(a.sisi.tujuan, a.trayek)

    def action_cost(self, s: State, a: Aksi) -> float:
        ganti = s.trayek is not None and a.trayek != s.trayek
        return a.sisi.jarak_km + (self.penalti if ganti else 0.0)

    def h(self, s: State) -> float:
        return self.alpha * self.graf.haversine(s.simpul, self.tujuan)

    def ekspansi(self, node: NodeCari) -> Iterator[NodeCari]:
        for a in self.actions(node.state):
            s2 = self.result(node.state, a)
            yield NodeCari(s2, node, a, node.g + self.action_cost(node.state, a),
                           node.jarak + a.sisi.jarak_km)


@dataclass
class HasilCari:
    algoritma: str
    node: Optional[NodeCari]
    diekspansi: int
    dibangkitkan: int
    waktu_ms: float = 0.0
    urutan_ekspansi: list[str] = field(default_factory=list)

    @property
    def ditemukan(self) -> bool:
        return self.node is not None


# ----------------------------------------------------------------------
# Breadth-First Search: antrean FIFO, uji tujuan saat simpul dibangkitkan
# ----------------------------------------------------------------------
def bfs(p: MasalahRute) -> HasilCari:
    akar = NodeCari(p.awal)
    if p.is_goal(akar.state):
        return HasilCari("BFS", akar, 0, 1)
    antrean, dicapai = deque([akar]), {p.awal}
    ekspansi, dibangkitkan, urutan = 0, 1, []
    while antrean:
        node = antrean.popleft()
        ekspansi += 1
        urutan.append(node.state.simpul)
        for anak in p.ekspansi(node):
            dibangkitkan += 1
            if p.is_goal(anak.state):
                return HasilCari("BFS", anak, ekspansi, dibangkitkan, urutan_ekspansi=urutan)
            if anak.state not in dicapai:
                dicapai.add(anak.state)
                antrean.append(anak)
    return HasilCari("BFS", None, ekspansi, dibangkitkan, urutan_ekspansi=urutan)


# ----------------------------------------------------------------------
# Best-first search umum: UCS memakai f = g, A* memakai f = g + h
# ----------------------------------------------------------------------
def best_first(p: MasalahRute, f: Callable[[NodeCari], float], nama: str) -> HasilCari:
    akar = NodeCari(p.awal)
    urut = itertools.count()                         # pemecah seri pada heap
    frontier = [(f(akar), next(urut), akar)]         # antrean prioritas
    dicapai = {p.awal: akar}                         # g terbaik per state
    ekspansi, dibangkitkan, urutan = 0, 1, []
    while frontier:
        _, _, node = heapq.heappop(frontier)
        if node is not dicapai.get(node.state):      # entri usang, lewati
            continue
        if p.is_goal(node.state):                    # uji tujuan saat diambil
            return HasilCari(nama, node, ekspansi, dibangkitkan, urutan_ekspansi=urutan)
        ekspansi += 1
        urutan.append(node.state.simpul)
        for anak in p.ekspansi(node):
            dibangkitkan += 1
            lama = dicapai.get(anak.state)
            if lama is None or anak.g < lama.g:
                dicapai[anak.state] = anak
                heapq.heappush(frontier, (f(anak), next(urut), anak))
    return HasilCari(nama, None, ekspansi, dibangkitkan, urutan_ekspansi=urutan)


def ucs(p: MasalahRute) -> HasilCari:
    return best_first(p, lambda n: n.g, "UCS")


def a_star(p: MasalahRute) -> HasilCari:
    return best_first(p, lambda n: n.g + p.h(n.state), "A*")


ALGORITMA = {"BFS": bfs, "UCS": ucs, "A*": a_star}


def jalankan(nama: str, p: MasalahRute, ulang: int = 1) -> HasilCari:
    """Menjalankan algoritma `ulang` kali dan mencatat waktu rata-rata (ms)."""
    fungsi = ALGORITMA[nama]
    mulai = time.perf_counter()
    for _ in range(ulang):
        hasil = fungsi(p)
    hasil.waktu_ms = (time.perf_counter() - mulai) * 1000 / ulang
    return hasil
