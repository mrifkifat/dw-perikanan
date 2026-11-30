DROP VIEW IF EXISTS vw_keputusan_melaut;
CREATE VIEW vw_keputusan_melaut AS
SELECT t.tanggal, t.nama_hari, t.musim_angin, p.nama AS pelabuhan, p.wpp,
       f.tinggi_gelombang_maks_m, f.kecepatan_angin_maks_ms, f.curah_hujan_mm,
       k.nama AS kategori_laut, f.skor_risiko, f.keputusan_melaut, f.status_data
FROM fact_kondisi_laut f
JOIN dim_tanggal t ON t.tanggal_key = f.tanggal_key
JOIN dim_pelabuhan p ON p.pelabuhan_key = f.pelabuhan_key
JOIN dim_kategori_laut k ON k.kategori_key = f.kategori_key;

DROP VIEW IF EXISTS vw_dampak_cuaca_pendaratan;
CREATE VIEW vw_dampak_cuaca_pendaratan AS
SELECT t.tanggal, p.nama AS pelabuhan, k.nama AS kategori_laut,
       f.keputusan_melaut, f.tinggi_gelombang_maks_m,
       SUM(l.berat_kg) AS total_kg, SUM(l.nilai_rp) AS total_nilai_rp,
       SUM(l.jumlah_kapal) AS total_kapal_tercatat
FROM fact_kondisi_laut f
JOIN fact_pendaratan l ON l.tanggal_key = f.tanggal_key AND l.pelabuhan_key = f.pelabuhan_key
JOIN dim_tanggal t ON t.tanggal_key = f.tanggal_key
JOIN dim_pelabuhan p ON p.pelabuhan_key = f.pelabuhan_key
JOIN dim_kategori_laut k ON k.kategori_key = f.kategori_key
GROUP BY t.tanggal, p.nama, k.nama, f.keputusan_melaut, f.tinggi_gelombang_maks_m;

DROP VIEW IF EXISTS vw_rata_hasil_per_kategori_laut;
CREATE VIEW vw_rata_hasil_per_kategori_laut AS
SELECT kategori_laut, COUNT(*) AS jumlah_hari_pelabuhan,
       ROUND(AVG(total_kg), 1) AS rata_kg_per_hari,
       ROUND(AVG(total_nilai_rp), 0) AS rata_nilai_rp_per_hari
FROM vw_dampak_cuaca_pendaratan GROUP BY kategori_laut;

DROP VIEW IF EXISTS vw_gempa_dekat_pelabuhan;
CREATE VIEW vw_gempa_dekat_pelabuhan AS
SELECT g.waktu_utc, g.magnitudo, g.kedalaman_km, g.wilayah, g.potensi,
       p.nama AS pelabuhan_terdekat, ROUND(g.jarak_ke_pelabuhan_km, 1) AS jarak_km
FROM fact_gempa g JOIN dim_pelabuhan p ON p.pelabuhan_key = g.pelabuhan_terdekat_key
WHERE g.dalam_radius = 1 ORDER BY g.waktu_utc DESC;
