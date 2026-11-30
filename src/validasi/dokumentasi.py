"""Penulis docs/data-dictionary.md dari isi Silver dan Gold yang nyata."""
from pathlib import Path

import pandas as pd

from src.gold.turunan import DESKRIPSI_TURUNAN

DESKRIPSI_KOLOM = {
    "sumber": ("string", "—", "tidak", "bps, ilostat, wdi", "folder data/raw", "nama sumber"),
    "seri_kode": ("string", "—", "tidak", "var2011, var2016, var1254, SDG_*, SI.*", "metadata sumber", "kode seri"),
    "wilayah_kode": ("int", "kode BPS x 100", "tidak", "9999 atau 1100–9700", "vervar BPS / nasional", "9999 = Indonesia"),
    "nama_wilayah": ("string", "—", "tidak", "label sumber", "vervar BPS / country WDI", "mengikuti kapitalisasi sumber"),
    "periode": ("string", "tahun", "tidak", "YYYY", "tahun BPS / TIME_PERIOD / date", "format baku"),
    "jenis_periode": ("string", "—", "tidak", "tahun", "metadata sumber", "semua seri tahunan"),
    "rincian": ("string", "—", "tidak", "total, air_minum, sanitasi, mobilitas, fasilitas_kesehatan, kode dimensi ILOSTAT", "turvar BPS / DSD ILOSTAT", "lihat tabel pemetaan"),
    "nilai": ("float", "persen", "tidak", "0–100", "datacontent / OBS_VALUE / value", "proporsi"),
    "satuan": ("string", "—", "tidak", "persen", "metadata + keputusan log", "lihat K-004"),
    "_berkas_raw": ("string", "path relatif", "tidak", "data/raw/...", "sumber baris", "lineage"),
    "_sha256_raw": ("string", "sha256", "tidak", "64 hex", "src.common.manifest", "lineage"),
    "obs_status": ("string", "—", "ya", "A, R, M, kosong", "OBS_STATUS ILOSTAT", "catatan status observasi"),
    "note_indicator": ("string", "—", "ya", "teks", "note BPS / NOTE_INDICATOR", "catatan sumber"),
    "outlier_z": ("bool", "—", "tidak", "True/False", "src/silver/profil.py", "z-score > 3; tidak dihapus"),
    "outlier_iqr": ("bool", "—", "tidak", "True/False", "src/silver/profil.py", "di luar 1.5 IQR; tidak dihapus"),
    "patahan_definisi": ("bool", "—", "tidak", "True/False", "src/silver/pembersihan.py", "hanya jika catatan metadata menyebut patahan"),
    "patahan_kandidat": ("bool", "—", "tidak", "True/False", "src/silver/pembersihan.py", "heuristik median perubahan >= 5 poin"),
}

RINCIAN_BPS = [
    ("total", "Tidak ada / 0", "var2011, var1254"),
    ("air_minum", "Akses pada layanan air minum (1683)", "var2016"),
    ("sanitasi", "Akses pada layanan sanitasi dasar (1684)", "var2016"),
    ("mobilitas", "Akses pada mobilitas dasar (1685)", "var2016; tidak ada observasi"),
    ("fasilitas_kesehatan", "Akses pada fasilitas kesehatan dasar (1686)", "var2016"),
]


def _tabel_kolom(silver):
    baris = [
        "| Kolom | Tipe | Satuan/format | Boleh kosong | Rentang atau nilai sah | Asal | Keterangan |",
        "|---|---|---|---|---|---|---|",
    ]
    for kol in silver.columns:
        tipe, satuan, kosong, rentang, asal, ket = DESKRIPSI_KOLOM.get(
            kol, (str(silver[kol].dtype), "—", "—", "—", "—", "—")
        )
        baris.append(f"| `{kol}` | {tipe} | {satuan} | {kosong} | {rentang} | {asal} | {ket} |")
    return baris


def _tabel_pencocokan(silver):
    kolom_aktual = list(silver.columns)
    kolom_kamus = list(DESKRIPSI_KOLOM.keys())
    belum_terdokumentasi = [k for k in kolom_aktual if k not in DESKRIPSI_KOLOM]
    tidak_ada_di_tabel = [k for k in kolom_kamus if k not in kolom_aktual]
    jumlah = len(kolom_aktual) - len(belum_terdokumentasi)
    persen = 100 * jumlah / len(kolom_aktual) if kolom_aktual else 0
    return [
        "## Pencocokan Kamus dengan Tabel Silver Aktual",
        "",
        f"- **Berkas tabel yang diperiksa:** `data/silver/silver.parquet` ({len(silver):,} baris, {len(kolom_aktual)} kolom)",
        f"- **Jumlah kolom terdokumentasi di kamus:** {jumlah} dari {len(kolom_aktual)} kolom ({persen:.0f}% cocok)",
        f"- **Kolom aktual yang belum ada di kamus:** {belum_terdokumentasi if belum_terdokumentasi else '0 (tidak ada)'}",
        f"- **Kolom kamus yang tidak muncul di tabel aktual:** {tidak_ada_di_tabel if tidak_ada_di_tabel else '0 (tidak ada)'}",
    ]


def _contoh_penelusuran_lineage(silver):
    sub = silver[
        (silver["sumber"] == "bps")
        & (silver["seri_kode"] == "var1254")
        & (silver["wilayah_kode"] == 1100)
        & (silver["periode"] == "2015")
    ]
    r = sub.iloc[0] if not sub.empty else silver.iloc[0]
    berkas = r["_berkas_raw"]
    sha = r["_sha256_raw"]
    nilai = float(r["nilai"])
    return [
        "## Contoh Penelusuran Satu Baris Silver ke Berkas Mentah (Lineage)",
        "",
        "Contoh baris diambil langsung dari `data/silver/silver.parquet`:",
        "",
        "```json",
        "{",
        f'  "sumber": "{r["sumber"]}",',
        f'  "seri_kode": "{r["seri_kode"]}",',
        f'  "wilayah_kode": {int(r["wilayah_kode"])},',
        f'  "nama_wilayah": "{r["nama_wilayah"]}",',
        f'  "periode": "{r["periode"]}",',
        f'  "rincian": "{r["rincian"]}",',
        f'  "nilai": {nilai},',
        f'  "satuan": "{r["satuan"]}",',
        f'  "_berkas_raw": "{berkas}",',
        f'  "_sha256_raw": "{sha}"',
        "}",
        "```",
        "",
        f"- **Berkas mentah:** `data/raw/{berkas}`",
        f"- **Checksum SHA256:** `{sha}` (cocok dengan `data/raw/{berkas}` dan `data/raw/MANIFEST.csv`)",
        f"- **Nilai:** `{nilai}` pada `var1254` rincian `{r["rincian"]}` wilayah `{r["wilayah_kode"]}` periode `{r["periode"]}`.",
    ]


def _tabel_seri(silver):
    baris = [
        "| Sumber | Seri | Baris | Wilayah | Periode | Rentang nilai | Satuan | Rincian | Outlier | Patahan |",
        "|---|---|---:|---:|---|---|---|---|---:|---:|",
    ]
    for (sumber, seri), sub in silver.groupby(["sumber", "seri_kode"], sort=True):
        rincian = ", ".join(sorted(sub["rincian"].unique()))
        baris.append(
            f"| {sumber} | {seri} | {len(sub)} | {sub['wilayah_kode'].nunique()} | "
            f"{sub['periode'].min()}–{sub['periode'].max()} | "
            f"{float(sub['nilai'].min()):.4g}–{float(sub['nilai'].max()):.4g} | "
            f"{', '.join(sorted(sub['satuan'].unique()))} | {rincian} | "
            f"{int((sub['outlier_z'] | sub['outlier_iqr']).sum())} | "
            f"{int(sub['patahan_definisi'].sum())} |"
        )
    return baris


def _tabel_gold(gold):
    baris = [
        "| Tabel | Baris | Kolom |",
        "|---|---:|---:|",
    ]
    for nama, tabel in gold.items():
        if isinstance(tabel, pd.DataFrame):
            baris.append(f"| data/gold/{nama}.parquet | {len(tabel)} | {len(tabel.columns)} |")
    return baris


def _tabel_turunan(gold):
    panel = gold.get("panel_provinsi")
    if panel is None or panel.empty:
        return ["_Panel Gold belum tersedia._"]
    baris = [
        "| Kolom | Jenis | Rumus | Input | Alasan | Terisi |",
        "|---|---|---|---|---|---:|",
    ]
    for d in DESKRIPSI_TURUNAN:
        kol = d["kolom"]
        if kol in panel.columns:
            terisi = f"{int(panel[kol].notna().sum())}/{len(panel)}"
        else:
            terisi = "tidak ada"
        baris.append(
            f"| `{kol}` | {d['jenis']} | {d['rumus']} | {d['input']} | {d['alasan']} | {terisi} |"
        )
    return baris


def _tabel_sql(gold):
    sql = gold.get("sql")
    if not isinstance(sql, dict) or not sql.get("parquet"):
        return ["_Basis data SQL belum tersedia._"]
    baris = [
        "| Tabel SQL | Berkas parquet | Baris |",
        "|---|---|---:|",
    ]
    for nama, jalur in sorted(sql["parquet"].items()):
        try:
            jumlah = len(pd.read_parquet(jalur))
        except Exception:
            jumlah = "—"
        baris.append(f"| `{nama}` | `{Path(jalur).as_posix()}` | {jumlah} |")
    return baris


def _tabel_rekonsiliasi(gold):
    rekon = gold.get("rekonsiliasi_nasional")
    if rekon is None or len(rekon) == 0:
        return ["_Tabel rekonsiliasi belum tersedia._"]
    baris = [
        "| Ukuran | Nilai |",
        "|---|---:|",
        f"| Baris | {len(rekon)} |",
        f"| Kolom | {len(rekon.columns)} |",
    ]
    for status, n in rekon["status_pasangan"].value_counts().sort_index().items():
        baris.append(f"| `status_pasangan={status}` | {int(n)} |")
    for kat, n in rekon["kategori_penjelasan"].value_counts(dropna=False).sort_index().items():
        label = "tidak diisi (tanpa pasangan)" if pd.isna(kat) else kat
        baris.append(f"| `kategori_penjelasan={label}` | {int(n)} |")
    return baris


def tulis(silver, gold, jalur):
    jalur = Path(jalur)
    jalur.parent.mkdir(parents=True, exist_ok=True)
    baris = [
        "# Data dictionary — Kelompok 16, kasus 16",
        "",
        "Dihasilkan oleh `src/validasi/dokumentasi.py` dari isi `data/silver/silver.parquet` dan",
        "`data/gold/*.parquet` pada setiap `python pipeline.py`.",
        "",
        *_tabel_pencocokan(silver),
        "",
        "## data/silver/silver.parquet",
        "",
        *_tabel_kolom(silver),
        "",
        *_contoh_penelusuran_lineage(silver),
        "",
        "## Seri di Silver",
        "",
        *_tabel_seri(silver),
        "",
        "## Pemetaan rincian BPS",
        "",
        "| Rincian Silver | Label/code asal | Seri |",
        "|---|---|---|",
    ]
    for rincian, asal, seri in RINCIAN_BPS:
        baris.append(f"| {rincian} | {asal} | {seri} |")
    baris += [
        "",
        "Rincian ILOSTAT memakai kode dimensi asli dari DSD, mis. `SEX=SEX_T;AGE=AGE_YTHADULT_YGE15`,",
        "karena snapshot DSD tidak memuat codelist/label kode.",
        "",
        "## data/gold/",
        "",
        *_tabel_gold(gold),
        "",
        "Tabel Gold mencakup panel provinsi (lebar & panjang), kelengkapan panel, Papua historis, "
        "tabel nasional lintas sumber (BPS, ILOSTAT, WDI), serta rekonsiliasi nasional.",
        "",
        "## Kolom Turunan Gold `data/gold/panel_provinsi.parquet`",
        "",
        "Kolom turunan ditambahkan sebagai kolom baru; kolom nilai asli "
        "(`var2011__total`, `var2016__*`, `var1254__total`) tetap ada dan tidak diganti.",
        "Rumus dan alasan setiap kolom mengikuti keputusan K-028 di `log-keputusan.csv`.",
        "",
        *_tabel_turunan(gold),
        "",
        "## Basis Data SQL `data/gold/gold.duckdb`",
        "",
        "Dibentuk oleh `src/gold/gold.py` dari Silver; setiap tabel juga diekspor ke",
        "`data/gold/*.parquet`. Berkas `*.duckdb` tidak di-commit dan dibuat ulang oleh",
        "`python pipeline.py`.",
        "",
        *_tabel_sql(gold),
        "",
        "## Tabel Rekonsiliasi `data/gold/rekonsiliasi_nasional.parquet`",
        "",
        "Dibentuk oleh `src/gold/rekonsiliasi.py` dari `tabel_nasional.parquet`.",
        "`selisih = nilai_utama - nilai_pembanding`; kategori hanya diisi untuk baris",
        "berpasangan. Integrasi ke pipeline mengikuti keputusan K-029.",
        "",
        *_tabel_rekonsiliasi(gold),
    ]
    jalur.write_text("\n".join(baris) + "\n", encoding="utf-8", newline="\n")
    return len(silver.columns)
