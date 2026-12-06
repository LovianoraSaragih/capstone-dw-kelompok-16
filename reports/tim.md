# Laporan tim — <Nama tim>, kasus <NN> <judul kasus>

Satu dokumen bersama, enam bagian. Angka harus dapat ditarik ulang dari `data/silver`, `data/gold`,
dan `log-keputusan.csv` yang sudah di-*commit*.

## Ringkasan
Kasus, seri yang ditangani, dan satu kalimat temuan utama tentang kualitas datanya.

## Data dan lineage
Sumber dan format mentah, jumlah berkas, cara `_berkas_raw`/`_sha256_raw` dibentuk, dan hasil tarik
ulang API (bila dilakukan): apa yang berubah sejak snapshot 17–20 Oktober 2026.

## Masalah data dan penanganannya

Pemeriksaan Sprint 1 menghasilkan 1.137 baris dan 17 kolom pada data Silver. Masalah yang ditemukan meliputi celah panel, nilai ekstrem, perbedaan format dan satuan, serta penyesuaian katalog wilayah dan metadata sumber.

| Masalah | Temuan dan jumlah | Penanganan | Bukti |
|---|---|---|---|
| Missing dan celah panel | Terdapat 292 sel kosong dari 1.092 sel grid tiga seri BPS, dengan kelengkapan keseluruhan 73,26%. var2011 memiliki 29 sel kosong (87,61% lengkap), var2016 memiliki 255 (67,31%), dan var1254 memiliki 8 (89,74%). | Sel kosong dipertahankan tanpa imputasi karena tidak ada sumber nilai pengganti yang dapat dipastikan. Rincian yang tidak memiliki observasi tetap dipertahankan agar kekosongan terlihat. | reports/kelengkapan.csv; K-005; K-006 |
| Outlier | Terdapat 25 baris terdeteksi metode IQR dan 13 baris terdeteksi Z-score. Sebanyak 13 baris terdeteksi oleh kedua metode, sedangkan 12 hanya terdeteksi IQR. | Outlier diberi penanda dan tidak dihapus maupun di-winsorize karena dapat menggambarkan kondisi wilayah yang sebenarnya. | reports/profil_anomali.csv; K-007 |
| Patahan seri | Tidak ada patahan terdefinisi dan tidak ada kandidat patahan pada seluruh seri yang diperiksa. | Patahan hanya ditandai apabila didukung catatan metadata atau memenuhi kriteria heuristik yang ditetapkan. | Silver: patahan_definisi dan patahan_kandidat; K-008 |
| Duplikasi | Tidak ditemukan duplikasi berdasarkan kunci sumber, seri, wilayah, periode, jenis periode, dan rincian. | Kunci unik dipertahankan dan hanya snapshot yang ditetapkan yang digunakan. | Silver; K-009; reports/validasi.md |
| Format dan satuan | Metadata sumber tidak selalu mencantumkan satuan. Periode berasal dari format berbeda antarsumber. | var2011 dan var1254 diseragamkan menjadi persen. Periode seluruh seri diseragamkan menjadi tahun tanpa mengubah nilai. | K-002; K-012 |
| Wilayah dan katalog | Kode 9999 digunakan untuk Indonesia, sedangkan kode wilayah provinsi mengikuti katalog BPS. Empat provinsi baru di Papua belum memiliki observasi pada ketiga seri BPS yang dibahas dalam keputusan katalog. | Pemetaan kode wilayah disesuaikan dengan katalog BPS. Baris provinsi pemekaran tanpa observasi tidak dibuat secara artifisial. | K-001 |
| Revisi ekstraksi BPS | Sebanyak 800 baris hasil ekstraksi JSON WebAPI BPS diperiksa silang terhadap CSV dan tidak ditemukan perbedaan nilai. | Struktur JSON berpaginasi diperbaiki dengan pencocokan kode metadata, bukan posisi baris. | K-003 |
| Metadata ILOSTAT | Penanganan mencakup 271 baris observasi dan pembacaan 3 CSV observasi serta 4 JSON metadata. | Kode dimensi asli dipertahankan agar label kategori tidak ditebak dan metadata tetap dapat ditelusuri. | K-004; K-014 |
| Status observasi dan pembanding nasional | Sebanyak 337 baris terkait pembanding nasional dan seri ILOSTAT ditangani dalam keputusan integrasi. | Kode 9999 dan nama sumber dipertahankan untuk pembanding nasional. Status observasi tidak dihilangkan agar informasi revisi dan provisional tetap tersedia. | K-013 |
| Integrasi dan pembentukan Gold | Data Silver berjumlah 1.137 baris, sedangkan Gold panel provinsi berjumlah 280 baris. | Integrasi dilakukan dengan mempertahankan sumber data terpisah pada tahap ekstraksi. Rekonsiliasi pembanding nasional ditunda ke Sprint 2 karena perbedaan cakupan dan granularitas. | K-010; K-011; K-016 |

Catatan interpretasi:
- Nilai kosong pada baris Silver berjumlah 0, tetapi grid panel tetap memiliki 292 sel kosong. Kedua angka mengukur hal yang berbeda.
- Pemeriksaan var2011 pada 35 wilayah yang tersedia menemukan 5 kombinasi wilayah-tahun yang tidak tersedia pada 2023. Angka ini berasal dari pemeriksaan rentang periode dan tidak menggantikan angka kelengkapan grid.
- Log K-005 secara khusus mencatat 195 sel kosong pada grid rincian mobilitas. Angka ini merupakan catatan dengan cakupan rincian tersendiri dan tidak dijumlahkan lagi ke total 292 sel kosong.
- Penanda outlier tidak otomatis berarti kesalahan data.
- Dampak baris dalam log merupakan jumlah sesuai konteks keputusan masing-masing, bukan selalu jumlah baris yang diubah atau dihapus.

Seluruh angka mengacu pada data Silver, laporan profiling, laporan kelengkapan, hasil validasi, dan ID keputusan dalam log Sprint 1.


## Integrasi dan rekonsiliasi

Integrasi lapisan Gold menyatukan 1.137 baris Silver menjadi panel provinsi berpadanan historis (`panel_provinsi_long.parquet` sebanyak 731 baris; `panel_provinsi.parquet` 304 baris untuk 38 provinsi × 8 tahun beserta 16 kolom turunan seperti indeks akses layanan dasar dan selisih terhadap nasional), laporan kelengkapan (`kelengkapan_panel.parquet`, 28 baris), arsip historis Papua sebelum pemekaran (`papua_historis.parquet`, 46 baris), serta tabel observasi nasional lintas sumber (`tabel_nasional.parquet`, 360 baris untuk 8 seri pada `wilayah_kode = 9999`). Seluruh tabel dimuat ke basis data SQL relasional dengan kunci primer eksplisit (`docs/ddl-gold.md`).

Rekonsiliasi lintas sumber (`rekonsiliasi_nasional.parquet`, 238 baris: **129 berpasangan**, **109 tanpa pasangan**) membandingkan seri utama BPS terhadap seri pembanding internasional WDI dan ILOSTAT pada tingkat nasional berdasarkan tahun kalender:

| ID | Jenis | Seri Utama (Sumber) | Seri Pembanding (Sumber) | Baris (Pasangan/Total) | Besar Selisih (Median; Min s.d. Maks) | Kategori Penjelasan |
|---|---|---|---|---:|---|---|
| **P1** | Langsung | `var2011` (BPS) | `SI.DST.50MD` (WDI) | 6 / 33 | **2,170** (1,940 s.d. 2,390) | `definisi berbeda` (sekunder: `metode berbeda`) |
| **P2** | Langsung | `SDG_0111_SEX_AGE_RT` (ILOSTAT) | `SI.POV.DDAY` (WDI) | 26 / 33 | **-1,154** (-2,326 s.d. 1,942) | `cakupan berbeda` (21 baris), `belum terjelaskan` (5 baris) |
| **K1** | Konteks | `var2016` (BPS) | `SDG_0131_SEX_SOC_RT` (ILOSTAT) | 78 / 85 | **49,340** (-56,190 s.d. 80,920) | `definisi berbeda` (selisih tidak bermakna) |
| **K2** | Konteks | `var2016` (BPS) | `SDG_1041_NOC_RT` (ILOSTAT) | 15 / 33 | **19,371** (-16,619 s.d. 24,204) | `definisi berbeda` (selisih tidak bermakna) |
| **K3** | Konteks | `var1254` (BPS) | `SDG_0131_SEX_SOC_RT` (ILOSTAT) | 2 / 31 | **-1,620** (-2,320 s.d. -0,920) | `definisi berbeda` (selisih tidak bermakna) |
| **K4** | Konteks | `var1254` (BPS) | `SDG_1041_NOC_RT` (ILOSTAT) | 2 / 23 | **-47,554** (-48,220 s.d. -46,888) | `definisi berbeda` (selisih tidak bermakna) |

Penjelasan setiap kategori pada 129 baris berpasangan (median selisih bermakna keseluruhan **-0,444 poin**):
- **`definisi berbeda` (103 baris — P1 dan seluruh pasangan konteks K1–K4):** Pada P1, kemiskinan absolut BPS (garis kebutuhan dasar pengeluaran Susenas) dibandingkan dengan kemiskinan relatif WDI (50% median pendapatan/konsumsi PPP 2021). Pada K1–K4, indikator akses layanan dasar (`var2016`) dan rasio pajak terhadap PDB (`var1254`) tidak memiliki padanan konseptual langsung dengan cakupan perlindungan sosial maupun pangsa pendapatan tenaga kerja ILOSTAT sehingga ditandai `selisih_bermakna = False`.
- **`metode berbeda` (kategori sekunder pada 6 baris P1):** Susenas BPS mengukur konsumsi rumah tangga dua kali setahun (Maret/September), sedangkan WDI menggunakan estimasi distribusi kesejahteraan tahunan berbasis survei yang dikonversi ke PPP 2021.
- **`cakupan berbeda` (21 baris pada P2):** Seri `SDG_0111_SEX_AGE_RT` ILOSTAT hanya mencakup penduduk bekerja usia 15+ tahun (tidak termasuk anak-anak dan pengangguran), sedangkan `SI.POV.DDAY` WDI mencakup seluruh populasi nasional.
- **`belum terjelaskan` (5 baris pada P2):** Pada lima titik tahun/rincian tertentu, angka pekerja miskin ILOSTAT tercatat lebih tinggi dibanding tingkat kemiskinan total WDI melampaui toleransi 1 poin persentase. Dugaan penyebabnya adalah perbedaan edisi garis kemiskinan ekstrem PPP (US$2,15 vs US$3,00), penggunaan model ekonometrik ILO pada tahun non-survei, atau perbedaan struktur demografis subpopulasi pekerja (bukti tersimpan pada kolom `dugaan` dan `bukti` di `rekonsiliasi_nasional.parquet`).

## Validasi dan reproduksibilitas

Validasi otomatis dijalankan melalui `validasi.jalankan(silver, gold)` di akhir `python pipeline.py` dan menghasilkan laporan `reports/validasi.md` serta dokumentasi skema `docs/data-dictionary.md`. Pada Sprint 2, 5 aturan dasar Silver dari Sprint 1 diperluas menjadi **11 aturan validasi** yang mencakup lapisan Gold dan rekonsiliasi:

1. **Aturan Silver (5 aturan):** kelengkapan 11 kolom wajib & kecocokan hash lineage (`silver_skema_minimal`), rentang 0–100 untuk satuan persen (`silver_nilai_persen_0_100`), keabsahan kode wilayah 9999 dan provinsi (`silver_wilayah_kode_valid`), keseragaman satuan per seri (`silver_satuan_seragam_per_seri`), dan kelengkapan label rincian (`silver_rincian_terisi`).
2. **Aturan Gold & Rekonsiliasi (6 aturan):** keberadaan seluruh tabel utama Gold (`gold_tabel_terbentuk`), keunikan kunci panel panjang dan lebar (`gold_kunci_panel_unik`), konsistensi satu satuan per indikator (`gold_satuan_satu_per_indikator`), keterlacakan dan kesamaan nilai setiap sel Gold terhadap Silver (`gold_sel_berpasangan_silver`), keunikan kunci tabel nasional (`gold_nasional_kunci_unik`), serta kelengkapan kategori sah dan konsistensi perhitungan selisih pada seluruh 129 baris rekonsiliasi berpasangan (`gold_rekonsiliasi_kategori_valid`).

Seluruh **11/11 aturan lolos** tanpa pelanggaran. Pada uji reproduksi dari klon bersih (`git clone` ke direktori baru), `python unduh_data.py --kasus 16` selesai dalam **7,44 detik** (18 berkas cocok dengan `MANIFEST.csv`) dan `python pipeline.py` selesai dalam **71,70 detik** (total **79,14 detik**), menghasilkan seluruh berkas Silver, panel Gold, dan tabel rekonsiliasi yang identik.

## Pembagian kerja
| Anggota | NIM | Komponen | Tugas sampingan | Bagian laporan yang ditulis |
|---|---|---|---|---|
