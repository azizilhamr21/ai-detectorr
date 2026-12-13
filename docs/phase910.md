# Fase 9.10 – Transfer learning pada foto

## Data dan metode

Riset lokal nonkomersial menggunakan [OpenFake](https://huggingface.co/datasets/ComplexDataLab/OpenFake). Dari 2.600 baris awal core/train, 2.213 gambar berhasil disimpan (475.111.621 byte). Empat halaman kosong berhasil diambil ulang dalam kelompok 25 baris. Batas ukuran, ketersediaan dan urutan layanan dapat memengaruhi distribusi sampel. Hanya sembilan hash unduhan cocok dengan hash sumber. Hasil berlaku pada salinan penampil.

Skrip mendaftarkan [48 gambar validasi](phase99.md) terlebih dahulu. Pemeriksaan ID, hash sumber, hash berkas, piksel RGB dan dHash dengan jarak Hamming maksimal lima bit menyisihkan enam gambar latih. Pemeriksaan ini belum menjamin pemisahan berdasarkan subjek atau prompt. Label real mengikuti LAION dan Pexels, tanpa konfirmasi kamera. Sebagian gambar sintetis berupa ilustrasi. Tidak ada akses ke core/test.

Data latih mencakup 961 referensi dan 1.246 gambar AI. Setiap gambar memiliki versi penampil dan JPEG kualitas 80 pada partisi yang sama. Ekstraktor EfficientNet-B0 beku mengambil statistik tekstur pada dua skala menggunakan PyTorch dan CUDA. StandardScaler dan regresi logistik dengan bobot kelas seimbang serta C=0,01 dilatih hanya pada 4.414 vektor latih. Bobot dasar diperiksa dengan SHA-256. Reproduksi mengikuti [README](../README.md).

Angka validasi bersifat eksploratif karena 48 gambar tersebut telah digunakan untuk membandingkan model sebelumnya. Dua versi gambar berkorelasi. Skor belum dikalibrasi. Sebelum penggunaan di aplikasi, perlukan evaluasi terpisah pada foto ponsel terkonfirmasi dan generator baru serta pemeriksaan regresi CIFAKE.

## Perbandingan pada sampel yang sama

|Model|Benar|AI terdeteksi|Referensi salah ditandai AI|
|---|---:|---:|---:|
|CNN|24/48|3/24|3/24|
|Tekstur fase 9.6|25/48|15/24|14/24|
|Kandidat fase 9.10|34/48|17/24|7/24|
|Kandidat setelah JPEG 80|33/48|18/24|9/24|

Data latih mencakup 68 label generator. Kandidat menambah 14 deteksi AI dibanding CNN sekaligus menambah empat positif palsu. Tiga dari enam Pexels dan empat dari 18 LAION salah ditandai. Setelah kompresi jumlah kesalahan LAION naik menjadi enam. Sampel belum memenuhi target riset. CNN tetap aktif.

- SHA-256 manifest 796de2e3f53f06f968501b6faf2664e45d63ebb7f574dbaab506d9906924498e
- SHA-256 head.npz cc4c254f2da95932310e7da1c69f301996fadbd478ee606d04e33c054c0e6b87
