# Laporan tim — Kelompok 16, kasus 16: Ketimpangan, layanan dasar, dan keuangan daerah

## 1. Ringkasan

Kelompok 16 mengerjakan kasus 16 dengan tema ketimpangan, layanan dasar, dan keuangan daerah yang berkaitan dengan SDG 1, SDG 10, dan SDG 17. Data yang diolah berasal dari tiga sumber, yaitu Badan Pusat Statistik (BPS), International Labour Organization (ILOSTAT), dan World Development Indicators (WDI).

Terdapat delapan seri indikator yang diolah, terdiri atas tiga seri BPS, tiga seri ILOSTAT, dan dua seri WDI. Seri BPS digunakan sebagai sumber utama untuk membangun panel provinsi, sedangkan ILOSTAT dan WDI digunakan sebagai pembanding nasional.

Hasil pengolahan menghasilkan 1.137 baris data Silver, 731 baris observasi panel Gold panjang, 304 baris panel Gold lebar, dan 238 baris rekonsiliasi nasional. Temuan utama kualitas data adalah adanya 292 sel kosong pada grid tiga seri BPS dan 25 kandidat nilai ekstrem. Nilai kosong dipertahankan tanpa imputasi, sedangkan nilai ekstrem diperiksa dan diberi penanda tanpa mengubah nilai aslinya.

## 2. Data dan lineage

Data mentah berasal dari tiga sumber:

1. **BPS:** tiga berkas JSON hasil ekstraksi data dan tiga berkas CSV pembanding, serta satu berkas manifest asal.
2. **ILOSTAT:** tiga berkas CSV observasi dan empat berkas JSON metadata yang terdiri atas tiga DSD dan satu dataflow.
3. **WDI:** satu berkas JSON data observasi dan tiga berkas JSON metadata.

Berdasarkan `data/raw/MANIFEST.csv`, terdapat 18 berkas mentah yang sesuai dengan manifest. Berkas tersebut menggunakan format JSON dan CSV. Data yang digunakan merupakan snapshot periode 17–20 Oktober 2026, dengan snapshot 20 Oktober 2026 sebagai snapshot aktif pada pipeline.

Setiap hasil ekstraksi dilengkapi dua atribut lineage. Kolom `_berkas_raw` menyimpan lokasi relatif berkas sumber terhadap direktori `data/raw/`, sedangkan `_sha256_raw` menyimpan nilai SHA-256 yang dihitung menggunakan fungsi `sha256_raw()` pada `src/common/manifest.py`. Dengan demikian, asal setiap observasi dapat ditelusuri kembali ke berkas mentah dan integritas berkas dapat diperiksa melalui manifest.

Hasil ekstraksi terdiri atas 800 baris BPS, 271 baris ILOSTAT, dan 66 baris WDI, sehingga menghasilkan total 1.137 baris Silver. Uji silang terhadap data BPS JSON dan CSV menghasilkan nol perbedaan nilai dari 800 baris yang diperiksa.

Pengunduhan ulang melalui `python unduh_data.py --kasus 16` berhasil memeriksa 18 berkas terhadap manifest. Namun, pipeline aktif menggunakan satu snapshot, yaitu snapshot 20 Oktober 2026. Perbandingan dua snapshot untuk mengidentifikasi revisi nilai antarsnapshot belum dijalankan, sehingga perubahan nilai antarversi belum dapat disimpulkan.

## 3. Masalah data dan penanganannya

Pemeriksaan data menemukan beberapa masalah yang berkaitan dengan kelengkapan panel, nilai ekstrem, konsistensi format, kode wilayah, dan metadata sumber. Hasil pengolahan Silver berjumlah 1.137 baris dengan 17 kolom.

| Masalah | Temuan dan jumlah | Penanganan | Alternatif yang ditolak | Bukti |
|---|---|---|---|---|
| Missing dan celah panel | Terdapat 292 sel kosong dari 1.092 sel grid tiga seri BPS. Kelengkapan keseluruhan 73,26%. var2011 memiliki 29 sel kosong, var2016 memiliki 255, dan var1254 memiliki 8. | Sel kosong dipertahankan tanpa imputasi. Rincian yang tidak memiliki observasi tetap dicatat agar kekosongan dapat terlihat. | Mengisi dengan rata-rata atau interpolasi karena dapat menghasilkan nilai yang tidak berasal dari sumber. | `reports/kelengkapan.csv`; K-005; K-006 |
| Outlier | Sebanyak 25 baris terdeteksi metode IQR dan 13 baris terdeteksi Z-score. Sebanyak 13 baris terdeteksi kedua metode dan 12 hanya oleh IQR. | Nilai ekstrem diberi penanda dan dipertahankan. Hasil pemeriksaan mengklasifikasikan 25 kandidat sebagai outlier asli, tanpa galat input atau patahan seri. | Menghapus atau melakukan winsorization terhadap nilai ekstrem tanpa bukti kesalahan. | `reports/profil_anomali.csv`; K-007; K-024; K-025 |
| Patahan seri | Tidak ditemukan patahan yang terdefinisi maupun kandidat patahan setelah pemeriksaan metadata dan kriteria heuristik. | Patahan hanya ditandai jika didukung metadata atau memenuhi kriteria yang ditetapkan. | Menganggap setiap perubahan nilai sebagai perubahan definisi indikator. | Kolom `patahan_definisi` dan `patahan_kandidat`; K-008 |
| Duplikasi | Tidak ditemukan duplikasi berdasarkan kunci alami observasi yang digunakan pada proses validasi. | Kunci unik dipertahankan dan pipeline menggunakan snapshot aktif yang ditetapkan. | Menghapus observasi hanya karena memiliki nilai yang sama tanpa memeriksa kunci dan asal datanya. | `reports/validasi.md`; K-009 |
| Format dan satuan | Metadata BPS tidak selalu mencantumkan satuan. Format periode juga berbeda antarsumber. | Satuan var2011 dan var1254 diseragamkan menjadi persen berdasarkan definisi indikator. Periode dinormalisasi menjadi tahun. | Menebak satuan dari nama kolom atau mengubah nilai tanpa dasar definisi. | K-002; K-012 |
| Wilayah dan katalog | Kode 9999 digunakan untuk Indonesia. Katalog provinsi mengikuti susunan 38 provinsi. Enam provinsi hasil pemekaran Papua belum memiliki observasi pada grid panel provinsi karena belum tersedia observasi historis yang sesuai. | Kode wilayah disesuaikan dengan katalog BPS. Wilayah tanpa observasi tidak dibuatkan nilai secara artifisial. | Memaksakan data historis wilayah lama ke kode provinsi pemekaran. | K-001; K-020 |
| Uji silang ekstraksi BPS | Sebanyak 800 baris hasil ekstraksi JSON WebAPI dibandingkan dengan CSV dan tidak ditemukan perbedaan nilai. | Struktur JSON berpaginasi dibaca berdasarkan pencocokan kode metadata. | Mengandalkan posisi baris untuk mencocokkan indikator. | K-003 |
| Metadata ILOSTAT | Sebanyak 271 baris observasi dibaca dari tiga CSV observasi dan empat JSON metadata. | Dimensi asli dipertahankan dalam rincian agar kategori dan metadata dapat ditelusuri. | Menebak label kategori tanpa merujuk metadata. | K-004; K-014 |
| Status observasi dan pembanding nasional | Terdapat 337 observasi non-BPS yang tidak dimasukkan ke panel provinsi utama. | Data pembanding nasional tetap dipertahankan dengan kode wilayah 9999. Status observasi ILOSTAT dipertahankan untuk menjaga informasi revisi dan provisional. | Mencampurkan data nasional ke panel provinsi atau menghilangkan status observasi. | K-013 |
| Seleksi data Gold | Sebanyak 731 observasi BPS dari 32 wilayah terpilih untuk panel provinsi. Sebanyak 69 observasi BPS tidak masuk seleksi, terdiri atas 46 observasi Papua historis dan 23 observasi nasional. | Panel provinsi dibentuk dari observasi BPS yang sesuai dengan aturan seleksi. Data historis Papua dan data nasional tetap disimpan pada keluaran yang sesuai. | Menggabungkan wilayah historis dan nasional ke panel provinsi tanpa mempertimbangkan kesesuaian wilayah. | K-010; K-027 |

Catatan interpretasi:

- Jumlah nilai kosong pada baris Silver adalah 0, sedangkan jumlah sel kosong pada grid panel adalah 292. Keduanya mengukur hal yang berbeda.
- Kelengkapan grid var2011 adalah 87,61%, var2016 sebesar 67,31%, dan var1254 sebesar 89,74%.
- K-005 mencatat 195 sel kosong pada rincian mobilitas. Angka ini merupakan bagian dari pemeriksaan grid dengan cakupan rincian tersendiri dan tidak dijumlahkan kembali ke total 292.
- Penanda outlier tidak otomatis menunjukkan kesalahan data.
- Pipeline aktif belum menjalankan audit revisi dua snapshot.

## 4. Integrasi dan rekonsiliasi

Integrasi dilakukan dengan mempertahankan data BPS sebagai sumber utama panel provinsi, sedangkan ILOSTAT dan WDI digunakan sebagai pembanding nasional.

Keluaran Gold meliputi:

- `panel_provinsi_long.parquet`: 731 baris observasi.
- `panel_provinsi.parquet`: 304 baris panel lebar yang dibentuk dari 38 wilayah dikalikan 8 periode.
- `kelengkapan_panel.parquet`: 28 baris laporan kelengkapan.
- `papua_historis.parquet`: 46 baris data wilayah Papua historis.
- `tabel_nasional.parquet`: 360 baris observasi nasional dari delapan seri.
- `panel_nasional.parquet`: 34 periode dan 32 kolom, yang terdiri atas 28 kolom indikator dan 4 kolom identitas atau metadata.

Panel provinsi juga memiliki 16 kolom turunan, antara lain indeks akses layanan dasar, nilai minimum dan rentang komponen layanan, selisih terhadap nilai nasional, perubahan antartahun berurutan, serta peringkat wilayah. Perhitungan turunan dilakukan tanpa mengimputasi nilai yang tidak tersedia.

Data Gold juga disimpan dalam basis data DuckDB. Integrasi tersebut dilengkapi tabel dimensi dan fakta serta keluaran rekonsiliasi nasional.

Rekonsiliasi lintas sumber menghasilkan 238 baris, terdiri atas 66 pasangan langsung dan 172 pasangan konteks. Dari seluruh baris tersebut, 129 berstatus berpasangan, 105 tidak memiliki data utama, dan 4 tidak memiliki data pembanding. Terdapat 32 baris yang ditandai memiliki selisih bermakna.

Pasangan langsung yang diperiksa adalah:

| Pasangan | Seri utama | Seri pembanding | Hasil |
|---|---|---|---|
| P1 | `var2011` (BPS) | `SI.DST.50MD` (WDI) | Terdapat 6 pasangan yang berhasil dicocokkan. Median selisih sebesar 2,170 poin. Perbedaan definisi dan metode pengukuran perlu diperhatikan. |
| P2 | `SDG_0111_SEX_AGE_RT` (ILOSTAT) | `SI.POV.DDAY` (WDI) | Terdapat 26 pasangan yang berhasil dicocokkan. Median selisih sebesar -1,154 poin. Terdapat 5 baris yang belum dapat dijelaskan sepenuhnya. |

Pasangan konteks K1–K4 membandingkan indikator BPS `var2016` dan `var1254` dengan indikator ILOSTAT `SDG_0131_SEX_SOC_RT` dan `SDG_1041_NOC_RT`. Pasangan tersebut tidak memiliki padanan pengukuran langsung sehingga digunakan sebagai informasi kontekstual, bukan untuk menyimpulkan kesamaan nilai.

Secara keseluruhan, terdapat 103 baris yang dikategorikan memiliki perbedaan definisi dan 21 baris memiliki perbedaan cakupan. Lima baris lainnya masih berstatus `belum terjelaskan`. Nilai median selisih bermakna pada keluaran rekonsiliasi tercatat sebesar -0,444 poin.

Hasil rekonsiliasi menunjukkan bahwa perbedaan angka antarsumber harus dibaca dengan mempertimbangkan definisi indikator, cakupan populasi, periode, dan metode pengukuran. Observasi tanpa pasangan tetap dipertahankan sebagai informasi cakupan dan tidak dipaksakan untuk dibandingkan.

## 5. Validasi dan reproduksibilitas

Validasi otomatis dijalankan pada akhir `python pipeline.py`. Hasil pengujian terbaru menunjukkan **21 dari 21 aturan validasi berhasil dilalui**.

Aturan validasi mencakup:

1. **Validasi dasar Silver:** pemeriksaan skema minimal, rentang nilai persen 0–100, keabsahan kode wilayah, keseragaman satuan, kelengkapan rincian, keunikan kunci Silver, penanda imputasi, dan kelengkapan panel.
2. **Validasi Gold:** pemeriksaan pembentukan panel, keutuhan nilai asli, kelengkapan kolom turunan, keunikan kunci, pembatasan sumber BPS, kesesuaian wilayah, jumlah observasi hasil seleksi, kesesuaian penanda anomali, dan cakupan panel.
3. **Validasi nasional:** pemeriksaan pembentukan tabel nasional, keunikan kunci per periode, cakupan seluruh seri, konsistensi nilai, serta kesesuaian asal berkas dengan manifest.

Hasil pengujian ulang pada virtual environment menunjukkan:

| Pemeriksaan | Hasil |
|---|---:|
| Berkas mentah sesuai manifest | 18 berkas |
| Ekstraksi BPS | 800 baris |
| Ekstraksi ILOSTAT | 271 baris |
| Ekstraksi WDI | 66 baris |
| Data Silver | 1.137 baris |
| Panel Gold panjang | 731 baris |
| Panel Gold lebar | 304 baris |
| Rekonsiliasi nasional | 238 baris |
| Validasi otomatis | 21/21 lolos |
| Pemeriksaan skema Silver | LOLOS |

Pengukuran waktu menggunakan perintah `time python pipeline.py` pada virtual environment menghasilkan waktu total (`real`) sebesar **20,324 detik**. Durasi tahap yang dilaporkan pipeline adalah sekitar 0,3 detik untuk ekstraksi, 5,4 detik untuk Silver, 1,5 detik untuk Gold, dan 1,0 detik untuk validasi. Waktu total pengukuran dan durasi tahap merupakan dua jenis pengukuran yang berbeda.

Perintah reproduksi sesuai README adalah:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python unduh_data.py --kasus 16
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
```

Untuk Windows Git Bash, perintah aktivasi virtual environment menggunakan:

```bash
source .venv/Scripts/activate
```

Pemeriksaan skema terakhir menghasilkan status:

```text
LOLOS  1,137 baris, 8 seri, 35 wilayah, 7 berkas sumber
```

Keterbatasan pekerjaan yang belum diselesaikan adalah analisis arsip WDI 142 rilis untuk membandingkan revisi indikator dan perbandingan kinerja pandas dengan DuckDB/Dask. Pipeline aktif juga belum melakukan perbandingan dua snapshot untuk mengidentifikasi revisi nilai antarsnapshot.

## 6. Pembagian kerja

| Nama anggota | NIM | Komponen utama | Tugas sampingan | Bagian laporan individu |
|---|---|---|---|---|
| Rafa Sabina Fahimah | 124450036 | Ekstraksi WDI dan lineage | Membantu pembacaan BPS, klasifikasi anomali, deduplikasi, serta dokumentasi kamus data | Ekstraksi WDI dan Dokumentasi Silver |
| Putri Manna | 124450056 | Ekstraksi ILOSTAT | Pembacaan metadata, pencatatan lineage, dan integrasi hasil ekstraksi | Ekstraksi dan Lineage |
| Lovianora Saragih | 124450105 | Profiling seri pembanding dan panel provinsi Gold | Analisis cakupan, seleksi observasi Gold, rekonsiliasi, dan dokumentasi validasi | Profil Pembanding dan Panel Provinsi Gold |
| Rifky Henry Ferdianto | 124450115 | Ekstraksi BPS dan integrasi pipeline | Uji silang JSON–CSV, pembentukan Silver–Gold, validasi, dan penanganan missing value | Ekstraksi dan Lineage |