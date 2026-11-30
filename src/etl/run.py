"""Entry point: python -m src.etl.run"""
import logging
import sys
from datetime import datetime, timezone

from . import config as C, extract as E, load as L, quality as Q, transform as T

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("etl")


def jalankan_sumber(con, nama, fn):
    mulai = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        baris = fn()
        L.catat_run(con, mulai, nama, "sukses", baris)
        log.info("%s: %d baris", nama, baris)
        return True
    except Exception as e:  # satu sumber gagal tidak menghentikan sumber lain
        log.exception("%s gagal", nama)
        L.catat_run(con, mulai, nama, "gagal", 0, str(e))
        return False
    finally:
        con.commit()


def main():
    con = L.koneksi()
    L.isi_dimensi(con)

    def laut():
        total = 0
        for p in C.PELABUHAN:
            marine, cuaca = E.ambil_laut_dan_cuaca(p)
            total += L.upsert_kondisi_laut(con, T.bangun_kondisi_laut(p[0], marine, cuaca))
        return total

    def gempa():
        keys = [(k, p[5], p[6]) for k, p in enumerate(C.PELABUHAN, start=1)]
        return L.upsert(con, "fact_gempa", T.bangun_gempa(E.ambil_gempa(), keys))

    def pendaratan():
        rows, ditolak = T.bersihkan_pendaratan(E.baca_pendaratan(), L.peta_pelabuhan(con), L.peta_spesies(con))
        if ditolak:
            log.warning("pendaratan: %d baris ditolak validasi", ditolak)
        return L.upsert(con, "fact_pendaratan", rows)

    ok = [jalankan_sumber(con, "open-meteo (laut+cuaca)", laut),
          jalankan_sumber(con, "bmkg gempa", gempa),
          jalankan_sumber(con, "csv pendaratan", pendaratan)]

    for nama, lolos, detail in Q.jalankan(con):
        log.info("DQ %-35s %s (%s)", nama, "LOLOS" if lolos else "GAGAL", detail)
        ok.append(lolos)
    con.commit()
    con.close()
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
