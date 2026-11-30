"""Pemuatan ke data warehouse SQLite (idempoten: upsert pada primary key)."""
import sqlite3
from datetime import date, timedelta

from . import config as C


def koneksi():
    C.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(C.DB_PATH)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(C.SCHEMA_SQL.read_text(encoding="utf-8"))
    return con


def isi_dimensi(con, mulai=date(2026, 1, 1), selesai=date(2028, 12, 31)):
    con.executemany("INSERT OR REPLACE INTO dim_pelabuhan VALUES (?,?,?,?,?,?,?,?,?,?)",
                    [(i, *p) for i, p in enumerate(C.PELABUHAN, start=1)])
    con.executemany("INSERT OR REPLACE INTO dim_spesies VALUES (?,?,?,?)",
                    [(i, *s) for i, s in enumerate(C.SPESIES)])
    con.executemany("INSERT OR REPLACE INTO dim_kategori_laut VALUES (?,?,?,?,?)", C.KATEGORI_LAUT)
    rows, d = [], mulai
    while d <= selesai:
        rows.append((int(d.strftime("%Y%m%d")), d.isoformat(), d.year, (d.month - 1) // 3 + 1, d.month,
                     C.NAMA_BULAN[d.month - 1], d.isoweekday(), C.NAMA_HARI[d.weekday()],
                     int(d.weekday() >= 5), C.MUSIM_ANGIN[d.month]))
        d += timedelta(days=1)
    con.executemany("INSERT OR REPLACE INTO dim_tanggal VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    con.executescript(C.VIEWS_SQL.read_text(encoding="utf-8"))


def peta_pelabuhan(con):
    return {k: key for key, k in con.execute("SELECT pelabuhan_key, kode FROM dim_pelabuhan")}


def peta_spesies(con):
    return {n: key for key, n in con.execute("SELECT spesies_key, nama FROM dim_spesies")}


def upsert(con, tabel, rows):
    if not rows:
        return 0
    cols = list(rows[0])
    sql = f"INSERT OR REPLACE INTO {tabel} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})"
    con.executemany(sql, [tuple(r[c] for c in cols) for r in rows])
    return len(rows)


def upsert_kondisi_laut(con, rows):
    kode_key = peta_pelabuhan(con)
    for r in rows:
        r["pelabuhan_key"] = kode_key[r.pop("kode")]
    return upsert(con, "fact_kondisi_laut", rows)


def catat_run(con, mulai, sumber, status, baris, pesan=""):
    from datetime import datetime, timezone
    con.execute("INSERT INTO etl_run (mulai, selesai, sumber, status, baris, pesan) VALUES (?,?,?,?,?,?)",
                (mulai, datetime.now(timezone.utc).isoformat(timespec="seconds"), sumber, status, baris, pesan[:500]))
