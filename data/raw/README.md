# Data mentah

Sumber yang ditetapkan: [Kaggle Air Quality Index in Jakarta (2010–2021), senadu34](https://www.kaggle.com/datasets/senadu34/air-quality-index-in-jakarta-2010-2021). Arsip yang tersedia di workspace bernama `archive.zip` dan berisi file gabungan `ispu_dki_all.csv` serta lima file per stasiun. Loader memakai file gabungan saja untuk menghindari data ganda.

Tanggal unduh dan ketentuan/lisensi Kaggle tidak tercatat pada arsip workspace ini; lengkapi provenance tersebut dari halaman Kaggle sebelum publikasi. Arsip sumber tidak diedit. Pipeline memfilter tanggal ke 2010-01-01–2021-12-31 sesuai cakupan proyek, walaupun arsip dapat memuat data setelah periode itu.

Metadata arsip pada workspace (dicatat 1 Desember 2026): ukuran 365.681 byte; SHA-256 `6691dcaa030a6a356efc3870b59f343a6bc5da7d90a2105fe1913216c240341b`. Waktu modifikasi file lokal tercatat 2026-12-01 06:35:55 +0700, tetapi ini bukan bukti tanggal unduh dari Kaggle. Halaman Kaggle yang terbuka tidak menampilkan lisensi/ketentuan yang dapat dibaca oleh tool; lisensi tetap perlu diperiksa pada halaman dataset sebelum distribusi ulang.

Kamus kolom dan pemetaan nama normalisasi ada di `reports/data_dictionary.md`. Metadata resmi dataset ISPU DKI tersedia di [data.go.id](https://data.go.id/dataset/dataset/data-indeks-standar-pencemar-udara-ispu-di-provinsi-dki-jakarta).
