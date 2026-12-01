# Replikasi ISPU Jakarta

Implementasi replikasi metodologi pada dataset Kaggle Air Quality Index in Jakarta (2010–2021), dengan klasifikasi hari-sama E0 dan forecasting `t+1` E1/E2. Target kategori memakai kolom sumber `categori`; target regresi memakai `max`. Dataset ISPU berisi subindeks, bukan konsentrasi mentah.

## Setup

Python 3.10–3.12 direkomendasikan. Jalankan perintah dari direktori ini:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Di Windows, aktifkan environment dengan `.venv\\Scripts\\Activate.ps1`.

Jika `pip` gagal dengan `EOFError: marshal data too short`, cache bytecode pip dalam virtual environment kemungkinan rusak. Coba hapus cache itu lalu perbarui pip:

```bash
find .venv/lib/python3.12/site-packages/pip -type d -name __pycache__ -prune -exec rm -rf {} +
.venv/bin/python -m pip install --upgrade pip
```

Jika masih gagal, buat ulang `.venv` lalu pasang ulang dependensi.

## Data

Taruh arsip Kaggle asli di `data/raw/` atau `data/raw/jakarta_ispu/`. Loader dapat membaca CSV/XLSX langsung atau ZIP. Bila ZIP berisi `ispu_dki_all.csv` serta file stasiun individual, loader memilih file `_all` saja untuk mencegah baris ganda. Data dibatasi ke 2010-01-01–2021-12-31. Baris kategori `TIDAK ADA DATA` diperlakukan sebagai target kosong. Ringkasan hasil audit arsip yang tersedia ada di `reports/data_audit_summary.md`; tanggal tidak lengkap dan jumlah pasangan hari berikutnya terbatas.

Audit skema, rentang nilai, gap kalender, serta konsistensi `max` dengan subindeks:

```bash
python src/inspect_raw.py
```

Audit menulis `raw_value_audit.csv`, `calendar_gap_audit.csv`, serta file audit konsistensi `max` ke `reports/tables/`. Audit menemukan 16 mismatch antara `max` dan subindeks yang tersedia serta 17 baris dengan `critical=PM25` tetapi PM2.5 kosong. Nilai sumber tetap dipertahankan; mismatch ditinjau, bukan dibetulkan otomatis.

## Cuaca opsional

Isi `configs/stations.csv` dengan format berikut. Nama harus sama dengan nilai `stasiun` dalam dataset; koordinat harus diverifikasi dari sumber tepercaya.

```csv
station,latitude,longitude
DKI1 (Bunderan HI),-6.19466,106.8235
DKI2 (Kelapa Gading),-6.15357,106.9109
DKI3 (Jagakarsa),-6.35693,106.8037
DKI4 (Lubang Buaya),-6.28889,106.9092
DKI5 (Kebon Jeruk),-6.207255,106.7526
```

Nama stasiun mengikuti dataset. Koordinat berasal dari Tabel 1 laporan pemantauan udara 2024 Dinas Lingkungan Hidup DKI Jakarta; sumber dan konvensi latitude/longitude tercatat di `configs/stations_provenance.md`. Cocokkan ejaan nama stasiun sebelum merge.

```bash
python src/download_weather.py
python src/merge_weather.py
```

Pengambilan cuaca memerlukan akses internet. Implementasi meminta model ERA5 agar konsisten sepanjang rentang waktu; dokumentasi Open-Meteo menyarankan ERA5/ERA5-Land untuk analisis lintas dekade karena model best-match dapat berganti sumber antarperiode. Data ini berbasis reanalisis, bukan pembacaan sensor stasiun. Penggabungan memakai stasiun dan tanggal. Sumber: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api).

## Persiapan, EDA, dan model

EDA utama dijalankan dengan `python src/eda.py`. Kamus kolom dan definisi yang digunakan ada di `reports/data_dictionary.md`.

```bash
python src/merge_weather.py  # setelah download_weather.py, untuk varian cuaca
python src/prepare_data.py
python src/eda.py
python src/train.py --mode same_day --target category
python src/train.py --mode forecast --target category
python src/train.py --mode forecast --target max
python src/train.py --mode forecast --target category --weather
python src/train.py --mode forecast --target max --weather
python src/train.py --mode forecast --target category --selected
python src/train.py --mode forecast --target category --engineered
python src/tune.py
python src/rolling_validation.py
python src/analyze_test.py
```

`prepare_data.py` membuat varian dasar, dan varian cuaca bila data Open-Meteo tersedia. Fitur rekayasa bercuaca mencakup interaksi kelembapan/angin dengan PM10; rasio PM2.5/PM10 menjadi kosong karena PM2.5 tidak tersedia pada train/validasi dataset ini. `tune.py` menjalankan grid temporal dan `rolling_validation.py` menjalankan tiga expanding windows. Model E1 menggunakan pembagian kronologis berbasis tanggal; pasangan di ujung train/validasi dipurge bila targetnya melewati batas split. E0 menetapkan holdout acak berstrata dan menyimpan setiap model agar dapat dievaluasi terpisah.

Evaluasi artefak model dengan nama yang dicetak saat training, misalnya:

```bash
python src/evaluate.py --model forecast_category_no_weather_base_rf
```

Varian `--weather` memilih fitur cuaca hari t untuk memprediksi target t+1. Jalankan `merge_weather.py` lebih dahulu agar data cuaca masuk ke varian hasil persiapan. Keluaran tabel berada di `reports/tables/`, grafik di `reports/figures/`, dan model beserta metadata di `models/`. Hasil E0–E4, perbandingan dengan persistensi, serta batas interpretasi tercatat di `reports/hasil_replikasi.md`. Tabel grouped test dan residual dibuat oleh `src/analyze_test.py`. Ringkasan hasil aktual tersedia di `reports/hasil_replikasi.md`. Nama artefak bervariasi menurut target, fitur, dan model terpilih.

## Batasan

E0 mengklasifikasikan kategori hari yang sama; E1/E2 memprediksi hari berikutnya sehingga metrik kedua eksperimen tidak menjawab pertanyaan yang sama. Evaluasi cuaca harus memakai split, target, dan baris test berpasangan yang sama. Kode memakai alias kolom yang didukung; audit ulang jika skema dataset yang digunakan berubah.
