"""Bandingkan DDL Silver dengan berkas Parquet: kolom, tipe, NOT NULL, kunci primer, CHECK.

    python -m src.common.cek_ddl
    python -m src.common.cek_ddl --ddl silver_ddl.sql --parquet data/silver/silver.parquet \
                                 --gold-dir data/gold --keluaran data/interim/cek_ddl_laporan.json

Cara kerja
  1. DDL dijalankan di SQLite memori; skema dibaca lewat PRAGMA (tanpa parser SQL buatan sendiri).
  2. Skema Parquet (pyarrow) dibandingkan dengan skema itu: kolom hilang/lebih, urutan, kelas tipe.
  3. Data diperiksa: NULL/NaN pada kolom NOT NULL, kunci primer ganda atau NULL.
  4. Seluruh baris Parquet dimuat ke tabel DDL di SQLite memori, sehingga semua CHECK dan
     PRIMARY KEY diuji oleh SQLite sendiri; pelanggaran dirangkum per jenis.
  5. (opsional, --gold-dir) kunci setiap tabel Gold diperiksa, tipe kolom bersama dibandingkan
     dengan DDL, dan baris Gold yang menyalin Silver dilacak balik ke kunci Silver.

Kode keluar 0 bila tidak ada FAIL, 1 bila ada. WARN tidak menggagalkan.
Hanya butuh pyarrow dan pandas (sqlite3 bawaan Python).
"""
import argparse
import hashlib
import json
import math
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

OK, WARN, FAIL, INFO = "OK", "WARN", "FAIL", "INFO"

DDL_KANDIDAT = ["silver_ddl.sql", "sql/silver_ddl.sql", "src/silver/silver_ddl.sql",
                "data/silver/silver_ddl.sql"]

# Kunci alami tabel Gold (sama dengan konstanta di panel.py dan nasional.py).
KUNCI_GOLD = {
    "tabel_nasional.parquet": ["sumber", "seri_kode", "periode", "rincian"],
    "panel_provinsi_long.parquet": ["wilayah_kode", "periode", "indikator"],
    "panel_provinsi.parquet": ["wilayah_kode", "periode"],
    "papua_historis.parquet": ["wilayah_kode", "periode", "indikator"],
    "kelengkapan_panel.parquet": ["seri_kode", "periode", "rincian"],
}

MAKS_CONTOH = 3


class Laporan:
    def __init__(self):
        self.baris = []

    def tambah(self, level, area, pesan):
        self.baris.append({"level": level, "area": area, "pesan": pesan})

    def jumlah(self, level):
        return sum(1 for b in self.baris if b["level"] == level)

    def cetak(self):
        area_sekarang = None
        for b in self.baris:
            if b["area"] != area_sekarang:
                area_sekarang = b["area"]
                print(f"\n== {area_sekarang}")
            print(f"  [{b['level']:<4}] {b['pesan']}")
        print(f"\nRingkasan: {self.jumlah(OK)} OK, {self.jumlah(WARN)} WARN, "
              f"{self.jumlah(FAIL)} FAIL")


# --------------------------------------------------------------------------- DDL
def baca_ddl(jalur_ddl, nama_tabel):
    """Jalankan DDL di SQLite memori dan kembalikan (koneksi, info tabel)."""
    sql = Path(jalur_ddl).read_text(encoding="utf-8")
    con = sqlite3.connect(":memory:")
    con.executescript(sql)
    tabel = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    if nama_tabel not in tabel:
        raise ValueError(f"Tabel {nama_tabel!r} tidak ada di DDL; yang ada: {tabel}")
    info = con.execute(f'PRAGMA table_info("{nama_tabel}")').fetchall()   # cid,name,type,notnull,dflt,pk
    kolom = [{"nama": r[1], "tipe": (r[2] or "").upper(), "notnull": bool(r[3]),
              "default": r[4], "pk": r[5]} for r in info]
    pk = [k["nama"] for k in sorted((k for k in kolom if k["pk"] > 0), key=lambda k: k["pk"])]
    indeks = []
    for _, nama, unik, origin, _ in con.execute(f'PRAGMA index_list("{nama_tabel}")').fetchall():
        if origin == "pk":
            continue
        kol = [r[2] for r in con.execute(f'PRAGMA index_info("{nama}")').fetchall()]
        indeks.append({"nama": nama, "unik": bool(unik), "kolom": kol})
    return con, {"tabel": nama_tabel, "semua_tabel": tabel, "kolom": kolom, "pk": pk,
                 "indeks": indeks}


def kelas_sqlite(tipe):
    t = tipe.upper()
    if "INT" in t:
        return "integer"
    if any(x in t for x in ("CHAR", "CLOB", "TEXT")):
        return "text"
    if any(x in t for x in ("REAL", "FLOA", "DOUB")):
        return "real"
    return "lain"


def kelas_arrow(tipe):
    if pa.types.is_dictionary(tipe):
        return kelas_arrow(tipe.value_type)
    if pa.types.is_string(tipe) or pa.types.is_large_string(tipe):
        return "text"
    if pa.types.is_integer(tipe):
        return "integer"
    if pa.types.is_floating(tipe):
        return "real"
    return "lain"


# --------------------------------------------------------------------------- pemeriksaan skema
def periksa_skema(lap, ddl, skema_pq, longgar):
    area = "Skema: DDL vs Parquet"
    nama_ddl = [k["nama"] for k in ddl["kolom"]]
    nama_pq = list(skema_pq.names)
    hilang = [n for n in nama_ddl if n not in nama_pq]
    lebih = [n for n in nama_pq if n not in nama_ddl]

    if hilang:
        lap.tambah(FAIL, area, f"kolom ada di DDL tetapi tidak di Parquet: {hilang}")
    if lebih:
        lap.tambah(WARN if longgar else FAIL, area,
                   f"kolom ada di Parquet tetapi tidak di DDL: {lebih}")
    if not hilang and not lebih:
        lap.tambah(OK, area, f"{len(nama_ddl)} kolom sama di kedua sisi")
        if nama_ddl != nama_pq:
            lap.tambah(WARN, area, "urutan kolom berbeda (tidak berpengaruh pada pemuatan "
                       f"bernama, tetapi berpengaruh pada INSERT posisional): Parquet={nama_pq}")

    for k in ddl["kolom"]:
        if k["nama"] not in nama_pq:
            continue
        tipe_pq = skema_pq.field(k["nama"]).type
        e, a = kelas_sqlite(k["tipe"]), kelas_arrow(tipe_pq)
        if e == a:
            lap.tambah(OK, area, f"{k['nama']}: {k['tipe']} ~ {tipe_pq}")
        elif e == "real" and a == "integer":
            lap.tambah(WARN, area, f"{k['nama']}: DDL REAL, Parquet {tipe_pq} (lolos CHECK "
                       "typeof, tetapi tipe Parquet tidak ketat)")
        else:
            lap.tambah(FAIL, area, f"{k['nama']}: DDL {k['tipe']} tidak cocok dengan "
                       f"Parquet {tipe_pq}")
    for x in ddl["indeks"]:
        tak_ada = [c for c in x["kolom"] if c not in nama_pq]
        lap.tambah(FAIL if tak_ada else OK, area,
                   f"indeks {x['nama']} ({', '.join(x['kolom'])})"
                   + (f": kolom tidak ada di Parquet {tak_ada}" if tak_ada else ""))


# --------------------------------------------------------------------------- pemeriksaan data
def _kosong(seri):
    """True untuk NULL dan NaN."""
    return seri.isna()


def periksa_notnull(lap, ddl, df):
    area = "Data: NOT NULL"
    for k in ddl["kolom"]:
        if k["nama"] not in df.columns:
            continue
        wajib = k["notnull"] or k["pk"] > 0
        if not wajib:
            continue
        n = int(_kosong(df[k["nama"]]).sum())
        if n:
            lap.tambah(FAIL, area, f"{k['nama']}: {n} NULL/NaN padahal NOT NULL")
        else:
            lap.tambah(OK, area, f"{k['nama']}: tanpa NULL/NaN")
        if kelas_sqlite(k["tipe"]) == "text" and k["default"] is None:
            kosong = int((df[k["nama"]].astype("string").str.strip() == "").sum())
            if kosong:
                lap.tambah(WARN, area, f"{k['nama']}: {kosong} string kosong (lolos NOT NULL, "
                           "tetapi biasanya tidak bermakna)")


def periksa_kunci(lap, area, kunci, df, label="kunci primer"):
    ada = [c for c in kunci if c in df.columns]
    if len(ada) != len(kunci):
        lap.tambah(FAIL, area, f"{label} memakai kolom yang tidak ada di Parquet: "
                   f"{[c for c in kunci if c not in df.columns]}")
        return False
    sub = df[kunci]
    n_null = int(sub.isna().any(axis=1).sum())
    ganda = sub.groupby(kunci, dropna=False).size()
    ganda = ganda[ganda > 1]
    n_baris_ganda = int(ganda.sum()) if len(ganda) else 0
    lolos = True
    if n_null:
        lap.tambah(FAIL, area, f"{label} ({', '.join(kunci)}): {n_null} baris berisi NULL/NaN")
        lolos = False
    if len(ganda):
        contoh = [dict(zip(kunci, (k if isinstance(k, tuple) else (k,)))) | {"jumlah": int(v)}
                  for k, v in ganda.head(MAKS_CONTOH).items()]
        lap.tambah(FAIL, area, f"{label} ({', '.join(kunci)}): {len(ganda)} kunci ganda "
                   f"({n_baris_ganda} baris). Contoh: {contoh}")
        lolos = False
    if lolos:
        lap.tambah(OK, area, f"{label} ({', '.join(kunci)}) unik dan tanpa NULL pada "
                   f"{len(df)} baris")
    return lolos


def periksa_pk_tanpa_berkas(lap, ddl, df):
    """Seberapa banyak baris Silver yang bertabrakan bila _berkas_raw dibuang dari PK.
    Relevan untuk Gold: tabel_nasional memakai kunci tanpa _berkas_raw."""
    area = "Kunci: Silver vs Gold"
    if "_berkas_raw" not in ddl["pk"] or not all(c in df.columns for c in ddl["pk"]):
        return
    kunci = [c for c in ddl["pk"] if c != "_berkas_raw"]
    g = df.groupby(kunci, dropna=False)["_berkas_raw"].agg(["size", "nunique"])
    g = g[g["nunique"] > 1]
    if len(g):
        lap.tambah(WARN, area,
                   f"{len(g)} kunci alami ({', '.join(kunci)}) muncul di lebih dari satu "
                   f"_berkas_raw ({int(g['size'].sum())} baris). PK Silver mengizinkannya, tetapi "
                   "tahap Gold yang memakai kunci tanpa _berkas_raw harus memilih satu baris "
                   "atau gagal.")
    else:
        lap.tambah(OK, area, f"kunci alami tanpa _berkas_raw sudah unik di Silver "
                   f"({', '.join(kunci)})")


# --------------------------------------------------------------------------- uji muat ke SQLite
def _bersihkan(nilai):
    return None if isinstance(nilai, float) and math.isnan(nilai) else nilai


def uji_muat(lap, con, ddl, tabel_pq):
    area = "Muat ke SQLite (CHECK dan PRIMARY KEY oleh SQLite)"
    hilang_wajib = [k["nama"] for k in ddl["kolom"] if k["nama"] not in tabel_pq.column_names
                    and (k["notnull"] or k["pk"] > 0) and k["default"] is None]
    if hilang_wajib:
        lap.tambah(WARN, area, f"dilewati: kolom wajib tanpa default hilang di Parquet {hilang_wajib}")
        return
    nama_ddl = [k["nama"] for k in ddl["kolom"] if k["nama"] in tabel_pq.column_names]
    kosong_default = [k["nama"] for k in ddl["kolom"] if k["nama"] not in nama_ddl]
    if kosong_default:
        lap.tambah(INFO, area, f"kolom hilang diisi default DDL saat uji muat: {kosong_default}")
    kolom_nyata = {k["nama"] for k in ddl["kolom"] if kelas_sqlite(k["tipe"]) == "real"}
    data = []
    for n in nama_ddl:
        nilai = tabel_pq.column(n).to_pylist()
        data.append([_bersihkan(v) for v in nilai] if n in kolom_nyata else nilai)
    baris = list(zip(*data))
    sql = (f'INSERT INTO "{ddl["tabel"]}" ({", ".join(nama_ddl)}) '
           f'VALUES ({", ".join("?" * len(nama_ddl))})')

    try:
        with con:
            con.executemany(sql, baris)
        galat = Counter()
        contoh = {}
    except (sqlite3.IntegrityError, sqlite3.InterfaceError, sqlite3.OperationalError):
        con.rollback()
        galat, contoh = Counter(), {}
        for i, b in enumerate(baris):
            try:
                con.execute(sql, b)
            except (sqlite3.IntegrityError, sqlite3.InterfaceError,
                    sqlite3.OperationalError) as e:
                pesan = str(e)
                if pesan.startswith("UNIQUE constraint failed"):
                    pesan = "PRIMARY KEY/UNIQUE: " + pesan.split(": ", 1)[1]
                galat[pesan] += 1
                contoh.setdefault(pesan, i)
        con.commit()

    n_masuk = con.execute(f'SELECT count(*) FROM "{ddl["tabel"]}"').fetchone()[0]
    if not galat:
        lap.tambah(OK, area, f"semua {len(baris)} baris diterima oleh DDL "
                   "(NOT NULL, CHECK, PRIMARY KEY lolos)")
    else:
        for pesan, n in galat.most_common():
            lap.tambah(FAIL, area, f"{n} baris ditolak: {pesan} (contoh baris Parquet ke-{contoh[pesan]})")
        lap.tambah(FAIL, area, f"{n_masuk} dari {len(baris)} baris dapat dimuat")
    return n_masuk


def ringkas_log(lap, con, ddl, jalur_pq, n_baris_pq):
    """Isi yang akan ditulis ke silver_muat_log, untuk pemeriksaan silang."""
    area = "Ringkasan untuk silver_muat_log"
    t = ddl["tabel"]
    if "silver_muat_log" not in ddl["semua_tabel"]:
        return
    sha = hashlib.sha256(Path(jalur_pq).read_bytes()).hexdigest()
    kol = {k["nama"] for k in ddl["kolom"]}
    if not {"seri_kode", "nilai"} <= kol:
        return
    n, seri, jumlah = con.execute(
        f'SELECT count(*), count(DISTINCT seri_kode), sum(nilai) FROM "{t}"').fetchone()
    lap.tambah(INFO, area, f"sha256_parquet={sha[:16]}…; jumlah_baris={n}; jumlah_seri={seri}; "
               f"jumlah_nilai={jumlah}")
    if n != n_baris_pq:
        lap.tambah(FAIL, area, f"jumlah_baris di SQLite ({n}) berbeda dari Parquet ({n_baris_pq})")
    else:
        lap.tambah(OK, area, "jumlah baris SQLite sama dengan Parquet")


# --------------------------------------------------------------------------- Gold
def periksa_gold(lap, ddl, df_silver, gold_dir):
    gold_dir = Path(gold_dir)
    if not gold_dir.is_dir():
        lap.tambah(WARN, "Gold", f"folder {gold_dir} tidak ada; pemeriksaan Gold dilewati")
        return
    kelas_ddl = {k["nama"]: kelas_sqlite(k["tipe"]) for k in ddl["kolom"]}
    pk = ddl["pk"]
    for nama, kunci in KUNCI_GOLD.items():
        jalur = gold_dir / nama
        area = f"Gold: {nama}"
        if not jalur.is_file():
            lap.tambah(INFO, area, "berkas tidak ada; dilewati")
            continue
        df = pd.read_parquet(jalur)
        periksa_kunci(lap, area, kunci, df, label="kunci Gold")

        skema = pq.read_schema(jalur)
        for kol in skema.names:
            if kol in kelas_ddl:
                a = kelas_arrow(skema.field(kol).type)
                e = kelas_ddl[kol]
                if a != e and not (e == "real" and a == "integer"):
                    lap.tambah(FAIL, area, f"{kol}: Gold {skema.field(kol).type} tidak "
                               f"cocok dengan DDL {e.upper()}")
        # ketertelusuran: baris Gold yang menyalin Silver harus ada di Silver dan bernilai sama
        if all(c in df.columns for c in pk) and "nilai" in df.columns and df_silver is not None:
            gabung = df[pk + ["nilai"]].merge(df_silver[pk + ["nilai"]], on=pk, how="left",
                                              suffixes=("", "_silver"), indicator=True)
            yatim = int((gabung["_merge"] == "left_only").sum())
            beda = int(((gabung["_merge"] == "both")
                        & ((gabung["nilai"] - gabung["nilai_silver"]).abs() > 1e-9)).sum())
            if yatim:
                lap.tambah(FAIL, area, f"{yatim} baris Gold tidak punya kunci primer Silver yang sama")
            if beda:
                lap.tambah(FAIL, area, f"{beda} baris Gold bernilai berbeda dari Silver")
            if not yatim and not beda:
                lap.tambah(OK, area, f"semua {len(df)} baris Gold tertelusur ke Silver "
                           "(kunci primer dan nilai sama)")


# --------------------------------------------------------------------------- utama
def cari_ddl(arg):
    if arg:
        return arg
    for c in DDL_KANDIDAT:
        if Path(c).is_file():
            return c
    raise FileNotFoundError(f"DDL tidak ditemukan; coba --ddl. Dicari: {DDL_KANDIDAT}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ddl", help="berkas DDL (default: dicari di lokasi umum)")
    ap.add_argument("--parquet", default="data/silver/silver.parquet")
    ap.add_argument("--tabel", default="silver_observasi")
    ap.add_argument("--gold-dir", default=None, help="folder Gold untuk pemeriksaan kunci")
    ap.add_argument("--longgar", action="store_true",
                    help="kolom ekstra di Parquet hanya WARN, bukan FAIL")
    ap.add_argument("--keluaran", default=None, help="tulis laporan JSON ke jalur ini")
    a = ap.parse_args(argv)

    lap = Laporan()
    jalur_ddl = cari_ddl(a.ddl)
    if not Path(a.parquet).is_file():
        sys.exit(f"Parquet tidak ditemukan: {a.parquet}")

    con, ddl = baca_ddl(jalur_ddl, a.tabel)
    lap.tambah(INFO, "DDL", f"{jalur_ddl}: tabel {ddl['semua_tabel']}; PK {a.tabel} = {ddl['pk']}")
    lain = [t for t in ddl["semua_tabel"] if t != a.tabel]
    if lain:
        lap.tambah(INFO, "DDL", f"tabel tanpa pasangan Parquet (tidak diperiksa): {lain}")

    pf = pq.ParquetFile(a.parquet)
    lap.tambah(INFO, "Parquet", f"{a.parquet}: {pf.metadata.num_rows} baris, "
               f"{pf.metadata.num_columns} kolom")
    periksa_skema(lap, ddl, pf.schema_arrow, a.longgar)

    tabel_pq = pf.read()
    df = tabel_pq.to_pandas()
    periksa_notnull(lap, ddl, df)
    if ddl["pk"]:
        periksa_kunci(lap, "Data: kunci primer", ddl["pk"], df)
    periksa_pk_tanpa_berkas(lap, ddl, df)

    n_masuk = uji_muat(lap, con, ddl, tabel_pq)
    if n_masuk is not None:
        ringkas_log(lap, con, ddl, a.parquet, len(df))
    if a.gold_dir:
        periksa_gold(lap, ddl, df, a.gold_dir)

    lap.cetak()
    if a.keluaran:
        Path(a.keluaran).parent.mkdir(parents=True, exist_ok=True)
        Path(a.keluaran).write_text(
            json.dumps({"ddl": str(jalur_ddl), "parquet": a.parquet, "temuan": lap.baris},
                       indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"Laporan: {a.keluaran}")
    return 1 if lap.jumlah(FAIL) else 0


if __name__ == "__main__":
    sys.exit(main())
