"""Transformasi murni (tanpa I/O) agar mudah diuji."""
import hashlib
import math
import re
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from . import config as C

WIB = timezone(timedelta(hours=7))


def tanggal_key(d):
    return int(str(d)[:10].replace("-", ""))


def kategori_key(tinggi_m):
    if tinggi_m is None or pd.isna(tinggi_m):
        return 1
    for key, _, lo, hi, _ in C.KATEGORI_LAUT:
        if lo <= tinggi_m < hi:
            return key
    return C.KATEGORI_LAUT[-1][0]


def skor_risiko(gelombang, angin, hujan):
    """Skor 0-100: gelombang 50%, angin 30%, hujan 20% (bobot adalah asumsi)."""
    g = min((gelombang or 0) / 2.5, 1.5) / 1.5
    a = min((angin or 0) / 15.0, 1.5) / 1.5
    h = min((hujan or 0) / 50.0, 1.0)
    return round(100 * (0.5 * g + 0.3 * a + 0.2 * h), 1)


def keputusan_melaut(gelombang, angin):
    g, a = gelombang or 0, angin or 0
    if g < 1.25 and a < 8:
        return "Layak"
    if g < 2.5 and a < 12:
        return "Waspada"
    return "Tunda"


def bangun_kondisi_laut(kode, marine, cuaca, hari_ini=None, diambil_pada=None):
    hari_ini = hari_ini or date.today().isoformat()
    m, c = marine["daily"], cuaca["daily"]
    dm = pd.DataFrame({"tanggal": m["time"], "gelombang": m["wave_height_max"],
                       "periode": m["wave_period_max"], "arah": m["wave_direction_dominant"]})
    dc = pd.DataFrame({"tanggal": c["time"], "angin": c["wind_speed_10m_max"],
                       "hembusan": c["wind_gusts_10m_max"], "hujan": c["precipitation_sum"]})
    df = dm.merge(dc, on="tanggal", how="inner")
    df = df.where(pd.notna(df), None)
    rows = []
    for r in df.itertuples(index=False):
        rows.append({
            "tanggal_key": tanggal_key(r.tanggal), "kode": kode,
            "kategori_key": kategori_key(r.gelombang),
            "tinggi_gelombang_maks_m": r.gelombang, "periode_gelombang_maks_s": r.periode,
            "arah_gelombang_deg": r.arah, "kecepatan_angin_maks_ms": r.angin,
            "hembusan_angin_maks_ms": r.hembusan, "curah_hujan_mm": r.hujan,
            "skor_risiko": skor_risiko(r.gelombang, r.angin, r.hujan),
            "keputusan_melaut": keputusan_melaut(r.gelombang, r.angin),
            "status_data": "arsip" if r.tanggal <= hari_ini else "prakiraan",
            "diambil_pada": diambil_pada or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
    return rows


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


def bangun_gempa(payload, pelabuhan_keys):
    """pelabuhan_keys: list (pelabuhan_key, lat_dermaga, lon_dermaga)."""
    rows = []
    for g in payload["Infogempa"]["gempa"]:
        lat, lon = (float(x) for x in g["Coordinates"].split(","))
        waktu = datetime.fromisoformat(g["DateTime"].replace("Z", "+00:00"))
        terdekat = min(((haversine_km(lat, lon, la, lo), k) for k, la, lo in pelabuhan_keys))
        jarak, key = terdekat
        gid = hashlib.sha1(f"{g['DateTime']}|{g['Coordinates']}|{g['Magnitude']}".encode()).hexdigest()[:16]
        rows.append({
            "gempa_id": gid, "tanggal_key": tanggal_key(waktu.astimezone(WIB).date()),
            "pelabuhan_terdekat_key": key, "waktu_utc": waktu.astimezone(timezone.utc).isoformat(timespec="seconds"),
            "lat": lat, "lon": lon, "magnitudo": float(g["Magnitude"]),
            "kedalaman_km": float(re.sub(r"[^\d.]", "", g["Kedalaman"]) or 0),
            "wilayah": g.get("Wilayah"), "potensi": g.get("Potensi"),
            "jarak_ke_pelabuhan_km": round(jarak, 2), "dalam_radius": int(jarak <= C.RADIUS_GEMPA_KM),
        })
    return rows


def bersihkan_pendaratan(df, kode_ke_key, nama_ke_key):
    """Validasi baris flat file. Mengembalikan (baris_valid, jumlah_ditolak)."""
    if df.empty:
        return [], 0
    df = df.copy()
    for k in ("jumlah_kapal", "berat_kg", "harga_per_kg"):
        df[k] = pd.to_numeric(df[k], errors="coerce")
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    ok = (df["tanggal"].notna() & df["kode_pelabuhan"].isin(kode_ke_key)
          & (df["berat_kg"] >= 0) & (df["harga_per_kg"] > 0) & (df["jumlah_kapal"] >= 0))
    ditolak = int((~ok).sum())
    df = df[ok].drop_duplicates(["tanggal", "kode_pelabuhan", "spesies"], keep="last")
    rows = []
    for r in df.itertuples(index=False):
        rows.append({
            "tanggal_key": tanggal_key(r.tanggal.date()),
            "pelabuhan_key": kode_ke_key[r.kode_pelabuhan],
            "spesies_key": nama_ke_key.get(str(r.spesies).strip(), 0),
            "jumlah_kapal": int(r.jumlah_kapal), "berat_kg": float(r.berat_kg),
            "harga_per_kg": float(r.harga_per_kg),
            "nilai_rp": round(float(r.berat_kg) * float(r.harga_per_kg), 0),
            "sumber_file": r.sumber_file,
        })
    return rows, ditolak
