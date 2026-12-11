# ============================================================
# app.py  ->  OTAK PROGRAM (APLIKASI WEB STREAMLIT)
# Sistem Inventarisasi dan Identifikasi Batuan
#
# Jalankan setelah setup_awal.py:   streamlit run app.py
#
# Peta materi:
#   MODUL 1 : syntax, komentar, variabel, operator, if/for/break/continue, fungsi
#   MODUL 2 : list, tuple, set, dictionary
#   MODUL 3 : class Batuan & class DatabaseBatuan (OOP)
#   MODUL 4 : file handling (foto & CSV) + NumPy, Pandas, SciPy
#   MODUL 5 : grafik Matplotlib (bar chart & line chart)
#   MODUL 6 : database SQLite (INSERT, SELECT, DELETE)
# ============================================================

import os
import sqlite3
from datetime import datetime

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib.pyplot as plt
import streamlit as st

# ------------------------------------------------------------
# MODUL 1 & 2 : KONSTANTA, TUPLE, LIST, SET, DICTIONARY
# ------------------------------------------------------------
NAMA_DB = "batuan.db"
FOLDER_FOTO = "foto_batuan"
FOLDER_DATA = "data"

JENIS_BATUAN = ("Beku", "Sedimen", "Metamorf")        # tuple

PILIHAN = {                                            # dictionary berisi list
    "warna": ["Terang", "Gelap", "Abu-abu", "Putih", "Cokelat", "Merah", "Hijau", "Hitam"],
    "tekstur": ["Faneritik", "Afanitik", "Porfiritik", "Gelas",
                "Klastik", "Non-klastik", "Kristalin"],
    "struktur": ["Masif", "Vesikuler", "Amigdaloidal",
                 "Berlapis", "Laminasi", "Foliasi", "Non-foliasi", "Bantal"],
}

# Aturan klasifikasi sederhana (dictionary berisi set)
ATURAN = {
    "Beku": {
        "tekstur": {"Faneritik", "Afanitik", "Porfiritik", "Gelas"},
        "struktur": {"Masif", "Vesikuler", "Amigdaloidal", "Bantal"},
        "mineral": {"kuarsa", "ortoklas", "plagioklas", "biotit",
                    "hornblende", "piroksen", "olivin"},
    },
    "Sedimen": {
        "tekstur": {"Klastik", "Non-klastik"},
        "struktur": {"Berlapis", "Laminasi"},
        "mineral": {"kalsit", "dolomit", "lempung", "gipsum", "halit", "fosil"},
    },
    "Metamorf": {
        "tekstur": {"Kristalin"},
        "struktur": {"Foliasi", "Non-foliasi"},
        "mineral": {"garnet", "mika", "muskovit", "klorit",
                    "staurolit", "kianit", "serpentin", "talk"},
    },
}


# Keterangan tiap jenis (ditampilkan di menu Detail Sampel)
DESKRIPSI_JENIS = {
    "Beku": "Terbentuk dari pembekuan magma/lava, baik di dalam bumi maupun di permukaan.",
    "Sedimen": "Terbentuk dari endapan material hasil pelapukan/erosi atau proses kimia-organik.",
    "Metamorf": "Terbentuk dari batuan lain yang berubah karena tekanan dan suhu tinggi.",
}


def teks(nilai):
    """Ubah nilai kosong (None/NaN) dari database jadi string kosong."""
    return nilai if isinstance(nilai, str) else ""


# ------------------------------------------------------------
# MODUL 1 : FUNGSI (logika klasifikasi)
# ------------------------------------------------------------
def ubah_mineral_ke_set(teks):
    """'Kuarsa, Biotit' -> {'kuarsa', 'biotit'}"""
    return {m.strip().lower() for m in teks.split(",") if m.strip() != ""}


def tentukan_jenis(tekstur, struktur, mineral_teks):
    """Beri skor tiap jenis: tekstur cocok +2, struktur cocok +2, tiap mineral cocok +1."""
    mineral = ubah_mineral_ke_set(mineral_teks)
    skor = {}
    for jenis, aturan in ATURAN.items():
        nilai = 0
        if tekstur in aturan["tekstur"]:
            nilai += 2
        if struktur in aturan["struktur"]:
            nilai += 2
        nilai += len(mineral & aturan["mineral"])   # irisan set
        skor[jenis] = nilai

    terbaik = max(skor, key=skor.get)
    if skor[terbaik] == 0:
        return "Tidak teridentifikasi", skor
    return terbaik, skor


# ------------------------------------------------------------
# MODUL 3 : CLASS / OOP
# ------------------------------------------------------------
class Batuan:
    def __init__(self, nama, warna, tekstur, struktur, mineral,
                 latitude=0.0, longitude=0.0, lokasi="", sumber=""):
        self.nama = nama.strip().title()
        self.warna = warna
        self.tekstur = tekstur
        self.struktur = struktur
        self.mineral = mineral
        self.latitude = latitude
        self.longitude = longitude
        self.lokasi = lokasi
        self.sumber = sumber
        self.jenis, self.skor = tentukan_jenis(tekstur, struktur, mineral)

    def tampilkan(self):
        return f"{self.nama} -> batuan {self.jenis} (tekstur {self.tekstur}, struktur {self.struktur})"

    def keyakinan(self):
        total = sum(self.skor.values())
        if total == 0:
            return 0.0
        return round(self.skor.get(self.jenis, 0) / total * 100, 1)


class DatabaseBatuan:
    KOLOM_CARI = ("nama", "warna", "tekstur", "struktur", "mineral", "jenis")

    def __init__(self, path_db):
        self.path_db = path_db

    def _koneksi(self):
        return sqlite3.connect(self.path_db)

    def tambah(self, batuan, nama_foto=""):
        sql = """INSERT INTO sampel
                 (nama, warna, tekstur, struktur, mineral, jenis,
                  latitude, longitude, tanggal, lokasi, sumber, foto)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
        data = (batuan.nama, batuan.warna, batuan.tekstur, batuan.struktur,
                batuan.mineral, batuan.jenis, batuan.latitude, batuan.longitude,
                datetime.now().strftime("%Y-%m-%d"), batuan.lokasi, batuan.sumber, nama_foto)
        with self._koneksi() as conn:
            conn.execute(sql, data)

    def ambil_semua(self):
        with self._koneksi() as conn:
            return pd.read_sql_query("SELECT * FROM sampel ORDER BY id", conn)

    def cari(self, kata, kolom):
        if kolom not in self.KOLOM_CARI:      # cegah SQL injection lewat nama kolom
            kolom = "nama"
        sql = f"SELECT * FROM sampel WHERE {kolom} LIKE ? ORDER BY id"
        with self._koneksi() as conn:
            return pd.read_sql_query(sql, conn, params=(f"%{kata}%",))

    def hapus(self, id_sampel):
        with self._koneksi() as conn:
            hasil = conn.execute("SELECT foto FROM sampel WHERE id = ?", (id_sampel,)).fetchone()
            if hasil is None:
                return False
            conn.execute("DELETE FROM sampel WHERE id = ?", (id_sampel,))
        # hapus juga file fotonya (file handling)
        if hasil[0]:
            path = os.path.join(FOLDER_FOTO, hasil[0])
            if os.path.exists(path):
                os.remove(path)
        return True


# ------------------------------------------------------------
# MODUL 4 : FILE HANDLING + NUMPY / PANDAS / SCIPY
# ------------------------------------------------------------
def simpan_foto(file_upload, nama_batuan):
    if file_upload is None:
        return ""
    ekstensi = os.path.splitext(file_upload.name)[1].lower()
    waktu = datetime.now().strftime("%Y%m%d%H%M%S")
    nama_file = f"{nama_batuan.replace(' ', '_')}_{waktu}{ekstensi}"
    with open(os.path.join(FOLDER_FOTO, nama_file), "wb") as f:
        f.write(file_upload.getbuffer())
    return nama_file


def hitung_statistik(df):
    jumlah = df["jenis"].value_counts().reindex(JENIS_BATUAN, fill_value=0)
    arr = np.array(jumlah.values, dtype=float)          # NumPy array
    total = arr.sum()
    persen = np.round(arr / total * 100, 1) if total > 0 else np.zeros(len(arr))

    tabel = pd.DataFrame({
        "Jenis Batuan": JENIS_BATUAN,
        "Jumlah": arr.astype(int),
        "Persentase (%)": persen,
    })
    info = {"total": int(total), "rata": float(np.mean(arr)),
            "std": float(np.std(arr)), "p": None}
    if total > 0:
        _, p = stats.chisquare(arr)                      # SciPy: uji sebaran merata
        info["p"] = float(p)
    return tabel, info


# ============================================================
# TAMPILAN WEB STREAMLIT
# ============================================================
st.set_page_config(page_title="Sistem Inventarisasi dan Identifikasi Batuan",
                   page_icon="🪨", layout="wide")
st.title("🪨 Sistem Inventarisasi dan Identifikasi Batuan")
st.caption("Tugas Besar Teknik Pemrograman")

if not os.path.exists(NAMA_DB):
    st.error("Database belum ada. Jalankan dulu:  python setup_awal.py")
    st.stop()
os.makedirs(FOLDER_FOTO, exist_ok=True)
os.makedirs(FOLDER_DATA, exist_ok=True)

db = DatabaseBatuan(NAMA_DB)
menu = st.sidebar.radio("Menu", ["🏠 Beranda", "➕ Input & Identifikasi", "🔍 Pencarian",
                                 "📍 Detail Sampel", "🖼️ Data & Foto", "📊 Statistik & Grafik"])

# ---------------- BERANDA ----------------
if menu == "🏠 Beranda":
    df = db.ambil_semua()
    st.subheader("Ringkasan")
    kolom = st.columns(4)
    kolom[0].metric("Total Sampel", len(df))
    for i, jenis in enumerate(JENIS_BATUAN):
        kolom[i + 1].metric(f"Batuan {jenis}", int((df["jenis"] == jenis).sum()))
    st.markdown("""
    **Fitur aplikasi:**
    1. Input data sampel (nama, warna, tekstur, struktur, mineral) + foto
    2. Identifikasi otomatis jenis batuan (beku / sedimen / metamorf) dengan aturan sederhana
    3. Pencarian sampel berdasarkan karakteristik
    4. Penyimpanan data (SQLite) dan dokumentasi foto
    5. Tabel & grafik jumlah sampel per jenis batuan
    """)

# ---------------- INPUT & IDENTIFIKASI ----------------
elif menu == "➕ Input & Identifikasi":
    st.subheader("Input Data Sampel Batuan")
    kiri, kanan = st.columns(2)
    with kiri:
        nama = st.text_input("Nama batuan")
        warna = st.selectbox("Warna", PILIHAN["warna"])
        tekstur = st.selectbox("Tekstur", PILIHAN["tekstur"])
        struktur = st.selectbox("Struktur", PILIHAN["struktur"])
    with kanan:
        mineral = st.text_input("Komposisi mineral (pisahkan dengan koma)",
                                placeholder="Kuarsa, Ortoklas, Biotit")
        lat = st.number_input("Latitude", value=0.0, format="%.5f")
        lon = st.number_input("Longitude", value=0.0, format="%.5f")
        lokasi = st.text_input("Nama lokasi pengambilan sampel")
        sumber = st.text_input("Sumber data (link web / literatur / pengamatan sendiri)")
        foto = st.file_uploader("Foto sampel", type=["jpg", "jpeg", "png"])

    batuan = Batuan(nama if nama else "-", warna, tekstur, struktur, mineral, lat, lon, lokasi, sumber)
    st.info(f"Hasil identifikasi: **{batuan.jenis}** (keyakinan {batuan.keyakinan()}%)")
    st.write("Skor aturan:", batuan.skor)

    if st.button("💾 Simpan Sampel"):
        wajib = {"Nama batuan": nama, "Komposisi mineral": mineral}
        kosong = None
        for label, isi in wajib.items():
            if isi.strip() == "":
                kosong = label
                break                       # cukup temukan yang pertama kosong
        if kosong is not None:
            st.warning(f"{kosong} wajib diisi!")
        else:
            nama_foto = simpan_foto(foto, batuan.nama)
            db.tambah(batuan, nama_foto)
            st.success(f"Tersimpan: {batuan.tampilkan()}")

# ---------------- PENCARIAN ----------------
elif menu == "🔍 Pencarian":
    st.subheader("Pencarian Sampel")
    kolom = st.selectbox("Cari berdasarkan", DatabaseBatuan.KOLOM_CARI)
    kata = st.text_input("Kata kunci (kosongkan untuk semua)")
    filter_jenis = st.multiselect("Filter jenis", JENIS_BATUAN, default=list(JENIS_BATUAN))

    hasil = db.cari(kata, kolom)                         # SQL SELECT ... LIKE
    hasil = hasil[hasil["jenis"].isin(filter_jenis)]     # filter Pandas
    st.write(f"Ditemukan **{len(hasil)}** sampel")
    st.dataframe(hasil)

# ---------------- DETAIL SAMPEL (klasifikasi + koordinat) ----------------
elif menu == "📍 Detail Sampel":
    df = db.ambil_semua()
    if df.empty:
        st.info("Belum ada data sampel.")
    else:
        daftar = [f"{r['id']} - {r['nama']} | {teks(r['lokasi'])}" for _, r in df.iterrows()]
        pilih = st.selectbox("Pilih sampel", daftar)
        baris = df.iloc[daftar.index(pilih)]
        cek = Batuan(baris["nama"], baris["warna"], baris["tekstur"],
                     baris["struktur"], teks(baris["mineral"]))
        lat, lon = float(baris["latitude"]), float(baris["longitude"])

        kiri, kanan = st.columns(2)
        with kiri:
            st.markdown(f"### {baris['nama']}")
            st.markdown(f"**Klasifikasi: Batuan {baris['jenis']}**")
            st.caption(DESKRIPSI_JENIS.get(baris["jenis"], ""))
            st.markdown(f"""
- Warna: {baris['warna']}
- Tekstur: {baris['tekstur']}
- Struktur: {baris['struktur']}
- Mineral: {teks(baris['mineral'])}
""")
            st.markdown(f"**Hasil aturan klasifikasi program:** {cek.jenis} "
                        f"(keyakinan {cek.keyakinan()}%)")
            st.markdown(f"**Lokasi:** {teks(baris['lokasi']) or '-'}")
            st.markdown(f"**Koordinat:** {lat:.5f}, {lon:.5f}")
            sumber = teks(baris["sumber"])
            if sumber.startswith("http"):
                st.markdown(f"**Sumber:** [{sumber}]({sumber})")
            else:
                st.markdown(f"**Sumber:** {sumber or 'Input pengguna'}")
            path_foto = os.path.join(FOLDER_FOTO, teks(baris["foto"]))
            if teks(baris["foto"]) and os.path.exists(path_foto):
                st.image(path_foto, width=260)
        with kanan:
            if lat == 0 and lon == 0:
                st.info("Sampel ini belum punya koordinat.")
            else:
                st.map(pd.DataFrame({"latitude": [lat], "longitude": [lon]}), zoom=11)

# ---------------- DATA & FOTO ----------------
elif menu == "🖼️ Data & Foto":
    df = db.ambil_semua()
    st.subheader("Tabel Seluruh Sampel")
    st.dataframe(df)

    c1, c2 = st.columns(2)
    if c1.button("💾 Simpan ke folder data/ (CSV)"):
        path = os.path.join(FOLDER_DATA, "data_batuan.csv")
        df.to_csv(path, index=False)
        c1.success(f"Tersimpan di {path}")
    c2.download_button("⬇️ Download CSV", df.to_csv(index=False).encode("utf-8"),
                       "data_batuan.csv", "text/csv")

    st.subheader("Galeri Foto Sampel")
    galeri = st.columns(3)
    jumlah_foto = 0
    for _, baris in df.iterrows():
        nama_foto = baris["foto"]
        if not isinstance(nama_foto, str) or nama_foto == "":
            continue                                    # lewati yang tanpa foto
        path = os.path.join(FOLDER_FOTO, nama_foto)
        if not os.path.exists(path):
            continue
        with galeri[jumlah_foto % 3]:
            st.image(path, caption=f"{baris['nama']} ({baris['jenis']})", width=220)
        jumlah_foto += 1
    if jumlah_foto == 0:
        st.info("Belum ada foto. Tambahkan lewat menu Input.")

    st.subheader("Peta Lokasi Sampel")
    lokasi = df[(df["latitude"] != 0) | (df["longitude"] != 0)]
    if lokasi.empty:
        st.info("Belum ada koordinat lokasi.")
    else:
        st.map(lokasi[["latitude", "longitude"]])

    st.subheader("Hapus Sampel")
    id_hapus = st.number_input("ID sampel", min_value=1, step=1)
    if st.button("🗑️ Hapus"):
        if db.hapus(int(id_hapus)):
            st.success(f"Sampel ID {int(id_hapus)} dihapus")
            st.rerun()
        else:
            st.warning("ID tidak ditemukan")

# ---------------- STATISTIK & GRAFIK ----------------
elif menu == "📊 Statistik & Grafik":
    df = db.ambil_semua()
    tabel, info = hitung_statistik(df)

    st.subheader("Tabel Jumlah Sampel per Jenis")
    st.table(tabel)

    m1, m2, m3 = st.columns(3)
    m1.metric("Total", info["total"])
    m2.metric("Rata-rata per jenis", f"{info['rata']:.2f}")
    m3.metric("Standar deviasi", f"{info['std']:.2f}")
    if info["p"] is not None:
        kesimpulan = "merata" if info["p"] > 0.05 else "tidak merata"
        st.write(f"Uji Chi-square (SciPy): p = {info['p']:.3f} -> sebaran sampel **{kesimpulan}**")

    st.subheader("Tabel Silang Jenis vs Tekstur")
    st.dataframe(pd.crosstab(df["jenis"], df["tekstur"]))

    # MODUL 5 : Bar chart
    fig1, ax1 = plt.subplots(figsize=(6, 4))
    ax1.bar(tabel["Jenis Batuan"], tabel["Jumlah"], color=["#d9534f", "#f0ad4e", "#5bc0de"])
    ax1.set_xlabel("Jenis Batuan")
    ax1.set_ylabel("Jumlah Sampel")
    ax1.set_title("Jumlah Sampel Berdasarkan Jenis Batuan")
    ax1.grid(True, axis="y")
    st.pyplot(fig1)

    # MODUL 5 : Line chart (tren jumlah sampel terhadap waktu)
    if not df.empty:
        tren = df.groupby("tanggal").size().cumsum()
        fig2, ax2 = plt.subplots(figsize=(6, 4))
        ax2.plot(tren.index, tren.values, marker="o")
        ax2.set_xlabel("Tanggal")
        ax2.set_ylabel("Jumlah Kumulatif")
        ax2.set_title("Pertambahan Sampel dari Waktu ke Waktu")
        ax2.grid(True)
        plt.setp(ax2.get_xticklabels(), rotation=45)
        st.pyplot(fig2)
