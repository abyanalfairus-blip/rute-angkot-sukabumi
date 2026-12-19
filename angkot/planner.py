"""
planner.py
==========
Integrasi reasoning dan searching:

  masukan pengguna
     -> [1] forward chaining fase pra-pencarian (validasi, tarif, periode,
            penalti transit, ruas ditutup)
     -> [2] algoritma searching (BFS / UCS / A*) pada graf aktif
     -> [3] forward chaining fase evaluasi-segmen (jumlah transit & biaya)
     -> [4] forward chaining fase pasca-pencarian (estimasi waktu & rekomendasi)
     -> keluaran rute
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .data import GrafAngkot
from .reasoning import MesinInferensi
from .search import HasilCari, MasalahRute, jalankan


@dataclass
class Leg:
    """Satu kali naik angkot: trayek yang sama dari simpul naik ke simpul turun."""
    trayek: str
    naik: str
    turun: str
    jarak_km: float
    sisi: list[str] = field(default_factory=list)


@dataclass
class HasilRencana:
    fakta: dict
    jejak_aturan: list[str]
    hasil_cari: HasilCari | None = None
    legs: list[Leg] = field(default_factory=list)


def susun_leg(hasil: HasilCari) -> list[Leg]:
    legs: list[Leg] = []
    for node in hasil.node.lintasan()[1:]:
        a = node.aksi
        if legs and legs[-1].trayek == a.trayek:
            legs[-1].turun = a.sisi.tujuan
            legs[-1].jarak_km += a.sisi.jarak_km
            legs[-1].sisi.append(a.sisi.kode)
        else:
            legs.append(Leg(a.trayek, a.sisi.asal, a.sisi.tujuan, a.sisi.jarak_km, [a.sisi.kode]))
    return legs


def rencanakan(graf: GrafAngkot, fakta_masukan: dict, algoritma: str = "A*",
               ulang: int = 1, alpha: float | None = None) -> HasilRencana:
    mesin = MesinInferensi()

    # [1] Reasoning sebelum pencarian
    fakta, jejak = mesin.jalankan(fakta_masukan, "pra-pencarian")
    rencana = HasilRencana(fakta, jejak)
    if fakta.get("status") != "dijalankan":
        return rencana

    # [2] Searching dengan fungsi biaya & graf hasil reasoning
    masalah = MasalahRute(graf, fakta["titik_awal"], fakta["titik_tujuan"],
                          penalti_transit=fakta["penalti_transit"],
                          ruas_ditutup=fakta.get("sisi_dihapus", set()), alpha=alpha)
    hasil = jalankan(algoritma, masalah, ulang)
    rencana.hasil_cari = hasil
    fakta["rute_ditemukan"] = hasil.ditemukan

    # [3] Reasoning per segmen rute (aturan R18-R20)
    if hasil.ditemukan:
        for i, node in enumerate(hasil.node.lintasan()[1:], start=1):
            fakta.update(langkah=i, trayek_segmen=node.aksi.trayek, segmen_selesai=False,
                         simpul_transit=graf.adalah_transit(node.aksi.sisi.asal))
            fakta, j = mesin.jalankan(fakta, "evaluasi-segmen")
            jejak += [f"{k}@{i}" for k in j]
        fakta["total_jarak_km"] = round(hasil.node.jarak, 2)
        rencana.legs = susun_leg(hasil)

    # [4] Reasoning setelah pencarian (aturan R21-R24)
    fakta, j = mesin.jalankan(fakta, "pasca-pencarian")
    rencana.fakta, rencana.jejak_aturan = fakta, jejak + j
    return rencana
