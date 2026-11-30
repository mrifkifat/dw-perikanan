"""Konfigurasi pipeline DW Perikanan Tangkap: pelabuhan, spesies, ambang batas."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "warehouse" / "dw_perikanan.db"
SCHEMA_SQL = ROOT / "sql" / "schema.sql"
VIEWS_SQL = ROOT / "sql" / "views.sql"
RAW_API_DIR = ROOT / "data" / "raw" / "api"
RAW_LANDING_DIR = ROOT / "data" / "raw" / "pendaratan"

# Sumber data (semuanya bukan OLTP: REST API, feed JSON, dan flat file)
URL_MARINE = "https://marine-api.open-meteo.com/v1/marine"
URL_CUACA = "https://api.open-meteo.com/v1/forecast"
URL_GEMPA = "https://data.bmkg.go.id/DataMKG/TEWS/gempaterkini.json"
HARI_MUNDUR = 3     # past_days
HARI_MAJU = 5       # forecast_days
RADIUS_GEMPA_KM = 300

# (kode, nama, provinsi, jenis, wpp, lat_dermaga, lon_dermaga, lat_laut, lon_laut)
# lat_laut/lon_laut = titik perairan terdekat agar grid model gelombang terisi.
PELABUHAN = [
    ("PLR", "PPN Palabuhanratu", "Jawa Barat", "PPN", "WPPNRI 573", -6.98, 106.54, -7.10, 106.52),
    ("CLP", "PPS Cilacap", "Jawa Tengah", "PPS", "WPPNRI 573", -7.74, 109.02, -7.85, 109.02),
    ("PKL", "PPP Pekalongan", "Jawa Tengah", "PPP", "WPPNRI 712", -6.87, 109.68, -6.75, 109.68),
    ("BGS", "PPS Bungus", "Sumatera Barat", "PPS", "WPPNRI 572", -1.03, 100.39, -1.10, 100.33),
    ("MBR", "PPS Nizam Zachman (Muara Baru)", "DKI Jakarta", "PPS", "WPPNRI 712", -6.11, 106.80, -6.04, 106.80),
]

# (nama, kelompok, harga_referensi_rp_per_kg)
SPESIES = [
    ("Lainnya / Tidak Dikenal", "Lainnya", 0),
    ("Tongkol", "Pelagis Kecil", 28000),
    ("Kembung", "Pelagis Kecil", 35000),
    ("Layur", "Demersal", 42000),
    ("Cakalang", "Pelagis Besar", 32000),
    ("Tuna Sirip Kuning", "Pelagis Besar", 65000),
    ("Tenggiri", "Pelagis Besar", 70000),
    ("Cumi-cumi", "Cephalopoda", 60000),
]

# Kategori tinggi gelombang (m), mengacu pada klasifikasi BMKG; batas operasional
# per armada bersifat asumsi dan harus divalidasi dengan pemilik proses bisnis.
KATEGORI_LAUT = [
    (1, "Tenang", 0.0, 0.5, "Semua armada aman melaut"),
    (2, "Rendah", 0.5, 1.25, "Aman untuk kapal motor tempel dan kapal besar"),
    (3, "Sedang", 1.25, 2.5, "Hanya kapal >10 GT; perahu kecil menunda"),
    (4, "Tinggi", 2.5, 4.0, "Tunda trip kecuali kapal >30 GT berpengalaman"),
    (5, "Sangat Tinggi", 4.0, 99.0, "Dilarang melaut"),
]

NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
              "Agustus", "September", "Oktober", "November", "Desember"]
MUSIM_ANGIN = {12: "Musim Barat", 1: "Musim Barat", 2: "Musim Barat",
               3: "Peralihan I", 4: "Peralihan I", 5: "Peralihan I",
               6: "Musim Timur", 7: "Musim Timur", 8: "Musim Timur",
               9: "Peralihan II", 10: "Peralihan II", 11: "Peralihan II"}
