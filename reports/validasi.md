# Validasi Silver dan Gold

| Aturan | Status | Detail |
|---|---|---|
| silver_skema_minimal | LOLOS | 11 kolom wajib, kunci unik, periode baku, lineage cocok |
| silver_nilai_persen_0_100 | LOLOS | 0 baris di luar 0-100 |
| silver_wilayah_kode_valid | LOLOS | 0 kode tidak valid |
| silver_satuan_seragam_per_seri | LOLOS | 0 seri punya lebih dari satu satuan |
| silver_rincian_terisi | LOLOS | 0 rincian kosong |
| gold_tabel_terbentuk | LOLOS | panel=304, long=731, nasional=360, rekonsiliasi=238 baris |
| gold_nilai_asli_utuh | LOLOS | Seluruh kolom nilai asli tersedia |
| gold_turunan_lengkap | LOLOS | 16 kolom turunan tersedia |
| gold_kunci_panel_unik | LOLOS | 0 duplikat panel panjang, 0 duplikat panel lebar |
| gold_satuan_satu_per_indikator | LOLOS | 0 indikator punya >1 satuan |
| gold_sel_berpasangan_silver | LOLOS | 0 sel tanpa pasangan di Silver, 0 sel berbeda nilai |
| gold_nasional_kunci_unik | LOLOS | 0 duplikat kunci nasional |
| gold_rekonsiliasi_kategori_valid | LOLOS | 129 baris berpasangan: 0 tanpa kategori, 0 kategori tidak sah, 0 non-pasangan berkategori, 0 selisih tidak konsisten |

Total: 13/13 aturan lolos.
