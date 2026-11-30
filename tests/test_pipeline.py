import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.etl import config as C, extract as E, load as L, transform as T  # noqa: E402

MARINE = {"daily": {"time": ["2026-11-29", "2026-12-02"], "wave_height_max": [0.9, 3.1],
                    "wave_period_max": [8.0, 11.0], "wave_direction_dominant": [200, 220]}}
CUACA = {"daily": {"time": ["2026-11-29", "2026-12-02"], "wind_speed_10m_max": [5.0, 13.0],
                   "wind_gusts_10m_max": [9.0, 20.0], "precipitation_sum": [0.0, 40.0]}}
GEMPA = {"Infogempa": {"gempa": [{
    "DateTime": "2026-11-30T03:11:12+00:00", "Coordinates": "-7.5,106.6", "Magnitude": "5.1",
    "Kedalaman": "10 km", "Wilayah": "Selatan Jawa", "Potensi": "Tidak berpotensi tsunami"}]}}


def test_kategori_dan_keputusan():
    assert T.kategori_key(0.3) == 1 and T.kategori_key(1.25) == 3 and T.kategori_key(6) == 5
    assert T.keputusan_melaut(0.9, 5) == "Layak"
    assert T.keputusan_melaut(3.1, 13) == "Tunda"
    assert 0 <= T.skor_risiko(9, 40, 500) <= 100


def test_kondisi_laut_status_arsip_prakiraan():
    rows = T.bangun_kondisi_laut("PLR", MARINE, CUACA, hari_ini="2026-11-30")
    assert [r["status_data"] for r in rows] == ["arsip", "prakiraan"]
    assert rows[1]["keputusan_melaut"] == "Tunda"


def test_gempa_terdekat_dan_radius():
    keys = [(k, p[5], p[6]) for k, p in enumerate(C.PELABUHAN, start=1)]
    r = T.bangun_gempa(GEMPA, keys)[0]
    assert r["pelabuhan_terdekat_key"] in (1, 2) and r["dalam_radius"] == 1
    assert r["tanggal_key"] == 20261130


def test_end_to_end_idempoten(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "DB_PATH", tmp_path / "dw.db")
    con = L.koneksi()
    L.isi_dimensi(con)
    for _ in range(2):  # dua kali jalan: jumlah baris harus tetap
        L.upsert_kondisi_laut(con, T.bangun_kondisi_laut("PLR", MARINE, CUACA))
        keys = [(k, p[5], p[6]) for k, p in enumerate(C.PELABUHAN, start=1)]
        L.upsert(con, "fact_gempa", T.bangun_gempa(GEMPA, keys))
        rows, ditolak = T.bersihkan_pendaratan(E.baca_pendaratan(), L.peta_pelabuhan(con), L.peta_spesies(con))
        L.upsert(con, "fact_pendaratan", rows)
    n = lambda t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    assert n("fact_kondisi_laut") == 2 and n("fact_gempa") == 1 and n("fact_pendaratan") > 100
    assert ditolak == 0
