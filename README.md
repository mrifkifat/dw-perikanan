# DW Perikanan Tangkap: Keputusan Melaut dan Hasil Pendaratan

Data warehouse bintang (SQLite) yang diisi otomatis setiap hari lewat GitHub Actions.
Pertanyaan bisnis utamanya: pada hari dan pelabuhan mana kondisi laut layak untuk melaut,
dan bagaimana kondisi itu berhubungan dengan volume dan nilai ikan yang didaratkan.

## Sumber data (bukan OLTP)

| Sumber | Bentuk | Isi |
|---|---|---|
| Open-Meteo Marine API | REST/JSON | tinggi, periode, arah gelombang harian |
| Open-Meteo Forecast API | REST/JSON | angin, hembusan, curah hujan harian |
| BMKG `gempaterkini.json` | feed JSON | gempa M5+ terbaru |
| `data/raw/pendaratan/*.csv` | flat file | log pendaratan per pelabuhan, hari, spesies |

CSV pendaratan pada repo ini sintetis, dibangkitkan `scripts/simulasi_pendaratan.py`
sebagai pengganti ekspor log dermaga atau SIPPI. Ganti isi folder itu dengan data asli
berkolom sama tanpa mengubah kode lain.

## Struktur

```
.github/workflows/etl.yml   jadwal harian 05:30 WIB + manual
src/etl/                    config, extract, transform, load, quality, run
sql/schema.sql              DDL star schema
sql/views.sql               view analitik
scripts/simulasi_pendaratan.py
tests/test_pipeline.py
warehouse/dw_perikanan.db   dibuat oleh pipeline, di-commit oleh bot
```

## Menjalankan

```bash
pip install -r requirements.txt
python scripts/simulasi_pendaratan.py 2026-10-01 2026-11-29   # data awal
BACKFILL_DAYS=60 python -m src.etl.run                         # isi riwayat laut/cuaca
pytest -q
sqlite3 warehouse/dw_perikanan.db "SELECT * FROM vw_rata_hasil_per_kategori_laut;"
```

Di GitHub: push repo, aktifkan Actions, lalu jalankan workflow "ETL Data Warehouse Perikanan"
dari tab Actions dengan `backfill_days` = 60 untuk run pertama. Setelah itu jadwal harian berjalan sendiri.

## Batasan

- Ambang kategori laut, bobot skor risiko, dan batas Layak/Waspada/Tunda adalah asumsi
  yang perlu divalidasi dengan pelaku usaha.
- Open-Meteo past_days dibatasi 92 hari. Riwayat lebih lama perlu endpoint archive.
- Karena CSV sintetis tidak dihubungkan dengan gelombang, view `vw_rata_hasil_per_kategori_laut`
  belum menunjukkan pengaruh cuaca. Dengan data pendaratan asli, pengaruh itu baru bisa dibaca.
