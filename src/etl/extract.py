"""Ekstraksi: REST API Open-Meteo, feed JSON BMKG, dan flat file CSV pendaratan."""
import json
import logging
import os
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from . import config as C

log = logging.getLogger(__name__)
KOLOM_PENDARATAN = ["tanggal", "kode_pelabuhan", "spesies", "jumlah_kapal", "berat_kg", "harga_per_kg"]


def get_json(url, params=None, retries=3, timeout=30):
    """GET dengan retry dan backoff eksponensial."""
    for i in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, timeout=timeout,
                             headers={"User-Agent": "dw-perikanan-etl/1.0"})
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            log.warning("percobaan %d/%d gagal untuk %s: %s", i, retries, url, e)
            if i == retries:
                raise
            time.sleep(2 ** i)


def simpan_raw(sumber, nama, payload):
    d = C.RAW_API_DIR / sumber / date.today().isoformat()
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{nama}.json").write_text(json.dumps(payload), encoding="utf-8")


def ambil_laut_dan_cuaca(pelabuhan):
    """Mengembalikan (payload_marine, payload_cuaca) untuk satu pelabuhan."""
    kode, lat, lon = pelabuhan[0], pelabuhan[7], pelabuhan[8]
    base = {"latitude": lat, "longitude": lon, "timezone": "Asia/Jakarta",
            "past_days": int(os.getenv("BACKFILL_DAYS", C.HARI_MUNDUR)),
            "forecast_days": C.HARI_MAJU}
    marine = get_json(C.URL_MARINE, {**base, "daily": "wave_height_max,wave_period_max,wave_direction_dominant"})
    cuaca = get_json(C.URL_CUACA, {**base, "wind_speed_unit": "ms",
                                   "daily": "wind_speed_10m_max,wind_gusts_10m_max,precipitation_sum"})
    simpan_raw("marine", kode, marine)
    simpan_raw("cuaca", kode, cuaca)
    return marine, cuaca


def ambil_gempa():
    payload = get_json(C.URL_GEMPA)
    simpan_raw("bmkg", "gempaterkini", payload)
    return payload


def baca_pendaratan(folder=None):
    """Gabungkan seluruh CSV pada folder drop pendaratan."""
    folder = Path(folder or C.RAW_LANDING_DIR)
    frames = []
    for f in sorted(folder.glob("*.csv")):
        df = pd.read_csv(f)
        faltan = set(KOLOM_PENDARATAN) - set(df.columns)
        if faltan:
            raise ValueError(f"{f.name}: kolom hilang {sorted(faltan)}")
        df["sumber_file"] = f.name
        frames.append(df)
    if not frames:
        return pd.DataFrame(columns=KOLOM_PENDARATAN + ["sumber_file"])
    return pd.concat(frames, ignore_index=True)
