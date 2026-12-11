# ============================================================
# setup_awal.py  ->  JALANKAN SEKALI PALING AWAL
# Tugas Besar Teknik Pemrograman
# Sistem Inventarisasi dan Identifikasi Batuan
#
# Tugas file ini:
#   1. Cek library yang dibutuhkan sudah terpasang
#   2. Membuat folder foto_batuan/ dan data/
#   3. Membuat database SQLite + tabel (SQL DDL: CREATE TABLE)
#   4. Mengisi data contoh (SQL DML: INSERT, SELECT)
#   5. Menyimpan salinan data ke CSV (File Handling)
#
# Cara pakai:  python setup_awal.py
# ============================================================

import os
import csv
import sqlite3
import importlib

# ---------- MODUL 1: Variabel & Tipe Data ----------
NAMA_DB = "batuan.db"          # str
FOLDER_FOTO = "foto_batuan"    # str
FOLDER_DATA = "data"           # str
VERSI = 1.0                    # float
SUDAH_SETUP = False            # bool

# ---------- MODUL 2: List of Tuple (data contoh dari web) ----------
# Sumber data contoh = data publik di web:
#   - Geopark Jogja (Pemda DIY)  : geoparkjogja.jogjaprov.go.id
#   - Jurnal Badan Geologi ESDM (JGSM) dan repositori UGM
# Jenis batuan & lokasi diambil dari sumber. Warna/tekstur/mineral adalah
# deskripsi umum. Koordinat = PERKIRAAN titik lokasi, cek ulang di Google Maps.
# (nama, warna, tekstur, struktur, mineral, jenis, lat, lon, tanggal, lokasi, sumber)
DATA_CONTOH = [
    ("Basalt", "Gelap", "Afanitik", "Bantal", "Plagioklas, Piroksen",
     "Beku", -7.8050, 110.4450, "2026-11-02",
     "Lava Bantal Berbah, Watuadeg, Sleman, DIY",
     "https://geoparkjogja.jogjaprov.go.id/geosites/lava-bantal-berbah"),
    ("Batugamping", "Putih", "Non-klastik", "Masif", "Kalsit, Fosil",
     "Sedimen", -7.8020, 110.3210, "2026-11-09",
     "Monumen Batugamping Eosen, Ambarketawang, Gamping, Sleman, DIY",
     "https://geoparkjogja.jogjaprov.go.id/geosites/batugamping-eosen"),
    ("Batupasir", "Cokelat", "Klastik", "Berlapis", "Kuarsa, Feldspar",
     "Sedimen", -7.7600, 110.6500, "2026-11-16",
     "Formasi Wungkal-Gamping, Perbukitan Jiwo, Bayat, Klaten",
     "https://jgsm.geologi.esdm.go.id/index.php/JGSM/article/view/157/152"),
    ("Sekis Mika", "Abu-abu", "Kristalin", "Foliasi", "Mika, Muskovit, Klorit, Kuarsa",
     "Metamorf", -7.7650, 110.6400, "2026-11-23",
     "Perbukitan Jiwo Barat, Bayat, Klaten",
     "https://etd.repository.ugm.ac.id/penelitian/detail/81908"),
    ("Marmer", "Putih", "Kristalin", "Non-foliasi", "Kalsit, Dolomit",
     "Metamorf", -7.7600, 110.6700, "2026-12-01",
     "Jokotuo, Perbukitan Jiwo Timur, Bayat, Klaten",
     "https://etd.repository.ugm.ac.id/penelitian/detail/89591"),
]

LIBRARY_WAJIB = ["streamlit", "numpy", "pandas", "scipy", "matplotlib"]


# ---------- MODUL 1: Fungsi & Modularisasi ----------
def cek_library():
    """Cek library satu per satu (loop + continue)."""
    kurang = []
    for nama_lib in LIBRARY_WAJIB:
        try:
            importlib.import_module(nama_lib)
        except ImportError:
            kurang.append(nama_lib)
            continue
        print(f"[OK] library {nama_lib} tersedia")

    if len(kurang) > 0:
        print("[!] Library belum terpasang:", ", ".join(kurang))
        print("    Jalankan: pip install -r requirements.txt")
        return False
    return True


def buat_folder():
    for folder in (FOLDER_FOTO, FOLDER_DATA):
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"[OK] folder '{folder}' dibuat")
        else:
            print(f"[--] folder '{folder}' sudah ada")


def buat_tabel(conn):
    """MODUL 6 - DDL. Primary key = id."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sampel (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            nama       TEXT NOT NULL,
            warna      TEXT,
            tekstur    TEXT,
            struktur   TEXT,
            mineral    TEXT,
            jenis      TEXT,
            latitude   REAL,
            longitude  REAL,
            tanggal    TEXT,
            lokasi     TEXT,
            sumber     TEXT,
            foto       TEXT
        )
    """)
    conn.commit()
    print("[OK] tabel 'sampel' siap")


def isi_data_contoh(conn):
    """MODUL 6 - DML (SELECT & INSERT)."""
    jumlah = conn.execute("SELECT COUNT(*) FROM sampel").fetchone()[0]
    if jumlah > 0:
        print(f"[--] tabel sudah berisi {jumlah} data, data contoh dilewati")
        return

    sql = """INSERT INTO sampel
             (nama, warna, tekstur, struktur, mineral, jenis,
              latitude, longitude, tanggal, lokasi, sumber, foto)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
    for baris in DATA_CONTOH:
        conn.execute(sql, baris + ("",))   # foto dikosongkan
    conn.commit()
    print(f"[OK] {len(DATA_CONTOH)} data contoh dimasukkan")


def ekspor_csv(conn):
    """MODUL 4 - File Handling: tulis ke file CSV."""
    cursor = conn.execute("SELECT * FROM sampel")
    kolom = [d[0] for d in cursor.description]
    baris = cursor.fetchall()

    path = os.path.join(FOLDER_DATA, "sampel_awal.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        penulis = csv.writer(f)
        penulis.writerow(kolom)
        penulis.writerows(baris)
    print(f"[OK] data disalin ke {path}")


def main():
    print("=" * 50)
    print(f" SETUP SISTEM INVENTARISASI BATUAN v{VERSI}")
    print("=" * 50)

    lib_ok = cek_library()
    buat_folder()

    conn = sqlite3.connect(NAMA_DB)
    buat_tabel(conn)
    isi_data_contoh(conn)
    ekspor_csv(conn)
    conn.close()

    print("=" * 50)
    if lib_ok:
        print("Setup selesai! Jalankan aplikasi:  streamlit run app.py")
    else:
        print("Setup database selesai, tapi pasang library dulu.")


if __name__ == "__main__":
    main()
