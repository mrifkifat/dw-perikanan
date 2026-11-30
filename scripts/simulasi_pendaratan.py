"""Pembangkit log pendaratan ikan (stand-in untuk ekspor log dermaga / SIPPI).

Data sintetis: volume dipengaruhi musim angin dan akhir pekan, harga berfluktuasi
sekitar harga referensi. Deterministik per tanggal (seed) sehingga bisa diulang.
Pemakaian: python scripts/simulasi_pendaratan.py 2026-10-01 2026-11-29
"""
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.etl import config as C  # noqa: E402

FAKTOR_MUSIM = {"Musim Barat": 0.65, "Peralihan I": 0.9, "Musim Timur": 1.15, "Peralihan II": 1.0}
SKALA_PELABUHAN = {"PLR": 0.7, "CLP": 1.0, "PKL": 0.8, "BGS": 0.9, "MBR": 1.6}


def buat(d):
    rnd = random.Random(f"{d.isoformat()}-perikanan")
    fm = FAKTOR_MUSIM[C.MUSIM_ANGIN[d.month]]
    fw = 0.75 if d.weekday() == 4 else 1.0  # Jumat: banyak kapal bersandar
    for kode, *_ in C.PELABUHAN:
        for nama, _, harga in C.SPESIES[1:]:
            if rnd.random() < 0.15:
                continue
            kapal = max(1, int(rnd.gauss(12, 4) * SKALA_PELABUHAN[kode] * fm * fw))
            kg = round(max(0.0, rnd.gauss(180, 60)) * kapal * (0.4 if harga > 55000 else 1.0), 1)
            hrg = round(harga * rnd.uniform(0.85, 1.2) / 500) * 500
            yield [d.isoformat(), kode, nama, kapal, kg, hrg]


def main(mulai, selesai):
    out = C.RAW_LANDING_DIR
    out.mkdir(parents=True, exist_ok=True)
    d = mulai
    while d <= selesai:
        with open(out / f"pendaratan_{d.isoformat()}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["tanggal", "kode_pelabuhan", "spesies", "jumlah_kapal", "berat_kg", "harga_per_kg"])
            w.writerows(buat(d))
        d += timedelta(days=1)


if __name__ == "__main__":
    a = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today() - timedelta(days=1)
    b = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else a
    main(a, b)
