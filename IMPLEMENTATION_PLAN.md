# Rencana Implementasi: Replikasi Peramalan AQI dengan Validasi Waktu dan Cuaca

Dokumen ini menerjemahkan outline replikasi AQI menjadi urutan kerja yang dapat dijalankan. Proyek memakai dataset tetap Kaggle Air Quality Index in Jakarta (2010–2021) dari senadu34. Dataset harian ini memuat subindeks ISPU per polutan, nilai maksimum (`max`), polutan kritis (`critical`), dan kategori (`categori`); PM2.5 hanya tersedia pada sebagian periode. Replikasi metodologis mengklasifikasikan kategori pada hari yang sama, sedangkan pengembangan temporal meramalkan kategori dan/atau `max` untuk hari berikutnya. Data cuaca historis Open-Meteo menjadi sumber eksternal. ISPU yang disediakan dataset bukan konsentrasi mentah; verifikasi definisi dan kategori, jangan membentuk ulang target memakai asumsi AQI lain. Jangan mengarang hasil sebelum eksperimen dijalankan.

## Status implementasi pada arsip workspace

Eksperimen E0 (acuan), E1 (kronologis), E2 (cuaca), E3 (seleksi/rekayasa fitur), dan E4 (baseline, model tunggal, soft voting) telah dijalankan. Audit kualitas juga menemukan 16 perbedaan `max` terhadap nilai maksimum subindeks yang tersedia dan 17 referensi `critical=PM25` pada baris yang PM2.5-nya kosong; sumber tidak dikoreksi otomatis. E1/E2 juga menggunakan grid tuning temporal dan tiga expanding windows sebelum periode test. Hasil aktual dicatat di `reports/hasil_replikasi.md` dan `reports/tables/`. Rasio PM2.5/PM10 tidak tersedia pada train/validasi; varian rekayasa cuaca menggunakan interaksi kelembapan/angin dengan PM10. Notebook EDA, data dictionary, metrik per stasiun/bulan, dan residual test kini tersedia. PR-AUC tidak dilaporkan karena kelas risiko tinggi tidak muncul di test; tidak ada kejadian `max ≥ 201` pada test. Verifikasi lisensi Kaggle dilewati sesuai arahan pengguna; jangan anggap lisensi telah diverifikasi. EDA dijalankan lewat `src/eda.py`; Jupyter tidak diperlukan. File notebook yang ada bersifat opsional dan bukan dependensi pipeline.

## Ruang lingkup dan batasan

- Dataset inti: Kaggle Air Quality Index in Jakarta (2010–2021), senadu34. Dataset harian berisi tanggal, stasiun, subindeks ISPU (`pm10`, `so2`, `co`, `o3`, `no2`), `max`, `critical`, dan `categori`; PM2.5 tersedia pada periode yang lebih baru. Dataset inti tidak memuat cuaca.
- Satuan observasi adalah stasiun × tanggal; audit apakah tanggal memiliki satu atau beberapa baris per stasiun. E0 memprediksi `categori` hari yang sama, sementara E1/E2 meramalkan `categori` dan/atau `max` pada `t+1` di stasiun yang sama. Laporkan kedua tujuan secara terpisah.
- Verifikasi definisi kategori ISPU dan kolom sumber. Pertahankan `max`, `critical`, dan `categori` untuk audit/target. Untuk klasifikasi hari-sama, keluarkan `max` dan `critical` dari prediktor karena dapat mengungkap label. Subindeks ISPU bukan konsentrasi mentah; hindari klaim kimia atau konversi AQI yang tidak didukung.
- Evaluasi kronologis (E1) adalah hasil utama untuk generalisasi waktu. Split acak berstrata (E0) hanya pembanding metodologis. Jangan memilih fitur, threshold, atau hyperparameter berdasarkan test.
- Eksperimen cuaca memasangkan observasi, target, split, model, tuning, dan seed yang sama; evaluasi E2 aktual memakai semua 700 pasangan kategori dan 702 pasangan max yang sama sumbernya, dengan test 102 baris per target. Gabungkan data harian Open-Meteo ke tanggal dan lokasi stasiun dengan koordinat/representasi lokasi yang terdokumentasi. Untuk target `t+1`, gunakan fitur cuaca sampai hari `t`; cuaca aktual pada hari target tidak sah sebagai prediktor.
- Dataset Jakarta bukan dataset jurnal dari India; hasil adalah replikasi metodologi pada data Indonesia, bukan reproduksi angka jurnal. Cakupan kota, kolom, target, horizon, dan distribusi kelas berbeda.
- Keluaran yang diharapkan: data bersih dengan label `t+1`, EDA melalui `src/eda.py` (notebook opsional), pipeline fitur, tabel eksperimen, visualisasi, model tersimpan, konfigurasi, dan laporan keterbatasan. Dashboard bukan keluaran wajib.

## Langkah 1 — Siapkan repository proyek

Folder `replikasi_aqi` adalah direktori kerja implementasi. Sebelum menulis kode, periksa apakah repository proyek telah disediakan atau tentukan repository baru. Outline hanya menyebut sumber data dan paper, bukan URL repository kode; jangan mengasumsikan repository tertentu atau menimpa file yang sudah ada.

Jika repository tersedia, clone ke lokasi ini atau pindah ke checkout yang benar, lalu verifikasi:

```bash
pwd
git remote -v
git status
find . -maxdepth 2 -type f | sort
```

Pastikan dokumentasi menjelaskan apakah direktori ini checkout Git atau folder proyek lokal. Jika belum ada repository kode, inisialisasi proyek secara eksplisit sebelum melanjutkan.

## Langkah 2 — Siapkan lingkungan Python terisolasi

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

Di Windows PowerShell, aktifkan dengan `\.venv\Scripts\Activate.ps1`. Verifikasi interpreter melalui `python --version` dan `which python` (atau `where python` di Windows).

## Langkah 3 — Pasang dependensi dan siapkan direktori data/output

Tetapkan dependensi di `requirements.txt` atau `environment.yml`. Paket yang digunakan tercantum pada `requirements.txt`; EDA dapat dijalankan lewat `src/eda.py`. Notebook opsional tidak diperlukan untuk pipeline. Kunci versi yang benar-benar dipakai dan catat pada metadata eksperimen.

```bash
python -m pip install -r requirements.txt
mkdir -p data/raw data/processed notebooks src reports/figures reports/tables models configs
```

Periksa `.gitignore` agar environment, data mentah, cache, artefak model, dan hasil besar tidak masuk Git secara tidak sengaja. Pertahankan file provenance di direktori data.

## Langkah 4 — Unduh dataset Jakarta dan data cuaca historis

Unduh [Air Quality Index in Jakarta (2010–2021) dari Kaggle](https://www.kaggle.com/datasets/senadu34/air-quality-index-in-jakarta-2010-2021). Catat pemilik senadu34, URL, waktu unduh bila diketahui, nama dan ukuran file, checksum bila tersedia, serta skema kolom. Verifikasi lisensi Kaggle dilewati sesuai arahan pengguna. Simpan arsip asli tanpa perubahan di `data/raw/jakarta_ispu/`. Verifikasi rentang tanggal, jumlah baris, cakupan stasiun, kolom, perubahan ketersediaan PM2.5, dan definisi `max`, `critical`, serta `categori` dari file dan dokumentasi aktual. Jangan menganggap nilai subindeks sebagai konsentrasi mentah.

Ambil data harian dari [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) untuk tanggal dan koordinat stasiun yang dapat dipertanggungjawabkan. Simpan respons mentah terpisah di `data/raw/open_meteo/`; catat variabel, koordinat, zona waktu, rentang tanggal, waktu unduh, dan metode agregasi/pencocokan. Historis Open-Meteo berbasis reanalisis/model, bukan pengukuran sensor tiap stasiun. Jika koordinat stasiun tidak dapat diverifikasi, dokumentasikan keterbatasannya sebelum membuat pencocokan.

## Langkah 5 — Validasi file mentah dan definisi target

Jalankan skrip audit (Lampiran A.5) tanpa mengubah sumber untuk memeriksa:

1. Daftar file, skema, tipe data, jumlah baris, contoh rekaman, dan rentang tanggal.
2. Rentang tanggal, jumlah stasiun dan baris per stasiun/tahun, tanggal yang hilang/tidak teratur, duplikasi, missingness per kolom/tahun, rentang nilai, perubahan ketersediaan PM2.5, serta definisi dan satuan subindeks yang didokumentasikan.
3. Kolom inti yang benar-benar tersedia dan definisinya; cuaca tidak ada dalam file Kaggle inti dan akan ditambahkan terpisah. Verifikasi arti kolom `max`, `critical`, `categori`, dan subindeks ISPU.
4. Definisi/aturan kategori ISPU yang dipakai dataset serta hubungan `max`/`critical` terhadap `categori`. Simpan keputusan, pemetaan kolom, dan sumber di `reports/data_dictionary.md`; pertahankan target sumber tanpa menghitung ulang formula AQI kecuali metode tervalidasi memang mengharuskannya.
5. Ketersediaan target `categori` dan `max` hari sama maupun hari berikutnya; catat baris yang tidak dapat digunakan karena target hilang atau tanggal putus.

Gunakan `categori` sebagai target klasifikasi sumber dan `max` sebagai target regresi sumber, sambil mengaudit definisi keduanya. Untuk E0, target adalah kategori hari yang sama; prediktor tidak boleh mencakup `max` atau `critical`. Untuk E1/E2, geser target satu hari pada stasiun yang sama dan gunakan hanya fitur sampai hari `t`. Jangan menghitung ulang ISPU dari subindeks seolah-olah konsentrasi mentah.

## Langkah 6 — Bersihkan dan sinkronkan deret waktu

Buat pipeline pembersihan (Lampiran A.6) yang dapat diulang:

1. Parse tanggal, standarkan nama kolom dan representasi stasiun, dokumentasikan unit/definisi subindeks, lalu urutkan per stasiun dan tanggal.
2. Audit kunci stasiun-tanggal yang duplikat. Jangan menghapus konflik tanpa aturan yang dapat dijelaskan.
3. Laporkan tanggal hilang dan hari yang tidak tercatat per stasiun. Jangan menganggap baris berturutan sebagai hari berturutan atau mengisi celah sebelum aturan ditetapkan.
4. Tandai nilai sensor ekstrem/tidak masuk akal memakai dokumentasi atau batas domain yang dapat dirujuk. Catat jumlah dan aturan perubahan/pengeluaran.
5. Terapkan imputasi fitur di dalam pipeline model, di-fit hanya pada train/fold. Jangan mengisi target AQI.
6. Untuk eksperimen forecasting, buat pasangan fitur hari `t` dengan target pada `t+1` hanya dalam stasiun yang sama dan ketika tanggal kalender berikutnya benar-benar tersedia; jangan membuat pasangan melintasi gap besar.
7. Simpan data hasil antara dalam Parquet untuk pengolahan berulang bila sesuai; CSV dapat dipakai untuk subset kecil dan tabel audit.
8. Buat tabel jumlah baris pada tiap tahap dan log keputusan pembersihan.

## Langkah 7 — Buat EDA dan baseline persistensi

Jalankan EDA deskriptif melalui `src/eda.py` dan, bila diinginkan, tinjau notebook opsional `notebooks/01_eda.ipynb`. EDA tidak memakai test untuk pemilihan model:

- Plot subindeks ISPU per polutan dan stasiun sepanjang periode; tinjau pola tahunan/musiman, missingness, dan perubahan ketersediaan PM2.5. Tinjau cuaca setelah penggabungan secara terpisah.
- Tampilkan distribusi `max` dan `categori`, proporsi kelas menurut stasiun/tahun, serta perubahan definisi atau ketersediaan data antarperiode.
- Periksa ketersediaan pasangan hari `t → t+1`, gap tanggal, kecocokan stasiun, dan distribusi target setelah aturan diterapkan.
- Hitung baseline persistensi: kategori/nilai ISPU saat ini sebagai prediksi hari berikutnya. Bandingkan dengan baseline mayoritas pada skema evaluasi yang sesuai.
- Simpan tabel ke `reports/tables/` dan grafik PNG ke `reports/figures/` dengan judul, satuan, periode/stasiun, dan ukuran sampel.

Gunakan EDA untuk memahami kualitas dan cakupan data. Jangan membuat klaim sebab-akibat dari korelasi atau grafik.

## Langkah 8 — Tetapkan fitur, ablation, dan split waktu

Susun fitur berdasarkan informasi yang tersedia saat prediksi:

- Waktu/lokasi: tanggal, tahun, bulan, hari dalam minggu, dan stasiun; pertimbangkan encoding siklik untuk bulan atau musim.
- Subindeks ISPU: nilai pada `t`, lag harian `t−1`, `t−3`, `t−7`, serta ringkasan rolling 3/7 hari yang hanya memakai data sampai `t` dan tidak melompati gap tanggal.
- Cuaca: variabel harian Open-Meteo (misalnya suhu, kelembapan, hujan, dan angin) dicocokkan menggunakan tanggal dan koordinat/representasi stasiun yang dicatat. Data historis Open-Meteo berbasis reanalisis/model, bukan sensor stasiun; untuk prediksi `t+1` gunakan cuaca hingga `t` saja.
- Fitur adaptasi: rasio/interaksi antar-subindeks yang tersedia, misalnya PM2.5/PM10 hanya pada periode dengan PM2.5; lindungi pembagian nol dan missingness. Jangan menyebut subindeks sebagai konsentrasi atau membuat fitur NO/NOx/NH3/VOC yang tidak tersedia.
- Seleksi (`--selected`): ranking korelasi Pearson dan mutual information dihitung hanya pada train. Simpan skor fitur; jangan menggunakan test untuk memilih fitur.

Gunakan split kalender yang sama untuk semua stasiun. Tetapkan tanggal batas setelah memeriksa cakupan, lalu simpan tanggal dan jumlah observasi di `reports/tables/split_dates.csv`.

Untuk E1, gunakan periode awal sebagai train, berikutnya sebagai validasi, dan rentang terakhir sebagai test (perkiraan awal 70%/15%/15% dari rentang waktu, bukan urutan baris). Untuk target `t+1`, purge pasangan yang label targetnya melewati batas akhir bagian train atau validasi agar target masa depan tidak bocor melintasi split. Sesuaikan batas hanya berdasarkan cakupan dan kecukupan data, kemudian bekukan. Semua stasiun pada tanggal kalender yang sama harus berada di sisi split yang sama agar model tidak melihat tanggal masa depan lewat stasiun lain. Jika memadai, tambahkan rolling/expanding validation pada train-validation. E0 menggunakan klasifikasi `categori` hari-sama dan split acak berstrata 80:20 sebagai pembanding paper; keluarkan `max` serta `critical` dari prediktor. E1 memakai target `categori` dan/atau `max` pada `t+1` dengan split kronologis. Laporkan tujuan hari-sama dan forecasting secara terpisah.

Rencana ablation: fitur dasar → terpilih → fitur adaptasi; tanpa cuaca → dengan cuaca. Dokumentasikan fitur jurnal yang tak dapat direplikasi dari kolom Jakarta. Semua perbandingan pasangan memakai target, split, seed, tuning, dan setup model yang sama.

## Langkah 9 — Latih baseline, model tunggal, dan ensemble

Jalankan pelatihan dengan pipeline yang dapat direproduksi (Lampiran A.8):

1. Buat baseline mayoritas dan persistensi untuk klasifikasi; untuk target regresi `max`, sertakan persistensi nilai `max` sebagai pembanding.
2. Latih Logistic Regression sebagai pembanding sederhana serta Random Forest, XGBoost, dan CatBoost sebagai model utama yang disebut outline.
3. Tuning hanya menggunakan train dan validasi temporal. Pertimbangkan bobot kelas bila distribusi kategori timpang.
4. Bangun soft-voting Random Forest + XGBoost + CatBoost menggunakan probabilitas kelas. Pastikan preprocessing, tuning, dan kalibrasi tidak melihat test.
5. Simpan pipeline, parameter, seed, versi library, daftar fitur, split, definisi target, dan ringkasan hasil di `models/` dan `reports/tables/`.
6. Jalankan eksperimen E0 sampai E4 secara terpisah dan catat konfigurasi agar perbandingan dapat diulang.

## Langkah 10 — Evaluasi akhir dan analisis kesalahan

Bekukan pilihan model dan konfigurasi sebelum menjalankan test kronologis sekali untuk pelaporan akhir. Evaluasi klasifikasi dengan macro-F1, weighted-F1, precision dan recall per kelas, confusion matrix, serta accuracy sebagai metrik pendukung. Laporkan PR-AUC bila definisi kelas positif relevan dan perhitungan multi-kelasnya dijelaskan. Evaluasi regresi nilai `max` (maksimum subindeks ISPU) secara terpisah dengan MAE, RMSE, dan R²; klasifikasi `categori` tetap dilaporkan terpisah.

Laporkan hasil per stasiun, bulan/musim, dan tingkat ISPU dengan jumlah observasi tiap kelompok. Untuk manfaat cuaca, sajikan selisih metrik varian cuaca minus tanpa-cuaca pada test temporal yang sama, termasuk kategori yang membaik atau memburuk. Tinjau kesalahan pada kategori berisiko tinggi dan lonjakan polusi tanpa menyatakan bahwa fitur penting menyebabkan polusi.

Simpan tabel model, metrik per kelas, confusion matrix, grafik skor menurut periode, aktual-vs-prediksi dan residual, serta plot ablation di `reports/`. Sertakan tanggal split, prevalensi kelas, ukuran sampel, dan batas interpretasi.

## Langkah 11 — Tulis laporan dan petunjuk menjalankan

README berisi tujuan, provenance sumber data, environment, dependensi, cara audit/menyiapkan data, menjalankan script pipeline, konfigurasi eksperimen, lokasi keluaran, dan batasan. Verifikasi lisensi Kaggle dilewati sesuai arahan pengguna. Tulis `reports/hasil_replikasi.md` setelah eksperimen selesai; isi angka aktual untuk audit, definisi ISPU, target hari-sama dan `t+1`, split, baseline/model, dampak cuaca, dan keterbatasan.

Jelaskan perbedaan dataset ini dengan dataset jurnal dan batasi klaim perbandingan. Simpan hasil aktual di `reports/hasil_replikasi.md` dan tabel perbandingan di `reports/tables/model_comparison.csv`. Laporkan hasil negatif atau tidak berubah. Jangan mengisi laporan dengan angka contoh atau menyatakan peningkatan sebelum eksperimen dilakukan.

## Urutan pemeriksaan akhir

1. Pastikan arsip mentah, URL sumber, tanggal unduh bila diketahui, versi, dan checksum bila tersedia terdokumentasi. Verifikasi lisensi Kaggle dilewati sesuai arahan pengguna.
2. Pastikan definisi ISPU, pemetaan kolom, target hari-sama dan `t+1`, aturan leakage, dan gap tanggal dinyatakan beserta sumber.
3. Pastikan tidak ada fitur masa depan atau lintas gap; preprocessing dan seleksi fitur di-fit di dalam train/fold.
4. Pastikan batas split waktu sama untuk semua stasiun dan varian eksperimen yang dibandingkan.
5. Pastikan test tidak digunakan untuk memilih fitur, tuning, threshold, atau model.
6. Pastikan metrik klasifikasi dan regresi dilaporkan terpisah dengan ukuran sampel.
7. Pastikan README dan laporan hanya memuat hasil dari eksekusi yang tercatat dan dapat diulang. Notebook EDA, kamus data, grouped metrics, dan residual test sudah tersedia; PR-AUC seluruh kelas tidak dilaporkan karena dua kelas risiko tinggi tidak memiliki contoh test.

## Lampiran A — Peta file dan implementasi kode

Bagian A.1–A.10 merangkum struktur serta tanggung jawab file. Mulai A.11, setiap sublampiran kode menunjuk satu file dan menyebutkan path lengkap tempat menyimpannya. File konfigurasi (requirements, `.gitignore`, dan CSV koordinat) dipisahkan karena bukan script Python. Jangan menaruh beberapa script berbeda dalam satu file.

### A.1 Struktur direktori proyek

```text
replikasi_aqi/
├── README.md
├── IMPLEMENTATION_PLAN.md
├── requirements.txt
├── .gitignore
├── configs/
├── data/
│   ├── raw/
│   │   ├── jakarta_ispu/
│   │   └── open_meteo/
│   └── processed/
├── notebooks/
├── src/
├── reports/
│   ├── figures/
│   └── tables/
└── models/
```

### A.2 Dependensi dan environment — `requirements.txt` (requirements.txt)

Daftarkan versi Python dan paket yang digunakan. Paket yang digunakan: pandas, NumPy, scikit-learn, Matplotlib, Seaborn, XGBoost, CatBoost, dan PyArrow. Jupyter tidak diperlukan. Simpan versi terpasang dan seed eksperimen.

### A.3 Aturan file lokal — `.gitignore` (.gitignore)

Abaikan `.venv/`, `__pycache__/`, cache notebook, data mentah/hasil besar, serta model terlatih. Pertahankan README/provenance dalam `data/raw/`; simpan konfigurasi dan tabel laporan yang memang perlu ditinjau di Git sesuai kebijakan proyek.

### A.4 Provenance dataset — `data/raw/README.md`

Simpan salinan asli dari Kaggle senadu34, jangan mengeditnya, dan catat URL, waktu unduh bila diketahui, nama file, ukuran, checksum bila tersedia, serta pemetaan kolom. Verifikasi lisensi dilewati sesuai arahan pengguna. Ambil cuaca historis dari Open-Meteo Historical Weather API; catat parameter, koordinat, zona waktu, waktu unduh, dan metode pencocokan stasiun.

### A.5 Audit skema dan kualitas — `inspect_raw.py` (`src/inspect_raw.py`)

Ringkas kolom, tipe, cakupan tanggal/stasiun, missingness per tahun, duplikasi stasiun-tanggal, rentang/nilai nol/negatif, gap kalender, konsistensi `max` dengan subindeks tersedia, perubahan ketersediaan PM2.5, serta kelengkapan koordinat. Hasilkan tabel audit di `reports/tables/` tanpa mengubah sumber.

### A.6 Pembersihan dan pembentukan target — `prepare_data.py` (`src/prepare_data.py`)

Parse dan urutkan waktu per stasiun, validasi kunci stasiun-tanggal, catat gap dan konflik, pertahankan target sumber ISPU dan bentuk pasangan hari `t → t+1` hanya jika tanggal berikutnya tersedia untuk stasiun yang sama. Pisahkan transformasi fitur dari imputasi yang harus di-fit pada train.

### A.7 EDA — `01_eda.ipynb` (`notebooks/01_eda.ipynb`)

EDA deskriptif utama dijalankan dengan `src/eda.py`; notebook opsional ada di `notebooks/01_eda.ipynb`. Periksa subindeks ISPU, `max`, `critical`, `categori`, missingness, distribusi target, variasi antarstasiun/tahun, perubahan cakupan PM2.5, pencocokan cuaca, dan baseline persistensi. Hasilkan grafik dan tabel deskriptif dengan ukuran sampel.

### A.8 Ringkasan pipeline fitur dan eksperimen (bukan blok script)

Implementasi dibagi ke dua lampiran terpisah: `features.py` (`src/features.py`, A.16) dan `train.py` (`src/train.py`, A.17). Kode setiap file hanya ditulis pada lampirannya sendiri.

Buat fitur tanggal, lag/rolling harian yang berakhir pada `t`, interaksi antar-subindeks yang didukung data, fitur Open-Meteo yang dicocokkan, seleksi di dalam fold, split E0/E1, model baseline/tunggal, soft-voting, serta ablation cuaca dan rekayasa fitur. E0 memakai target hari-sama tanpa `max`/`critical` sebagai prediktor; E1/E2 memakai target hari berikutnya. Catat konfigurasi dan seed.

### A.9 Evaluasi — `evaluate.py` (`src/evaluate.py`)

Hitung metrik klasifikasi dan regresi secara terpisah; `evaluate.py` membuat tabel per model/kelas, confusion matrix, serta aktual-vs-prediksi. `analyze_test.py` membuat agregasi per stasiun/bulan, tabel residual, kategori risiko tinggi, nilai lonjakan, dan plot residual. Jalankan evaluasi test hanya setelah keputusan model dibekukan.

### A.10 Urutan eksekusi keseluruhan

```text
audit data ISPU
→ jika data cuaca belum tersedia: download_weather.py
→ jika menjalankan eksperimen cuaca: merge_weather.py untuk audit pencocokan
→ prepare_data.py satu kali untuk menghasilkan varian dasar dan varian cuaca yang tersedia
→ EDA melalui eda.py; features.py dipanggil otomatis oleh training/evaluasi
→ jalankan E0, E1/E2, E3, dan E4; tune.py dan rolling_validation.py hanya memakai train/validasi
→ evaluasi test untuk artefak yang ditetapkan
→ analyze_test.py untuk grouped metrics dan residual model final
→ tulis laporan dan provenance hasil
```

### A.11 File konfigurasi proyek

Isi berikut adalah implementasi referensi satu-file-per-blok. Jalankan dari root `replikasi_aqi/`. Sebelum pemodelan, periksa alias kolom dan provenance koordinat di `configs/stations.csv` serta `configs/stations_provenance.md`. Kode lampiran disinkronkan dengan script di `src/`; jalankan dari root proyek. Koordinat pada konfigurasi saat ini sudah diisi dan provenance tersedia di `configs/stations_provenance.md`. Skrip gagal dengan pesan jelas bila skema berbeda.

#### A.11.1 Dependensi — `requirements.txt` (requirements.txt)

```text
pandas>=2.2,<3
numpy>=1.26,<3
scikit-learn>=1.5,<2
matplotlib>=3.8,<4
seaborn>=0.13,<1
requests>=2.31,<3
joblib>=1.4,<2
pyarrow>=16,<25
openpyxl>=3.1,<4
xgboost>=2.0,<4
catboost>=1.2,<2
```

#### A.11.2 Aturan file lokal — `.gitignore` (.gitignore)

```gitignore
catboost_info/
.matplotlib/
.venv/
__pycache__/
*.py[cod]
.ipynb_checkpoints/
.DS_Store
.env
models/*
!models/.gitkeep
data/raw/jakarta_ispu/*
!data/raw/jakarta_ispu/README.md
data/raw/open_meteo/*
!data/raw/open_meteo/README.md
data/raw/*.zip
data/processed/*
reports/figures/*
reports/tables/*
!reports/figures/.gitkeep
!reports/tables/.gitkeep
```

#### A.11.3 Koordinat stasiun — `stations.csv` (configs/stations.csv)

Isi koordinat dari sumber yang dapat dipertanggungjawabkan. Jangan menebak koordinat; bila stasiun Kaggle tidak dapat dipetakan, kecualikan dari eksperimen cuaca dan catat alasannya.

```csv
station,latitude,longitude
DKI1 (Bunderan HI),-6.19466,106.8235
DKI2 (Kelapa Gading),-6.15357,106.9109
DKI3 (Jagakarsa),-6.35693,106.8037
DKI4 (Lubang Buaya),-6.28889,106.9092
DKI5 (Kebon Jeruk),-6.207255,106.7526
```

### A.12 Utilitas bersama — `common.py` (src/common.py)

```python
from pathlib import Path
import re
import zipfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
JAKARTA_RAW = RAW / "jakarta_ispu"
WEATHER_RAW = RAW / "open_meteo"
PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "reports" / "figures"
MODELS = ROOT / "models"
CONFIGS = ROOT / "configs"
START_DATE = pd.Timestamp("2010-01-01")
END_DATE = pd.Timestamp("2021-12-31")

for directory in (PROCESSED, TABLES, FIGURES, MODELS, CONFIGS, JAKARTA_RAW, WEATHER_RAW):
    directory.mkdir(parents=True, exist_ok=True)

ALIASES = {
    "tanggal": "date", "date": "date", "datetime": "date",
    "stasiun": "station", "station": "station", "lokasi": "station",
    "pm2.5": "pm25", "pm_2_5": "pm25", "pm25": "pm25",
    "pm10": "pm10", "so2": "so2", "co": "co", "o3": "o3", "no2": "no2",
    "max": "max", "critical": "critical", "categori": "category",
    "kategori": "category", "category": "category",
}
POLLUTANTS = ["pm25", "pm10", "so2", "co", "o3", "no2"]


def normalize_columns(frame):
    out = frame.copy()
    out.columns = [
        ALIASES.get(re.sub(r"\s+", "", str(column).strip().lower()),
                    re.sub(r"\s+", "", str(column).strip().lower()))
        for column in out.columns
    ]
    return out


def _read_csv_bytes(name, source):
    frame = pd.read_csv(source, low_memory=False)
    frame = normalize_columns(frame)
    frame["source_file"] = name
    return frame


def _select_csv_member(names, source_label):
    csvs = [name for name in names if name.lower().endswith(".csv")]
    consolidated = [name for name in csvs if "_all" in Path(name).stem.lower() or "all_station" in Path(name).stem.lower()]
    if len(consolidated) == 1:
        return consolidated[0]
    if len(csvs) == 1:
        return csvs[0]
    raise ValueError(
        f"{source_label} berisi beberapa CSV tanpa file gabungan yang jelas. "
        f"Pilih satu file gabungan secara eksplisit; ditemukan: {csvs}"
    )


def read_jakarta_files():
    sources = sorted(
        path for path in RAW.rglob("*")
        if path.is_file() and path.suffix.lower() in {".csv", ".xlsx", ".xls", ".zip"}
    )
    if not sources:
        raise FileNotFoundError(
            f"Simpan arsip Kaggle atau CSV gabungan di {JAKARTA_RAW} atau {RAW}"
        )

    consolidated = [path for path in sources if "_all" in path.stem.lower()]
    if consolidated:
        sources = consolidated
    elif len(sources) > 1:
        archives = [path for path in sources if path.suffix.lower() == ".zip"]
        if len(archives) == 1:
            sources = archives
        else:
            raise ValueError(
                "Ditemukan beberapa sumber data. Simpan satu arsip gabungan atau "
                "sisakan satu CSV gabungan agar file per stasiun tidak tergabung ganda: "
                + ", ".join(str(path) for path in sources)
            )

    source = sources[0]
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as archive:
            member = _select_csv_member(archive.namelist(), str(source))
            with archive.open(member) as stream:
                data = _read_csv_bytes(f"{source.relative_to(ROOT)}::{member}", stream)
    elif source.suffix.lower() == ".csv":
        data = _read_csv_bytes(str(source.relative_to(ROOT)), source)
    else:
        data = normalize_columns(pd.read_excel(source))
        data["source_file"] = str(source.relative_to(ROOT))

    required = {"date", "station", "max", "category"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {sorted(missing)}; tersedia: {list(data.columns)}")

    data["date"] = pd.to_datetime(data["date"], errors="coerce", dayfirst=True).dt.normalize()
    data["station"] = data["station"].astype("string").str.strip()
    data["category"] = data["category"].astype("string").str.strip().str.upper()
    data["category"] = data["category"].replace({"TIDAK ADA DATA": pd.NA, "": pd.NA, "NAN": pd.NA})
    for column in POLLUTANTS + ["max"]:
        if column in data:
            data[column] = pd.to_numeric(data[column], errors="coerce")

    data = data.dropna(subset=["date", "station"])
    data = data.loc[data["date"].between(START_DATE, END_DATE)]
    if data.empty:
        raise ValueError(f"Tidak ada observasi dalam periode {START_DATE.date()} sampai {END_DATE.date()}")
    return data.sort_values(["station", "date"]).reset_index(drop=True)
```

### A.13 Unduh cuaca — `download_weather.py` (src/download_weather.py)

Skrip ini meminta data harian ERA5 untuk setiap baris `configs/stations.csv`; API key tidak diperlukan. ERA5 dipilih untuk menjaga konsistensi sumber cuaca sepanjang periode multi-tahun. Gunakan hanya stasiun dengan koordinat tervalidasi. Respons mentah disimpan per stasiun agar permintaan dapat diaudit.

```python
import json
import time
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

import pandas as pd
import requests

from common import CONFIGS, WEATHER_RAW

API = "https://archive-api.open-meteo.com/v1/archive"
START = "2010-01-01"
END = "2021-12-31"
VARIABLES = [
    "temperature_2m_mean", "relative_humidity_2m_mean", "precipitation_sum",
    "wind_speed_10m_mean", "wind_direction_10m_dominant", "surface_pressure_mean",
]


def main():
    stations_path = CONFIGS / "stations.csv"
    if not stations_path.exists():
        raise FileNotFoundError(f"Buat {stations_path} dengan kolom station,latitude,longitude")
    stations = pd.read_csv(stations_path, comment="#")
    required = {"station", "latitude", "longitude"}
    if not required.issubset(stations.columns) or stations.empty:
        raise ValueError(
            "Isi configs/stations.csv dengan koordinat yang diverifikasi. "
            "Format: station,latitude,longitude"
        )
    if stations[list(required)].isna().any().any():
        raise ValueError("Nama stasiun dan koordinat tidak boleh kosong")
    if stations["station"].astype(str).duplicated().any():
        raise ValueError("Nama station pada configs/stations.csv harus unik")

    WEATHER_RAW.mkdir(parents=True, exist_ok=True)
    all_rows = []
    with requests.Session() as session:
        for row in stations.itertuples(index=False):
            params = {
                "latitude": float(row.latitude), "longitude": float(row.longitude),
                "start_date": START, "end_date": END,
                "daily": ",".join(VARIABLES), "timezone": "Asia/Jakarta",
                "models": "era5",
            }
            response_path = WEATHER_RAW / f"{row.station}.json"
            if response_path.exists():
                payload = json.loads(response_path.read_text(encoding="utf-8"))
            else:
                for attempt in range(5):
                    response = session.get(API, params=params, timeout=120)
                    if response.status_code == 429:
                        retry_after = response.headers.get("Retry-After", "60")
                        try:
                            wait_seconds = float(retry_after)
                        except ValueError:
                            retry_at = parsedate_to_datetime(retry_after).astimezone(timezone.utc)
                            wait_seconds = max(1.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
                        if attempt == 4:
                            response.raise_for_status()
                        time.sleep(max(wait_seconds, 1.0))
                        continue
                    response.raise_for_status()
                    payload = response.json()
                    response_path.write_text(
                        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
                    )
                    break
                else:
                    raise RuntimeError(f"Tidak berhasil mengunduh data cuaca untuk {row.station}")
            daily = payload.get("daily")
            if not daily or "time" not in daily:
                raise ValueError(f"Respons cuaca untuk {row.station} tidak memiliki data daily")
            frame = pd.DataFrame(daily).rename(columns={"time": "date"})
            frame["station"] = str(row.station).strip()
            all_rows.append(frame)
            time.sleep(2.0)

    weather = pd.concat(all_rows, ignore_index=True)
    weather["date"] = pd.to_datetime(weather["date"], errors="coerce").dt.normalize()
    weather.to_parquet(WEATHER_RAW / "open_meteo_daily.parquet", index=False)
    print(f"Saved {len(weather):,} station-days to {WEATHER_RAW / 'open_meteo_daily.parquet'}")


if __name__ == "__main__":
    main()
```

### A.14 Audit data mentah — `inspect_raw.py` (src/inspect_raw.py)

```python
import pandas as pd

from common import POLLUTANTS, TABLES, read_jakarta_files


def main():
    data = read_jakarta_files()
    summary = pd.DataFrame({
        "column": data.columns,
        "dtype": [str(data[column].dtype) for column in data.columns],
        "missing": [int(data[column].isna().sum()) for column in data.columns],
        "missing_pct": [float(data[column].isna().mean() * 100) for column in data.columns],
        "n_unique": [int(data[column].nunique(dropna=True)) for column in data.columns],
    })
    summary.to_csv(TABLES / "raw_schema_audit.csv", index=False)

    station = data.groupby("station").agg(
        rows=("date", "size"), first_date=("date", "min"), last_date=("date", "max"),
        unique_dates=("date", "nunique"),
    ).reset_index()
    station["duplicate_station_dates"] = data.groupby("station")["date"].apply(
        lambda values: int(values.duplicated().sum())
    ).to_numpy()
    station.to_csv(TABLES / "station_coverage.csv", index=False)

    data["year"] = data["date"].dt.year
    aggregations = {
        "rows": ("date", "size"),
        "stations": ("station", "nunique"),
        "category_missing": ("category", lambda values: int(values.isna().sum())),
    }
    if "pm25" in data:
        aggregations["pm25_available"] = ("pm25", lambda values: int(values.notna().sum()))
    for column in POLLUTANTS + ["max"]:
        if column in data:
            aggregations[f"{column}_missing"] = (column, lambda values: int(values.isna().sum()))
    data.groupby("year").agg(**aggregations).reset_index().to_csv(
        TABLES / "yearly_coverage.csv", index=False
    )

    numeric_columns = [column for column in POLLUTANTS + ["max"] if column in data]
    value_rows = []
    for column in numeric_columns:
        values = pd.to_numeric(data[column], errors="coerce")
        value_rows.append({
            "column": column,
            "n_valid": int(values.notna().sum()),
            "missing": int(values.isna().sum()),
            "minimum": values.min(),
            "q01": values.quantile(0.01),
            "median": values.median(),
            "q99": values.quantile(0.99),
            "maximum": values.max(),
            "negative_count": int((values < 0).sum()),
            "zero_count": int((values == 0).sum()),
        })
    pd.DataFrame(value_rows).to_csv(TABLES / "raw_value_audit.csv", index=False)

    pollutant_columns = [column for column in POLLUTANTS if column in data]
    computed_max = data[pollutant_columns].max(axis=1, skipna=True)
    comparable = data["max"].notna() & computed_max.notna()
    mismatch = comparable & data["max"].ne(computed_max)
    max_audit = data.loc[mismatch, ["date", "station"] + pollutant_columns + ["max", "critical", "category"]].copy()
    max_audit.insert(2, "available_pollutant_max", computed_max.loc[mismatch].to_numpy())
    max_audit["difference"] = max_audit["max"] - max_audit["available_pollutant_max"]
    max_audit.to_csv(TABLES / "max_consistency_audit.csv", index=False)
    critical = data["critical"] if "critical" in data else pd.Series(pd.NA, index=data.index)
    pd.DataFrame([{
        "rows_with_comparable_max": int(comparable.sum()),
        "rows_equal_to_available_pollutant_max": int((comparable & data["max"].eq(computed_max)).sum()),
        "rows_different_from_available_pollutant_max": int(mismatch.sum()),
        "rows_critical_pm25_but_pm25_missing": int(
            (critical.astype("string").str.upper().eq("PM25") & data["pm25"].isna()).sum()
        ) if "pm25" in data else 0,
    }]).to_csv(TABLES / "max_consistency_summary.csv", index=False)

    gap_rows = []
    for station, group in data.groupby("station"):
        intervals = group.sort_values("date")["date"].diff().dt.days.dropna()
        long_gaps = intervals[intervals > 1]
        gap_rows.append({
            "station": station,
            "observed_rows": len(group),
            "gap_intervals": int(len(long_gaps)),
            "missing_calendar_days_between_observations": int((long_gaps - 1).sum()),
            "largest_gap_days": int(intervals.max()) if not intervals.empty else 0,
        })
    pd.DataFrame(gap_rows).to_csv(TABLES / "calendar_gap_audit.csv", index=False)

    duplicates = data[data.duplicated(["station", "date"], keep=False)]
    duplicates.to_csv(TABLES / "duplicate_station_dates.csv", index=False)
    print(f"Rows: {len(data):,}")
    print(f"Date range: {data.date.min().date()} to {data.date.max().date()}")
    print(f"Stations: {data.station.nunique()}")
    print(f"Duplicated station-days: {len(duplicates):,}")
    print(f"Max/subindex mismatches: {int(mismatch.sum()):,}")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
```

### A.15 Bersihkan dan bentuk target — `prepare_data.py` (src/prepare_data.py)

Menghasilkan dua mode target. `same_day` mempertahankan target `category` hari yang sama. `forecast` memasangkan fitur hari `t` dengan target category/max pada hari kalender berikutnya; tanggal yang hilang tidak dilewati.

```python
import pandas as pd

from common import PROCESSED, RAW, TABLES, read_jakarta_files


def build_variants(air):
    variants = [("base", air)]
    weather_path = RAW / "open_meteo" / "open_meteo_daily.parquet"
    if weather_path.exists():
        weather = pd.read_parquet(weather_path)
        weather["date"] = pd.to_datetime(weather["date"], errors="coerce").dt.normalize()
        weather["station"] = weather["station"].astype("string").str.strip()
        merged = air.merge(weather, on=["station", "date"], how="left", validate="one_to_one")
        variants.append(("weather", merged))
    return variants


def make_targets(data):
    duplicate_mask = data.duplicated(["station", "date"], keep=False)
    if duplicate_mask.any():
        raise ValueError(
            "Ada beberapa baris per stasiun-tanggal. Audit duplikasi sebelum membentuk target. "
            "Tidak ada agregasi otomatis."
        )

    same = data.dropna(subset=["category"]).copy()
    same["target_category"] = same["category"]

    features = data.copy()
    features["target_date"] = features["date"] + pd.Timedelta(1, unit="D")
    targets = data[["station", "date", "category", "max"]].rename(columns={
        "date": "target_date", "category": "target_category", "max": "target_max",
    })
    forecast = features.merge(
        targets, on=["station", "target_date"], how="left", validate="one_to_one"
    )
    forecast["target_max"] = pd.to_numeric(forecast["target_max"], errors="coerce")
    return same, forecast


def main():
    air = read_jakarta_files()
    all_counts = []
    for variant, data in build_variants(air):
        same, forecast = make_targets(data)
        suffix = "_weather" if variant == "weather" else ""
        same.to_parquet(PROCESSED / f"jakarta_same_day{suffix}.parquet", index=False)
        forecast.to_parquet(PROCESSED / f"jakarta_forecast_pairs{suffix}.parquet", index=False)
        all_counts.extend([
            {"variant": variant, "stage": "raw", "rows": len(data)},
            {"variant": variant, "stage": "same_day_labeled", "rows": int(data["category"].notna().sum())},
            {"variant": variant, "stage": "forecast_category_labeled", "rows": int(forecast["target_category"].notna().sum())},
            {"variant": variant, "stage": "forecast_max_labeled", "rows": int(forecast["target_max"].notna().sum())},
        ])
    pd.DataFrame(all_counts).to_csv(TABLES / "cleaning_counts.csv", index=False)
    print(pd.DataFrame(all_counts).to_string(index=False))


if __name__ == "__main__":
    main()
```

### A.16 Fitur tanpa leakage — `features.py` (src/features.py)

Untuk fitur lag/rolling, masukkan hanya data hingga hari origin `t` dan izinkan lag hanya bila tanggal kalender sumber tersedia. Kolom `max` hari yang sama dikeluarkan sebagai prediktor; pada forecasting, `max_lag*` boleh menjadi fitur masa lalu. `features.py` adalah modul library yang diimpor otomatis oleh `train.py`, `tune.py`, `rolling_validation.py`, `evaluate.py`, dan `analyze_test.py`; jangan jalankan sebagai command mandiri.

```python
import numpy as np
import pandas as pd

from common import POLLUTANTS

WEATHER_COLUMNS = [
    "temperature_2m_mean", "relative_humidity_2m_mean", "precipitation_sum",
    "wind_speed_10m_mean", "wind_direction_10m_dominant", "surface_pressure_mean",
]


def _add_history_features(data, columns):
    for station, group in data.groupby("station", sort=False):
        dates = pd.DatetimeIndex(group["date"])
        original_index = group.index
        for column in columns:
            indexed = pd.Series(group[column].to_numpy(), index=dates)
            for lag in (1, 3, 7):
                source_dates = dates - pd.to_timedelta(lag, unit="D")
                data.loc[original_index, f"{column}_lag{lag}"] = indexed.reindex(source_dates).to_numpy()
            calendar = pd.date_range(dates.min(), dates.max(), freq="D")
            daily = indexed.reindex(calendar)
            for window in (3, 7):
                rolling = daily.shift(1).rolling(window, min_periods=window).mean()
                data.loc[original_index, f"{column}_roll{window}"] = rolling.reindex(dates).to_numpy()


def make_features(frame, forecast=False, with_weather=False, engineered=False):
    data = frame.sort_values(["station", "date"]).copy().reset_index(drop=True)
    data["year"] = data["date"].dt.year
    data["month"] = data["date"].dt.month
    data["day_of_week"] = data["date"].dt.dayofweek
    data["day_of_year"] = data["date"].dt.dayofyear
    data["month_sin"] = np.sin(2 * np.pi * data["month"] / 12)
    data["month_cos"] = np.cos(2 * np.pi * data["month"] / 12)
    data["doy_sin"] = np.sin(2 * np.pi * data["day_of_year"] / 365.25)
    data["doy_cos"] = np.cos(2 * np.pi * data["day_of_year"] / 365.25)

    value_columns = [column for column in POLLUTANTS + ["max"] if column in data]
    if forecast:
        _add_history_features(data, value_columns)
    if engineered and {"pm25", "pm10"}.issubset(data.columns):
        data["pm25_pm10_ratio"] = data["pm25"] / data["pm10"].replace(0, np.nan)
    if with_weather:
        missing = [column for column in WEATHER_COLUMNS if column not in data]
        if missing:
            raise ValueError(f"Kolom cuaca tidak tersedia: {missing}")
        if engineered:
            # Same-day weather and pollutant values are available at forecast origin t.
            data["humidity_x_pm10"] = data["relative_humidity_2m_mean"] * data["pm10"]
            data["wind_speed_x_pm10"] = data["wind_speed_10m_mean"] * data["pm10"]
    else:
        data = data.drop(columns=[column for column in WEATHER_COLUMNS if column in data])

    forbidden = {
        "date", "critical", "category", "target_category", "target_max",
        "target_date", "source_file", "max",
    }
    features = data.drop(columns=[column for column in forbidden if column in data])
    target_category = data.get("target_category", data.get("category"))
    target_max = data.get("target_max", data.get("max"))
    return features, target_category, target_max
```

### A.17 Split, fit, dan simpan model — `train.py` (src/train.py)

E0 menjalankan klasifikasi hari-sama dengan split acak berstrata 80:20; algoritme E0 ditetapkan sebelum membuka partisi uji agar partisi itu tidak dipakai untuk memilih model. E1 memilih model berdasarkan validasi kronologis, lalu menyimpan estimator yang di-fit pada train+validasi. Test tidak dibaca oleh skrip pelatihan.

```python
import argparse
import json

import numpy as np
import pandas as pd
from joblib import dump
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error
from sklearn.feature_selection import mutual_info_classif, mutual_info_regression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

from common import MODELS, PROCESSED, TABLES
from features import make_features

SEED = 42


def make_preprocessor(features):
    categorical = list(features.select_dtypes(include=["object", "string", "category"]).columns)
    numeric = [column for column in features.columns if column not in categorical]
    numeric_pipeline = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
    ])
    category_pipeline = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer([
        ("numeric", numeric_pipeline, numeric),
        ("categorical", category_pipeline, categorical),
    ])


def classification_models(preprocessor, n_classes):
    base_estimators = [
        ("logreg", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ("rf", RandomForestClassifier(
            n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample",
            n_jobs=-1, random_state=SEED,
        )),
        ("xgb", XGBClassifier(
            n_estimators=400, max_depth=6, learning_rate=0.05, subsample=0.85,
            colsample_bytree=0.85, objective="multi:softprob", num_class=n_classes,
            eval_metric="mlogloss", n_jobs=-1, random_state=SEED,
        )),
        ("cat", CatBoostClassifier(
            iterations=400, depth=6, learning_rate=0.05, loss_function="MultiClass",
            verbose=False, random_seed=SEED,
        )),
    ]
    models = {
        "majority": Pipeline([
            ("preprocess", preprocessor),
            ("model", DummyClassifier(strategy="prior")),
        ])
    }
    for name, estimator in base_estimators:
        models[name] = Pipeline([("preprocess", preprocessor), ("model", estimator)])
    voting = VotingClassifier(estimators=base_estimators[1:], voting="soft", n_jobs=-1)
    models["soft_vote"] = Pipeline([("preprocess", preprocessor), ("model", voting)])
    return models


def regression_models(preprocessor):
    estimators = {
        "mean_baseline": DummyRegressor(strategy="mean"),
        "ridge": Ridge(),
        "rf": RandomForestRegressor(
            n_estimators=400, min_samples_leaf=2, n_jobs=-1, random_state=SEED,
        ),
    }
    return {
        name: Pipeline([("preprocess", preprocessor), ("model", estimator)])
        for name, estimator in estimators.items()
    }



def select_features(train_features, train_target, target_kind, labels=None):
    """Rank numeric columns using train-only mutual information and Pearson association."""
    numeric = list(train_features.select_dtypes(include=["number"]).columns)
    categorical = [column for column in train_features.columns if column not in numeric]
    if len(numeric) < 2:
        return list(train_features.columns), pd.DataFrame()

    numeric_train = train_features[numeric].replace([np.inf, -np.inf], np.nan).copy()
    medians = numeric_train.median()
    numeric_train = numeric_train.fillna(medians).fillna(0.0)
    if target_kind == "category":
        encoded = pd.to_numeric(train_target)
        classes = sorted(encoded.unique())
        mi = mutual_info_classif(numeric_train, encoded, random_state=SEED)
        pearson = []
        for column in numeric:
            associations = []
            for label in classes:
                binary = encoded.eq(label).astype(int)
                value = numeric_train[column].corr(binary)
                if pd.notna(value):
                    associations.append(abs(float(value)))
            pearson.append(max(associations, default=0.0))
    else:
        y = pd.to_numeric(train_target)
        mi = mutual_info_regression(numeric_train, y, random_state=SEED)
        pearson = [abs(float(numeric_train[column].corr(y))) if pd.notna(numeric_train[column].corr(y)) else 0.0 for column in numeric]

    scores = pd.DataFrame({"feature": numeric, "mutual_information": mi, "pearson_abs": pearson})
    count = min(max(5, int(np.ceil(np.sqrt(len(numeric))))), len(numeric))
    mi_top = set(scores.nlargest(count, "mutual_information")["feature"])
    pearson_top = set(scores.nlargest(count, "pearson_abs")["feature"])
    chosen_numeric = mi_top | pearson_top
    chosen = [column for column in train_features.columns if column in chosen_numeric or column in categorical]
    scores["selected"] = scores["feature"].isin(chosen_numeric)
    return chosen, scores


def save_model(estimator, tag, metadata):
    dump(estimator, MODELS / f"{tag}.joblib")
    (MODELS / f"{tag}.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["same_day", "forecast"], required=True)
    parser.add_argument("--target", choices=["category", "max"], default="category")
    parser.add_argument("--weather", action="store_true")
    parser.add_argument("--engineered", action="store_true")
    parser.add_argument("--selected", action="store_true", help="Seleksi fitur dari train saja dengan mutual information dan Pearson")
    args = parser.parse_args()
    if args.mode == "same_day" and args.target != "category":
        raise ValueError("E0 hanya menguji klasifikasi category hari-sama")

    variant = "_weather" if args.weather else ""
    stem = "jakarta_same_day" if args.mode == "same_day" else "jakarta_forecast_pairs"
    frame = pd.read_parquet(PROCESSED / f"{stem}{variant}.parquet")
    features, category_target, max_target = make_features(
        frame, forecast=args.mode == "forecast", with_weather=args.weather,
        engineered=args.engineered,
    )
    target = category_target if args.target == "category" else max_target
    if target is None:
        raise ValueError(f"Kolom target {args.target} tidak ditemukan")
    keep = target.notna()
    features = features.loc[keep].copy()
    target = target.loc[keep].copy()
    dates = frame.loc[keep, "date"]

    if args.mode == "same_day":
        counts = target.value_counts()
        rare_labels = counts[counts < 2].index
        rare_index = target.index[target.isin(rare_labels)]
        splittable_index = target.index[~target.isin(rare_labels)]
        train_pool, test_index = train_test_split(
            splittable_index, test_size=0.2, random_state=SEED,
            stratify=target.loc[splittable_index],
        )
        fit_index = pd.Index(list(train_pool) + list(rare_index))
        validation_index = None
        test_start = None
    else:
        target_dates = pd.to_datetime(frame.loc[keep, "target_date"])
        calendar = sorted(pd.to_datetime(frame["date"].dropna().unique()))
        if len(calendar) < 10:
            raise ValueError("Rentang kalender terlalu pendek untuk split temporal 70/15/15")
        train_end = calendar[int(len(calendar) * 0.70)]
        valid_end = calendar[int(len(calendar) * 0.85)]
        fit_index = features.index[(dates < train_end) & (target_dates < train_end)]
        validation_index = features.index[
            (dates >= train_end) & (dates < valid_end) & (target_dates < valid_end)
        ]
        test_index = features.index[dates >= valid_end]
        test_start = pd.Timestamp(valid_end).date().isoformat()
        if fit_index.empty or validation_index.empty or test_index.empty:
            raise ValueError("Salah satu split kosong; tinjau rentang tanggal dan target")

    all_missing_in_train = features.loc[fit_index].isna().all(axis=0)
    features = features.drop(columns=all_missing_in_train[all_missing_in_train].index)
    if args.target == "category":
        labels = sorted(target.astype(str).unique())
        if len(labels) < 2:
            raise ValueError("Target kategori memiliki kurang dari dua kelas")
        encoded_target = target.astype(str).map({label: index for index, label in enumerate(labels)})
    else:
        labels = None
        encoded_target = target

    selection_scores = pd.DataFrame()
    if args.selected:
        chosen, selection_scores = select_features(
            features.loc[fit_index], encoded_target.loc[fit_index], args.target, labels
        )
        features = features[chosen]
        if not selection_scores.empty:
            selection_name = (
                f"{args.mode}_{args.target}_{'weather' if args.weather else 'no_weather'}_"
                f"{'engineered' if args.engineered else 'base'}_feature_selection.csv"
            )
            selection_scores.to_csv(TABLES / selection_name, index=False)
    preprocessor = make_preprocessor(features)
    candidates = (
        classification_models(preprocessor, len(labels))
        if args.target == "category" else regression_models(preprocessor)
    )

    scores = []
    if args.mode == "same_day":
        # E0 menguji model yang ditetapkan, tanpa memakai holdout untuk memilihnya.
        for name, estimator in candidates.items():
            estimator.fit(features.loc[fit_index], encoded_target.loc[fit_index])
            tag = (
                f"same_day_category_{'weather' if args.weather else 'no_weather'}_"
                f"{'engineered' if args.engineered else 'base'}_"
                f"{'selected_' if args.selected else ''}{name}"
            )
            metadata = {
                "mode": args.mode, "target": args.target, "weather": args.weather,
                "engineered": args.engineered, "selected": args.selected,
                "seed": SEED, "selected_model": name,
                "category_labels": labels, "feature_columns": list(features.columns),
                "test_row_indices": [int(index) for index in test_index],
            }
            save_model(estimator, tag, metadata)
        print(f"Saved {len(candidates)} E0 classifiers; holdout indices recorded")
        return

    best_name = None
    best_score = float("-inf")
    for name, estimator in candidates.items():
        train_y = encoded_target.loc[fit_index]
        valid_y = encoded_target.loc[validation_index]
        estimator.fit(features.loc[fit_index], train_y)
        prediction = estimator.predict(features.loc[validation_index])
        if args.target == "category":
            score = f1_score(valid_y, prediction, labels=range(len(labels)), average="macro", zero_division=0)
            metric_name = "validation_macro_f1"
        else:
            score = -mean_absolute_error(valid_y, prediction)
            metric_name = "negative_validation_mae"
        scores.append({"model": name, metric_name: float(score)})
        if score > best_score:
            best_name, best_score = name, float(score)

    pretest_index = features.index[(dates < valid_end) & (target_dates < valid_end)]
    variant = (
        f"forecast_{args.target}_{'weather' if args.weather else 'no_weather'}_"
        f"{'engineered' if args.engineered else 'base'}_"
        f"{'selected_' if args.selected else ''}"
    )
    for name, estimator in candidates.items():
        estimator.fit(features.loc[pretest_index], encoded_target.loc[pretest_index])
        tag = f"{variant}{name}"
        metadata = {
            "mode": args.mode, "target": args.target, "weather": args.weather,
            "engineered": args.engineered, "selected": args.selected,
            "seed": SEED, "selected_model": best_name, "model": name,
            "validation_score": best_score, "category_labels": labels,
            "feature_columns": list(features.columns),
            "train_end_exclusive": pd.Timestamp(train_end).date().isoformat(),
            "validation_start": pd.Timestamp(train_end).date().isoformat(),
            "test_start": test_start,
        }
        save_model(estimator, tag, metadata)
    pd.DataFrame(scores).to_csv(TABLES / f"{variant}validation_models.csv", index=False)
    selected_tag = f"{variant}{best_name}"
    print(
        f"Selected {best_name}; validation score={best_score:.4f}; "
        f"saved {len(candidates)} candidates under {variant}"
    )


if __name__ == "__main__":
    main()
```

### A.18 Evaluasi model dan baseline — `evaluate.py` (src/evaluate.py)

Evaluasi test hanya membaca artefak model terpilih dan baris test yang dibekukan. E0 memakai indeks holdout acak tersimpan; E1/E2 memakai rentang tanggal terakhir. Skor E0 adalah pembanding metodologis, bukan generalisasi waktu.

```python
import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".matplotlib"))

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from joblib import load
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix, f1_score,
    mean_absolute_error, mean_squared_error, r2_score,
)

from common import FIGURES, MODELS, PROCESSED, TABLES
from features import make_features


def persistence_baseline(test_rows, target, category_labels=None):
    if target == "category":
        valid = test_rows["target_category"].notna() & test_rows["category"].notna()
        y = test_rows.loc[valid, "target_category"].astype(str)
        prediction = test_rows.loc[valid, "category"].astype(str)
        return {
            "n": int(valid.sum()),
            "macro_f1": f1_score(
                y, prediction, labels=category_labels, average="macro", zero_division=0
            ),
        }
    valid = test_rows["target_max"].notna() & test_rows["max"].notna()
    y = pd.to_numeric(test_rows.loc[valid, "target_max"])
    prediction = pd.to_numeric(test_rows.loc[valid, "max"])
    return {
        "n": int(valid.sum()),
        "mae": mean_absolute_error(y, prediction),
        "rmse": mean_squared_error(y, prediction) ** 0.5,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Nama artefak model tanpa ekstensi")
    args = parser.parse_args()
    metadata = json.loads((MODELS / f"{args.model}.json").read_text(encoding="utf-8"))
    suffix = "_weather" if metadata["weather"] else ""
    stem = "jakarta_same_day" if metadata["mode"] == "same_day" else "jakarta_forecast_pairs"
    frame = pd.read_parquet(PROCESSED / f"{stem}{suffix}.parquet")
    features, category_target, max_target = make_features(
        frame, forecast=metadata["mode"] == "forecast",
        with_weather=metadata["weather"], engineered=metadata["engineered"],
    )
    features = features.reindex(columns=metadata["feature_columns"])
    target = category_target if metadata["target"] == "category" else max_target
    valid = target.notna()
    features, target = features.loc[valid], target.loc[valid]

    if metadata["mode"] == "same_day":
        test_mask = features.index.isin(metadata["test_row_indices"])
    else:
        anchor_dates = frame.loc[valid, "date"]
        test_mask = anchor_dates >= pd.Timestamp(metadata["test_start"])
    test_features = features.loc[test_mask]
    test_target = target.loc[test_mask]
    test_rows = frame.loc[test_features.index].copy()
    if test_features.empty:
        raise ValueError("Subset test kosong; periksa split yang tersimpan pada model")

    baseline = None
    if metadata["mode"] == "forecast":
        baseline = persistence_baseline(
            test_rows, metadata["target"], metadata.get("category_labels")
        )
        (TABLES / f"{args.model}_persistence_baseline.json").write_text(
            json.dumps(baseline, indent=2), encoding="utf-8"
        )

    model = load(MODELS / f"{args.model}.joblib")
    prediction = model.predict(test_features)
    if metadata["target"] == "category":
        labels = metadata["category_labels"]
        label_to_id = {label: index for index, label in enumerate(labels)}
        actual_ids = test_target.astype(str).map(label_to_id)
        report = classification_report(
            actual_ids, prediction, labels=range(len(labels)), target_names=labels,
            output_dict=True, zero_division=0,
        )
        pd.DataFrame(report).T.to_csv(TABLES / f"{args.model}_test_classification.csv")
        matrix = confusion_matrix(actual_ids, prediction, labels=range(len(labels)))
        plt.figure(figsize=(8, 6))
        sns.heatmap(matrix, annot=True, fmt="d", xticklabels=labels, yticklabels=labels, cmap="Blues")
        plt.xlabel("Prediksi")
        plt.ylabel("Aktual")
        plt.tight_layout()
        plt.savefig(FIGURES / f"{args.model}_confusion_matrix.png", dpi=180)
        plt.close()
        result = {
            "n_test": int(len(test_target)),
            "accuracy": accuracy_score(actual_ids, prediction),
            "macro_f1": f1_score(actual_ids, prediction, labels=range(len(labels)), average="macro", zero_division=0),
            "persistence_baseline": baseline,
        }
    else:
        result = {
            "n_test": int(len(test_target)),
            "mae": mean_absolute_error(test_target, prediction),
            "rmse": mean_squared_error(test_target, prediction) ** 0.5,
            "r2": r2_score(test_target, prediction),
            "persistence_baseline": baseline,
        }
        pd.DataFrame([result]).to_csv(TABLES / f"{args.model}_test_regression.csv", index=False)
        plt.figure(figsize=(7, 6))
        plt.scatter(test_target, prediction, alpha=0.35)
        plt.xlabel("Aktual max ISPU")
        plt.ylabel("Prediksi max ISPU")
        plt.tight_layout()
        plt.savefig(FIGURES / f"{args.model}_actual_vs_predicted.png", dpi=180)
        plt.close()
    print(result)


if __name__ == "__main__":
    main()
```

### A.19 Penggabungan cuaca — `merge_weather.py` (src/merge_weather.py)

`merge_weather.py` dijalankan setelah download untuk menghasilkan Parquet gabungan dan laporan coverage sebagai audit. Skrip ini bukan prasyarat teknis bagi `prepare_data.py`: `prepare_data.py` membaca `open_meteo_daily.parquet` mentah secara langsung lalu membuat data pasangan dasar dan weather. Alur penuh tetap menjalankan merge sebelum persiapan agar coverage dapat ditinjau.

```python
import pandas as pd

from common import PROCESSED, RAW, TABLES, read_jakarta_files


def main():
    air = read_jakarta_files()
    weather_path = RAW / "open_meteo" / "open_meteo_daily.parquet"
    if not weather_path.exists():
        raise FileNotFoundError(f"Jalankan src/download_weather.py terlebih dahulu: {weather_path}")
    weather = pd.read_parquet(weather_path)
    weather["date"] = pd.to_datetime(weather["date"], errors="coerce").dt.normalize()
    weather["station"] = weather["station"].astype("string").str.strip()
    merged = air.merge(
        weather, on=["station", "date"], how="left", validate="one_to_one"
    )
    merged.to_parquet(PROCESSED / "jakarta_with_weather.parquet", index=False)
    coverage = merged.groupby("station").agg(
        rows=("date", "size"), weather_rows=("temperature_2m_mean", "count")
    ).reset_index()
    coverage["weather_match_pct"] = 100 * coverage["weather_rows"] / coverage["rows"]
    if coverage["weather_rows"].sum() == 0:
        raise ValueError("Tidak ada nama stasiun yang cocok; pastikan station pada configs/stations.csv sama persis dengan data ISPU")
    coverage.to_csv(TABLES / "weather_merge_coverage.csv", index=False)
    print(coverage.to_string(index=False))


if __name__ == "__main__":
    main()
```

`prepare_data.py` akan memakai `open_meteo_daily.parquet` bila file tersedia dan menulis varian processed berakhiran `_weather`; varian dasar tetap dibuat bila cuaca belum diunduh. Data cuaca historis hari `t+1` tidak boleh masuk fitur. Pemisahan dan fitur lag tetap memakai tanggal kalender.

Urutan eksekusi aktual dari root proyek

`download_weather.py` hanya perlu dijalankan bila `data/raw/open_meteo/open_meteo_daily.parquet` belum tersedia atau koordinat/rentang data berubah. `merge_weather.py` membuat Parquet gabungan dan tabel coverage untuk audit. `prepare_data.py` membaca Parquet cuaca mentah secara langsung dan membuat pasangan dasar serta weather dalam satu pemanggilan. Karena itu, untuk menjalankan seluruh eksperimen cuaca, cukup lakukan satu `prepare_data.py` setelah download dan merge. Jika data cuaca belum diunduh tetapi hasil dasar ingin dibuat lebih dulu, `prepare_data.py` boleh dijalankan sebelum download, lalu dijalankan sekali lagi setelah cuaca tersedia. Untuk satu eksekusi penuh yang menyiapkan semua varian, cukup jalankan sekali setelah data cuaca tersedia.

```bash
python -m pip install -r requirements.txt
python src/inspect_raw.py
# Opsional: lewati bila open_meteo_daily.parquet sudah tersedia.
python src/download_weather.py
# Jalankan untuk audit join/coverage cuaca.
python src/merge_weather.py
# Satu kali: membuat base dan weather (bila cuaca tersedia).
python src/prepare_data.py
python src/eda.py

# E0 klasifikasi kategori hari-sama.
python src/train.py --mode same_day --target category

# E1/E2/E3: ulangi 8 varian fitur/cuaca untuk kedua target.
# Variannya: dasar, weather, selected, weather+selected,
# engineered, weather+engineered, engineered+selected,
# weather+engineered+selected.
for target in category max; do
  python src/train.py --mode forecast --target "$target"
  python src/train.py --mode forecast --target "$target" --weather
  python src/train.py --mode forecast --target "$target" --selected
  python src/train.py --mode forecast --target "$target" --weather --selected
  python src/train.py --mode forecast --target "$target" --engineered
  python src/train.py --mode forecast --target "$target" --weather --engineered
  python src/train.py --mode forecast --target "$target" --engineered --selected
  python src/train.py --mode forecast --target "$target" --weather --engineered --selected
done

# Temporal tuning dan expanding windows menggunakan train/validasi saja.
python src/tune.py
python src/rolling_validation.py

# Laporkan seluruh kandidat yang sudah dilatih pada split test yang dibekukan.
for model_file in models/same_day_*.json models/forecast_*.json; do
  [ -e "$model_file" ] || continue
  model="${model_file##*/}"
  python src/evaluate.py --model "${model%.json}"
done

# Analisis grouped test/residual memakai model tuned yang dibuat oleh tune.py.
python src/analyze_test.py
```

`train.py` memanggil `features.py` otomatis dan menyimpan kandidat model temporal serta skor validasi. `features.py` tidak dijalankan sebagai program mandiri. Loop di atas menjalankan semua 8 kombinasi flag untuk target `category` dan `max`. `analyze_test.py` memakai empat model tuned yang dibuat oleh `tune.py`. Hasil aktual tersedia di `reports/hasil_replikasi.md`; kamus kolom ada di `reports/data_dictionary.md`.

### A.20 Pemeriksaan sebelum eksekusi (catatan, bukan script)

Kode di atas telah dijalankan terhadap arsip aktual pada workspace. Audit menemukan 1.728 baris, lima stasiun, dan tanpa duplikat stasiun-hari; cuaca cocok 100% pada semua stasiun. Catatan berikut tetap berlaku untuk peninjauan atau perubahan sumber data:

1. Konfirmasi ejaan kolom Kaggle, pemisah CSV, format tanggal, kemungkinan file tahunan, dan apakah satu stasiun memiliki beberapa baris per hari. Tambahkan alias/aturan agregasi yang dapat dibenarkan, jangan menggabungkan konflik secara diam-diam.
2. Nama stasiun dan koordinat yang digunakan telah dicatat di `configs/stations.csv` dan diverifikasi dari laporan DLH DKI 2024; jika dataset atau stasiun berubah, ulangi verifikasi sebelum mengunduh cuaca.
3. Pastikan split E1 ditetapkan berdasarkan tanggal kalender sebelum training. Untuk target `t+1`, buang/purge baris di ujung train dan validasi bila tanggal label jatuh ke bagian berikutnya. Untuk hasil final, simpan batas train/validasi/test dalam konfigurasi dan gunakan batas identik untuk semua model serta ablation. Kode contoh menggunakan proporsi periode sebagai titik awal.
4. Latih setiap varian dengan label yang sama, baris observasi berpasangan, dan metrik yang sama. Laporkan jumlah baris yang hilang setelah menambah cuaca; jangan membandingkan subset yang berbeda tanpa menjelaskannya.
5. E0 menyimpan indeks holdout acak pada metadata setiap model. Kelas tunggal (bila ada) dipertahankan di train karena tidak dapat di-stratifikasi ke kedua partisi. Evaluasi semua artefak E0 pada indeks holdout yang sama; jangan memilih model berdasarkan hasil holdout.
6. Pemilihan model regresi pada contoh menggunakan MAE validasi; catat kriteria sebelum melihat test.
7. Periksa metrik multi-kelas dan probabilitas kelas sebelum menghitung PR-AUC; metrik ini hanya dilaporkan bila definisi dan agregasi kelasnya jelas.
8. Jalankan evaluasi test sekali setelah model dibekukan. Simpan konfigurasi, versi paket, seed, data dictionary, provenance, dan hasil aktual.

### A.21 EDA — `eda.py` (src/eda.py)

```python
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".matplotlib"))

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from common import FIGURES, POLLUTANTS, PROCESSED, TABLES


def main():
    path = PROCESSED / "jakarta_same_day.parquet"
    if not path.exists():
        raise FileNotFoundError("Jalankan src/prepare_data.py terlebih dahulu")
    data = pd.read_parquet(path)
    data["year"] = data["date"].dt.year
    data.groupby(["year", "category"], dropna=False).size().rename("rows").reset_index().to_csv(
        TABLES / "category_by_year.csv", index=False
    )
    data.groupby("station").agg(
        rows=("date", "size"), first_date=("date", "min"), last_date=("date", "max"),
        category_missing=("category", lambda values: int(values.isna().sum())),
    ).to_csv(TABLES / "eda_by_station.csv")

    labeled = data.dropna(subset=["category"])
    plt.figure(figsize=(9, 5))
    sns.countplot(data=labeled, x="category", order=sorted(labeled["category"].unique()))
    plt.title("Distribusi kategori ISPU hari yang sama")
    plt.xlabel("Kategori ISPU")
    plt.ylabel("Jumlah baris")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(FIGURES / "category_distribution.png", dpi=180)
    plt.close()

    columns = [column for column in POLLUTANTS + ["max"] if column in data]
    monthly = data.groupby(data["date"].dt.to_period("M"))[columns].mean(numeric_only=True)
    ax = monthly.plot(figsize=(12, 6))
    ax.set_title("Rata-rata subindeks ISPU per bulan")
    ax.set_xlabel("Bulan")
    ax.set_ylabel("Subindeks ISPU (unit sesuai dokumentasi)")
    plt.tight_layout()
    plt.savefig(FIGURES / "monthly_subindices.png", dpi=180)
    plt.close()

    missing = data[columns].isna().mean().rename("missing_fraction").rename_axis("feature").reset_index()
    missing.to_csv(TABLES / "pollutant_missingness.csv", index=False)
    print(f"Rows: {len(data):,}; stations: {data.station.nunique()}")
    print(f"Date range: {data.date.min().date()} to {data.date.max().date()}")


if __name__ == "__main__":
    main()
```

### A.22 Penempatan baseline persistensi (kode berada di A.18)

Fungsi `persistence_baseline()` berada di `src/evaluate.py`, tepat sebelum `main()`. Panggil setelah `X_test` dan `y_test` dipilih; contoh A.18 menggunakan indeks `X_test` untuk mengambil `test_rows`, lalu menyimpan hasil baseline ke `reports/tables/`. Dengan begitu, baseline dan model dinilai pada observasi test yang sama. Tidak perlu membuat file script terpisah untuk fungsi ini.

Tambahkan EDA pada urutan eksekusi:

```bash
python src/eda.py
```

### A.23 Catatan konsistensi model dan laporan (catatan, bukan script)

- Bandingkan E0 klasifikasi kategori hari-sama (split acak 80:20) dengan E1/E2 forecasting `t+1` secara terpisah; skor keduanya menjawab pertanyaan berbeda.
- Pada E1/E2, tanggal batas ditentukan dari rentang kalender dan identik lintas stasiun, model, target, ablation, serta varian cuaca.
- Untuk model cuaca, pastikan observasi dan target yang dibandingkan sama. Karena file dasar dan Open-Meteo dapat memiliki missingness berbeda, tampilkan jumlah baris pasangan sebelum/sesudah merge.
- Jangan memasukkan `max`, `critical`, ataupun target-derived metadata sebagai fitur klasifikasi kategori hari-sama. Pastikan lag hanya berisi informasi tanggal lampau.
- Kode lampiran telah disalin dari script implementasi yang dijalankan pada arsip workspace. Jika mengganti dataset atau parameter API, audit ulang skema serta variabel cuaca dan catat perubahan di data dictionary dan konfigurasi eksperimen.


### A.24 Validasi expanding-window — `rolling_validation.py` (src/rolling_validation.py)

Menilai stabilitas model sederhana pada tiga jendela validasi kronologis sebelum periode test final. Setiap fold memakai fitur dan imputasi yang di-fit pada data train fold; pasangan label yang melewati batas kalender dipurge. Script menghasilkan `reports/tables/rolling_validation.csv`.

```python
"""Expanding-window validation on pre-test years only."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer

from common import PROCESSED, TABLES
from features import make_features
from train import SEED

FOLDS = [
    ("fold_2013_2015", "2013-01-01", "2015-01-01"),
    ("fold_2015_2017", "2015-01-01", "2017-01-01"),
    ("fold_2017_2019", "2017-01-01", "2019-01-01"),
]
LABELS = ["BAIK", "SEDANG", "TIDAK SEHAT", "SANGAT TIDAK SEHAT", "BERBAHAYA"]


def build_preprocessor(features):
    categorical = list(features.select_dtypes(include=["object", "string", "category"]).columns)
    numeric = [column for column in features.columns if column not in categorical]
    numeric_pipeline = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
    ])
    category_pipeline = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer([
        ("numeric", numeric_pipeline, numeric),
        ("categorical", category_pipeline, categorical),
    ])


def main():
    rows = []
    for weather in (False, True):
        suffix = "_weather" if weather else ""
        frame = pd.read_parquet(PROCESSED / f"jakarta_forecast_pairs{suffix}.parquet")
        features, category_target, max_target = make_features(
            frame, forecast=True, with_weather=weather, engineered=False
        )
        dates = pd.to_datetime(frame["date"])
        target_dates = pd.to_datetime(frame["target_date"])
        for target_name, target in (("category", category_target), ("max", max_target)):
            keep = target.notna()
            x = features.loc[keep].copy()
            y = target.loc[keep].copy()
            anchor = dates.loc[keep]
            label_date = target_dates.loc[keep]
            for fold, train_end, valid_end in FOLDS:
                train_end, valid_end = pd.Timestamp(train_end), pd.Timestamp(valid_end)
                train_idx = x.index[(anchor < train_end) & (label_date < train_end)]
                valid_idx = x.index[
                    (anchor >= train_end) & (anchor < valid_end) & (label_date < valid_end)
                ]
                if train_idx.empty or valid_idx.empty:
                    continue
                fold_x = x.drop(columns=x.loc[train_idx].columns[x.loc[train_idx].isna().all()])
                preprocessor = build_preprocessor(fold_x)
                if target_name == "category":
                    target_ids = y.astype(str).map({label: i for i, label in enumerate(LABELS)})
                    model = Pipeline([
                        ("preprocess", preprocessor),
                        ("model", LogisticRegression(max_iter=2000, class_weight="balanced")),
                    ])
                    model.fit(fold_x.loc[train_idx], target_ids.loc[train_idx])
                    predicted = model.predict(fold_x.loc[valid_idx])
                    truth = target_ids.loc[valid_idx]
                    score = f1_score(
                        truth, predicted, labels=range(len(LABELS)),
                        average="macro", zero_division=0,
                    )
                    valid_rows = frame.loc[valid_idx]
                    base_valid = valid_rows["target_category"].notna() & valid_rows["category"].notna()
                    persistence = f1_score(
                        valid_rows.loc[base_valid, "target_category"].astype(str),
                        valid_rows.loc[base_valid, "category"].astype(str),
                        labels=LABELS, average="macro", zero_division=0,
                    )
                    rows.append({
                        "weather": weather, "target": target_name, "fold": fold,
                        "train_end_exclusive": train_end.date().isoformat(),
                        "validation_end_exclusive": valid_end.date().isoformat(),
                        "model": "logreg", "n_train": len(train_idx), "n_validation": len(valid_idx),
                        "metric": "macro_f1", "score": score,
                        "persistence_score": persistence,
                    })
                else:
                    for name, estimator in (
                        ("ridge", Ridge()),
                        ("rf", RandomForestRegressor(
                            n_estimators=400, min_samples_leaf=2, n_jobs=-1, random_state=SEED
                        )),
                    ):
                        model = Pipeline([("preprocess", preprocessor), ("model", estimator)])
                        model.fit(fold_x.loc[train_idx], y.loc[train_idx])
                        predicted = model.predict(fold_x.loc[valid_idx])
                        truth = y.loc[valid_idx]
                        valid_rows = frame.loc[valid_idx]
                        baseline_mask = valid_rows["target_max"].notna() & valid_rows["max"].notna()
                        persistence = mean_absolute_error(
                            valid_rows.loc[baseline_mask, "target_max"],
                            valid_rows.loc[baseline_mask, "max"],
                        )
                        rows.append({
                            "weather": weather, "target": target_name, "fold": fold,
                            "train_end_exclusive": train_end.date().isoformat(),
                            "validation_end_exclusive": valid_end.date().isoformat(),
                            "model": name, "n_train": len(train_idx), "n_validation": len(valid_idx),
                            "metric": "mae", "score": mean_absolute_error(truth, predicted),
                            "rmse": mean_squared_error(truth, predicted) ** 0.5,
                            "persistence_score": persistence,
                        })
    output = pd.DataFrame(rows)
    output.to_csv(TABLES / "rolling_validation.csv", index=False)
    print(output.to_string(index=False))


if __name__ == "__main__":
    main()
```

### A.25 Tuning temporal — `tune.py` (src/tune.py)

Menguji grid kecil Logistic Regression/Random Forest dan Ridge/Random Forest pada train dan validasi kronologis. Model terbaik per target/varian di-fit ulang pada train+validasi, disimpan sebagai artefak, dan dievaluasi di test oleh `evaluate.py`. Test tidak dipakai untuk memilih parameter.

```python
"""Tune compact model grids on the frozen temporal validation split only."""
import json
from itertools import product

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error
from sklearn.pipeline import Pipeline

from common import MODELS, PROCESSED, TABLES
from features import make_features
from train import SEED, make_preprocessor, save_model


def candidates(target):
    if target == "category":
        for c in (0.01, 0.1, 1.0, 10.0):
            yield "logreg", {"C": c}, LogisticRegression(
                C=c, max_iter=2000, class_weight="balanced"
            )
        for leaf, depth in product((1, 2, 4), (None, 12)):
            yield "rf", {"min_samples_leaf": leaf, "max_depth": depth}, RandomForestClassifier(
                n_estimators=300, min_samples_leaf=leaf, max_depth=depth,
                class_weight="balanced_subsample", n_jobs=-1, random_state=SEED,
            )
    else:
        for alpha in (0.1, 1.0, 10.0, 100.0, 1000.0):
            yield "ridge", {"alpha": alpha}, Ridge(alpha=alpha)
        for leaf, depth in product((1, 2, 4), (None, 12)):
            yield "rf", {"min_samples_leaf": leaf, "max_depth": depth}, RandomForestRegressor(
                n_estimators=300, min_samples_leaf=leaf, max_depth=depth,
                n_jobs=-1, random_state=SEED,
            )


def main():
    all_scores=[]
    for weather in (False, True):
        suffix="_weather" if weather else ""
        frame=pd.read_parquet(PROCESSED/f"jakarta_forecast_pairs{suffix}.parquet")
        features, category_target, max_target=make_features(
            frame, forecast=True, with_weather=weather, engineered=False
        )
        dates=pd.to_datetime(frame.date)
        target_dates=pd.to_datetime(frame.target_date)
        calendar=sorted(dates.dropna().unique())
        train_end=calendar[int(len(calendar)*0.70)]
        valid_end=calendar[int(len(calendar)*0.85)]
        for target_name,target in (("category",category_target),("max",max_target)):
            keep=target.notna()
            X=features.loc[keep].copy(); y=target.loc[keep].copy()
            anchor=dates.loc[keep]; label_date=target_dates.loc[keep]
            train_idx=X.index[(anchor<train_end)&(label_date<train_end)]
            valid_idx=X.index[(anchor>=train_end)&(anchor<valid_end)&(label_date<valid_end)]
            pretest_idx=X.index[(anchor<valid_end)&(label_date<valid_end)]
            X=X.drop(columns=X.loc[train_idx].columns[X.loc[train_idx].isna().all()])
            prep=make_preprocessor(X)
            if target_name=="category":
                labels=sorted(y.astype(str).unique())
                mapping={label:i for i,label in enumerate(labels)}
                y_encoded=y.astype(str).map(mapping)
                scorer=lambda truth,pred:f1_score(
                    truth,pred,labels=range(len(labels)),average="macro",zero_division=0
                )
            else:
                labels=None; y_encoded=y
                scorer=lambda truth,pred:-mean_absolute_error(truth,pred)
            best=None
            for model_name,params,estimator in candidates(target_name):
                pipeline=Pipeline([("preprocess",prep),("model",estimator)])
                pipeline.fit(X.loc[train_idx],y_encoded.loc[train_idx])
                pred=pipeline.predict(X.loc[valid_idx])
                score=float(scorer(y_encoded.loc[valid_idx],pred))
                row={"weather":weather,"target":target_name,"model":model_name,
                     "params":json.dumps(params,sort_keys=True),
                     "validation_macro_f1" if target_name=="category" else "negative_validation_mae":score}
                all_scores.append(row)
                if best is None or score>best["score"]:
                    best={"name":model_name,"params":params,"estimator":estimator,"score":score}
            final=Pipeline([("preprocess",prep),("model",best["estimator"])])
            final.fit(X.loc[pretest_idx],y_encoded.loc[pretest_idx])
            tag=f"forecast_{target_name}_{'weather' if weather else 'no_weather'}_base_tuned_{best['name']}"
            save_model(final,tag,{
                "mode":"forecast","target":target_name,"weather":weather,
                "engineered":False,"selected":False,"seed":SEED,
                "selected_model":f"tuned_{best['name']}","model":f"tuned_{best['name']}",
                "tuned_params":best["params"],"validation_score":best["score"],
                "category_labels":labels,"feature_columns":list(X.columns),
                "train_end_exclusive":pd.Timestamp(train_end).date().isoformat(),
                "validation_start":pd.Timestamp(train_end).date().isoformat(),
                "test_start":pd.Timestamp(valid_end).date().isoformat(),
            })
            print(f"weather={weather} target={target_name} selected={best['name']} params={best['params']} score={best['score']:.4f} tag={tag}")
    score_frame=pd.DataFrame(all_scores)
    score_frame.to_csv(TABLES/"temporal_tuning_validation.csv",index=False)


if __name__=="__main__":
    main()
```


### A.26 Analisis kelompok dan residual test — `analyze_test.py` (src/analyze_test.py)

Menggunakan empat model yang dipilih dan dituning pada validasi (kategori/max, cuaca/tanpa cuaca) untuk menghasilkan prediksi per baris test, metrik per stasiun dan bulan, residual regresi, serta daftar kejadian kategori/`max` berisiko tinggi. Script tidak mengubah pilihan model.

```python
"""Create grouped metrics and residuals for the validation-selected final models."""
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".matplotlib"))

import matplotlib.pyplot as plt
import pandas as pd
from joblib import load
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error

from common import FIGURES, MODELS, PROCESSED, TABLES
from features import make_features

FINAL_MODELS = [
    "forecast_category_no_weather_base_tuned_logreg",
    "forecast_category_weather_base_tuned_logreg",
    "forecast_max_no_weather_base_tuned_ridge",
    "forecast_max_weather_base_tuned_ridge",
]
CATEGORY_LABELS = ["BAIK", "SEDANG", "TIDAK SEHAT", "SANGAT TIDAK SEHAT", "BERBAHAYA"]


def main():
    category_details = []
    max_details = []
    for tag in FINAL_MODELS:
        metadata = json.loads((MODELS / f"{tag}.json").read_text(encoding="utf-8"))
        suffix = "_weather" if metadata["weather"] else ""
        frame = pd.read_parquet(PROCESSED / f"jakarta_forecast_pairs{suffix}.parquet")
        features, category_target, max_target = make_features(
            frame, forecast=True, with_weather=metadata["weather"], engineered=False
        )
        features = features.reindex(columns=metadata["feature_columns"])
        target = category_target if metadata["target"] == "category" else max_target
        valid = target.notna()
        features = features.loc[valid]
        target = target.loc[valid]
        test_mask = pd.to_datetime(frame.loc[valid, "date"]) >= pd.Timestamp(metadata["test_start"])
        X_test = features.loc[test_mask]
        y_test = target.loc[test_mask]
        rows = frame.loc[X_test.index, ["station", "date", "target_date", "category", "target_category", "max", "target_max"]].copy()
        model = load(MODELS / f"{tag}.joblib")
        prediction = model.predict(X_test)
        if metadata["target"] == "category":
            labels = metadata.get("category_labels") or CATEGORY_LABELS
            reverse = {i: label for i, label in enumerate(labels)}
            rows["actual_category"] = y_test.astype(str).to_numpy()
            rows["predicted_category"] = pd.Series(prediction, index=rows.index).map(reverse).to_numpy()
            rows["correct"] = rows.actual_category == rows.predicted_category
            rows["model"] = tag
            rows["weather"] = metadata["weather"]
            category_details.append(rows[["model", "weather", "station", "date", "target_date", "actual_category", "predicted_category", "correct"]])
        else:
            rows["actual_max"] = pd.to_numeric(y_test).to_numpy()
            rows["predicted_max"] = pd.to_numeric(prediction)
            rows["residual"] = rows.actual_max - rows.predicted_max
            rows["absolute_error"] = rows.residual.abs()
            rows["model"] = tag
            rows["weather"] = metadata["weather"]
            max_details.append(rows[["model", "weather", "station", "date", "target_date", "actual_max", "predicted_max", "residual", "absolute_error"]])

    category = pd.concat(category_details, ignore_index=True)
    regression = pd.concat(max_details, ignore_index=True)
    category.to_csv(TABLES / "test_category_predictions.csv", index=False)
    regression.to_csv(TABLES / "test_max_predictions_residuals.csv", index=False)

    station_rows = []
    month_rows = []
    for data, group_col, result in ((category, "station", "category"),
                                    (category.assign(month=pd.to_datetime(category.target_date).dt.to_period("M").astype(str)), "month", "category")):
        for (model, weather, group), subset in data.groupby(["model", "weather", group_col], dropna=False):
            station_rows.append({
                "target": result, "model": model, "weather": weather, "group_type": group_col,
                "group": str(group), "n": len(subset),
                "accuracy": accuracy_score(subset.actual_category, subset.predicted_category),
                "macro_f1": f1_score(subset.actual_category, subset.predicted_category,
                                      labels=CATEGORY_LABELS, average="macro", zero_division=0),
            })
    for group_col, source in (("station", regression),
                              ("month", regression.assign(month=pd.to_datetime(regression.target_date).dt.to_period("M").astype(str)))):
        for (model, weather, group), subset in source.groupby(["model", "weather", group_col], dropna=False):
            station_rows.append({
                "target": "max", "model": model, "weather": weather, "group_type": group_col,
                "group": str(group), "n": len(subset),
                "mae": mean_absolute_error(subset.actual_max, subset.predicted_max),
                "rmse": mean_squared_error(subset.actual_max, subset.predicted_max) ** 0.5,
                "mean_residual": subset.residual.mean(),
            })
    grouped = pd.DataFrame(station_rows)
    grouped.to_csv(TABLES / "test_metrics_by_station_month.csv", index=False)

    category[category.actual_category.isin(["SANGAT TIDAK SEHAT", "BERBAHAYA"])].to_csv(
        TABLES / "test_high_risk_category_errors.csv", index=False
    )
    high_pollution = regression[regression.actual_max >= 201].copy()
    high_pollution.to_csv(TABLES / "test_high_pollution_max_errors.csv", index=False)
    counts = {
        "test_rows_category": len(category),
        "test_actual_very_unhealthy_or_hazardous": int(category.actual_category.isin(["SANGAT TIDAK SEHAT", "BERBAHAYA"]).sum()),
        "test_rows_max": len(regression),
        "test_max_at_least_201": int((regression.actual_max >= 201).sum()),
        "test_max_at_least_301": int((regression.actual_max >= 301).sum()),
    }
    (TABLES / "test_error_analysis_counts.json").write_text(json.dumps(counts, indent=2), encoding="utf-8")

    for (model, weather), subset in regression.groupby(["model", "weather"]):
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.axhline(0, color="black", linewidth=1)
        ax.scatter(pd.to_datetime(subset.target_date), subset.residual, alpha=0.65)
        ax.set_title(f"Residual max t+1 — {'weather' if weather else 'no weather'}")
        ax.set_xlabel("Tanggal target")
        ax.set_ylabel("Aktual − prediksi max ISPU")
        fig.tight_layout()
        fig.savefig(FIGURES / f"{model}_residuals_by_time.png", dpi=180)
        plt.close(fig)
    print(json.dumps(counts, indent=2))
    print(f"Saved grouped metrics: {TABLES / 'test_metrics_by_station_month.csv'}")


if __name__ == "__main__":
    main()
```
