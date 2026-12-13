# Fase 9.13 – Sampel tambahan untuk pelatihan foto

Pada 13 Desember 2026, sebanyak 23 JPEG dari [Wikimedia Commons](https://commons.wikimedia.org/) lolos pemeriksaan. Ada 14 nilai atribusi berbeda. Jumlah ini belum memastikan banyaknya fotografer unik.

|Perangkat|Foto diterima|
|---|---:|
|Nikon D7000|8|
|Canon EOS 600D|7|
|Google Pixel 7|7|
|iPhone 13|1|
|Samsung Galaxy S21|0|

Pengambilan memilih JPEG kecil lebih dulu dari maksimal empat halaman kategori per perangkat, sisi pendek minimal 800 piksel, maksimal delapan foto per perangkat. Tidak ada sampel Galaxy S21 yang diterima. Penyebab spesifik tidak dicatat. Pemilihan ini cenderung mengutamakan berkas terkompresi. EXIF dan kategori mendukung label referensi tetapi tidak membuktikan keaslian atau riwayat edit.

Skrip memeriksa SHA-1 Commons, SHA-256 lokal, model EXIF dan lisensi. Halaman sumber, atribusi dan informasi lisensi disimpan per foto. Ikuti ketentuan tiap berkas jika menggunakannya kembali. Gambar dan metadata lokal dikecualikan dari Git.

Manifest dasar [fase 9.12](phase912.md) diverifikasi sebelum membaca cache lokal tepercaya. Sebanyak 10.497 entri lama dan sampel baru dibandingkan berdasarkan hash berkas, hash piksel RGB dan dHash dengan jarak Hamming maksimal lima bit. URL dan teks atribusi juga dibandingkan dengan koleksi ponsel Commons lama. Seluruh 23 JPEG lolos. Pemeriksaan belum menjamin pemisahan subjek, lokasi atau fotografer lintas sumber.

SHA-256 manifest tambahan khusus latih adalah `1246f68c62f3342911a6a7c9d7ec603184d9aff8caec6272f9ba19d2fb5266f3`. Lihat [petunjuk reproduksi](../README.md#fase-913---sampel-foto-latih). Data lama tetap terpisah. Belum ada pelatihan atau akses uji akhir. Tambahan delapan foto ponsel masih kecil dibanding 4.297 referensi latih lama. Perlu memperbanyak perangkat dan pembuat sebelum menarik kesimpulan mengenai perubahan positif palsu.

## Perluasan ponsel 13 Desember 2026

Opsi --phones menambah 37 JPEG. Kode model EXIF dicocokkan dengan daftar per perangkat. Seluruh 37 lolos pemeriksaan yang sama terhadap koleksi lama dan antarfoto.

|Perangkat|Tambahan|
|---|---:|
|Samsung Galaxy A52|8|
|Samsung Galaxy S10|8|
|Huawei P30 Pro|8|
|Xiaomi Mi 9|7|
|OnePlus 6|6|

Manifest kumulatif memiliki SHA-256 `c301b8a9f98f89b2fadbbc8231ee415348e15f1357d658cef6f2770fabc6385a`. Gunakan hanya manifest ini untuk keseluruhan sampel. Seluruh 23 entri lama sudah termasuk dan identik. Semua 60 entri berlabel referensi dan khusus latih, terdiri dari 45 foto ponsel serta 15 foto kamera. Ada sembilan model perangkat dan 31 nilai atribusi, dengan maksimal delapan foto untuk satu nilai atribusi. Sampel masih kecil dan tidak merata. Pengaruh terhadap kesalahan deteksi belum diukur.
