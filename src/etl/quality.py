"""Pemeriksaan kualitas data setelah load. Mengembalikan daftar (nama, lolos, detail)."""

CEK = {
    "gelombang_tidak_negatif": "SELECT COUNT(*) FROM fact_kondisi_laut WHERE tinggi_gelombang_maks_m < 0",
    "berat_tidak_negatif": "SELECT COUNT(*) FROM fact_pendaratan WHERE berat_kg < 0",
    "nilai_sesuai_berat_x_harga": "SELECT COUNT(*) FROM fact_pendaratan WHERE ABS(nilai_rp - berat_kg*harga_per_kg) > 1",
    "fk_pelabuhan_yatim": "SELECT COUNT(*) FROM fact_pendaratan f LEFT JOIN dim_pelabuhan p USING(pelabuhan_key) WHERE p.pelabuhan_key IS NULL",
    "magnitudo_wajar": "SELECT COUNT(*) FROM fact_gempa WHERE magnitudo < 0 OR magnitudo > 10",
}


def jalankan(con):
    hasil = []
    for nama, sql in CEK.items():
        n = con.execute(sql).fetchone()[0]
        hasil.append((nama, n == 0, f"{n} baris melanggar"))
    n_laut = con.execute("SELECT COUNT(*) FROM fact_kondisi_laut").fetchone()[0]
    hasil.append(("fact_kondisi_laut_tidak_kosong", n_laut > 0, f"{n_laut} baris"))
    return hasil
