# Data dictionary — Kelompok 16, kasus 16

Dihasilkan oleh `src/validasi/dokumentasi.py` dari isi `data/silver/silver.parquet` dan
`data/gold/*.parquet` pada setiap `python pipeline.py`. Dokumentasi mencakup skema Silver dan keluaran Gold.

## Pencocokan Kamus dengan Tabel Silver Aktual

- **Berkas tabel yang diperiksa:** `data/silver/silver.parquet` (1,137 baris, 17 kolom)
- **Jumlah kolom terdokumentasi di kamus:** 17 dari 17 kolom (100% cocok)
- **Kolom aktual yang belum ada di kamus:** 0 (tidak ada)
- **Kolom kamus yang tidak muncul di tabel aktual:** 0 (tidak ada)

## Kamus Kolom `data/silver/silver.parquet`

| Kolom | Tipe kamus | Dtype aktual | Satuan/format | Boleh kosong | Rentang atau nilai sah | Asal | Arti / keterangan |
|---|---|---|---|---|---|---|---|
| `sumber` | string | `str` | — | tidak | bps, ilostat, wdi | folder data/raw (K-016) | nama sumber data |
| `seri_kode` | string | `str` | — | tidak | var2011, var2016, var1254, SDG_*, SI.* | metadata sumber | kode indikator/seri |
| `wilayah_kode` | int | `int64` | kode BPS x 100 | tidak | 9999 atau 1100–9700 | vervar BPS / nasional (K-001, K-013) | 9999 = Indonesia; provinsi = kode BPS x 100 |
| `nama_wilayah` | string | `str` | — | tidak | label sumber | vervar BPS / country WDI | nama wilayah mengikuti kapitalisasi sumber |
| `periode` | string | `str` | tahun | tidak | YYYY | tahun BPS / TIME_PERIOD / date | tahun observasi format baku 4 digit |
| `jenis_periode` | string | `str` | — | tidak | tahun | keputusan log (K-012) | granulasi waktu observasi (semua seri tahunan) |
| `rincian` | string | `str` | — | tidak | total, air_minum, sanitasi, mobilitas, fasilitas_kesehatan, kode dimensi ILOSTAT | turvar BPS / DSD ILOSTAT (K-004, K-005) | dimensi disagregasi indikator; lihat tabel pemetaan |
| `nilai` | float | `float64` | persen | tidak | 0–100 | datacontent / OBS_VALUE / value | nilai numerik proporsi indikator |
| `satuan` | string | `str` | — | tidak | persen | metadata sumber dan log-keputusan.csv (K-002, K-021, K-022) | var2011 dan var1254 mengikuti keputusan K-002; seri lain mengikuti metadata sumber |
| `_berkas_raw` | string | `str` | path relatif | tidak | bps/..., ilostat/..., wdi/... | lineage ekstraksi (K-015) | lokasi berkas mentah relatif terhadap data/raw/ |
| `_sha256_raw` | string | `str` | sha256 | tidak | 64 hex | src.common.manifest (K-015) | checksum SHA256 berkas mentah untuk verifikasi integritas |
| `obs_status` | string | `str` | — | ya | A, R, M, kosong | OBS_STATUS ILOSTAT (K-013) | status observasi sumber (A=normal, R=revisi, M=hilang) |
| `note_indicator` | string | `str` | — | ya | teks | note BPS / NOTE_INDICATOR | catatan atau keterangan tambahan dari sumber |
| `outlier_z` | bool | `bool` | — | tidak | True/False | src/silver/profil.py (K-007) | penanda pencilan |z-score| > 3; ditandai tanpa dihapus |
| `outlier_iqr` | bool | `bool` | — | tidak | True/False | src/silver/profil.py (K-007) | penanda pencilan di luar 1.5 x IQR; ditandai tanpa dihapus |
| `patahan_definisi` | bool | `bool` | — | tidak | True/False | src/silver/pembersihan.py (K-008) | penanda patahan seri jika catatan metadata menyebut perubahan definisi |
| `patahan_kandidat` | bool | `bool` | — | tidak | True/False | src/silver/pembersihan.py (K-008) | kandidat patahan heuristik (median perubahan lintas provinsi >= 5 poin) |

## Contoh Penelusuran Satu Baris Silver ke Berkas Mentah (Lineage)

Contoh baris diambil langsung dari `data/silver/silver.parquet` (baris indeks 0):

```json
{
  "sumber": "bps",
  "seri_kode": "var1254",
  "wilayah_kode": 1100,
  "nama_wilayah": "ACEH",
  "periode": "2015",
  "jenis_periode": "tahun",
  "rincian": "total",
  "nilai": 1.54,
  "satuan": "persen",
  "_berkas_raw": "bps/2026-10-20/json/sdg17_17_1_1_v1254.json",
  "_sha256_raw": "0bdc1b62f4a7ec0d96175254a4a4e0df7421b3ee89e0d08fd29a5b878d67c531",
  "obs_status": "",
  "note_indicator": "Sumber : BPS",
  "outlier_z": false,
  "outlier_iqr": false,
  "patahan_definisi": false,
  "patahan_kandidat": false
}
```

**Langkah penelusuran ke sumber mentah:**
1. **Lokasi berkas mentah:** Kolom `_berkas_raw` menunjuk ke `data/raw/bps/2026-10-20/json/sdg17_17_1_1_v1254.json`.
2. **Verifikasi integritas SHA256:** Nilai `_sha256_raw` (`0bdc1b62f4a7ec0d96175254a4a4e0df7421b3ee89e0d08fd29a5b878d67c531`) cocok 100% dengan checksum SHA256 berkas aktual pada `data/raw/bps/2026-10-20/json/sdg17_17_1_1_v1254.json` dan entri `bps/2026-10-20/json/sdg17_17_1_1_v1254.json` di `data/raw/MANIFEST.csv`.
3. **Pencocokan nilai di berkas mentah:** Di dalam berkas JSON WebAPI BPS (`bps/2026-10-20/json/sdg17_17_1_1_v1254.json`), kode wilayah `vervar = 11` (`ACEH` -> dipetakan menjadi `wilayah_kode = 1100` sesuai K-001), variabel `var = 1254`, turunan `turvar = 0` (`total`), dan periode `2015` membentuk kunci `datacontent` `"11125401150"` dengan nilai mentah `1.54` (`satuan = "persen"` sesuai K-002 dan K-022).

## Seri di Silver

| Sumber | Seri | Baris | Wilayah | Periode | Rentang nilai | Satuan | Rincian | Outlier | Patahan |
|---|---|---:|---:|---|---|---|---|---:|---:|
| bps | var1254 | 70 | 35 | 2015–2016 | 0.3–14.4 | persen | total | 4 | 0 |
| bps | var2011 | 205 | 35 | 2018–2023 | 0.01–31.7 | persen | total | 3 | 0 |
| bps | var2016 | 525 | 35 | 2019–2023 | 13.02–97.12 | persen | air_minum, fasilitas_kesehatan, sanitasi | 17 | 0 |
| ilostat | SDG_0111_SEX_AGE_RT | 218 | 1 | 2000–2025 | 5.642–72.24 | persen | SEX=SEX_F;AGE=AGE_YTHADULT_Y15-24, SEX=SEX_F;AGE=AGE_YTHADULT_YGE15, SEX=SEX_F;AGE=AGE_YTHADULT_YGE25, SEX=SEX_M;AGE=AGE_YTHADULT_Y15-24, SEX=SEX_M;AGE=AGE_YTHADULT_YGE15, SEX=SEX_M;AGE=AGE_YTHADULT_YGE25, SEX=SEX_T;AGE=AGE_YTHADULT_Y15-24, SEX=SEX_T;AGE=AGE_YTHADULT_YGE15, SEX=SEX_T;AGE=AGE_YTHADULT_YGE25 | 0 | 0 |
| ilostat | SDG_0131_SEX_SOC_RT | 30 | 1 | 2002–2022 | 0–100 | persen | SEX=SEX_F;SOC=SOC_CONTIG_MAT, SEX=SEX_F;SOC=SOC_CONTIG_UNE, SEX=SEX_M;SOC=SOC_CONTIG_UNE, SEX=SEX_T;SOC=SOC_CONTIG_CHILD, SEX=SEX_T;SOC=SOC_CONTIG_DISAB, SEX=SEX_T;SOC=SOC_CONTIG_INJ, SEX=SEX_T;SOC=SOC_CONTIG_PENSION, SEX=SEX_T;SOC=SOC_CONTIG_POOR, SEX=SEX_T;SOC=SOC_CONTIG_TOTAL, SEX=SEX_T;SOC=SOC_CONTIG_UNE, SEX=SEX_T;SOC=SOC_CONTIG_VULN | 1 | 0 |
| ilostat | SDG_1041_NOC_RT | 23 | 1 | 2004–2026 | 57.66–62.82 | persen | total | 0 | 0 |
| wdi | SI.DST.50MD | 33 | 1 | 1984–2025 | 3.6–10.3 | persen | total | 0 | 0 |
| wdi | SI.POV.DDAY | 33 | 1 | 1984–2025 | 3.7–86.8 | persen | total | 0 | 0 |

## Pemetaan rincian BPS

| Rincian Silver | Label/code asal | Seri |
|---|---|---|
| total | Tidak ada / 0 | var2011, var1254 |
| air_minum | Akses pada layanan air minum (1683) | var2016 |
| sanitasi | Akses pada layanan sanitasi dasar (1684) | var2016 |
| mobilitas | Akses pada mobilitas dasar (1685) | var2016; tidak ada observasi |
| fasilitas_kesehatan | Akses pada fasilitas kesehatan dasar (1686) | var2016 |

Rincian ILOSTAT memakai kode dimensi asli dari DSD, mis. `SEX=SEX_T;AGE=AGE_YTHADULT_YGE15`,
karena snapshot DSD tidak memuat codelist/label kode (keputusan K-004).

## data/gold/

| Tabel | Baris | Kolom |
|---|---:|---:|
| data/gold/panel_provinsi.parquet | 304 | 26 |
| data/gold/panel_provinsi_long.parquet | 731 | 17 |
| data/gold/kelengkapan_panel.parquet | 28 | 10 |
| data/gold/papua_historis.parquet | 46 | 19 |
| data/gold/tabel_nasional.parquet | 360 | 19 |
| data/gold/panel_nasional.parquet | 34 | 32 |
| data/gold/rekonsiliasi_nasional.parquet | 238 | 26 |

### Kamus Kolom `data/gold/panel_nasional.parquet`

Tabel nasional menyandingkan seri utama BPS dan pembanding nasional (WDI & ILOSTAT) pada `wilayah_kode = 9999` (34 periode, 32 kolom).
Sel tanpa observasi dipertahankan kosong (`NaN`) tanpa imputasi; rincian `var2016` (`air_minum`, `fasilitas_kesehatan`, `sanitasi`) tidak digabung menjadi satu indeks (`mobilitas` memiliki 0 observasi pada datacontent).

| Kolom / pola | Tipe kamus | Dtype aktual | Satuan | Boleh kosong | Cakupan / nilai sah | Asal | Keterangan |
|---|---|---|---|---|---|---|---|
| `wilayah_kode` | int | `int64` | kode baku | tidak | 9999 | Silver wilayah_kode=9999 | Kode wilayah nasional Indonesia |
| `nama_wilayah` | string | `str` | — | tidak | Indonesia | K-001, K-013 | Nama wilayah nasional diseragamkan menjadi Indonesia |
| `periode` | string | `str` | tahun | tidak | 1984–2026 (34 tahun teramati) | Silver periode | Tahun observasi 4 digit tanpa pengisian tahun kosong |
| `jenis_periode` | string | `str` | — | tidak | tahun | K-012 | Granulasi waktu tahunan |
| `var2011_total` | float | `float64` | persen | ya | 0–100 (2018–2023) | BPS var2011 (total) | Proporsi penduduk di bawah 50% median pendapatan |
| `var2016_air_minum` | float | `float64` | persen | ya | 0–100 (2019–2023) | BPS var2016 (air_minum) | Proporsi rumah tangga akses air minum layak |
| `var2016_fasilitas_kesehatan` | float | `float64` | persen | ya | 0–100 (2019–2023) | BPS var2016 (fasilitas_kesehatan) | Proporsi rumah tangga akses fasilitas kesehatan dasar |
| `var2016_sanitasi` | float | `float64` | persen | ya | 0–100 (2019–2023) | BPS var2016 (sanitasi) | Proporsi rumah tangga akses sanitasi dasar |
| `var1254_total` | float | `float64` | persen | ya | 0–100 (2015–2016) | BPS var1254 (total) | Total pendapatan pemerintah sebagai proporsi terhadap PDB |
| `SI.DST.50MD_total` | float | `float64` | persen | ya | 0–100 (1984–2025) | WDI SI.DST.50MD (total) | Pembanding proporsi penduduk di bawah 50% median pendapatan |
| `SI.POV.DDAY_total` | float | `float64` | persen | ya | 0–100 (1984–2025) | WDI SI.POV.DDAY (total) | Pembanding kemiskinan ekstrem $3.00/hari PPP 2021 |
| `SDG_0111_SEX_AGE_RT_*` | float | `float64` | persen | ya | 0–100 (2000–2025; 9 kolom rincian) | ILOSTAT SDG_0111_SEX_AGE_RT | Pembanding tingkat kemiskinan pekerja menurut SEX dan AGE |
| `SDG_0131_SEX_SOC_RT_*` | float | `float64` | persen | ya | 0–100 (2002–2022; 11 kolom rincian) | ILOSTAT SDG_0131_SEX_SOC_RT | Pembanding cakupan perlindungan sosial menurut SEX dan SOC |
| `SDG_1041_NOC_RT_total` | float | `float64` | persen | ya | 0–100 (2004–2026) | ILOSTAT SDG_1041_NOC_RT (total) | Pembanding porsi pendapatan tenaga kerja terhadap PDB |

### Asal Angka (Lineage) Keluaran Nasional Gold

Setiap nilai pada `data/gold/panel_nasional.parquet` dipetakan 1-ke-1 ke `data/gold/tabel_nasional.parquet` melalui kunci `(periode, kolom_panel)` beserta kolom `asal_nilai`, `_berkas_raw`, dan `_sha256_raw`:

| Kelompok | Sumber | Seri | Kolom di `panel_nasional` | Observasi | Periode | Berkas mentah (`_berkas_raw`) | SHA256 (`_sha256_raw`) |
|---|---|---|---|---:|---|---|---|
| utama | bps | `var1254` | 1 kolom | 2 | 2015–2016 | `bps/2026-10-20/json/sdg17_17_1_1_v1254.json` | `0bdc1b62f4a7ec0d96175254a4a4e0df7421b3ee89e0d08fd29a5b878d67c531` |
| utama | bps | `var2011` | 1 kolom | 6 | 2018–2023 | `bps/2026-10-20/json/sdg10_10_2_1_v2011.json` | `6ce652c5f1a982a33d89b625211b9610d718da9afe6258012821f185ed24da9c` |
| utama | bps | `var2016` | 3 kolom | 15 | 2019–2023 | `bps/2026-10-20/json/sdg1_1_4_1_v2016.json` | `acba9b5b1f38380ed9863e469f6561d93517e9f5b1d920217f2c39df75f5d284` |
| pembanding | ilostat | `SDG_0111_SEX_AGE_RT` | 9 kolom | 218 | 2000–2025 | `ilostat/2026-10-20/data/DF_SDG_0111_SEX_AGE_RT.csv` | `458f8cab8eb810c52df5dccc9e61011140bc13309962d22abf1120bf7cf266cb` |
| pembanding | ilostat | `SDG_0131_SEX_SOC_RT` | 11 kolom | 30 | 2002–2022 | `ilostat/2026-10-20/data/DF_SDG_0131_SEX_SOC_RT.csv` | `91ba6f705812d6b0ba24f626094bb90f9c9957316280ef405ef8dcf255eafdb2` |
| pembanding | ilostat | `SDG_1041_NOC_RT` | 1 kolom | 23 | 2004–2026 | `ilostat/2026-10-20/data/DF_SDG_1041_NOC_RT.csv` | `090033aba4597bdb3f949a2abdffc129698b0d32a8d88e3cbf29be216f655f6c` |
| pembanding | wdi | `SI.DST.50MD` | 1 kolom | 33 | 1984–2025 | `wdi/2026-10-20/data/kelompok-06-hal-01.json` | `71851285cf2e3d256a725a283af5b4c2966faf853f90c420c333e9550ed5c235` |
| pembanding | wdi | `SI.POV.DDAY` | 1 kolom | 33 | 1984–2025 | `wdi/2026-10-20/data/kelompok-06-hal-01.json` | `71851285cf2e3d256a725a283af5b4c2966faf853f90c420c333e9550ed5c235` |

Panel provinsi Gold berisi 731 observasi BPS dari 32 provinsi yang memiliki padanan historis (panel lebar 304 baris × 28 kolom; panel panjang 731 baris × 15 kolom). Empat penanda anomali tetap dibawa ke Gold. Tabel nasional Gold (`panel_nasional.parquet` dan `tabel_nasional.parquet`) menyandingkan seluruh 8 seri (3 seri utama BPS dan 5 seri pembanding WDI/ILOSTAT) pada `wilayah_kode = 9999` per periode tanpa agregasi atau imputasi.

## Kolom Turunan Gold `data/gold/panel_provinsi.parquet`

Kolom turunan ditambahkan sebagai kolom baru; kolom nilai asli (`var2011__total`, `var2016__*`, `var1254__total`) tetap ada dan tidak diganti.
Rumus dan alasan setiap kolom mengikuti keputusan K-028 di `log-keputusan.csv`.

| Kolom | Jenis | Rumus | Input | Alasan | Terisi |
|---|---|---|---|---|---:|
| `layanan_dasar_indeks` | analisis | rata-rata komponen var2016 yang tidak kosong: air_minum, sanitasi, fasilitas_kesehatan, mobilitas | var2016__air_minum, var2016__sanitasi, var2016__fasilitas_kesehatan, var2016__mobilitas | Ringkasan akses layanan dasar dalam satu angka 0-100; mobilitas tidak diimputasi sehingga hanya komponen tersedia yang dihitung. | 160/304 |
| `layanan_dasar_n_komponen` | analisis | jumlah komponen var2016 yang tidak kosong pada baris tersebut | var2016__air_minum, var2016__sanitasi, var2016__fasilitas_kesehatan, var2016__mobilitas | Menunjukkan berapa komponen yang benar-benar menyusun indeks; nilai 3 berarti mobilitas kosong. | 304/304 |
| `layanan_dasar_terendah` | analisis | nilai minimum komponen var2016 yang tidak kosong | var2016__air_minum, var2016__sanitasi, var2016__fasilitas_kesehatan, var2016__mobilitas | Mengidentifikasi jenis layanan dasar yang paling lemah di suatu provinsi pada tahun tertentu. | 160/304 |
| `layanan_dasar_rentang` | analisis | maksimum komponen dikurangi minimum komponen; kosong bila komponen tersedia kurang dari dua | var2016__air_minum, var2016__sanitasi, var2016__fasilitas_kesehatan, var2016__mobilitas | Mengukur ketimpangan antarjenis layanan dasar di dalam satu provinsi. | 160/304 |
| `var2011_nasional` | pendukung | nilai var2011 total pada wilayah_kode 9999 untuk periode yang sama | Silver bps var2011 rincian total wilayah 9999 | Pembanding nasional resmi untuk menghitung selisih provinsi tanpa membuat rata-rata provinsi baru. | 228/304 |
| `var1254_nasional` | pendukung | nilai var1254 total pada wilayah_kode 9999 untuk periode yang sama | Silver bps var1254 rincian total wilayah 9999 | Pembanding nasional resmi untuk rasio pendapatan pemerintah terhadap PDB. | 76/304 |
| `layanan_dasar_nasional` | pendukung | rata-rata komponen var2016 yang tidak kosong pada wilayah_kode 9999 untuk periode yang sama | Silver bps var2016 wilayah 9999 | Pembanding nasional untuk indeks layanan dasar dengan formula yang sama seperti provinsi. | 190/304 |
| `layanan_dasar_n_komponen_nasional` | pendukung | jumlah komponen var2016 yang tidak kosong pada wilayah_kode 9999 untuk periode yang sama | Silver bps var2016 wilayah 9999 | Menunjukkan jumlah komponen penyusun indeks nasional. | 190/304 |
| `var2011_gap_nasional` | analisis | var2011__total provinsi dikurangi var2011_nasional pada periode yang sama | var2011__total, var2011_nasional | Selisih proporsi penduduk di bawah 50 persen median terhadap nasional; nilai positif berarti ketimpangan lebih tinggi dari nasional. | 187/304 |
| `layanan_dasar_gap_nasional` | analisis | layanan_dasar_indeks provinsi dikurangi layanan_dasar_nasional pada periode yang sama | layanan_dasar_indeks, layanan_dasar_nasional | Selisih akses layanan dasar terhadap nasional; nilai negatif berarti tertinggal dari nasional. | 160/304 |
| `var1254_gap_nasional` | analisis | var1254__total provinsi dikurangi var1254_nasional pada periode yang sama | var1254__total, var1254_nasional | Selisih rasio pendapatan pemerintah terhadap PDB dari nasional; menggambarkan kapasitas fiskal relatif. | 64/304 |
| `perubahan_layanan_dasar` | analisis | layanan_dasar_indeks tahun t dikurangi tahun t-1; kosong bila t-1 tidak tersedia | layanan_dasar_indeks, periode | Mengukur arah dan besar perubahan akses layanan dasar antartahun berurutan tanpa mencampur loncatan tahun. | 128/304 |
| `perubahan_var2011` | analisis | var2011__total tahun t dikurangi tahun t-1; kosong bila t-1 tidak tersedia | var2011__total, periode | Mengukur perubahan relatif kemiskinan terhadap median antartahun berurutan. | 155/304 |
| `perubahan_var1254` | analisis | var1254__total tahun t dikurangi tahun t-1; kosong bila t-1 tidak tersedia | var1254__total, periode | Mengukur perubahan rasio pendapatan pemerintah terhadap PDB antartahun berurutan. | 32/304 |
| `peringkat_var2011` | analisis | peringkat var2011__total lintas provinsi per periode; 1 = paling rendah | var2011__total, periode | Memudahkan analisis ketimpangan lintas provinsi pada tahun yang sama. | 187/304 |
| `peringkat_layanan_dasar` | analisis | peringkat layanan_dasar_indeks lintas provinsi per periode; 1 = paling tinggi | layanan_dasar_indeks, periode | Memudahkan analisis ketimpangan akses layanan dasar lintas provinsi pada tahun yang sama. | 160/304 |

## Basis Data SQL `data/gold/gold.duckdb`

Dibentuk oleh `src/gold/gold.py` dari Silver; setiap tabel juga diekspor ke
`data/gold/*.parquet`. Berkas `*.duckdb` tidak di-commit dan dibuat ulang oleh
`python pipeline.py`.

| Tabel SQL | Berkas parquet | Baris |
|---|---|---:|
| `dim_seri` | `data/gold/dim_seri.parquet` | 28 |
| `dim_waktu` | `data/gold/dim_waktu.parquet` | 34 |
| `dim_wilayah` | `data/gold/dim_wilayah.parquet` | 35 |
| `fakta_observasi` | `data/gold/fakta_observasi.parquet` | 1137 |
| `gold_metrik` | `data/gold/gold_metrik.parquet` | 1 |
| `panel_lebar` | `data/gold/panel_lebar.parquet` | 306 |
| `panel_tahunan` | `data/gold/panel_tahunan.parquet` | 1137 |

## Tabel Rekonsiliasi `data/gold/rekonsiliasi_nasional.parquet`

Dibentuk oleh `src/gold/rekonsiliasi.py` dari `tabel_nasional.parquet`.
`selisih = nilai_utama - nilai_pembanding`; kategori hanya diisi untuk baris
berpasangan. Integrasi ke pipeline mengikuti keputusan K-029.

| Ukuran | Nilai |
|---|---:|
| Baris | 238 |
| Kolom | 26 |
| `status_pasangan=berpasangan` | 129 |
| `status_pasangan=tanpa_pembanding` | 4 |
| `status_pasangan=tanpa_utama` | 105 |
| `kategori_penjelasan=belum terjelaskan` | 5 |
| `kategori_penjelasan=cakupan berbeda` | 21 |
| `kategori_penjelasan=definisi berbeda` | 103 |
| `kategori_penjelasan=tidak diisi (tanpa pasangan)` | 109 |
