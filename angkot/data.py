"""
data.py
=======
Memuat data jaringan angkot Kota Sukabumi dari file Excel kelompok
(data/angkot_sukabumi.xlsx) dan menyajikannya sebagai graf berarah berbobot.

Struktur data:
- Simpul (node): ruas/titik jalan yang dilalui angkot, lengkap dengan koordinat
  lintang-bujur dan status (Node Lintasan / Node Transit / Hub Transit Utama).
- Sisi (edge): ruas berarah u -> v dengan bobot jarak (km) dan daftar kode
  trayek yang melewatinya. Graf berarah karena banyak trayek bersifat satu arah
  (loop) atau memiliki arus pergi-pulang yang berbeda.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

DATA_DEFAULT = Path(__file__).resolve().parent.parent / "data" / "angkot_sukabumi.xlsx"
JARI_JARI_BUMI_KM = 6371.0
STATUS_TRANSIT = {"Node Transit", "Hub Transit Utama"}


@dataclass(frozen=True)
class Simpul:
    kode: str          # contoh: N034
    nama: str          # contoh: Jl. R.E. Martadinata
    lintang: float
    bujur: float
    status: str        # Node Lintasan / Node Transit / Hub Transit Utama
    trayek: tuple[str, ...]


@dataclass(frozen=True)
class Sisi:
    kode: str          # contoh: E006
    asal: str          # nama simpul asal (u)
    tujuan: str        # nama simpul tujuan (v)
    jarak_km: float    # bobot g
    trayek: tuple[str, ...]


@dataclass
class Trayek:
    kode: str
    warna: str
    jurusan: str


@dataclass
class GrafAngkot:
    simpul: dict[str, Simpul] = field(default_factory=dict)
    sisi: dict[str, Sisi] = field(default_factory=dict)
    keluar: dict[str, list[Sisi]] = field(default_factory=dict)  # daftar ketetanggaan
    trayek: dict[str, Trayek] = field(default_factory=dict)

    # ------------------------------------------------------------------
    def haversine(self, a: str, b: str) -> float:
        """Jarak garis lurus (km) antara dua simpul dengan rumus Haversine."""
        s1, s2 = self.simpul[a], self.simpul[b]
        p1, p2 = math.radians(s1.lintang), math.radians(s2.lintang)
        dp = p2 - p1
        dl = math.radians(s2.bujur - s1.bujur)
        x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * JARI_JARI_BUMI_KM * math.asin(math.sqrt(x))

    def adalah_transit(self, nama: str) -> bool:
        """Simpul tempat penumpang boleh berganti trayek (aturan transit)."""
        return self.simpul[nama].status in STATUS_TRANSIT

    def faktor_alpha(self) -> float:
        """
        Faktor koreksi heuristik alpha = min(1, min_e  w(u,v) / haversine(u,v)).
        Dengan alpha ini, h(n) = alpha * haversine(n, tujuan) dijamin konsisten
        (dan karena itu admissible) walaupun koordinat simpul belum presisi.
        """
        rasio = [
            s.jarak_km / d
            for s in self.sisi.values()
            if (d := self.haversine(s.asal, s.tujuan)) > 1e-9
        ]
        return min(1.0, min(rasio))

    def kode_ke_nama(self, kode: str) -> str:
        for s in self.simpul.values():
            if s.kode == kode:
                return s.nama
        raise KeyError(kode)


def _daftar(teks) -> tuple[str, ...]:
    return tuple(t.strip() for t in str(teks).split(",") if t.strip())


def muat_graf(path: str | Path = DATA_DEFAULT) -> GrafAngkot:
    """Membaca sheet 1 (trayek), 3 (sisi), dan 4 (simpul) dari file Excel."""
    teks = {"Kode_Trayek": str, "Daftar_Kode_Trayek": str, "Daftar_Trayek": str}
    xl = pd.read_excel(path, sheet_name=None, dtype=teks)
    g = GrafAngkot()

    for _, r in xl["1_Master_Trayek"].iterrows():
        g.trayek[r.Kode_Trayek] = Trayek(r.Kode_Trayek, r.Warna, r.Jurusan)

    for _, r in xl["4_Node_Koordinat_Heuristik"].iterrows():
        g.simpul[r.Nama_Node] = Simpul(
            kode=r.Node_ID, nama=r.Nama_Node,
            lintang=float(r.Latitude), bujur=float(r.Longitude),
            status=r.Status_Node, trayek=_daftar(r.Daftar_Trayek),
        )
        g.keluar[r.Nama_Node] = []

    for _, r in xl["3_Graf_Edge_UCS_AStar"].iterrows():
        s = Sisi(r.Edge_ID, r.Node_Awal_u, r.Node_Tujuan_v,
                 float(r.Bobot_Jarak_g_KM), _daftar(r.Daftar_Kode_Trayek))
        g.sisi[s.kode] = s
        g.keluar[s.asal].append(s)
    return g
