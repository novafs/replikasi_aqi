# Hasil replikasi ISPU Jakarta

Dokumen ini merangkum eksperimen E0–E4 pada arsip `archive.zip` yang tersedia di workspace. Target kategori menggunakan kolom sumber `categori`; target regresi menggunakan `max`. E0 adalah klasifikasi hari-sama, sementara E1–E4 memakai forecasting `t+1`. Angka ini merupakan hasil satu arsip Kaggle dan bukan reproduksi angka jurnal.

## Audit dan cakupan data

Loader memilih file gabungan `ispu_dki_all.csv` di dalam ZIP, mengabaikan file per stasiun yang tumpang tindih, lalu membatasi periode 2010–2021. Audit menemukan 1.728 baris dari lima stasiun, tanpa duplikat stasiun-tanggal. Tanggal terakhir yang teramati ialah 12 Desember 2021. Terdapat 1.726 label kategori hari-sama, 700 pasangan kategori `t → t+1`, dan 702 pasangan `max`.

Tanggal sumber sangat jarang dan banyak yang tidak tercatat: antarobservasi terdapat sekitar 3.081–3.957 hari kalender kosong per stasiun, dengan gap terpanjang 121–316 hari. Pasangan forecasting hanya dibentuk saat tanggal kalender berikutnya tersedia di stasiun yang sama. PM2.5 tidak tersedia pada baris train dan validasi forecasting, sehingga rasio PM2.5/PM10 tidak dapat dipakai dalam eksperimen ini. Dari 1.726 baris yang memiliki `max` dan setidaknya satu subindeks, 16 nilai `max` berbeda dari maksimum subindeks yang tersedia; 17 baris menyebut PM2.5 sebagai `critical` sementara nilai PM2.5 kosong. Nilai sumber dipertahankan tanpa koreksi. Audit angka dan detail baris tersedia di `reports/tables/raw_value_audit.csv`, `reports/tables/max_consistency_summary.csv`, dan `reports/tables/max_consistency_audit.csv`. Tidak ditemukan nilai subindeks negatif; nilai nol dipertahankan karena tidak ada aturan sumber yang membuktikan nol adalah kode missing.

Batas waktu global untuk eksperimen final: train sebelum 10 Mei 2018, validasi dari 10 Mei 2018 sampai sebelum 5 Maret 2020, test mulai 5 Maret 2020. Pasangan di ujung train dan validasi dipurge jika label `t+1` melewati batas bagian. Test memuat 102 pasangan untuk masing-masing target. Rincian jumlah baris per split ada di `reports/tables/split_dates.csv`.

## E0 — Replikasi acuan hari-sama

Split acak berstrata 80:20 dengan seed 42. `max` dan `critical` dikeluarkan dari prediktor.

| Model | Akurasi | Macro-F1 | n test |
|---|---:|---:|---:|
| Majority | 0,571 | 0,145 | 345 |
| Logistic Regression | 0,872 | 0,668 | 345 |
| Random Forest | 0,968 | 0,751 | 345 |
| XGBoost | 0,994 | 0,788 | 345 |
| CatBoost | 0,994 | 0,788 | 345 |
| Soft voting RF + XGBoost + CatBoost | 0,994 | 0,788 | 345 |

Test E0 tidak memuat contoh `BERBAHAYA`, dan E0 bukan evaluasi forecasting.

## E1 — Validasi lintas waktu tanpa cuaca

Model dasar dibandingkan pada validasi temporal; model terpilih lalu di-fit pada train+validasi. Grid tuning kecil juga dipilih dari validasi saja: Logistic Regression `C ∈ {0,01; 0,1; 1; 10}`, Random Forest variasi `min_samples_leaf` dan `max_depth`, Ridge `alpha ∈ {0,1; 1; 10; 100; 1000}`.

| Target | Model dari validasi | Skor validasi | Skor test | Persistensi test |
|---|---|---:|---:|---:|
| Kategori `t+1` | Logistic Regression, C=1 | Macro-F1 0,268 | Macro-F1 0,083; akurasi 0,147 (n=102) | Macro-F1 0,208 |
| `max t+1` | Ridge, alpha=100 | MAE 30,165 | MAE 35,615; RMSE 43,318; R² −1,849 (n=102) | MAE 25,176; RMSE 31,654 |

Tuning memperbaiki skor validasi Ridge dibanding default, tetapi tidak memperbaiki test. Pilihan final tetap ditentukan oleh validasi, bukan test.

## E2 — Ablation cuaca

Lima koordinat stasiun berasal dari tabel lokasi SPKU pada laporan DLH DKI Jakarta 2024 dan dicatat di `configs/stations_provenance.md`. Open-Meteo ERA5 harian dicocokkan menurut stasiun dan tanggal; coverage adalah 100% untuk 1.728 baris. Data ERA5 berupa reanalisis grid, bukan sensor cuaca pada SPKU. Fitur prediksi hanya memakai cuaca hari `t`.

Perbandingan terkontrol memakai Logistic Regression untuk kategori dan Ridge untuk `max`, dengan grid dan split identik.

| Target | Varian tanpa cuaca | Varian cuaca | Selisih cuaca − tanpa cuaca | Persistensi |
|---|---:|---:|---:|---:|
| Kategori: macro-F1 | 0,083 (C=1) | 0,099 (C=1) | +0,016 | 0,208 |
| `max`: MAE | 35,615 (alpha=100) | 35,557 (alpha=100) | −0,058 | 25,176 |

Untuk regresi, selisih MAE −0,058 hanya perubahan kecil dan kedua model masih kalah dari persistensi. Untuk klasifikasi, macro-F1 naik tetapi tetap di bawah persistensi. Tabel model yang dipasangkan dan selisih per kelas tersedia di `reports/tables/weather_paired_deltas.csv` dan `reports/tables/weather_category_recall_delta.csv`.

## E3 — Seleksi fitur dan rekayasa fitur

Seleksi Pearson/mutual information hanya memakai train. Rekayasa fitur memuat rasio PM2.5/PM10 bila tersedia, serta interaksi kelembapan×PM10 dan kecepatan angin×PM10 pada varian cuaca. PM2.5 tidak hadir pada train/validasi; rasio karena itu seluruhnya kosong dan tidak memberi fitur efektif. Interaksi cuaca×PM10 dapat dihitung.

| Target dan varian | Model terpilih validasi | Test |
|---|---|---:|
| Kategori, selected tanpa cuaca | Logistic Regression | Macro-F1 0,128; akurasi 0,255 |
| Kategori, selected + cuaca | CatBoost | Macro-F1 0,150; akurasi 0,490 |
| Kategori, engineered + cuaca (interaksi) | Logistic Regression | Macro-F1 0,084; akurasi 0,147 |
| Kategori, selected + engineered + cuaca | Logistic Regression | Macro-F1 0,137; akurasi 0,255 |
| `max`, selected tanpa cuaca | Ridge | MAE 36,126; RMSE 42,916 |
| `max`, selected + cuaca | Ridge | MAE 34,830; RMSE 41,121 |
| `max`, engineered + cuaca (interaksi) | Random Forest | MAE 25,821; RMSE 32,188 |
| `max`, selected + engineered + cuaca | Ridge | MAE 36,602; RMSE 43,364 |

Varian no-weather dengan rasio PM2.5/PM10 identik secara efektif dengan fitur dasar karena rasio tidak tersedia pada train. Karena itu baris tersebut tidak menguji manfaat rasio.

## E4 — Baseline, model tunggal, dan ensemble

Seluruh kandidat temporal dasar dinilai pada validasi, lalu dipasang ulang pada train+validasi dan dilaporkan pada test tetap. Tabel lengkap termasuk varian cuaca tersedia di `reports/tables/forecast_model_comparison.csv`; tabel E4 dasar ada di `reports/tables/e4_model_comparison.csv`.

Pada kategori, macro-F1 terbaik di antara kandidat dasar tanpa cuaca adalah CatBoost 0,184; soft voting mendapat 0,172. Varian cuaca menghasilkan macro-F1 terbaik 0,175 untuk soft voting dan 0,175 untuk Random Forest. Semuanya di bawah persistensi 0,208.

Pada `max`, baseline rerata yang dipasang pada train+validasi mendapat MAE test 21,944 (RMSE 28,054), lebih baik daripada persistensi 25,176 pada split ini. Namun baseline rerata tidak terpilih di validasi (MAE validasi 38,919), sehingga tidak menggantikan pilihan model validasi untuk laporan utama. Random Forest dasar menghasilkan MAE 25,893 tanpa cuaca dan 25,740 dengan cuaca. Ridge dasar jauh lebih buruk pada test.

## Stabilitas validasi expanding-window

Tiga jendela validasi expanding dijalankan seluruhnya sebelum test final: 2013–2015, 2015–2017, dan 2017–2019. Rata-rata macro-F1 Logistic Regression ialah 0,227 tanpa cuaca dan 0,229 dengan cuaca, dibanding persistensi kategori 0,254. Rata-rata MAE Random Forest `max` ialah 32,795 tanpa cuaca dan 32,289 dengan cuaca, dibanding persistensi 33,423 pada jendela-jendela tersebut. Hasil per jendela tersimpan di `reports/tables/rolling_validation.csv`; jumlah validasi tiap jendela berkisar 85–113 pasangan.

## Analisis kesalahan, stasiun, dan bulan

Prediksi model tuned yang dipilih pada validasi disimpan per baris di `reports/tables/test_category_predictions.csv` dan `reports/tables/test_max_predictions_residuals.csv`. Agregat per stasiun dan bulan, termasuk jumlah baris, tersedia di `reports/tables/test_metrics_by_station_month.csv`; plot residual menurut waktu ada di `reports/figures/`. Di antara empat stasiun yang memiliki test, kategori menunjukkan macro-F1 terendah pada DKI4 (0,034 tanpa cuaca; 0,021 dengan cuaca), sedangkan nilai MAE `max` terbesar juga pada DKI4 (41,908 tanpa cuaca; 41,253 dengan cuaca). Jumlah test DKI2 hanya 6 dan DKI3 hanya 12, sehingga metrik kelompok kecil sangat tidak stabil. DKI1 tidak memiliki pasangan test.

Tidak ada baris test dengan kategori aktual `SANGAT TIDAK SEHAT` atau `BERBAHAYA`; tidak ada pula nilai aktual `max ≥ 201` atau `max ≥ 301`. Karena tidak ada kejadian risiko tinggi di test, analisis recall kejadian tersebut dan PR-AUC makro untuk seluruh kelas tidak representatif dan tidak dilaporkan. Daftar kosong serta jumlah kejadian dicatat di `reports/tables/test_high_risk_category_errors.csv`, `reports/tables/test_high_pollution_max_errors.csv`, dan `reports/tables/test_error_analysis_counts.json`.

## Batas interpretasi dan pekerjaan yang belum tercakup

- Kelas test kategori hanya memiliki 2 `BAIK`, 59 `SEDANG`, dan 41 `TIDAK SEHAT`; tidak ada test `BERBAHAYA` atau `SANGAT TIDAK SEHAT`. Macro-F1 tidak menunjukkan performa untuk kelas yang tidak memiliki dukungan test.
- PR-AUC tidak dihitung. Data target sangat kecil dan satu kelas `BERBAHAYA` hanya muncul sekali pada pasangan keseluruhan; PR-AUC multi-kelas akan memerlukan protokol kelas yang dinyatakan khusus.
- Notebook EDA deskriptif, data dictionary, audit gap/konsistensi, agregat per stasiun/bulan, analisis ketersediaan kejadian berisiko, dan residual menurut waktu sudah dibuat. EDA tersedia dan dijalankan melalui `src/eda.py`; Jupyter tidak diperlukan. Notebook opsional disimpan sebagai referensi. Lisensi/ketentuan Kaggle belum dapat diverifikasi dari arsip lokal, dan harus diperiksa manual sebelum distribusi ulang.
- Arsip banyak memiliki gap kalender; hasil forecasting hanya berlaku pada pasangan berurutan yang tercatat. Hasil satu kota tidak otomatis berlaku untuk wilayah lain.

Angka model dan baseline yang dapat dimuat ulang tercatat di `reports/tables/model_comparison.csv`, tabel per kelas di `reports/tables/`, dan artefak terlatih di `models/`.
