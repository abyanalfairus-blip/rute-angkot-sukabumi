"""
app.py - Antarmuka Streamlit Sistem Rekomendasi Rute Angkot Kota Sukabumi

Jalankan:  streamlit run app.py
"""
from __future__ import annotations

import datetime as dt

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from angkot import ATURAN, MasalahRute, jalankan, muat_graf, rencanakan

st.set_page_config(page_title="Rute Angkot Kota Sukabumi", page_icon="🚐", layout="wide")


@st.cache_resource
def graf():
    return muat_graf()


G = graf()
NAMA = sorted(G.simpul, key=lambda n: G.simpul[n].kode)
LABEL = {n: f"{G.simpul[n].kode} · {n}" for n in NAMA}
WARNA_LEG = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b", "#e377c2"]

# ------------------------------ Masukan ------------------------------
with st.sidebar:
    st.header("Masukan Perjalanan")
    awal = st.selectbox("Titik awal (F1)", NAMA, index=NAMA.index("Jl. R. Syamsudin, SH"),
                        format_func=LABEL.get)
    tujuan = st.selectbox("Titik tujuan (F2)", NAMA, index=NAMA.index("Pasar Cisaat"),
                          format_func=LABEL.get)
    kategori = st.radio("Kategori penumpang (F3)", ["Umum", "Mahasiswa", "Pelajar"], index=1,
                        horizontal=True)
    preferensi = st.radio("Preferensi (F4)", ["Terdekat", "Hemat"], horizontal=True,
                          help="Terdekat = jarak minimum; Hemat = transit/biaya minimum")
    jam = st.time_input("Jam berangkat (F5)", dt.time(7, 0), step=dt.timedelta(minutes=15))
    ditutup = st.multiselect(
        "Ruas ditutup (F6)", sorted(G.sisi),
        format_func=lambda k: f"{k}: {G.sisi[k].asal} → {G.sisi[k].tujuan}")
    algoritma = st.radio("Algoritma", ["A*", "UCS", "BFS"], horizontal=True)

fakta = dict(titik_awal=awal, titik_tujuan=tujuan, kategori_penumpang=kategori,
             preferensi=preferensi, jam_berangkat=jam.hour * 60 + jam.minute,
             ruas_ditutup=set(ditutup))
rencana = rencanakan(G, fakta, algoritma)
f = rencana.fakta

st.title("🚐 Rekomendasi Rute Angkot Kota Sukabumi")
st.caption(f"{len(G.simpul)} simpul · {len(G.sisi)} sisi berarah · {len(G.trayek)} trayek · "
           f"heuristik h(n) = α·Haversine, α = {G.faktor_alpha():.4f}")

# ------------------------------ Keluaran ------------------------------
if f.get("status") == "tidak_perlu":
    st.info("Titik awal sama dengan titik tujuan. Tidak perlu naik angkot (R01).")
elif f.get("status") == "ditolak":
    st.error("Angkot tidak beroperasi pada jam tersebut (R02, R04). Pilih jam 05.00–20.59.")
elif not f.get("rute_ditemukan"):
    st.warning(f.get("rekomendasi", "Rute tidak ditemukan."))
else:
    hc = rencana.hasil_cari
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total jarak", f"{f['total_jarak_km']:.2f} km")
    k2.metric("Jumlah transit", f["jumlah_transit"])
    k3.metric("Total biaya", f"Rp{f['total_biaya']:,}".replace(",", "."))
    k4.metric("Estimasi waktu", f"± {f['estimasi_menit']} menit")
    k5.metric("Simpul diekspansi", hc.diekspansi)
    if f.get("catatan"):
        st.success(f["catatan"])
    if f.get("peringatan"):
        st.warning(f["peringatan"] + " Coba preferensi **Hemat**.")

    kiri, kanan = st.columns([1.35, 1])
    with kiri:
        st.subheader("Panduan perjalanan")
        baris = []
        for i, leg in enumerate(rencana.legs, start=1):
            t = G.trayek[leg.trayek]
            baris.append({"Naik ke-": i, "Trayek": f"{t.kode} ({t.warna})",
                          "Naik di": leg.naik, "Turun di": leg.turun,
                          "Jarak (km)": round(leg.jarak_km, 2)})
        st.dataframe(pd.DataFrame(baris), hide_index=True, use_container_width=True)
        st.caption(f"Tarif {f['kategori_tarif']} Rp{f['tarif_per_naik']:,} per naik · periode "
                   f"{f['periode'].replace('_', ' ')} · kecepatan {f['kecepatan_kmj']} km/jam · "
                   f"waktu tunggu {f['waktu_tunggu_mnt']} menit".replace(",", "."))
    with kanan:
        st.subheader("Peta skematis rute")
        fig, ax = plt.subplots(figsize=(6, 4.6))
        for s in G.sisi.values():
            a, b = G.simpul[s.asal], G.simpul[s.tujuan]
            ls = ":" if s.kode in ditutup else "-"
            ax.plot([a.bujur, b.bujur], [a.lintang, b.lintang], ls, color="#c9c9c9", lw=0.8, zorder=1)
        for i, leg in enumerate(rencana.legs):
            for kode in leg.sisi:
                s = G.sisi[kode]
                a, b = G.simpul[s.asal], G.simpul[s.tujuan]
                ax.annotate("", xy=(b.bujur, b.lintang), xytext=(a.bujur, a.lintang),
                            arrowprops=dict(arrowstyle="-|>", color=WARNA_LEG[i % 7], lw=2.4))
        for n in G.simpul.values():
            ax.scatter(n.bujur, n.lintang, s=14, color="#555555", zorder=2)
        for n in (awal, tujuan):
            s = G.simpul[n]
            ax.scatter(s.bujur, s.lintang, s=90, color="#111111", zorder=3)
            ax.annotate(s.kode, (s.bujur, s.lintang), xytext=(4, 4), textcoords="offset points",
                        fontsize=9, weight="bold")
        ax.set_xlabel("Bujur"); ax.set_ylabel("Lintang")
        ax.tick_params(labelsize=7); ax.grid(alpha=0.25)
        st.pyplot(fig, use_container_width=True)

# ------------------------------ Tab tambahan ------------------------------
tab1, tab2, tab3 = st.tabs(["Perbandingan algoritma", "Jejak reasoning", "Basis pengetahuan"])
with tab1:
    if f.get("status") == "dijalankan":
        rows = []
        for label, alg, alpha in [("BFS", "BFS", None), ("UCS", "UCS", None), ("A*", "A*", None),
                                  ("A* (h murni)", "A*", 1.0)]:
            p = MasalahRute(G, awal, tujuan, f["penalti_transit"], f.get("sisi_dihapus"), alpha)
            r = jalankan(alg, p, ulang=50)
            rows.append({"Algoritma": label,
                         "Jarak (km)": round(r.node.jarak, 2) if r.ditemukan else None,
                         "Path cost": round(r.node.g, 3) if r.ditemukan else None,
                         "Simpul diekspansi": r.diekspansi, "Dibangkitkan": r.dibangkitkan,
                         "Waktu (ms)": round(r.waktu_ms, 3)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
with tab2:
    teks = {r.kode: r for r in ATURAN}
    for kode in rencana.jejak_aturan:
        r = teks[kode.split("@")[0]]
        langkah = f" (segmen {kode.split('@')[1]})" if "@" in kode else ""
        st.markdown(f"**{r.kode}**{langkah}: JIKA {r.jika} MAKA {r.maka}")
with tab3:
    st.dataframe(pd.DataFrame([{"Kode": r.kode, "Fase": r.fase, "JIKA": r.jika, "MAKA": r.maka,
                                "Sumber": r.sumber} for r in ATURAN]),
                 hide_index=True, use_container_width=True)
