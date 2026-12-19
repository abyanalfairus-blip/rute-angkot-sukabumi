# Sistem Rekomendasi Rute Angkot Kota Sukabumi

Project akhir Mata Kuliah Kecerdasan Buatan (5501029) — Kelompok 3, Kelas A,
Teknik Informatika Universitas Muhammadiyah Sukabumi.

Sistem ini mencari rute angkot antar-titik di Kota Sukabumi dengan **algoritma
searching** (BFS, UCS, A*) dan menentukan tarif, estimasi waktu, fungsi biaya,
serta rekomendasi dengan **reasoning forward chaining** (24 aturan).

## Struktur

```
data/angkot_sukabumi.xlsx   data trayek, sisi, simpul, aturan (+ catatan koreksi)
angkot/data.py              pemuatan graf, Haversine, faktor alpha heuristik
angkot/search.py            formulasi masalah, BFS, UCS, A*
angkot/reasoning.py         basis pengetahuan R01–R24 + mesin forward chaining
angkot/planner.py           integrasi reasoning -> searching -> reasoning
app.py                      antarmuka Streamlit
eksperimen.py               pengujian skenario S1–S5 dan kasus K1–K9
hasil/                      keluaran pengujian (JSON & CSV)
```

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py        # antarmuka
python eksperimen.py        # pengujian, hasil disimpan di folder hasil/
```

## Catatan data

Empat koordinat simpul pada data asli dikoreksi (lihat sheet `6_Catatan_Koreksi`).
Karena koordinat lain belum seluruhnya konsisten dengan jarak ruas, heuristik
A* memakai `h(n) = alpha × Haversine(n, tujuan)` dengan
`alpha = min(1, min w(u,v)/Haversine(u,v))` sehingga heuristik tetap konsisten
dan admissible. Nilai alpha dihitung otomatis dari data; jika koordinat diperbaiki,
alpha akan mendekati 1 dan A* makin efisien.
