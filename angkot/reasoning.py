"""
reasoning.py
============
Basis pengetahuan (24 aturan JIKA-MAKA) dan mesin inferensi forward chaining.

Fakta masukan (diisi pengguna):
  F1 titik_awal         : nama simpul
  F2 titik_tujuan       : nama simpul
  F3 kategori_penumpang : Umum | Mahasiswa | Pelajar
  F4 preferensi         : Terdekat | Hemat
  F5 jam_berangkat      : menit sejak 00.00 (0-1439)
  F6 ruas_ditutup       : himpunan kode sisi, boleh kosong

Mesin inferensi bekerja dengan siklus recognize-act:
  1. periksa aturan berurutan dari R01 (strategi resolusi konflik: urutan aturan),
  2. aturan pertama yang kondisinya terpenuhi dan belum pernah aktif (refraksi)
     dieksekusi dan menambahkan fakta baru ke memori kerja,
  3. ulangi dari atas sampai tidak ada aturan yang dapat aktif (titik tetap).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

Fakta = dict


@dataclass(frozen=True)
class Aturan:
    kode: str
    fase: str            # pra-pencarian | evaluasi-segmen | pasca-pencarian
    jika: str            # teks kondisi untuk laporan & antarmuka
    maka: str            # teks kesimpulan
    sumber: str
    kondisi: Callable[[Fakta], bool]
    aksi: Callable[[Fakta], Fakta]


def _jam(f: Fakta) -> int:
    return f.get("jam_berangkat", -1)


def _jam_sibuk(m: int) -> bool:          # 06.00-08.59 dan 15.00-17.59
    return 360 <= m < 540 or 900 <= m < 1080


SUMBER_TARIF = "Fatimah (2022); sheet 5 R01-R02"
SUMBER_HUBDAT = "Direktorat Jenderal Perhubungan Darat (2002)"
SUMBER_ASUMSI = "Asumsi perancangan kelompok"

ATURAN: list[Aturan] = [
    # ---------------- A. Validasi dan ketersediaan layanan ----------------
    Aturan("R01", "pra-pencarian", "F1 = F2", "status = tidak_perlu (sudah di tujuan)",
           "Definisi goal test",
           lambda f: f["titik_awal"] == f["titik_tujuan"],
           lambda f: {"status": "tidak_perlu"}),
    Aturan("R02", "pra-pencarian", "F5 < 05.00 ATAU F5 >= 21.00", "layanan = tidak_tersedia",
           SUMBER_ASUMSI,
           lambda f: _jam(f) < 300 or _jam(f) >= 1260,
           lambda f: {"layanan": "tidak_tersedia"}),
    Aturan("R03", "pra-pencarian", "05.00 <= F5 < 21.00", "layanan = tersedia",
           SUMBER_ASUMSI,
           lambda f: 300 <= _jam(f) < 1260,
           lambda f: {"layanan": "tersedia"}),
    Aturan("R04", "pra-pencarian", "layanan = tidak_tersedia DAN status belum ditetapkan",
           "status = ditolak (angkot tidak beroperasi)", SUMBER_ASUMSI,
           lambda f: f.get("layanan") == "tidak_tersedia" and "status" not in f,
           lambda f: {"status": "ditolak"}),
    Aturan("R05", "pra-pencarian", "layanan = tersedia DAN F1 != F2", "status = dijalankan",
           "Definisi goal test",
           lambda f: f.get("layanan") == "tersedia" and f["titik_awal"] != f["titik_tujuan"],
           lambda f: {"status": "dijalankan"}),
    # ---------------- B. Penentuan tarif ----------------
    Aturan("R06", "pra-pencarian", "F3 = Mahasiswa", "kategori_tarif = Umum",
           SUMBER_TARIF, lambda f: f["kategori_penumpang"] == "Mahasiswa",
           lambda f: {"kategori_tarif": "Umum"}),
    Aturan("R07", "pra-pencarian", "F3 = Umum", "kategori_tarif = Umum",
           SUMBER_TARIF, lambda f: f["kategori_penumpang"] == "Umum",
           lambda f: {"kategori_tarif": "Umum"}),
    Aturan("R08", "pra-pencarian", "F3 = Pelajar", "kategori_tarif = Pelajar",
           SUMBER_TARIF, lambda f: f["kategori_penumpang"] == "Pelajar",
           lambda f: {"kategori_tarif": "Pelajar"}),
    Aturan("R09", "pra-pencarian", "kategori_tarif = Umum", "tarif_per_naik = Rp6.000",
           SUMBER_TARIF, lambda f: f.get("kategori_tarif") == "Umum",
           lambda f: {"tarif_per_naik": 6000}),
    Aturan("R10", "pra-pencarian", "kategori_tarif = Pelajar", "tarif_per_naik = Rp3.000",
           SUMBER_TARIF, lambda f: f.get("kategori_tarif") == "Pelajar",
           lambda f: {"tarif_per_naik": 3000}),
    # ---------------- C. Periode perjalanan dan parameter waktu ----------------
    Aturan("R11", "pra-pencarian", "layanan = tersedia DAN F5 di 06.00-08.59 atau 15.00-17.59",
           "periode = jam_sibuk", SUMBER_ASUMSI,
           lambda f: f.get("layanan") == "tersedia" and _jam_sibuk(_jam(f)),
           lambda f: {"periode": "jam_sibuk"}),
    Aturan("R12", "pra-pencarian", "layanan = tersedia DAN F5 di luar jam sibuk",
           "periode = normal", SUMBER_ASUMSI,
           lambda f: f.get("layanan") == "tersedia" and not _jam_sibuk(_jam(f)),
           lambda f: {"periode": "normal"}),
    Aturan("R13", "pra-pencarian", "periode = jam_sibuk",
           "kecepatan = 11 km/jam; waktu_tunggu = 10 menit", SUMBER_HUBDAT,
           lambda f: f.get("periode") == "jam_sibuk",
           lambda f: {"kecepatan_kmj": 11, "waktu_tunggu_mnt": 10}),
    Aturan("R14", "pra-pencarian", "periode = normal",
           "kecepatan = 25 km/jam; waktu_tunggu = 5 menit", SUMBER_HUBDAT,
           lambda f: f.get("periode") == "normal",
           lambda f: {"kecepatan_kmj": 25, "waktu_tunggu_mnt": 5}),
    # ---------------- D. Preferensi -> fungsi biaya pencarian ----------------
    Aturan("R15", "pra-pencarian", "F4 = Terdekat",
           "penalti_transit = 0,001 km (hanya pemecah seri); biaya = jarak",
           "Sheet 5 R06", lambda f: f["preferensi"] == "Terdekat",
           lambda f: {"penalti_transit": 0.001, "mode_biaya": "jarak"}),
    Aturan("R16", "pra-pencarian", "F4 = Hemat",
           "penalti_transit = 100 km-ekuivalen; biaya = transit, lalu jarak",
           "Sheet 5 R07", lambda f: f["preferensi"] == "Hemat",
           lambda f: {"penalti_transit": 100.0, "mode_biaya": "transit"}),
    # ---------------- E. Kondisi ruas -> graf aktif ----------------
    Aturan("R17", "pra-pencarian", "F6 tidak kosong", "setiap sisi pada F6 dihapus dari graf aktif",
           SUMBER_ASUMSI, lambda f: bool(f.get("ruas_ditutup")),
           lambda f: {"sisi_dihapus": set(f["ruas_ditutup"])}),
    # ---------------- F. Evaluasi tiap segmen rute ----------------
    Aturan("R18", "evaluasi-segmen", "langkah = 1",
           "jumlah_naik = 1; jumlah_transit = 0; total_biaya = tarif_per_naik", "Sheet 5 R03",
           lambda f: f["langkah"] == 1 and not f["segmen_selesai"],
           lambda f: {"jumlah_naik": 1, "jumlah_transit": 0, "total_biaya": f["tarif_per_naik"],
                      "trayek_aktif": f["trayek_segmen"], "segmen_selesai": True}),
    Aturan("R19", "evaluasi-segmen", "langkah > 1 DAN trayek_segmen = trayek_aktif",
           "tetap di angkot yang sama; biaya + 0", "Sheet 5 R04",
           lambda f: (f["langkah"] > 1 and not f["segmen_selesai"]
                      and f["trayek_segmen"] == f["trayek_aktif"]),
           lambda f: {"segmen_selesai": True}),
    Aturan("R20", "evaluasi-segmen",
           "langkah > 1 DAN trayek_segmen != trayek_aktif DAN simpul berstatus transit/hub",
           "jumlah_transit + 1; jumlah_naik + 1; total_biaya + tarif_per_naik", "Sheet 5 R05",
           lambda f: (f["langkah"] > 1 and not f["segmen_selesai"]
                      and f["trayek_segmen"] != f["trayek_aktif"] and f["simpul_transit"]),
           lambda f: {"jumlah_transit": f["jumlah_transit"] + 1,
                      "jumlah_naik": f["jumlah_naik"] + 1,
                      "total_biaya": f["total_biaya"] + f["tarif_per_naik"],
                      "trayek_aktif": f["trayek_segmen"], "segmen_selesai": True}),
    # ---------------- G. Kesimpulan dan rekomendasi ----------------
    Aturan("R21", "pasca-pencarian", "status = dijalankan DAN rute tidak ditemukan",
           "rekomendasi = rute tidak tersedia; buka ruas atau ubah titik", SUMBER_ASUMSI,
           lambda f: f.get("status") == "dijalankan" and not f.get("rute_ditemukan"),
           lambda f: {"rekomendasi": "Rute tidak tersedia. Buka kembali ruas yang ditutup "
                                     "atau pilih titik lain."}),
    Aturan("R22", "pasca-pencarian", "rute ditemukan",
           "estimasi_waktu = jarak/kecepatan x 60 + jumlah_naik x waktu_tunggu", SUMBER_HUBDAT,
           lambda f: bool(f.get("rute_ditemukan")),
           lambda f: {"estimasi_menit": round(f["total_jarak_km"] / f["kecepatan_kmj"] * 60
                                              + f["jumlah_naik"] * f["waktu_tunggu_mnt"])}),
    Aturan("R23", "pasca-pencarian", "rute ditemukan DAN jumlah_transit = 0",
           "catatan = rute langsung tanpa ganti angkot", "Sheet 5 R07",
           lambda f: bool(f.get("rute_ditemukan")) and f.get("jumlah_transit") == 0,
           lambda f: {"catatan": "Rute langsung tanpa ganti angkot."}),
    Aturan("R24", "pasca-pencarian", "jumlah_transit > 2",
           "peringatan = melebihi batas pergantian maksimum 2 kali", SUMBER_HUBDAT,
           lambda f: f.get("jumlah_transit", 0) > 2,
           lambda f: {"peringatan": "Jumlah pergantian angkot melebihi batas maksimum "
                                    "2 kali pada pedoman pelayanan angkutan perkotaan."}),
]


class MesinInferensi:
    """Forward chaining dengan resolusi konflik berdasarkan urutan aturan + refraksi."""

    def __init__(self, aturan: list[Aturan] = ATURAN):
        self.aturan = aturan

    def jalankan(self, fakta: Fakta, fase: str) -> tuple[Fakta, list[str]]:
        memori = dict(fakta)                          # memori kerja
        kandidat = [r for r in self.aturan if r.fase == fase]
        aktif: list[str] = []                          # jejak aturan yang aktif
        berubah = True
        while berubah:                                 # ulangi hingga titik tetap
            berubah = False
            for r in kandidat:                         # periksa berurutan R01, R02, ...
                if r.kode in aktif:                    # refraksi: aktif sekali saja
                    continue
                if r.kondisi(memori):                  # JIKA terpenuhi
                    memori.update(r.aksi(memori))      # MAKA: tambah fakta baru
                    aktif.append(r.kode)
                    berubah = True
                    break                              # kembali ke aturan pertama
        return memori, aktif
