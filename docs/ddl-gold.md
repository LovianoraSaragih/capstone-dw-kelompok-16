Dokumen ini menjelaskan alasan di balik tipe data, kunci, constraint, dan indeks pada `sql/gold_ddl.sql`. Skema mengikuti keluaran `src/gold/nasional.py`, `panel.py`, dan `rekonsiliasi.py`. Kunci unik mengikuti `KUNCI_NASIONAL` dan `KUNCI_PANEL`. Dokumen pendamping untuk lapisan sebelumnya adalah `ddl-silver.md`.

## 1. Ringkasan

| Tabel | Berkas parquet | Fungsi | Kunci | Jenis kunci |
|---|---|---|---|---|
| `gold_tabel_nasional` | `tabel_nasional.parquet` | Observasi nasional delapan seri | `(sumber, seri_kode, periode, rincian)` | Komposit, alami |
| `gold_panel_provinsi_long` | `panel_provinsi_long.parquet` | Panel provinsi x periode x indikator | `(wilayah_kode, periode, indikator)` | Komposit, alami |
| `gold_papua_historis` | `papua_historis.parquet` | Observasi Papua dan Papua Barat berkode lama | `(wilayah_kode, periode, indikator)` | Komposit, alami |
| `gold_kelengkapan_panel` | `kelengkapan_panel.parquet` | Kelengkapan panel per seri, periode, rincian | `(seri_kode, periode, rincian)` | Komposit, alami |
| `gold_rekonsiliasi_nasional` | `rekonsiliasi_nasional.parquet` | Pasangan seri utama dan pembanding | Indeks unik berekspresi | Komposit, alami |
| `gold_muat_log` | tidak ada | Catatan setiap pemuatan parquet Gold | `id` | Surrogate, auto-increment |

`panel_provinsi.parquet` (panel lebar) sengaja tidak dibuat sebagai tabel. Alasannya ada di bagian 3.6.

Ada tiga keputusan dasar:

1. **Tipe data mengikuti Silver parquet.** Gold tidak mengubah tipe atau makna nilai yang diwarisi dari Silver. Kolom baru (`indikator`, `asal_nilai`, kolom rekonsiliasi) memakai tiga tipe dasar yang sama: `TEXT`, `INTEGER`, `REAL`.
2. **Kunci Gold sengaja berbeda dari kunci Silver.** Silver menyimpan satu baris per observasi *per berkas mentah*. Gold menyimpan satu nilai per observasi, jadi `_berkas_raw` tidak ikut kunci. Bagian 5 membahasnya.
3. **`CHECK` menyatakan aturan yang sudah diperiksa Python.** Misalnya pasangan seri dan sumber di `nasional.py`, kesamaan `indikator` dengan `seri_kode__rincian` di `panel.py`, dan kategori rekonsiliasi di `rekonsiliasi.py`. Database dan kode menguji hal yang sama.

## 2. Catatan tentang tipe data SQLite

Catatan *type affinity* di `ddl-silver.md` bagian 2 berlaku sama di sini. Tambahan untuk Gold:

- **Boolean disimpan sebagai `INTEGER` 0 atau 1**, dengan `CHECK (kolom IN (0, 1))`. SQLite tidak punya tipe boolean. Parquet menyimpannya sebagai `bool`, dan pemeriksa (`src/common/cek_ddl.py`) menerima pasangan itu.
- **`CHECK` bernilai NULL dianggap lolos di SQLite.** Setiap aturan yang menyangkut kolom nullable ditulis sebagai implikasi (`A OR B`) agar tidak lolos diam-diam, dan `NOT NULL` dipakai di kolom yang tidak boleh kosong.

## 3. Tabel Gold

### 3.1 `gold_tabel_nasional`

Isinya baris Silver bernomor wilayah 9999 untuk delapan seri `SERI_NASIONAL`, ditambah `asal_nilai`.

| Kolom | Tipe | Null | Alasan |
|---|---|---|---|
| `sumber`, `seri_kode`, `nama_wilayah`, `periode`, `jenis_periode`, `rincian`, `satuan` | `TEXT` | NOT NULL | Diwarisi dari Silver tanpa perubahan (lihat `ddl-silver.md` bagian 3.1). |
| `wilayah_kode` | `INTEGER` | NOT NULL | `CHECK (wilayah_kode = 9999)`: tabel ini hanya memuat nasional. Baris provinsi yang masuk berarti filter di `nasional.py` rusak. |
| `nilai` | `REAL` | NOT NULL | Sama dengan Silver, termasuk `CHECK (typeof(nilai) IN ('real','integer'))`. |
| `_berkas_raw`, `_sha256_raw` | `TEXT` | NOT NULL | Jejak asal diwarisi dari Silver. `CHECK (length(_sha256_raw) = 64)`. |
| `obs_status`, `note_indicator` | `TEXT` | NOT NULL, default `''` | Sama dengan Silver. |
| `asal_nilai` | `TEXT` | NOT NULL | Penanda asal angka nasional. Saat ini selalu `baris_indonesia`. Tidak diberi `CHECK` karena daftar nilai sahnya belum tetap. Jika kelak ada angka turunan, nilainya bertambah. |

Constraint tambahan:

- `CHECK` pasangan seri dan sumber menyamai `SERI_NASIONAL`: tiga seri BPS, tiga seri ILOSTAT, dua seri WDI. Menambah seri nasional berarti mengubah `nasional.py` dan constraint ini bersama-sama.

Kunci: `(sumber, seri_kode, periode, rincian)`, sama dengan `KUNCI_NASIONAL`. `wilayah_kode` tidak perlu masuk kunci karena nilainya tetap 9999.

### 3.2 `gold_panel_provinsi_long`

| Kolom | Tipe | Null | Alasan |
|---|---|---|---|
| `sumber` | `TEXT` | NOT NULL | `CHECK (sumber = 'bps')`: panel hanya dibentuk dari BPS (`_pilih_seri_bps`). |
| `seri_kode` | `TEXT` | NOT NULL | `CHECK` tiga seri utama (`SERI_UTAMA`). |
| `wilayah_kode` | `INTEGER` | NOT NULL | `CHECK (BETWEEN 1100 AND 9700)`: rentang kode provinsi menurut `ddl-silver.md`. Kode nasional 9999 tidak boleh masuk panel provinsi. |
| `nama_wilayah`, `periode`, `jenis_periode`, `rincian`, `satuan` | `TEXT` | NOT NULL | Diwarisi dari Silver. |
| `nilai` | `REAL` | NOT NULL | Sama dengan Silver. |
| `_berkas_raw`, `_sha256_raw` | `TEXT` | NOT NULL | Jejak asal. |
| `indikator` | `TEXT` | NOT NULL | Dibentuk `seri_kode || '__' || rincian`. `CHECK (indikator = seri_kode || '__' || rincian)` menjaga agar kolom turunan ini tidak menyimpang dari kolom asalnya. |
| `_silver_row_id` | `TEXT` | NOT NULL, `UNIQUE` | Hash baris Silver, berbentuk `silver-` ditambah 16 digit heksadesimal (23 karakter). `CHECK` memeriksa panjang dan awalan. `UNIQUE` menyamai pemeriksaan di `panel.jalankan()`. |

Tabel `gold_panel_provinsi_long` hanya memuat provinsi yang dapat dibandingkan secara historis (`KODE_PROVINSI_PADANAN`). Daftar kodenya tidak dipasang sebagai `CHECK` karena berasal dari `PROVINSI_38` dan `KODE_TANPA_PADANAN`, yang bisa berubah.

Kunci: `(wilayah_kode, periode, indikator)`, sama dengan `KUNCI_PANEL`. `sumber` dan `seri_kode` tidak perlu masuk kunci karena `indikator` sudah memuat `seri_kode`, dan `sumber` selalu `bps`.

### 3.3 `gold_papua_historis`

Strukturnya sama dengan 3.2. Bedanya hanya `CHECK (wilayah_kode IN (9100, 9400))`, yaitu kode Papua dan Papua Barat sebelum pemekaran (`KODE_PAPUA_LAMA`, sesuai `ddl-silver.md`). Tabel dipisah dari panel utama karena kedua wilayah ini tidak punya padanan historis di 38 provinsi, sehingga sengaja tidak boleh bercampur dalam satu panel.

### 3.4 `gold_kelengkapan_panel`

| Kolom | Tipe | Null | Alasan |
|---|---|---|---|
| `seri_kode` | `TEXT` | NOT NULL | `CHECK` tiga seri utama. |
| `periode`, `rincian` | `TEXT` | NOT NULL | Teks, sama dengan Silver. |
| `satuan` | `TEXT` | boleh NULL | `None` bila tidak ada provinsi terisi. `CHECK (satuan IS NOT NULL OR provinsi_terisi = 0)` membatasi NULL hanya pada kasus itu. |
| `provinsi_diharapkan`, `provinsi_tanpa_padanan_historis`, `provinsi_terisi`, `provinsi_kosong`, `baris_gold` | `INTEGER` | NOT NULL | Hitungan, `CHECK (>= 0)`. |
| `persen_lengkap` | `REAL` | NOT NULL | `CHECK (BETWEEN 0 AND 100)`, sama dengan pemeriksaan di `panel.jalankan()`. |

Constraint antarkolom:

- `provinsi_terisi + provinsi_kosong = provinsi_diharapkan`, karena `provinsi_kosong` dihitung dari selisih itu.
- `baris_gold >= provinsi_terisi`. Dengan kunci panel yang unik keduanya sama, tetapi aturan yang lebih longgar dipilih agar constraint tidak menolak data valid jika definisinya berubah.
- `persen_lengkap` harus sama dengan `terisi / diharapkan x 100` dalam toleransi 0,0051, karena `panel.py` membulatkan ke dua desimal (galat maksimum 0,005). Bila `provinsi_diharapkan` nol, persen harus nol.

Kunci: `(seri_kode, periode, rincian)`. Laporan dibentuk dengan satu baris per kombinasi itu.

### 3.5 `gold_rekonsiliasi_nasional`

Tabel ini berbeda dari lainnya: kolom sisi utama atau sisi pembanding boleh NULL, karena periode tanpa pasangan tetap ditampilkan.

| Kolom | Tipe | Null | Alasan |
|---|---|---|---|
| `id_pasangan`, `seri_utama`, `seri_pembanding` | `TEXT` | NOT NULL | Identitas pasangan menurut daftar `PASANGAN` di `rekonsiliasi.py`. |
| `jenis_pasangan` | `TEXT` | NOT NULL | `CHECK IN ('langsung','konteks')`. |
| `tahun` | `INTEGER` | NOT NULL | Kunci pemasangan: empat digit pertama `periode`. |
| `periode_utama`, `periode_pembanding` | `TEXT` | boleh NULL | Label periode asli. NULL bila sisi itu tidak punya pengamatan pada tahun tersebut. |
| `rincian_utama`, `rincian_pembanding`, `satuan_utama`, `satuan_pembanding` | `TEXT` | boleh NULL | Sama dengan di atas. |
| `nilai_utama`, `nilai_pembanding` | `REAL` | boleh NULL | `CHECK (typeof(...) IN ('real','integer','null'))`: teks tidak boleh masuk. |
| `selisih`, `selisih_abs` | `REAL` | boleh NULL | `selisih = nilai_utama - nilai_pembanding`. Dua `CHECK` memastikan nilainya tidak menyimpang dari kedua sisi dalam toleransi `1e-9`. Selisih tidak pernah dihapus atau dipaksa sama. |
| `satuan_sebanding` | `INTEGER` | boleh NULL | Boolean 0 atau 1, NULL bila salah satu sisi kosong. |
| `selisih_bermakna` | `INTEGER` | NOT NULL | Boolean 0 atau 1. `CHECK`: hanya boleh 1 untuk pasangan `langsung` yang `berpasangan`. |
| `status_pasangan` | `TEXT` | NOT NULL | `CHECK IN ('berpasangan','tanpa_utama','tanpa_pembanding')`. |
| `kategori_penjelasan` | `TEXT` | boleh NULL | `CHECK IN` lima kategori: definisi berbeda, metode berbeda, vintage berbeda, cakupan berbeda, belum terjelaskan. NULL untuk baris tanpa pasangan. |
| `kategori_sekunder`, `penjelasan`, `dugaan`, `bukti`, `catatan` | `TEXT` | boleh NULL | Teks penjelasan. Lihat aturan `belum terjelaskan` di bawah. |
| `berkas_utama`, `berkas_pembanding` | `TEXT` | boleh NULL | Jejak asal masing-masing sisi. |

Constraint antarkolom (semua ditulis sebagai implikasi karena kolomnya nullable):

- `berpasangan` mewajibkan kedua nilai, `selisih`, dan `kategori_penjelasan` terisi.
- `tanpa_utama` mewajibkan nilai utama kosong dan nilai pembanding terisi. `tanpa_pembanding` sebaliknya.
- Baris yang bukan `berpasangan` tidak boleh punya `kategori_penjelasan`.
- `belum terjelaskan` mewajibkan `dugaan` dan `bukti` terisi, sesuai syarat tugas rekonsiliasi.

**Kunci.** Kolom pasangan bisa NULL, sedangkan PRIMARY KEY pada tabel `WITHOUT ROWID` tidak boleh mengandung NULL, dan di tabel biasa SQLite menganggap dua NULL berbeda sehingga `UNIQUE` biasa tidak menolak duplikat. Karena itu kuncinya dipasang sebagai indeks unik berekspresi:

`(id_pasangan, tahun, coalesce(periode_utama,''), coalesce(periode_pembanding,''), coalesce(rincian_utama,''), coalesce(rincian_pembanding,''))`

Satu baris mewakili satu kombinasi pasangan, tahun, periode kedua sisi, dan rincian kedua sisi. Tabel tidak diberi `id` surrogate karena parquet tidak memilikinya, dan menambahkannya hanya di database akan membuat skema berbeda dari parquet.

Indeks tambahan `ix_gold_rekon_belum_terjelaskan` adalah indeks parsial (`WHERE kategori_penjelasan = 'belum terjelaskan'`). Isinya hanya baris yang perlu ditinjau, jadi kecil dan murah.

### 3.6 Panel lebar tidak dibuat sebagai tabel

`panel_provinsi.parquet` berisi satu kolom per indikator, dan kolom itu dibentuk dari `domain_bps()` (`seri__rincian`). Daftar kolomnya tidak tetap, sehingga DDL statis akan usang begitu domain berubah. Isinya juga turunan murni dari `gold_panel_provinsi_long` (pivot), ditambah grid 38 provinsi x periode dan `status_padanan`.

Kunci panel lebar, `(wilayah_kode, periode)`, tetap diperiksa oleh `cek_ddl.py` melalui `KUNCI_GOLD`. Jika panel lebar perlu masuk database, dua pilihan: membentuknya sebagai `VIEW` dari tabel panjang di sisi yang menjalankan query, atau membuat DDL-nya dari parquet pada saat pemuatan.

## 4. Tabel `gold_muat_log`

| Kolom | Tipe | Alasan |
|---|---|---|
| `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Surrogate key. Alasannya sama dengan `silver_muat_log` (`ddl-silver.md` bagian 4.2). |
| `waktu_utc` | `TEXT` | ISO-8601 UTC. |
| `tabel` | `TEXT` | Tabel Gold yang dimuat. `CHECK` membatasi pada lima nama tabel. Berbeda dari Silver, Gold punya beberapa parquet, jadi log perlu tahu tabel mana. |
| `berkas_parquet`, `sha256_parquet` | `TEXT` | Nama berkas dan checksum. `CHECK (length(sha256_parquet) = 64)`. |
| `sha256_silver` | `TEXT` | Checksum parquet Silver yang menjadi sumber build ini. Menjawab "angka Gold ini berasal dari Silver versi yang mana?". `CHECK (length = 64)`. |
| `jumlah_baris`, `jumlah_kolom` | `INTEGER` | Hitungan. |
| `jumlah_nilai` | `REAL`, boleh NULL | `SUM(nilai)` untuk tabel yang punya kolom `nilai`. NULL untuk `gold_kelengkapan_panel`, yang tidak punya kolom itu. Ini satu-satunya kolom log yang boleh NULL, dan itu disengaja. |

Tidak ada foreign key ke tabel data, dengan alasan sama seperti `silver_muat_log`: log mencatat peristiwa pemuatan, bukan observasi.

## 5. Kunci Silver vs kunci Gold

| Aspek | Silver (`silver_observasi`) | Gold |
|---|---|---|
| Granularitas | Satu baris per observasi per berkas mentah | Satu nilai per observasi |
| `_berkas_raw` dalam kunci | Ya | Tidak |
| Dua snapshot untuk observasi sama | Tersimpan berdampingan | Ditolak (`ValueError` di `nasional.py` dan `panel.py`) |
| Tempat keputusan memilih snapshot | Belum dibuat | Tahap sebelum Gold, mis. `deduplikasi_dua_snapshot()` |

Konsekuensinya: Silver boleh memuat dua baris yang hanya berbeda di `_berkas_raw`, tetapi Gold tidak. Jika itu terjadi, kode Gold gagal dengan pesan duplikat, bukan memilih salah satu secara diam-diam. Pemeriksa `cek_ddl.py` memberi peringatan lebih dulu: ia menghitung kunci alami (tanpa `_berkas_raw`) yang muncul di lebih dari satu berkas pada Silver.

Alternatif kunci yang ditolak:

| Alternatif | Alasan ditolak |
|---|---|
| Gold memakai kunci Silver (dengan `_berkas_raw`) | Dua nilai untuk satu observasi lolos ke analisis tanpa ada yang memutuskan mana yang dipakai. |
| Surrogate key (`id` auto-increment) saja | Tidak mencegah baris ganda secara semantik, dan parquet Gold tidak memiliki kolom itu. |
| `_silver_row_id` sebagai kunci | Hash baris menyertakan `nilai`, jadi dua nilai berbeda untuk observasi sama akan dianggap dua baris sah. Dipakai sebagai `UNIQUE` untuk keterlacakan, bukan sebagai identitas observasi. |

## 6. Constraint yang sengaja tidak dipasang

| Constraint | Alasan |
|---|---|
| `FOREIGN KEY` ke `silver_observasi` | Gold bisa disimpan di database atau mesin lain (mis. DuckDB), dan FK ke tabel yang tidak ada membuat insert gagal. Keterlacakan diuji oleh `cek_ddl.py --gold-dir`: kunci primer Silver dan nilai harus sama. |
| `CHECK` daftar kode provinsi | Daftarnya berasal dari `PROVINSI_38` dan `KODE_TANPA_PADANAN` di `src/silver/panel.py`. Menyalinnya ke DDL menggandakan sumber kebenaran. |
| `CHECK (nilai BETWEEN 0 AND 100)` | Tidak semua seri berupa persentase (lihat `ddl-silver.md` bagian 5). |
| `CHECK` pada `jenis_periode`, `satuan`, `asal_nilai` | Daftar nilai sah belum tetap. |
| `CHECK` kategori sekunder di rekonsiliasi | Teks bebas berisi satu atau lebih kategori, misalnya `vintage berbeda; metode berbeda`. |

## 7. Pemetaan ke PostgreSQL (jika dipindahkan)

| SQLite | PostgreSQL | Catatan |
|---|---|---|
| `TEXT` | `TEXT` | Sama. |
| `INTEGER` (`wilayah_kode`, `tahun`) | `INTEGER` | Kode maksimum 9999. |
| `INTEGER` (hitungan) | `BIGINT` | Mengikuti `int64` di parquet. |
| `INTEGER` boolean 0/1 | `BOOLEAN` | Hapus `CHECK (... IN (0, 1))`. |
| `REAL` | `DOUBLE PRECISION` | `REAL` di PostgreSQL hanya 4 byte, jangan dipakai langsung. |
| `waktu_utc TEXT` | `TIMESTAMPTZ` | |
| `INTEGER PRIMARY KEY AUTOINCREMENT` | `BIGINT GENERATED ALWAYS AS IDENTITY` | |
| `WITHOUT ROWID` | dihapus | Gunakan `CLUSTER` jika urutan fisik penting. |
| `CHECK (typeof(...))` | dihapus | Tipe kolom sudah ketat. |
| Indeks berekspresi `coalesce(...)` | Indeks berekspresi | Didukung. Alternatif: `UNIQUE NULLS NOT DISTINCT` (PostgreSQL 15 ke atas) tanpa `coalesce`. |
| `LIKE 'silver-%'` | `LIKE` atau `~` | Sama. |

## 8. Cara memverifikasi

Satu perintah per tabel. Pemeriksa menjalankan DDL, membandingkan kolom, tipe, dan kunci dengan parquet, lalu memuat semua baris ke SQLite sehingga seluruh `CHECK` dan indeks unik diuji SQLite sendiri:

```
python -m src.common.cek_ddl --ddl sql/gold_ddl.sql --tabel gold_tabel_nasional          --parquet data/gold/tabel_nasional.parquet
python -m src.common.cek_ddl --ddl sql/gold_ddl.sql --tabel gold_panel_provinsi_long     --parquet data/gold/panel_provinsi_long.parquet
python -m src.common.cek_ddl --ddl sql/gold_ddl.sql --tabel gold_papua_historis          --parquet data/gold/papua_historis.parquet
python -m src.common.cek_ddl --ddl sql/gold_ddl.sql --tabel gold_kelengkapan_panel       --parquet data/gold/kelengkapan_panel.parquet
python -m src.common.cek_ddl --ddl sql/gold_ddl.sql --tabel gold_rekonsiliasi_nasional   --parquet data/gold/rekonsiliasi_nasional.parquet
```

Keterlacakan ke Silver diperiksa dengan DDL Silver:

```
python -m src.common.cek_ddl --ddl sql/silver_ddl.sql --parquet data/silver/silver.parquet --gold-dir data/gold
```

## 9. Keterbatasan

- **Diuji pada data sintetis.** Seluruh tabel dimuat dari parquet buatan yang meniru kolom keluaran kode, dan pelanggaran `CHECK` diuji dengan data yang sengaja dirusak. Belum dijalankan pada `data/gold/` asli, sehingga ketidakcocokan kecil (urutan kolom, tipe) baru akan terlihat saat itu.
- **Asumsi kolom `gold_tabel_nasional`.** DDL mengasumsikan parquet Silver memuat 13 kolom (termasuk `obs_status` dan `note_indicator`), sehingga `nasional.py` meneruskan semuanya ditambah `asal_nilai`. Jika Silver asli tidak memuat dua kolom itu, hapus dari DDL.
- **Tipe `periode` di `kelengkapan_panel`.** `laporan_kelengkapan()` mengambil periode dari `domain_bps()["tahun"]`. Jika nilainya `int`, kolom parquet bertipe integer dan DDL ini (`TEXT`) akan ditolak oleh pemeriksa, sekaligus menandakan perbandingan dengan `periode` Silver yang bertipe teks tidak pernah cocok. Pastikan tipenya string.
- **Kode wilayah.** Rentang `1100` sampai `9700` dan kode Papua lama `9100` dan `9400` diambil dari `ddl-silver.md`, bukan dari `panel.py`. Cocokkan dengan `PROVINSI_38` dan `KODE_PAPUA_LAMA`.
- **Daftar seri dan pasangan ditulis ke DDL.** `SERI_NASIONAL`, `SERI_UTAMA`, lima kategori rekonsiliasi, dan lima nama tabel di `gold_muat_log` harus diperbarui bersama kodenya.
- **Panel lebar tidak tercakup** (bagian 3.6), begitu pula model DuckDB di `src/gold/model_duckdb.py`, yang menghasilkan tabel `dim_*` dan `fakta_observasi` dengan skema berbeda dan tidak dipakai oleh `pipeline.py`.
- **Tabel `gold_muat_log` belum ada pemuatnya.** Skema sudah disiapkan, tetapi `pemuat.py` perlu mengisinya, termasuk menghitung `sha256_silver`.
