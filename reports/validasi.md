# Validasi Silver dan Gold

| Aturan | Status | Detail |
|---|---|---|
| skema_minimal | LOLOS | Kolom wajib, periode, dan lineage sesuai |
| nilai_persen_0_100 | LOLOS | 0 baris di luar rentang 0-100 |
| wilayah_kode_valid | LOLOS | 0 kode tidak valid |
| satuan_seragam_per_seri | LOLOS | 0 seri memiliki lebih dari satu satuan |
| rincian_terisi | LOLOS | 0 rincian kosong |
| silver_kunci_unik | LOLOS | 0 baris duplikat pada kunci Silver |
| imputasi_memiliki_penanda | LOLOS | Tidak ada imputasi nilai dalam transformasi Silver; nilai berasal dari observasi sumber. Imputasi di masa depan wajib memakai is_imputed. |
| kelengkapan_panel_per_seri | LOLOS | 3 seri dilaporkan |
| gold_panel_terbentuk | LOLOS | 304 baris |
| gold_nilai_asli_utuh | LOLOS | Seluruh kolom nilai asli tersedia |
| gold_turunan_lengkap | LOLOS | 16 kolom turunan tersedia |
| gold_kunci_unik | LOLOS | 0 duplikat |
| gold_hanya_bps | LOLOS | 0 baris non-BPS di Gold |
| gold_wilayah_sesuai | LOLOS | 32 wilayah pada Gold |
| gold_observasi_sesuai_seleksi | LOLOS | 731 observasi aktual; 731 observasi hasil seleksi; 0 kunci berbeda |
| gold_penanda_anomali | LOLOS | Empat penanda tersedia dan nilainya sama dengan Silver |
| gold_cakupan_panel | LOLOS | 304 kombinasi aktual; 304 kombinasi diharapkan; 0 kombinasi berbeda |
| gold_nasional_terbentuk | LOLOS | panel_nasional 34 periode x 32 kolom, tabel_nasional 360 baris |
| gold_nasional_unik_per_periode | LOLOS | 0 duplikat periode di wide; 0 duplikat kunci di long |
| gold_nasional_cakupan_semua_seri | LOLOS | 8/8 seri tercakup (28 kolom indikator) |
| gold_nasional_konsistensi_dan_asal | LOLOS | 360/360 nilai cocok 100% (0 selisih) dan 7 berkas asal cocok MANIFEST.csv |

## Kelengkapan panel per seri

Sumber: `reports/kelengkapan.csv`.

| Seri | Sel grid | Terisi | Kosong | Kelengkapan |
|---|---:|---:|---:|---:|
| var2011 | 234 | 205 | 29 | 87.61% |
| var2016 | 780 | 525 | 255 | 67.31% |
| var1254 | 78 | 70 | 8 | 89.74% |

## Cakupan seri dan asal angka tabel nasional Gold

Sumber: `data/gold/panel_nasional.parquet`, `data/gold/tabel_nasional.parquet`, dan `reports/cakupan_nasional.csv`.

| Kelompok | Sumber | Seri | Kolom | Observasi | Periode | Cakupan periode | Berkas asal (`_berkas_raw`) |
|---|---|---|---:|---:|---|---:|---|
| utama | bps | `var1254` | 1 | 2 | 2015–2016 (2/34) | 5.88% | `bps/2026-10-20/json/sdg17_17_1_1_v1254.json` |
| utama | bps | `var2011` | 1 | 6 | 2018–2023 (6/34) | 17.65% | `bps/2026-10-20/json/sdg10_10_2_1_v2011.json` |
| utama | bps | `var2016` | 3 | 15 | 2019–2023 (5/34) | 14.71% | `bps/2026-10-20/json/sdg1_1_4_1_v2016.json` |
| pembanding | ilostat | `SDG_0111_SEX_AGE_RT` | 9 | 218 | 2000–2025 (26/34) | 76.47% | `ilostat/2026-10-20/data/DF_SDG_0111_SEX_AGE_RT.csv` |
| pembanding | ilostat | `SDG_0131_SEX_SOC_RT` | 11 | 30 | 2002–2022 (7/34) | 20.59% | `ilostat/2026-10-20/data/DF_SDG_0131_SEX_SOC_RT.csv` |
| pembanding | ilostat | `SDG_1041_NOC_RT` | 1 | 23 | 2004–2026 (23/34) | 67.65% | `ilostat/2026-10-20/data/DF_SDG_1041_NOC_RT.csv` |
| pembanding | wdi | `SI.DST.50MD` | 1 | 33 | 1984–2025 (33/34) | 97.06% | `wdi/2026-10-20/data/kelompok-06-hal-01.json` |
| pembanding | wdi | `SI.POV.DDAY` | 1 | 33 | 1984–2025 (33/34) | 97.06% | `wdi/2026-10-20/data/kelompok-06-hal-01.json` |

## Ringkasan

Total: 21/21 aturan lolos.

Nilai kosong pada grid menunjukkan tidak adanya observasi sumber dan tidak diimputasi.
