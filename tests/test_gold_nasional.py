"""Pengujian tabel nasional Gold: cakupan semua seri, struktur per periode, dan asal angka ke data mentah."""
import csv
import hashlib
import json
from pathlib import Path
import unittest

import pandas as pd

from src.common.manifest import baca

SERI_UTAMA = {"var2011", "var2016", "var1254"}
SERI_PEMBANDING = {
    "SI.DST.50MD",
    "SI.POV.DDAY",
    "SDG_0111_SEX_AGE_RT",
    "SDG_0131_SEX_SOC_RT",
    "SDG_1041_NOC_RT",
}
SEMUA_SERI = SERI_UTAMA | SERI_PEMBANDING


class TestGoldNasional(unittest.TestCase):
    def test_cakupan_semua_seri_dan_struktur_per_periode(self):
        silver = pd.read_parquet("data/silver/silver.parquet")
        wide = pd.read_parquet("data/gold/panel_nasional.parquet")
        long = pd.read_parquet("data/gold/tabel_nasional.parquet")

        self.assertEqual(set(silver["seri_kode"].unique()), SEMUA_SERI)
        self.assertEqual(set(long["seri_kode"].unique()), SEMUA_SERI)

        # Satu baris per periode untuk Indonesia (9999)
        self.assertTrue((wide["wilayah_kode"] == 9999).all())
        self.assertTrue((wide["nama_wilayah"] == "Indonesia").all())
        self.assertEqual(int(wide.duplicated(["periode"]).sum()), 0)
        self.assertEqual(len(wide), int(long["periode"].nunique()))

        # Setiap seri memiliki minimal satu kolom indikator bernilai di tabel wide
        kolom_indikator = sorted(long["kolom_panel"].unique())
        self.assertEqual(len(kolom_indikator), 28)
        for kol in kolom_indikator:
            self.assertIn(kol, wide.columns)
            self.assertTrue(wide[kol].notna().any())

        # Tidak ada imputasi untuk seri pendek BPS: var1254 hanya 2015-2016, var2011 2018-2023, var2016 2019-2023
        self.assertEqual(
            sorted(wide.loc[wide["var1254_total"].notna(), "periode"].tolist()),
            ["2015", "2016"],
        )
        self.assertEqual(
            sorted(wide.loc[wide["var2011_total"].notna(), "periode"].tolist()),
            ["2018", "2019", "2020", "2021", "2022", "2023"],
        )
        for kol in ("var2016_air_minum", "var2016_fasilitas_kesehatan", "var2016_sanitasi"):
            self.assertEqual(
                sorted(wide.loc[wide[kol].notna(), "periode"].tolist()),
                ["2019", "2020", "2021", "2022", "2023"],
            )

    def test_konsistensi_nilai_dan_asal_angka_ke_raw(self):
        silver = pd.read_parquet("data/silver/silver.parquet")
        wide = pd.read_parquet("data/gold/panel_nasional.parquet")
        long = pd.read_parquet("data/gold/tabel_nasional.parquet")
        manifest = baca()

        silver_nas = silver[silver["wilayah_kode"] == 9999]
        self.assertEqual(len(long), len(silver_nas))
        self.assertTrue((long["asal_nilai"] == "baris_indonesia").all())

        # Cocokkan seluruh nilai non-null wide dengan tabel_nasional (0 selisih)
        kolom_indikator = sorted(long["kolom_panel"].unique())
        melted = wide.melt(
            id_vars=["wilayah_kode", "nama_wilayah", "periode", "jenis_periode"],
            value_vars=kolom_indikator,
            var_name="kolom_panel",
            value_name="nilai_wide",
        ).dropna(subset=["nilai_wide"])
        self.assertEqual(len(melted), len(long))

        merged = long.merge(melted, on=["periode", "kolom_panel"], how="inner")
        self.assertEqual(len(merged), len(long))
        self.assertTrue(((merged["nilai"] - merged["nilai_wide"]).abs() <= 1e-12).all())

        # Verifikasi _berkas_raw dan _sha256_raw terhadap MANIFEST.csv dan SHA256 file mentah
        for rel, sha in long[["_berkas_raw", "_sha256_raw"]].drop_duplicates().itertuples(index=False):
            self.assertEqual(manifest[rel], sha)
            sha_disk = hashlib.sha256(Path(f"data/raw/{rel}").read_bytes()).hexdigest()
            self.assertEqual(sha_disk, sha)

        # Spot-check penelusuran nilai langsung dari tabel wide ke berkas mentah BPS, WDI, dan ILOSTAT
        val_v2011_2023 = float(wide.loc[wide["periode"] == "2023", "var2011_total"].iloc[0])
        with open("data/raw/bps/2026-10-20/sdg10_10_2_1_v2011.csv", encoding="utf-8-sig", newline="") as f:
            bps_rows = [r for r in csv.DictReader(f) if r["wilayah_id"] == "9999" and r["tahun"] == "2023"]
        self.assertEqual(len(bps_rows), 1)
        self.assertAlmostEqual(val_v2011_2023, float(bps_rows[0]["nilai"]))

        val_wdi_2023 = float(wide.loc[wide["periode"] == "2023", "SI.DST.50MD_total"].iloc[0])
        wdi_json = json.loads(Path("data/raw/wdi/2026-10-20/data/kelompok-06-hal-01.json").read_text(encoding="utf-8"))
        wdi_rows = [
            o for o in wdi_json[1]
            if o["indicator"]["id"] == "SI.DST.50MD" and str(o["date"]) == "2023"
        ]
        self.assertEqual(len(wdi_rows), 1)
        self.assertAlmostEqual(val_wdi_2023, float(wdi_rows[0]["value"]))

        val_ilo_2023 = float(
            wide.loc[wide["periode"] == "2023", "SDG_0111_SEX_AGE_RT_SEX=SEX_T;AGE=AGE_YTHADULT_YGE15"].iloc[0]
        )
        with open("data/raw/ilostat/2026-10-20/data/DF_SDG_0111_SEX_AGE_RT.csv", encoding="utf-8-sig", newline="") as f:
            ilo_rows = [
                r for r in csv.DictReader(f)
                if r["TIME_PERIOD"] == "2023" and r["SEX"] == "SEX_T" and r["AGE"] == "AGE_YTHADULT_YGE15"
            ]
        self.assertEqual(len(ilo_rows), 1)
        self.assertAlmostEqual(val_ilo_2023, float(ilo_rows[0]["OBS_VALUE"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
