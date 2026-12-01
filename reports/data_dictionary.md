# Kamus data ISPU Jakarta dan fitur turunan

## Sumber dan unit

Arsip analisis adalah `data/raw/archive.zip`, bersumber dari [Air Quality Index in Jakarta (2010–2021) di Kaggle](https://www.kaggle.com/datasets/senadu34/air-quality-index-in-jakarta-2010-2021). Metadata resmi DKI menyebut ISPU sebagai angka tanpa satuan untuk menggambarkan mutu udara ambien berdasarkan dampak terhadap kesehatan dan lingkungan ([Satu Data Indonesia — Provinsi DKI Jakarta](https://data.go.id/dataset/dataset/data-indeks-standar-pencemar-udara-ispu-di-provinsi-dki-jakarta)). Dataset Kaggle menyalin data pemantauan SPKU dan tidak menyertakan konsentrasi mentah.

Pemetaan kolom `max`, `critical`, dan `categori` mengikuti nama serta contoh data yang tersedia di sumber DKI/Kaggle. Pipeline mempertahankan nilai target dari sumber dan **tidak menghitung ulang** kategori atau nilai indeks. Untuk konteks kategori yang berlaku pada Permen LHK P.14/2020: Baik 1–50, Sedang 51–100, Tidak Sehat 101–200, Sangat Tidak Sehat 201–300, dan Berbahaya ≥301 ([Lampiran II Permen LHK P.14/2020](https://ppkl.menlhk.go.id/website/filebox/988/210704011643PERMEN%20ISPU%20NO%2014%20TAHUN%202020.pdf#page=14)). Label historis pada arsip tidak divalidasi ulang terhadap perubahan regulasi sepanjang 2010–2021.

## Kolom sumber setelah normalisasi

| Kolom | Makna yang digunakan | Catatan |
|---|---|---|
| `date` | Tanggal observasi indeks | Dinormalisasi ke tengah malam; parsing gagal menjadi missing dan dikeluarkan. |
| `station` | Nama SPKU Jakarta | String disamakan persis dengan konfigurasi stasiun saat pencocokan cuaca. |
| `pm25` | Subindeks ISPU parameter PM2.5 | Tidak tersedia sebelum 2021 di arsip ini; bukan konsentrasi. |
| `pm10` | Subindeks ISPU parameter PM10 | Bukan konsentrasi mentah. |
| `so2` | Subindeks ISPU parameter SO2 | Bukan konsentrasi mentah. |
| `co` | Subindeks ISPU parameter CO | Bukan konsentrasi mentah. |
| `o3` | Subindeks ISPU parameter O3 | Bukan konsentrasi mentah. |
| `no2` | Subindeks ISPU parameter NO2 | Bukan konsentrasi mentah. |
| `max` | Nilai maksimum yang disediakan sumber | Target regresi; dipertahankan dari sumber. Tidak selalu sama dengan maksimum kolom subindeks yang tersedia ketika nilai PM2.5 kosong. |
| `critical` | Nama parameter yang ditandai sumber sebagai kritis | Metadata; tidak digunakan sebagai prediktor kategori hari-sama. |
| `category` | Label kategori dari kolom sumber `categori` | Target kategori; `TIDAK ADA DATA`, string kosong, dan `NAN` dipetakan menjadi missing. |
| `source_file` | Nama file sumber atau anggota ZIP | Provenance internal loader; bukan fitur model. |

Nama sumber `tanggal`, `stasiun`, `pm2.5`, dan `categori` dinormalisasi oleh loader menjadi nama kolom di atas. Satuan angka `pm*`, `so2`, `co`, `o3`, `no2`, dan `max` adalah **angka indeks ISPU tanpa satuan**, bukan µg/m³ atau ppm. Audit arsip menemukan 16 dari 1.726 baris yang dapat dibandingkan memiliki `max` berbeda dari maksimum subindeks yang teramati; 17 baris menyebut `critical=PM25` sementara nilai PM2.5 kosong. Karena itu `max`, `critical`, dan `category` tidak dihitung ulang atau dikoreksi otomatis. Detail ada di `reports/tables/max_consistency_audit.csv` dan `max_consistency_summary.csv`.

## Kolom cuaca Open-Meteo

Data cuaca ERA5 harian dicocokkan ke `station` dan `date`, disimpan di `data/raw/open_meteo/` dan digabung di Parquet processed. Unit mengikuti unit bawaan API Open-Meteo:

| Kolom | Makna | Unit API |
|---|---|---|
| `temperature_2m_mean` | Suhu rata-rata 2 m | °C |
| `relative_humidity_2m_mean` | Kelembapan relatif rata-rata 2 m | % |
| `precipitation_sum` | Total presipitasi harian | mm |
| `wind_speed_10m_mean` | Kecepatan angin rata-rata 10 m | km/jam |
| `wind_direction_10m_dominant` | Arah angin dominan 10 m | derajat |
| `surface_pressure_mean` | Tekanan permukaan rata-rata | hPa |

Data merupakan reanalisis grid ERA5 pada koordinat referensi SPKU, bukan pengukuran sensor cuaca langsung. Untuk forecasting `t+1`, hanya cuaca hari origin `t` yang menjadi fitur.

## Kolom dan fitur turunan

| Kolom/fitur | Pembentukan |
|---|---|
| `target_date` | `date + 1 hari kalender`; target hanya dicocokkan bila tanggal berikutnya tercatat pada stasiun yang sama. |
| `target_category` | `category` pada `target_date`; label sumber tidak dihitung ulang. |
| `target_max` | `max` pada `target_date`. |
| `year`, `month`, `day_of_week`, `day_of_year` | Komponen kalender dari tanggal fitur `t`. |
| `month_sin/cos`, `doy_sin/cos` | Encoding siklik bulan dan hari dalam tahun. |
| `*_lag1`, `*_lag3`, `*_lag7` | Nilai subindeks/max masa lampau; hanya diisi bila tanggal kalender sumber tersedia. |
| `*_roll3`, `*_roll7` | Rata-rata rolling yang berakhir sebelum tanggal fitur; tidak mengisi gap tanggal. |
| `pm25_pm10_ratio` | `pm25 / pm10`; nol pada penyebut menjadi missing. Tidak efektif pada train/validasi karena PM2.5 tidak tersedia di sana. |
| `humidity_x_pm10`, `wind_speed_x_pm10` | Interaksi cuaca hari `t` dengan subindeks PM10 hari `t`; bukan interaksi dengan konsentrasi mentah. |

## Aturan pemakaian target

- E0 memakai `category` hari-sama dan mengeluarkan `max` serta `critical` dari prediktor.
- Forecasting memakai `target_category` atau `target_max` untuk `t+1`; cuaca/lag pada hari target tidak dimasukkan.
- Missing target tidak diimputasi. Imputasi prediktor dipelajari di pipeline pada train.
- Fitur seleksi Pearson dan mutual information dihitung hanya dari train.
