# Koordinat stasiun

Koordinat untuk lima SPKU DKI di `stations.csv` disalin dari Tabel 1, *Laporan Akhir: Kegiatan Pemantauan Kualitas Udara Provinsi DKI Jakarta Tahun 2024*, yang diterbitkan Dinas Lingkungan Hidup Provinsi DKI Jakarta. Tabel tersebut mencantumkan bujur timur dan lintang selatan; kolom file CSV disusun sebagai latitude lalu longitude.

Sumber: https://dev.dinaslhdki.id/uploads/images/galery/udara-2024-la_20250702130046.pdf (halaman PDF 24; Tabel 1).

Nama stasiun di CSV mengikuti ejaan data Kaggle supaya join stasiun cocok. Nilai koordinat tetap merupakan lokasi referensi stasiun; ERA5 memberikan reanalisis pada grid cuaca, bukan pengukuran di sensor SPKU.
