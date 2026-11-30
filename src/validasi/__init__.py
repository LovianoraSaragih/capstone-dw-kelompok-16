
"""Tahap validasi Silver dan Gold."""

import json
from pathlib import Path

import pandas as pd

from src.common.manifest import baca
from src.common.skema import KUNCI, periksa_silver
from src.gold import KUNCI_ALAMI, KOLOM_PENANDA
from src.gold.turunan import KOLOM_ASLI, KOLOM_TURUNAN
from src.silver.panel import PROVINSI_38, KODE_TANPA_PADANAN

from . import dokumentasi

AKAR = Path(__file__).resolve().parents[2]
REPORTS = AKAR / "reports"
INTERIM = AKAR / "data" / "interim"


def _baca_kelengkapan():
    """Membaca laporan kelengkapan yang dibuat tahap Silver."""
    jalur = REPORTS / "kelengkapan.csv"

    if not jalur.exists():
        return pd.DataFrame()

    return pd.read_csv(jalur)


def _aturan(silver, gold, manifest, panel):
    aturan = []

    # 1. Skema dan lineage minimal Silver
    salah = periksa_silver(silver, manifest)
    aturan.append((
        "skema_minimal",
        not salah,
        "; ".join(salah) if salah else "Kolom wajib, periode, dan lineage sesuai"
    ))

    # 2. Rentang proporsi
    persen = silver[silver["satuan"].str.lower() == "persen"]
    buruk = persen[
        (persen["nilai"] < 0) | (persen["nilai"] > 100)
    ]
    aturan.append((
        "nilai_persen_0_100",
        buruk.empty,
        f"{len(buruk)} baris di luar rentang 0-100"
    ))

    # 3. Kode wilayah
    kode = silver["wilayah_kode"]
    valid = (
        (kode == 9999)
        | ((kode >= 1100) & (kode <= 9700) & (kode % 100 == 0))
    )
    aturan.append((
        "wilayah_kode_valid",
        bool(valid.all()),
        f"{int((~valid).sum())} kode tidak valid"
    ))

    # 4. Konsistensi satuan
    satuan = silver.groupby(
        ["sumber", "seri_kode"]
    )["satuan"].nunique()

    aturan.append((
        "satuan_seragam_per_seri",
        bool((satuan <= 1).all()),
        f"{int((satuan > 1).sum())} seri memiliki lebih dari satu satuan"
    ))

    # 5. Rincian terisi
    rincian = silver["rincian"].astype(str).str.strip()
    aturan.append((
        "rincian_terisi",
        bool((rincian != "").all()),
        f"{int((rincian == '').sum())} rincian kosong"
    ))

    # 6. Keunikan kunci Silver
    duplikat = int(silver.duplicated(KUNCI).sum())
    aturan.append((
        "silver_kunci_unik",
        duplikat == 0,
        f"{duplikat} baris duplikat pada kunci Silver"
    ))

    # 7. Penanda imputasi
    # Pipeline saat ini tidak melakukan imputasi pada kolom nilai.
    # Jika imputasi diterapkan di masa depan, kolom is_imputed wajib ada.
    if "is_imputed" in silver.columns:
        marker = silver["is_imputed"]
        marker_valid = (
            marker.notna().all()
            and marker.isin([True, False]).all()
        )
        detail_imputasi = (
            "Kolom is_imputed tersedia dan seluruh penandanya valid"
        )
    else:
        marker_valid = True
        detail_imputasi = (
            "Tidak ada imputasi nilai dalam transformasi Silver; "
            "nilai berasal dari observasi sumber. "
            "Imputasi di masa depan wajib memakai is_imputed."
        )

    aturan.append((
        "imputasi_memiliki_penanda",
        bool(marker_valid),
        detail_imputasi
    ))

    # 8. Kelengkapan panel per seri
    kolom_panel = {
        "seri_kode", "sel_grid", "sel_terisi",
        "sel_kosong", "persen_lengkap"
    }

    panel_valid = (
        not panel.empty
        and kolom_panel.issubset(panel.columns)
    )

    if panel_valid:
        panel_valid = (
            (panel["sel_grid"] > 0).all()
            and (
                panel["sel_grid"]
                == panel["sel_terisi"] + panel["sel_kosong"]
            ).all()
            and (
                (
                    100 * panel["sel_terisi"] / panel["sel_grid"]
                ).round(2)
                - panel["persen_lengkap"]
            ).abs().le(0.01).all()
        )

    aturan.append((
        "kelengkapan_panel_per_seri",
        bool(panel_valid),
        (
            f"{len(panel)} seri dilaporkan"
            if panel_valid
            else "Laporan panel tidak tersedia atau perhitungannya tidak sesuai"
        )
    ))

    # 9. Gold terbentuk
    gold_panel = gold.get("panel_provinsi")
    aturan.append((
        "gold_panel_terbentuk",
        gold_panel is not None and len(gold_panel) > 0,
        f"{0 if gold_panel is None else len(gold_panel)} baris"
    ))

    # 10. Nilai asli tetap ada di panel Gold
    if gold_panel is None or gold_panel.empty:
        aturan.append(("gold_nilai_asli_utuh", False, "Panel Gold tidak ada"))
    else:
        kurang_asli = [k for k in KOLOM_ASLI if k not in gold_panel.columns]
        aturan.append((
            "gold_nilai_asli_utuh",
            not kurang_asli,
            (
                "Seluruh kolom nilai asli tersedia"
                if not kurang_asli
                else f"Kolom nilai asli hilang: {kurang_asli}"
            ),
        ))

    # 11. Seluruh kolom turunan tersedia di panel Gold
    if gold_panel is None or gold_panel.empty:
        aturan.append(("gold_turunan_lengkap", False, "Panel Gold tidak ada"))
    else:
        kurang_turunan = [k for k in KOLOM_TURUNAN if k not in gold_panel.columns]
        aturan.append((
            "gold_turunan_lengkap",
            not kurang_turunan,
            (
                f"{len(KOLOM_TURUNAN)} kolom turunan tersedia"
                if not kurang_turunan
                else f"Kolom turunan hilang: {kurang_turunan}"
            ),
        ))

    # 12. Keunikan kunci Gold
    panjang = gold.get("panel_provinsi_long")

    if panjang is None:
        aturan.append((
            "gold_kunci_unik",
            False,
            "Tabel panjang tidak ada"
        ))
    else:
        dup = int(panjang.duplicated(KUNCI).sum())
        aturan.append((
            "gold_kunci_unik",
            dup == 0,
            f"{dup} duplikat"
        ))

    # 13. Gold hanya menggunakan sumber BPS
    panjang_aman = (
        panjang
        if panjang is not None
        else pd.DataFrame(columns=silver.columns)
    )

    hanya_bps = (
        not panjang_aman.empty
        and panjang_aman["sumber"].eq("bps").all()
    )

    aturan.append((
        "gold_hanya_bps",
        bool(hanya_bps),
        f"{int((panjang_aman['sumber'] != 'bps').sum())} baris non-BPS di Gold"
    ))

    # 14. Wilayah Gold sesuai aturan provinsi
    wilayah_diizinkan = (
        panjang_aman["wilayah_kode"].isin(PROVINSI_38)
        & ~panjang_aman["wilayah_kode"].isin(KODE_TANPA_PADANAN)
    )

    aturan.append((
        "gold_wilayah_sesuai",
        bool(not panjang_aman.empty and wilayah_diizinkan.all()),
        f"{panjang_aman['wilayah_kode'].nunique()} wilayah pada Gold"
    ))

    # 15. Kunci observasi Gold harus sama dengan hasil seleksi Silver
    kandidat_bps = silver[silver["sumber"] == "bps"]
    expected = kandidat_bps[
        kandidat_bps["wilayah_kode"].isin(PROVINSI_38)
        & ~kandidat_bps["wilayah_kode"].isin(KODE_TANPA_PADANAN)
    ]

    kunci_expected = set(
        expected[KUNCI_ALAMI].itertuples(index=False, name=None)
    )
    kunci_aktual = set(
        panjang_aman[KUNCI_ALAMI].itertuples(index=False, name=None)
    )

    selisih_kunci = len(kunci_expected.symmetric_difference(kunci_aktual))

    aturan.append((
        "gold_observasi_sesuai_seleksi",
        selisih_kunci == 0 and len(expected) == len(panjang_aman),
        f"{len(panjang_aman)} observasi aktual; "
        f"{len(expected)} observasi hasil seleksi; "
        f"{selisih_kunci} kunci berbeda"
    ))

    # 16. Empat penanda anomali tetap tersedia dan nilainya terjaga
    penanda_tersedia = set(KOLOM_PENANDA).issubset(panjang_aman.columns)

    penanda_sesuai = False

    if penanda_tersedia and set(KOLOM_PENANDA).issubset(kandidat_bps.columns):
        pembanding = kandidat_bps.merge(
            panjang_aman,
            on=KUNCI_ALAMI,
            how="inner",
            suffixes=("_silver", "_gold"),
            validate="one_to_one",
        )

        penanda_sesuai = all(
            pembanding[f"{kolom}_silver"].equals(
                pembanding[f"{kolom}_gold"]
            )
            for kolom in KOLOM_PENANDA
        ) and len(pembanding) == len(panjang_aman)

    aturan.append((
        "gold_penanda_anomali",
        bool(penanda_tersedia and penanda_sesuai),
        (
            "Empat penanda tersedia dan nilainya sama dengan Silver"
            if penanda_tersedia and penanda_sesuai
            else "Penanda tidak tersedia atau nilainya berbeda dari Silver"
        )
    ))

    # 17. Panel lebar mencakup 38 provinsi x seluruh periode terpilih
    periode_expected = sorted(expected["periode"].dropna().unique())
    grid_expected = set(
        pd.MultiIndex.from_product(
            [sorted(PROVINSI_38), periode_expected]
        ).to_list()
    )

    if gold_panel is not None and {
        "wilayah_kode", "periode"
    }.issubset(gold_panel.columns):
        grid_aktual = set(
            gold_panel[["wilayah_kode", "periode"]].itertuples(
                index=False, name=None
            )
        )
    else:
        grid_aktual = set()

    selisih_grid = len(grid_expected.symmetric_difference(grid_aktual))

    aturan.append((
        "gold_cakupan_panel",
        selisih_grid == 0 and len(gold_panel) == len(grid_expected)
        if gold_panel is not None else False,
        f"{len(grid_aktual)} kombinasi aktual; "
        f"{len(grid_expected)} kombinasi diharapkan; "
        f"{selisih_grid} kombinasi berbeda"
    ))

    # 16. Gold nasional terbentuk (tabel_nasional & panel_nasional)
    nas_wide = gold.get("panel_nasional")
    nas_long = gold.get("tabel_nasional")
    nas_ok = (
        nas_wide is not None
        and nas_long is not None
        and len(nas_wide) > 0
        and len(nas_long) > 0
    )
    aturan.append((
        "gold_nasional_terbentuk",
        nas_ok,
        (
            f"panel_nasional {len(nas_wide)} periode x {len(nas_wide.columns)} kolom, "
            f"tabel_nasional {len(nas_long)} baris"
            if nas_ok
            else "Tabel nasional Gold belum terbentuk"
        ),
    ))

    # 17. Keunikan kunci Gold nasional
    if not nas_ok:
        aturan.append((
            "gold_nasional_unik_per_periode",
            False,
            "Tabel nasional Gold tidak tersedia",
        ))
    else:
        dup_periode = int(nas_wide.duplicated(["wilayah_kode", "periode", "jenis_periode"]).sum())
        dup_long = int(nas_long.duplicated(KUNCI).sum())
        aturan.append((
            "gold_nasional_unik_per_periode",
            dup_periode == 0 and dup_long == 0,
            f"{dup_periode} duplikat periode di wide; {dup_long} duplikat kunci di long",
        ))

    # 18. Cakupan seluruh seri pada tabel nasional Gold
    seri_silver = set(silver["seri_kode"].unique())
    if not nas_ok:
        aturan.append((
            "gold_nasional_cakupan_semua_seri",
            False,
            "Tabel nasional Gold tidak tersedia",
        ))
    else:
        seri_long = set(nas_long["seri_kode"].unique())
        kolom_kurang = [k for k in nas_long["kolom_panel"].unique() if k not in nas_wide.columns]
        seri_tanpa_nilai = []
        for seri in sorted(seri_silver):
            cols_seri = nas_long.loc[nas_long["seri_kode"] == seri, "kolom_panel"].unique().tolist()
            if not cols_seri or not any(c in nas_wide.columns and nas_wide[c].notna().any() for c in cols_seri):
                seri_tanpa_nilai.append(seri)
        cakupan_ok = (seri_silver == seri_long) and not kolom_kurang and not seri_tanpa_nilai
        aturan.append((
            "gold_nasional_cakupan_semua_seri",
            cakupan_ok,
            (
                f"{len(seri_long)}/{len(seri_silver)} seri tercakup ({len(nas_long['kolom_panel'].unique())} kolom indikator)"
                if cakupan_ok
                else f"Seri kurang: {sorted(seri_silver - seri_long)}, kolom kurang: {kolom_kurang}, tanpa nilai: {seri_tanpa_nilai}"
            ),
        ))

    # 19. Konsistensi nilai dan asal angka (lineage) tabel nasional Gold
    if not nas_ok:
        aturan.append((
            "gold_nasional_konsistensi_dan_asal",
            False,
            "Tabel nasional Gold tidak tersedia",
        ))
    else:
        silver_nas = silver[silver["wilayah_kode"] == 9999].copy()
        kolom_indikator = nas_long["kolom_panel"].unique().tolist()
        long_dari_wide = nas_wide.melt(
            id_vars=["wilayah_kode", "nama_wilayah", "periode", "jenis_periode"],
            value_vars=kolom_indikator,
            var_name="kolom_panel",
            value_name="nilai_wide",
        ).dropna(subset=["nilai_wide"])
        gabung = nas_long.merge(
            long_dari_wide,
            on=["wilayah_kode", "periode", "jenis_periode", "kolom_panel"],
            how="outer",
        )
        selisih_nilai = gabung[
            gabung["nilai"].isna()
            | gabung["nilai_wide"].isna()
            | ((gabung["nilai"] - gabung["nilai_wide"]).abs() > 1e-12)
        ]
        pasangan_nas = nas_long[["_berkas_raw", "_sha256_raw"]].drop_duplicates()
        lineage_salah = [
            b for b, h in pasangan_nas.itertuples(index=False) if manifest.get(b) != h
        ]
        konsisten_ok = (
            len(nas_long) == len(silver_nas)
            and len(long_dari_wide) == len(nas_long)
            and selisih_nilai.empty
            and not lineage_salah
        )
        aturan.append((
            "gold_nasional_konsistensi_dan_asal",
            konsisten_ok,
            (
                f"{len(long_dari_wide)}/{len(silver_nas)} nilai cocok 100% (0 selisih) dan "
                f"{len(pasangan_nas)} berkas asal cocok MANIFEST.csv"
                if konsisten_ok
                else f"Selisih nilai: {len(selisih_nilai)}, lineage tidak cocok: {lineage_salah}"
            ),
        ))

    return aturan


def _ringkasan_cakupan_nasional(silver, gold):
    """Susun ringkasan cakupan semua seri dan asal berkas untuk tabel nasional Gold."""
    nas_wide = gold.get("panel_nasional")
    nas_long = gold.get("tabel_nasional")
    if nas_wide is None or nas_long is None or nas_wide.empty or nas_long.empty:
        return pd.DataFrame()

    total_periode = int(nas_wide["periode"].nunique())
    baris = []
    for (sumber, seri), sub in nas_long.groupby(["sumber", "seri_kode"], sort=True):
        kelompok = "utama" if sumber == "bps" else "pembanding"
        n_periode = int(sub["periode"].nunique())
        baris.append({
            "kelompok_seri": kelompok,
            "sumber": sumber,
            "seri_kode": seri,
            "jumlah_kolom_panel": int(sub["kolom_panel"].nunique()),
            "rincian_teramati": ", ".join(sorted(sub["rincian"].unique())),
            "jumlah_observasi": int(len(sub)),
            "jumlah_periode": n_periode,
            "periode_min": sub["periode"].min(),
            "periode_max": sub["periode"].max(),
            "total_periode_nasional": total_periode,
            "persen_cakupan_periode": round(100.0 * n_periode / total_periode, 2),
            "satuan": ", ".join(sorted(sub["satuan"].unique())),
            "asal_nilai": ", ".join(sorted(sub["asal_nilai"].unique())),
            "_berkas_raw": "; ".join(sorted(sub["_berkas_raw"].unique())),
            "_sha256_raw": "; ".join(sorted(sub["_sha256_raw"].unique())),
        })
    return pd.DataFrame(baris).sort_values(["kelompok_seri", "sumber", "seri_kode"], ascending=[False, True, True]).reset_index(drop=True)


def jalankan(silver, gold):
    manifest = baca()
    panel = _baca_kelengkapan()

    aturan = _aturan(silver, gold, manifest, panel)
    lolos = sum(1 for _, ok, _ in aturan if ok)

    kolom = dokumentasi.tulis(
        silver,
        gold,
        AKAR / "docs" / "data-dictionary.md"
    )

    REPORTS.mkdir(parents=True, exist_ok=True)

    baris = [
        "# Validasi Silver dan Gold",
        "",
        "| Aturan | Status | Detail |",
        "|---|---|---|",
    ]

    for nama, ok, detail in aturan:
        status = "LOLOS" if ok else "GAGAL"
        baris.append(f"| {nama} | {status} | {detail} |")

    # Tabel kelengkapan panel
    baris += [
        "",
        "## Kelengkapan panel per seri",
        "",
        "Sumber: `reports/kelengkapan.csv`.",
        "",
        "| Seri | Sel grid | Terisi | Kosong | Kelengkapan |",
        "|---|---:|---:|---:|---:|",
    ]

    if panel.empty:
        baris.append("| Belum tersedia | - | - | - | - |")
    else:
        for _, r in panel.iterrows():
            baris.append(
                f"| {r['seri_kode']} | {int(r['sel_grid'])} "
                f"| {int(r['sel_terisi'])} | {int(r['sel_kosong'])} "
                f"| {r['persen_lengkap']:.2f}% |"
            )

    cakupan_nasional = _ringkasan_cakupan_nasional(silver, gold)
    if not cakupan_nasional.empty:
        cakupan_nasional.to_csv(
            REPORTS / "cakupan_nasional.csv",
            index=False,
            lineterminator="\n",
        )

    baris += [
        "",
        "## Cakupan seri dan asal angka tabel nasional Gold",
        "",
        "Sumber: `data/gold/panel_nasional.parquet`, `data/gold/tabel_nasional.parquet`, dan `reports/cakupan_nasional.csv`.",
        "",
        "| Kelompok | Sumber | Seri | Kolom | Observasi | Periode | Cakupan periode | Berkas asal (`_berkas_raw`) |",
        "|---|---|---|---:|---:|---|---:|---|",
    ]
    if cakupan_nasional.empty:
        baris.append("| Belum tersedia | - | - | - | - | - | - | - |")
    else:
        for _, r in cakupan_nasional.iterrows():
            baris.append(
                f"| {r['kelompok_seri']} | {r['sumber']} | `{r['seri_kode']}` | "
                f"{int(r['jumlah_kolom_panel'])} | {int(r['jumlah_observasi'])} | "
                f"{r['periode_min']}–{r['periode_max']} ({int(r['jumlah_periode'])}/{int(r['total_periode_nasional'])}) | "
                f"{r['persen_cakupan_periode']:.2f}% | `{r['_berkas_raw']}` |"
            )

    baris += [
        "",
        f"## Ringkasan",
        "",
        f"Total: {lolos}/{len(aturan)} aturan lolos.",
        "",
        "Nilai kosong pada grid menunjukkan tidak adanya observasi "
        "sumber dan tidak diimputasi.",
        "",
    ]

    (REPORTS / "validasi.md").write_text(
        "\n".join(baris),
        encoding="utf-8",
        newline="\n"
    )

    metrik = {
        "aturan_validasi": len(aturan),
        "aturan_lolos": lolos,
        "kolom_terdokumentasi": kolom,
        "aturan": [
            {
                "nama": n,
                "lolos": bool(ok),
                "detail": d
            }
            for n, ok, d in aturan
        ]
    }

    INTERIM.mkdir(parents=True, exist_ok=True)

    (INTERIM / "validasi_metrik.json").write_text(
        json.dumps(metrik, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n"
    )

    print(f"validasi: {lolos}/{len(aturan)} aturan lolos")

    gagal = [n for n, ok, _ in aturan if not ok]

    if gagal:
        raise RuntimeError(f"validasi gagal: {gagal}")

    return {"metrik": metrik}
