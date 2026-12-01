# Ringkasan audit arsip Jakarta

Sumber audit: file gabungan `ispu_dki_all.csv` dalam `data/raw/archive.zip`; lima file per stasiun pada ZIP tidak digabung ulang. Periode analisis 1 Januari 2010–31 Desember 2021.

| Pemeriksaan | Hasil |
|---|---:|
| Baris | 1.728 |
| Stasiun | 5 |
| Rentang tanggal teramati | 2010-01-01–2021-12-12 |
| Duplikat stasiun-tanggal | 0 |
| Label kategori hari-sama | 1.726 |
| Pasangan kategori `t+1` | 700 |
| Pasangan `max t+1` | 702 |
| PM2.5 terisi | 143 baris, seluruhnya pada 2021 |
| Nilai subindeks negatif | 0 |
| Baris dengan `max` berbeda dari max subindeks tersedia | 16 dari 1.726 baris yang dapat dibandingkan |
| Baris `critical=PM25` saat PM2.5 kosong | 17 |

Tanggal sangat jarang: antarobservasi terdapat 3.081–3.957 hari kalender kosong per stasiun dan gap maksimum 121–316 hari. Pasangan forecasting hanya dibentuk jika tanggal berikutnya tersedia di stasiun yang sama. Nilai `max`, `critical`, dan kategori sumber dipertahankan; tidak ada koreksi otomatis. Detail tersedia pada `reports/tables/calendar_gap_audit.csv`, `raw_value_audit.csv`, `max_consistency_summary.csv`, dan `max_consistency_audit.csv`.

Kategori `TIDAK ADA DATA` diperlakukan sebagai missing. PM2.5 yang jarang membuat rasio PM2.5/PM10 tidak tersedia pada train/validasi forecasting.
