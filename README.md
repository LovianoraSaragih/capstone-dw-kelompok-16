# Kasus 16 — Ketimpangan, Layanan Dasar, dan Keuangan Daerah (Indonesia)

Repositori proyek **Capstone Data Wrangling: Indikator SDG Indonesia dari Banyak Sumber** (Program Studi Sains Data, Institut Teknologi Sumatera — Kelompok 16, Kelas RB). Proyek ini membangun pipeline data terotomatisasi dan dapat direproduksi dari lapisan mentah (Bronze) hingga lapisan bersih terstandar (Silver), tabel analitik & basis data relasional (Gold/SQL), serta rekonsiliasi lintas sumber internasional.

## Pertanyaan yang dijawab

1. Bagaimana perkembangan ketimpangan pendapatan/konsumsi, akses layanan dasar rumah tangga, dan kapasitas keuangan daerah di 38 provinsi Indonesia (termasuk kesenjangan historis wilayah Papua sebelum dan sesudah pemekaran)?
2. Bagaimana struktur kelengkapan data panel lintas indikator dan sumber, serta bagaimana anomali (nilai ekstrem, celah panel, dan perbedaan satuan) ditangani tanpa menghilangkan jejak asal data (*data lineage*)?
3. Seberapa konsisten indikator kemiskinan, perlindungan sosial, dan ketenagakerjaan Indonesia pada data resmi nasional (BPS) dibandingkan dengan rujukan internasional (World Bank WDI dan ILOSTAT), serta faktor metodologis apa yang menjelaskan selisihnya?

## Sumber data

Data lapisan Bronze berasal dari snapshot resmi yang diunduh pada 17-20 Oktober 2026 melalui paket rilis kasus (\python unduh_data.py --kasus 16\, 18 berkas terverifikasi SHA-256 pada \data/raw/MANIFEST.csv\):

| Sumber | Kode Seri | Indikator | Cakupan | Format Mentah |
|---|---|---|---|---|
| **BPS** | \ar2011\ | Persentase Penduduk Miskin / Ketimpangan Pengeluaran | Nasional & 34/38 Provinsi | JSON WebAPI & CSV |
| **BPS** | \ar2016\ | Akses Layanan Dasar Rumah Tangga | Nasional & Provinsi | JSON WebAPI & CSV |
| **BPS** | \ar1254\ | Rasio Keuangan Daerah / Kapasitas Fiskal | Nasional & Provinsi | JSON WebAPI & CSV |
| **World Bank (WDI)** | \SI.DST.50MD\ | Proporsi Penduduk Hidup di Bawah 50% Median Pendapatan | Nasional (Indonesia) | CSV & Metadata JSON |
| **World Bank (WDI)** | \SI.POV.DDAY\ | Tingkat Kemiskinan Ekstrem Internasional (PPP) | Nasional (Indonesia) | CSV & Metadata JSON |
| **ILOSTAT** | \SDG_0111_SEX_AGE_RT\ | Proporsi Pekerja Miskin menurut Jenis Kelamin & Usia (SDG 1.1.1) | Nasional (Indonesia) | CSV & Metadata JSON |
| **ILOSTAT** | \SDG_0131_SEX_SOC_RT\ | Cakupan Perlindungan Sosial menurut Jenis Kelamin (SDG 1.3.1) | Nasional (Indonesia) | CSV & Metadata JSON |
| **ILOSTAT** | \SDG_1041_NOC_RT\ | Pangsa Pendapatan Tenaga Kerja terhadap PDB (SDG 10.4.1) | Nasional (Indonesia) | CSV & Metadata JSON |

## Alur pipeline: Bronze -> Silver -> Gold -> SQL -> Rekonsiliasi

1. **Bronze (\data/raw/\):** Mengunduh 18 berkas mentah BPS, WDI, dan ILOSTAT beserta verifikasi hash SHA-256 (\MANIFEST.csv\).
2. **Ekstraksi (\src/ekstraksi/\):** Membaca JSON WebAPI/CSV dan menyematkan provenans \_berkas_raw\ serta \_sha256_raw\.
3. **Silver (\data/silver/silver.parquet\):** Menyeragamkan 1.137 baris (kode wilayah 9999 & 38 provinsi, periode tahunan, satuan persen) serta menandai celah panel dan outlier (IQR/Z-score) tanpa menghapus baris.
4. **Gold & SQL (\data/gold/*.parquet\):** Membentuk \panel_provinsi\ (304 baris), \panel_provinsi_long\ (731 baris), \papua_historis\ (46 baris), \	abel_nasional\ (360 baris), dan skema bintang SQL (\docs/ddl-gold.md\).
5. **Rekonsiliasi (\data/gold/rekonsiliasi_nasional.parquet\):** Membandingkan 6 pasangan seri nasional BPS vs WDI & ILOSTAT (129 berpasangan dari 238 baris) dan menjelaskan setiap selisihnya.
6. **Validasi (\src/validasi/\):** Memeriksa 11 aturan otomatis Silver dan Gold dengan keluaran \
eports/validasi.md\.

## Temuan utama

- **Kualitas dan kelengkapan Silver:** Lapisan Silver menyatukan **1.137 baris** bersih dengan **0 nilai kosong pada sel observasi** dan **0 duplikasi kunci unik**, serta 100% keterlacakan hash SHA-256 ke berkas mentah. Pada grid panel provinsi BPS (1.092 sel), kelengkapan keseluruhan mencapai **73,26%** (292 sel kosong dipertahankan tanpa imputasi; 25 outlier IQR dan 13 Z-score ditandai tanpa dihapus).
- **Panel 38 provinsi & dinamika Papua:** Lapisan Gold membentuk panel provinsi lebar (\304 baris\ = 38 provinsi x 8 tahun beserta 16 variabel turunan seperti indeks akses layanan dasar dan selisih terhadap nasional) dan memisahkan arsip historis Papua sebelum pemekaran (\46 baris\).
- **Rekonsiliasi lintas sumber (129 berpasangan dari 238 baris):**
  - **Pasangan langsung P1 (\ar2011\ BPS vs \SI.DST.50MD\ WDI, 6 pasangan):** median selisih **2,170 poin** (1,940 s.d. 2,390), dijelaskan oleh kategori \definisi berbeda\ (kemiskinan absolut garis pengeluaran Susenas vs kemiskinan relatif 50% median PPP) dan kategori sekunder \metode berbeda\.
  - **Pasangan langsung P2 (\SDG_0111_SEX_AGE_RT\ ILOSTAT vs \SI.POV.DDAY\ WDI, 26 pasangan):** median selisih **-1,154 poin**, terbagi atas \cakupan berbeda\ (21 baris; pekerja usia 15+ vs seluruh populasi) dan \elum terjelaskan\ (5 baris; perbedaan edisi garis PPP dan model ekonometrik non-survei).
  - **Pasangan konteks K1-K4 (97 pasangan):** seluruhnya diklasifikasikan \definisi berbeda\ (\selisih_bermakna = False\).
- **Validasi otomatis:** Seluruh **11 dari 11 aturan validasi** (5 aturan Silver dan 6 aturan Gold & rekonsiliasi) lolos tanpa pelanggaran.

## Cara menjalankan ulang

Jalankan perintah berikut dari klon bersih untuk mengunduh data mentah terverifikasi, membangun seluruh tabel Silver hingga Gold, menjalankan validasi otomatis, dan memeriksa skema Silver:

\\\ash
git clone https://github.com/LovianoraSaragih/capstone-dw-kelompok-16.git && cd capstone-dw-kelompok-16
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python unduh_data.py --kasus 16
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
\\\

## Struktur folder

- \unduh_data.py\ — Pengunduh paket Kasus 16 & pemeriksa SHA-256 \MANIFEST.csv\
- \pipeline.py\ — Orkestrator end-to-end: ekstraksi -> silver -> gold -> validasi
- \
equirements.txt\ — Daftar pustaka Python yang dibutuhkan
- \log-keputusan.csv\ — Catatan keputusan wrangling beserta alternatif dan dampak baris
- \AI_LOG.md\ — Log penggunaan asisten AI selama pengerjaan proyek
- \data/\ — \kasus.json\, \silver/silver.parquet\, dan tabel-tabel \gold/*.parquet\
- \docs/\ — \data-dictionary.md\, \ddl-silver.md\, \ddl-gold.md\, dan \katalog-seri.md\
- \src/\ — Kode sumber modular (\common/\, \ekstraksi/\, \silver/\, \gold/\, \alidasi/\)
- \
eports/\ — \	im.md\, \alidasi.md\, \pembersihan.md\, \gambar/\, dan \individu/\
- \	ests/\ — Pengujian unit otomatis (\pytest\)

## Anggota tim — Kelompok 16 (Kelas RB)

| Nama | NIM | Peran & Komponen Utama |
|---|---|---|
| **Rafa Sabina Fahimah** | \124450036\ | Ekstraksi WDI, Dokumentasi Silver & Laporan Tim (Integrasi/Rekonsiliasi), Reproduksibilitas |
| **Putri Manna** | \124450056\ | Ekstraksi & Data Lineage (\_berkas_raw\ / \_sha256_raw\) |
| **Adinda** | \124450083\ | Pembersihan Data, Profiling & Penanganan Anomali |
| **Lovianora Saragih** | \124450105\ | Profil Seri Pembanding & Transformasi Panel 38 Provinsi |
| **Rifky Henry Ferdianto** | \124450115\ | Ekstraksi BPS/ILOSTAT, Orkestrasi Pipeline & Validasi Otomatis |
| **Arya Bimo** | \124450125\ | Integrasi Nasional, Penyimpanan Gold/SQL & Dokumentasi Kamus Data |

## Tautan laporan & dokumentasi

- [Laporan Kelompok (\
eports/tim.md\)](reports/tim.md)
- [Log Penggunaan AI (\AI_LOG.md\)](AI_LOG.md)
- [Log Keputusan Wrangling (\log-keputusan.csv\)](log-keputusan.csv)
- [Kamus Data Silver & Gold (\docs/data-dictionary.md\)](docs/data-dictionary.md)
- [Skema DDL SQL Gold (\docs/ddl-gold.md\)](docs/ddl-gold.md)
- [Laporan Validasi Otomatis (\
eports/validasi.md\)](reports/validasi.md)

## Lisensi

Kode sumber proyek menggunakan lisensi **MIT** (\LICENSE\). Data sumber merujuk pada ketentuan masing-masing penyedia (BPS, World Bank WDI, dan ILOSTAT) dengan lisensi turunan **ODbL 1.0**.
