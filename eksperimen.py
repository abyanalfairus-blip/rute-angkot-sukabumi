"""
eksperimen.py
=============
Menjalankan skenario pengujian searching (S1-S5) dan kasus pengujian
reasoning (K1-K8), lalu menyimpan hasilnya ke folder hasil/.

Jalankan:  python eksperimen.py
"""
from __future__ import annotations

import csv
import json
import platform
import sys
from pathlib import Path

from angkot import MasalahRute, jalankan, muat_graf, rencanakan

ULANG = 300                     # waktu eksekusi dirata-ratakan dari 300 kali jalan
HASIL = Path(__file__).parent / "hasil"
HASIL.mkdir(exist_ok=True)


def jam(teks: str) -> int:
    h, m = teks.split(".")
    return int(h) * 60 + int(m)


SKENARIO = [
    dict(kode="S1", titik_awal="Jl. R. Syamsudin, SH", titik_tujuan="Pasar Cisaat",
         kategori_penumpang="Mahasiswa", preferensi="Terdekat", jam="07.00", ruas_ditutup=[]),
    dict(kode="S2", titik_awal="Pasar Cisaat", titik_tujuan="Terminal Jubleg",
         kategori_penumpang="Umum", preferensi="Hemat", jam="10.00", ruas_ditutup=[]),
    dict(kode="S3", titik_awal="Kawasan Selabintana", titik_tujuan="Cikundul",
         kategori_penumpang="Pelajar", preferensi="Terdekat", jam="13.00", ruas_ditutup=[]),
    dict(kode="S4", titik_awal="Jl. R. Syamsudin, SH", titik_tujuan="Pasar Cisaat",
         kategori_penumpang="Mahasiswa", preferensi="Hemat", jam="07.00", ruas_ditutup=[]),
    dict(kode="S5", titik_awal="Kawasan Selabintana", titik_tujuan="Cikundul",
         kategori_penumpang="Pelajar", preferensi="Terdekat", jam="13.00", ruas_ditutup=["E048"]),
]

VARIAN = [("BFS", "BFS", None), ("UCS", "UCS", None), ("A*", "A*", None),
          ("A* (h murni)", "A*", 1.0)]


def fakta_dari(s: dict) -> dict:
    return dict(titik_awal=s["titik_awal"], titik_tujuan=s["titik_tujuan"],
                kategori_penumpang=s["kategori_penumpang"], preferensi=s["preferensi"],
                jam_berangkat=jam(s["jam"]), ruas_ditutup=set(s["ruas_ditutup"]))


def ringkas_rute(graf, rencana) -> str:
    bagian = []
    for leg in rencana.legs:
        bagian.append(f"{graf.simpul[leg.naik].kode}-[{leg.trayek}]->{graf.simpul[leg.turun].kode}")
    return "; ".join(bagian)


def uji_searching(graf) -> list[dict]:
    baris = []
    for s in SKENARIO:
        for label, alg, alpha in VARIAN:
            r = rencanakan(graf, fakta_dari(s), alg, ULANG, alpha)
            f, hc = r.fakta, r.hasil_cari
            baris.append(dict(
                skenario=s["kode"], algoritma=label,
                rute=ringkas_rute(graf, r),
                simpul=[graf.simpul[n.state.simpul].kode for n in hc.node.lintasan()],
                path_cost=round(hc.node.g, 3), jarak_km=round(hc.node.jarak, 2),
                transit=f["jumlah_transit"], naik=f["jumlah_naik"], biaya=f["total_biaya"],
                estimasi_menit=f["estimasi_menit"], diekspansi=hc.diekspansi,
                dibangkitkan=hc.dibangkitkan, waktu_ms=round(hc.waktu_ms, 4),
                jejak=r.jejak_aturan, peringatan=f.get("peringatan", ""),
                catatan=f.get("catatan", "")))
    return baris


KASUS = [
    ("K1", dict(titik_awal="Jl. R. Syamsudin, SH", titik_tujuan="Pasar Cisaat",
                kategori_penumpang="Mahasiswa", preferensi="Terdekat", jam_berangkat=jam("07.00")),
     "kategori_tarif = Umum; tarif Rp6.000; jam_sibuk; 11 km/jam; tunggu 10 menit"),
    ("K2", dict(titik_awal="Kawasan Selabintana", titik_tujuan="Cikundul",
                kategori_penumpang="Pelajar", preferensi="Terdekat", jam_berangkat=jam("13.00")),
     "kategori_tarif = Pelajar; tarif Rp3.000; periode normal; 25 km/jam; tunggu 5 menit"),
    ("K3", dict(titik_awal="Pasar Cisaat", titik_tujuan="Terminal Jubleg",
                kategori_penumpang="Umum", preferensi="Hemat", jam_berangkat=jam("04.30")),
     "layanan tidak tersedia; pencarian ditolak"),
    ("K4", dict(titik_awal="Jl. Siliwangi", titik_tujuan="Jl. Siliwangi",
                kategori_penumpang="Umum", preferensi="Terdekat", jam_berangkat=jam("09.00")),
     "status tidak_perlu; pencarian tidak dijalankan"),
    ("K5", dict(titik_awal="Pasar Cisaat", titik_tujuan="Terminal Jubleg",
                kategori_penumpang="Umum", preferensi="Hemat", jam_berangkat=jam("16.30")),
     "penalti transit 100; jam_sibuk; rute minim transit"),
    ("K6", dict(titik_awal="Kawasan Selabintana", titik_tujuan="Cikundul",
                kategori_penumpang="Pelajar", preferensi="Terdekat", jam_berangkat=jam("13.00"),
                ruas_ditutup={"E048"}),
     "sisi E048 dihapus; rute baru tanpa E048"),
    ("K7", dict(titik_awal="Terminal Lembursitu", titik_tujuan="Jl. R. Syamsudin, SH",
                kategori_penumpang="Mahasiswa", preferensi="Terdekat", jam_berangkat=jam("20.30")),
     "periode normal; transit > 2 sehingga muncul peringatan batas pergantian"),
    ("K8", dict(titik_awal="Jl. Jend. Sudirman", titik_tujuan="Jl. Veteran II",
                kategori_penumpang="Pelajar", preferensi="Terdekat", jam_berangkat=jam("09.30")),
     "rute langsung tanpa ganti angkot; biaya Rp3.000"),
    ("K9", dict(titik_awal="Jl. Jend. Sudirman", titik_tujuan="Kawasan Selabintana",
                kategori_penumpang="Umum", preferensi="Terdekat", jam_berangkat=jam("10.00"),
                ruas_ditutup={"E003", "E013", "E094"}),
     "semua sisi keluar Jl. Jend. Sudirman ditutup; rute tidak tersedia"),
]


def uji_reasoning(graf) -> list[dict]:
    baris = []
    for kode, fakta, harapan in KASUS:
        fakta.setdefault("ruas_ditutup", set())
        r = rencanakan(graf, fakta, "A*")
        f = r.fakta
        baris.append(dict(kasus=kode, masukan=fakta, harapan=harapan,
                          status=f.get("status"), layanan=f.get("layanan"),
                          kategori_tarif=f.get("kategori_tarif"), tarif=f.get("tarif_per_naik"),
                          periode=f.get("periode"), kecepatan=f.get("kecepatan_kmj"),
                          tunggu=f.get("waktu_tunggu_mnt"), penalti=f.get("penalti_transit"),
                          rute_ditemukan=f.get("rute_ditemukan"), transit=f.get("jumlah_transit"),
                          biaya=f.get("total_biaya"), estimasi=f.get("estimasi_menit"),
                          jarak=f.get("total_jarak_km"), catatan=f.get("catatan"),
                          peringatan=f.get("peringatan"), rekomendasi=f.get("rekomendasi"),
                          rute=ringkas_rute(graf, r) if r.legs else "",
                          jejak=r.jejak_aturan))
    return baris


def main() -> None:
    graf = muat_graf()
    info = dict(python=sys.version.split()[0], platform=platform.platform(),
                prosesor=platform.processor() or platform.machine(),
                alpha=round(graf.faktor_alpha(), 4), simpul=len(graf.simpul),
                sisi=len(graf.sisi), ulang=ULANG)
    hasil = dict(info=info, searching=uji_searching(graf), reasoning=uji_reasoning(graf))
    (HASIL / "hasil_pengujian.json").write_text(
        json.dumps(hasil, indent=2, ensure_ascii=False, default=list), encoding="utf-8")
    with open(HASIL / "perbandingan_algoritma.csv", "w", newline="", encoding="utf-8") as fh:
        kolom = ["skenario", "algoritma", "rute", "jarak_km", "path_cost", "transit",
                 "biaya", "estimasi_menit", "diekspansi", "dibangkitkan", "waktu_ms"]
        w = csv.DictWriter(fh, fieldnames=kolom, extrasaction="ignore")
        w.writeheader()
        w.writerows(hasil["searching"])
    print(json.dumps(info, indent=2))
    for b in hasil["searching"]:
        print(f"{b['skenario']} {b['algoritma']:<13} jarak={b['jarak_km']:<6} cost={b['path_cost']:<9}"
              f" transit={b['transit']} biaya={b['biaya']} t={b['estimasi_menit']}m "
              f"exp={b['diekspansi']:<4} gen={b['dibangkitkan']:<4} {b['waktu_ms']} ms | {b['rute']}")
    for b in hasil["reasoning"]:
        print(b["kasus"], b["status"], b["kategori_tarif"], b["tarif"], b["periode"],
              b["kecepatan"], b["tunggu"], b["penalti"], b["transit"], b["biaya"], b["estimasi"],
              b["catatan"], b["peringatan"], b["rekomendasi"], "|", b["rute"], "|", " ".join(b["jejak"]))


if __name__ == "__main__":
    main()
