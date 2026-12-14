# Fase 9.19 — Foto iPhone 17 Pro dan CLIP

## Metode

Eksperimen riset lokal nonkomersial. Lihat [perintah reproduksi](../README.md#fase-919--kamera-ponsel-dan-clip). Salinan lokal menyimpan URL sumber dan metadata lisensi. Sumber daring dapat berubah. Kelas AI mengikuti label OpenFake.

- [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Taken_with_iPhone_17_Pro) menyediakan JPEG dari beragam ponsel. Skrip memeriksa SHA-1, EXIF Model, batas dimensi dan lisensi Commons. Dari 166 JPEG termasuk 39 iPhone 17 Pro, empat tersisih saat memisahkan atribusi. Model iPhone diperiksa secara persis. Nama kategori perangkat lain dapat berbeda dari model di EXIF. Atribusi yang sama dikelompokkan menurut teks yang dinormalisasi. Nama berbeda mungkin merujuk ke orang yang sama.
- Dari [HDR+ Google, Hasinoff dkk.](https://www.hdrplusdata.org/dataset.html), 975 JPEG berlisensi CC BY-SA diambil berdasarkan ukuran terkecil setelah menyingkirkan tanggal pengambilan yang dipakai fase 9.11. MD5 dibandingkan dengan katalog. Pemilihan berdasarkan ukuran berpotensi mengubah distribusi detail gambar. Banyak contoh berasal dari Nexus dan Pixel generasi lama.
- Pemeriksaan memakai SHA-256 sumber dan piksel, serta dHash dengan jarak Hamming maksimal lima terhadap indeks lama dan foto baru. Kemiripan adegan atau pemrosesan sebelumnya masih mungkin luput. EXIF tidak menjamin asal gambar.
- Pada [CLIP ViT-B/32](https://github.com/openai/CLIP/blob/main/clip/clip.py), SHA-256 checkpoint diperiksa sebelum memuat ekstraktor visual beku. JPEG memakai dekode draft Pillow, koreksi orientasi, potongan tengah 224 piksel dan normalisasi CLIP. Vektor 512 dimensi dinormalisasi L2. StandardScaler dan regresi logistik alpha 100 berbobot kelas seimbang dilatih hanya pada data latih. Ambang margin tetap nol. Dua kandidat memakai 5.000 tambahan fase 9.17 sebagai dasar, bukan seluruh gabungan lama. Kandidat kedua mendapat tambahan foto ponsel. Perbandingan keduanya mengukur efek tambahan data pada CLIP.
- Kelompok iPhone 17 Pro hanya berisi referensi foto, sehingga hanya mengukur positif palsu. Pembagian mencadangkan semua kelompok atribusi kecuali yang terbesar untuk validasi. Validasi lain memakai ulang 32 foto ponsel dan 23 gambar AI fase 9.15. Model 9.14, 9.16 dan 9.18 menggunakan pelatihan berbeda. Semua hasil mengukur klasifikator visual tunggal tanpa keputusan website, pemeriksaan asal atau C2PA.
- Kecerahan memakai rerata luminans hasil konversi abu-abu Pillow dalam rentang 0–255. Kelompok gelap di bawah 85, sedang 85–169, terang mulai 170. Kelompok ISO dipisah pada 400. Kedua indikator ini tidak mengukur pencahayaan lokasi secara langsung.

## Hasil

Dari 1.141 berkas awal, empat dikeluarkan berdasarkan atribusi dan 46 karena sumber berulang atau kemiripan. Terpilih 1.068 foto latih baru (929 HDR+, 139 Commons termasuk 16 iPhone 17 Pro dari satu atribusi) dan 23 foto validasi iPhone 17 Pro dari delapan atribusi lain. CLIP dasar memakai 2.500 referensi dan 2.500 AI. CLIP ponsel memakai 3.568 referensi dan 2.500 AI.

|Klasifikator|iPhone 17 Pro salah AI /23|Ponsel 9.15 salah AI /32|AI terdeteksi /23|Benar 9.15 /55|
|---|---:|---:|---:|---:|
|9.14|8|8|21|45|
|9.16|5|5|20|47|
|9.18 augmentasi|7|9|21|44|
|CLIP dasar|4|6|20|46|
|CLIP ponsel|4|3|20|49|

CLIP ponsel dan dasar menghasilkan label identik pada semua 23 iPhone 17 Pro. Empat kesalahan berasal dari tiga atribusi. Seluruhnya berada pada ISO ≥400 (4/8), dibandingkan 0/15 di bawah 400. Dua gambar gelap benar, empat dari 21 gambar sedang salah, tanpa gambar kelompok terang. Belum ada dasar untuk menetapkan aturan ISO atau menyimpulkan penyebab kesalahan.

Pada 9.15, positif palsu CLIP ponsel per delapan foto adalah Pixel 6 dua, Galaxy S20 FE satu, Galaxy S23 Ultra nol dan iPhone 11 nol. Tiga gambar AI yang terlewat berlabel ideogram-3.0, flux.2-dev dan sdxl-realvis-v5. Jumlah per generator terlalu kecil untuk klaim umum.

Target riset 95% akurasi dan recall AI serta maksimal 3% positif palsu belum tercapai. CLIP ponsel mencapai 89,09% akurasi, 86,96% recall AI dan 9,38% positif palsu pada 9.15. Positif palsu iPhone 17 Pro 17,39%. Pertahankan sebagai eksperimen. Uji lanjutan perlu perangkat, fotografer, ISO dan paparan cahaya yang lebih beragam. Tiga foto pengguna belum diuji. JPEG publik tidak mencakup HEIC asli. Tidak ada pengujian akhir, perubahan aplikasi, kalibrasi atau dukungan video.

SHA-256 manifest lokal cdc8339bf076d5a214c678f1f52ff35b1a6dc70e4e0b3a6cdf0ac93946a9d921. SHA-256 report.json b56964596134594d198d83c9f87b874de9e1a151671447ce3f15c270da6d98f4.
