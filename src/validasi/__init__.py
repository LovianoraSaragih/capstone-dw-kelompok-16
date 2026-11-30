"""Tahap 8 — Validasi dan dokumentasi (pertemuan XIV–XV). Milik tim.

Melanjutkan aturan Silver dari Sprint 1 ke Gold:
- Skema minimal Silver, rentang nilai persen, kode wilayah, satuan seragam, dan rincian terisi.
- Panel Gold terbentuk (`panel_provinsi`, `panel_provinsi_long`, `tabel_nasional`, `rekonsiliasi_nasional`).
- Kunci panel Gold unik (`wilayah_kode`, `periode`, `indikator`) dan kunci tabel nasional unik.
- Satu satuan per indikator pada panel Gold panjang.
- Setiap sel Gold (`panel_provinsi_long`) memiliki pasangan observasi sah di Silver.
- Setiap baris `rekonsiliasi_nasional` berpasangan memiliki `kategori_penjelasan` yang sah dan selisih konsisten.
"""
import json
from pathlib import Path

import pandas as pd

from src.common.manifest import baca
from src.common.skema import periksa_silver
from src.gold.nasional import KUNCI_NASIONAL
from src.gold.panel import KUNCI_PANEL
from src.gold.rekonsiliasi import KATEGORI
from src.gold.turunan import KOLOM_ASLI, KOLOM_TURUNAN

from . import dokumentasi

AKAR = Path(__file__).resolve().parents[2]
REPORTS = AKAR / "reports"
INTERIM = AKAR / "data" / "interim"

KUNCI_PASANGAN_SILVER = ["sumber", "seri_kode", "wilayah_kode", "periode", "rincian", "_berkas_raw"]


def _aturan(silver, gold, manifest):
    aturan = []

    # 1–5: Lanjutan aturan Silver dari Sprint 1
    salah = periksa_silver(silver, manifest)
    aturan.append((
        "silver_skema_minimal",
        not salah,
        "; ".join(salah) if salah else "11 kolom wajib, kunci unik, periode baku, lineage cocok",
    ))

    persen = silver[silver["satuan"] == "persen"]
    buruk = persen[(persen["nilai"] < 0) | (persen["nilai"] > 100)]
    aturan.append(("silver_nilai_persen_0_100", buruk.empty, f"{len(buruk)} baris di luar 0-100"))

    kode = silver["wilayah_kode"]
    valid_kode = (kode == 9999) | ((kode >= 1100) & (kode <= 9700) & (kode % 100 == 0))
    aturan.append(("silver_wilayah_kode_valid", bool(valid_kode.all()), f"{int((~valid_kode).sum())} kode tidak valid"))

    satuan_seri = silver.groupby(["sumber", "seri_kode"])["satuan"].nunique()
    aturan.append((
        "silver_satuan_seragam_per_seri",
        bool((satuan_seri <= 1).all()),
        f"{int((satuan_seri > 1).sum())} seri punya lebih dari satu satuan",
    ))

    rincian = silver["rincian"].astype(str).str.strip()
    aturan.append(("silver_rincian_terisi", bool((rincian != "").all()), f"{int((rincian == '').sum())} rincian kosong"))

    # 6: Keberadaan tabel-tabel Gold Sprint 2
    panel = gold.get("panel_provinsi")
    panjang = gold.get("panel_provinsi_long")
    nasional = gold.get("tabel_nasional")
    rekon = gold.get("rekonsiliasi_nasional")

    tabel_ada = (
        panel is not None and len(panel) > 0
        and panjang is not None and len(panjang) > 0
        and nasional is not None and len(nasional) > 0
        and rekon is not None and len(rekon) > 0
    )
    aturan.append((
        "gold_tabel_terbentuk",
        tabel_ada,
        (
            f"panel={0 if panel is None else len(panel)}, "
            f"long={0 if panjang is None else len(panjang)}, "
            f"nasional={0 if nasional is None else len(nasional)}, "
            f"rekonsiliasi={0 if rekon is None else len(rekon)} baris"
        ),
    ))

    # 7: Nilai asli tetap ada di panel Gold
    if panel is None or panel.empty:
        aturan.append(("gold_nilai_asli_utuh", False, "Panel Gold tidak ada"))
    else:
        kurang_asli = [k for k in KOLOM_ASLI if k not in panel.columns]
        aturan.append((
            "gold_nilai_asli_utuh",
            not kurang_asli,
            (
                "Seluruh kolom nilai asli tersedia"
                if not kurang_asli
                else f"Kolom nilai asli hilang: {kurang_asli}"
            ),
        ))

    # 8: Seluruh kolom turunan tersedia di panel Gold
    if panel is None or panel.empty:
        aturan.append(("gold_turunan_lengkap", False, "Panel Gold tidak ada"))
    else:
        kurang_turunan = [k for k in KOLOM_TURUNAN if k not in panel.columns]
        aturan.append((
            "gold_turunan_lengkap",
            not kurang_turunan,
            (
                f"{len(KOLOM_TURUNAN)} kolom turunan tersedia"
                if not kurang_turunan
                else f"Kolom turunan hilang: {kurang_turunan}"
            ),
        ))

    # 9: Kunci panel Gold unik (wilayah_kode, periode, indikator) & kunci panel lebar unik
    if panjang is None or panel is None:
        aturan.append(("gold_kunci_panel_unik", False, "panel Gold tidak tersedia"))
    else:
        dup_long = int(panjang.duplicated(KUNCI_PANEL).sum())
        dup_wide = int(panel.duplicated(["wilayah_kode", "periode"]).sum())
        aturan.append((
            "gold_kunci_panel_unik",
            dup_long == 0 and dup_wide == 0,
            f"{dup_long} duplikat panel panjang, {dup_wide} duplikat panel lebar",
        ))

    # 10: Satuan satu per indikator pada panel Gold
    if panjang is None or "satuan" not in panjang.columns:
        aturan.append(("gold_satuan_satu_per_indikator", False, "kolom satuan tidak tersedia di panel Gold"))
    else:
        sat_ind = panjang.groupby("indikator")["satuan"].nunique(dropna=False)
        lebih_satu = sat_ind[sat_ind > 1]
        aturan.append((
            "gold_satuan_satu_per_indikator",
            lebih_satu.empty,
            f"{len(lebih_satu)} indikator punya >1 satuan",
        ))

    # 11: Setiap sel Gold punya pasangan di Silver
    if panjang is None:
        aturan.append(("gold_sel_berpasangan_silver", False, "panel_provinsi_long tidak tersedia"))
    else:
        gabung_gold = panjang[KUNCI_PASANGAN_SILVER + ["nilai"]].merge(
            silver[KUNCI_PASANGAN_SILVER + ["nilai"]],
            on=KUNCI_PASANGAN_SILVER,
            how="left",
            suffixes=("_gold", "_silver"),
        )
        tanpa_pasangan_silver = int(gabung_gold["nilai_silver"].isna().sum())
        selisih_nilai = int(
            (
                gabung_gold["nilai_silver"].notna()
                & (gabung_gold["nilai_gold"].round(9) != gabung_gold["nilai_silver"].round(9))
            ).sum()
        )
        aturan.append((
            "gold_sel_berpasangan_silver",
            tanpa_pasangan_silver == 0 and selisih_nilai == 0,
            f"{tanpa_pasangan_silver} sel tanpa pasangan di Silver, {selisih_nilai} sel berbeda nilai",
        ))

    # 12: Kunci tabel nasional unik
    if nasional is None:
        aturan.append(("gold_nasional_kunci_unik", False, "tabel_nasional tidak tersedia"))
    else:
        dup_nas = int(nasional.duplicated(KUNCI_NASIONAL).sum())
        aturan.append(("gold_nasional_kunci_unik", dup_nas == 0, f"{dup_nas} duplikat kunci nasional"))

    # 13: Setiap baris rekonsiliasi berpasangan punya kategori sah & tanpa kategori untuk non-pasangan
    if rekon is None:
        aturan.append(("gold_rekonsiliasi_kategori_valid", False, "rekonsiliasi_nasional tidak tersedia"))
    else:
        brs = rekon[rekon["status_pasangan"] == "berpasangan"]
        tanpa = rekon[rekon["status_pasangan"] != "berpasangan"]
        tanpa_kat = int(brs["kategori_penjelasan"].isna().sum())
        kat_asing = int((~brs["kategori_penjelasan"].isin(KATEGORI)).sum())
        non_berisi_kat = int(tanpa["kategori_penjelasan"].notna().sum())
        bt = brs[brs["kategori_penjelasan"] == "belum terjelaskan"]
        bt_kosong = int(bt[["dugaan", "bukti"]].isna().any(axis=1).sum())
        selisih_salah = int(
            (brs["selisih"].round(9) != (brs["nilai_utama"] - brs["nilai_pembanding"]).round(9)).sum()
        )
        ok_rekon = (
            len(brs) > 0
            and tanpa_kat == 0
            and kat_asing == 0
            and non_berisi_kat == 0
            and bt_kosong == 0
            and selisih_salah == 0
        )
        aturan.append((
            "gold_rekonsiliasi_kategori_valid",
            ok_rekon,
            (
                f"{len(brs)} baris berpasangan: {tanpa_kat} tanpa kategori, "
                f"{kat_asing} kategori tidak sah, {non_berisi_kat} non-pasangan berkategori, "
                f"{selisih_salah} selisih tidak konsisten"
            ),
        ))

    return aturan


def jalankan(silver, gold):
    manifest = baca()
    aturan = _aturan(silver, gold, manifest)
    lolos = sum(1 for _, ok, _ in aturan if ok)

    kolom = dokumentasi.tulis(silver, gold, AKAR / "docs" / "data-dictionary.md")

    REPORTS.mkdir(parents=True, exist_ok=True)
    baris = [
        "# Validasi Silver dan Gold",
        "",
        "| Aturan | Status | Detail |",
        "|---|---|---|",
    ]
    for nama, ok, detail in aturan:
        baris.append(f"| {nama} | {'LOLOS' if ok else 'GAGAL'} | {detail} |")
    baris += ["", f"Total: {lolos}/{len(aturan)} aturan lolos."]
    (REPORTS / "validasi.md").write_text("\n".join(baris) + "\n", encoding="utf-8", newline="\n")

    metrik = {
        "aturan_validasi": len(aturan),
        "aturan_lolos": lolos,
        "kolom_terdokumentasi": kolom,
        "aturan": [{"nama": n, "lolos": bool(ok), "detail": d} for n, ok, d in aturan],
    }
    INTERIM.mkdir(parents=True, exist_ok=True)
    (INTERIM / "validasi_metrik.json").write_text(
        json.dumps(metrik, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    print(f"validasi: {lolos}/{len(aturan)} aturan lolos")
    gagal = [n for n, ok, _ in aturan if not ok]
    if gagal:
        raise RuntimeError(f"validasi gagal: {gagal}")
    return {"metrik": metrik}
