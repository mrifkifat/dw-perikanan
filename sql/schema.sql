-- Skema bintang DW Perikanan Tangkap (SQLite)
CREATE TABLE IF NOT EXISTS dim_tanggal (
    tanggal_key   INTEGER PRIMARY KEY,   -- YYYYMMDD
    tanggal       TEXT NOT NULL,
    tahun         INTEGER, kuartal INTEGER, bulan INTEGER, nama_bulan TEXT,
    hari_ke_minggu INTEGER, nama_hari TEXT, is_akhir_pekan INTEGER,
    musim_angin   TEXT
);
CREATE TABLE IF NOT EXISTS dim_pelabuhan (
    pelabuhan_key INTEGER PRIMARY KEY,
    kode TEXT UNIQUE NOT NULL, nama TEXT, provinsi TEXT, jenis TEXT, wpp TEXT,
    lat_dermaga REAL, lon_dermaga REAL, lat_laut REAL, lon_laut REAL
);
CREATE TABLE IF NOT EXISTS dim_spesies (
    spesies_key INTEGER PRIMARY KEY,
    nama TEXT UNIQUE NOT NULL, kelompok TEXT, harga_referensi REAL
);
CREATE TABLE IF NOT EXISTS dim_kategori_laut (
    kategori_key INTEGER PRIMARY KEY,
    nama TEXT, min_gelombang_m REAL, max_gelombang_m REAL, rekomendasi TEXT
);

-- Grain: 1 baris per pelabuhan per hari
CREATE TABLE IF NOT EXISTS fact_kondisi_laut (
    tanggal_key   INTEGER NOT NULL REFERENCES dim_tanggal(tanggal_key),
    pelabuhan_key INTEGER NOT NULL REFERENCES dim_pelabuhan(pelabuhan_key),
    kategori_key  INTEGER NOT NULL REFERENCES dim_kategori_laut(kategori_key),
    tinggi_gelombang_maks_m REAL, periode_gelombang_maks_s REAL,
    arah_gelombang_deg REAL, kecepatan_angin_maks_ms REAL,
    hembusan_angin_maks_ms REAL, curah_hujan_mm REAL,
    skor_risiko REAL, keputusan_melaut TEXT,
    status_data TEXT,            -- 'arsip' (<= hari ini) atau 'prakiraan'
    diambil_pada TEXT,
    PRIMARY KEY (tanggal_key, pelabuhan_key)
);
-- Grain: 1 baris per pelabuhan per hari per spesies
CREATE TABLE IF NOT EXISTS fact_pendaratan (
    tanggal_key   INTEGER NOT NULL REFERENCES dim_tanggal(tanggal_key),
    pelabuhan_key INTEGER NOT NULL REFERENCES dim_pelabuhan(pelabuhan_key),
    spesies_key   INTEGER NOT NULL REFERENCES dim_spesies(spesies_key),
    jumlah_kapal INTEGER, berat_kg REAL, harga_per_kg REAL, nilai_rp REAL,
    sumber_file TEXT,
    PRIMARY KEY (tanggal_key, pelabuhan_key, spesies_key)
);
-- Grain: 1 baris per kejadian gempa (feed BMKG)
CREATE TABLE IF NOT EXISTS fact_gempa (
    gempa_id TEXT PRIMARY KEY,
    tanggal_key INTEGER NOT NULL REFERENCES dim_tanggal(tanggal_key),
    pelabuhan_terdekat_key INTEGER REFERENCES dim_pelabuhan(pelabuhan_key),
    waktu_utc TEXT, lat REAL, lon REAL, magnitudo REAL, kedalaman_km REAL,
    wilayah TEXT, potensi TEXT, jarak_ke_pelabuhan_km REAL, dalam_radius INTEGER
);
CREATE TABLE IF NOT EXISTS etl_run (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    mulai TEXT, selesai TEXT, sumber TEXT, status TEXT, baris INTEGER, pesan TEXT
);
