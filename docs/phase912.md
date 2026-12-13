# Fase 9.12 – Perbandingan arsitektur foto

## Sumber dan pemisahan data

Eksperimen lokal nonkomersial memakai 2.207 gambar latih fase 9.10 serta salinan tambahan dari [OpenFake core/train](https://huggingface.co/datasets/ComplexDataLab/OpenFake), mulai dari offset 2600. Urutan, ketersediaan gambar dan batas ukuran memengaruhi komposisi. Label mengikuti penyedia. Sebagian gambar sintetis berupa ilustrasi. Partisi uji resmi tidak dibuka.

Set regresi terdiri dari 48 gambar OpenFake fase 9.9 serta 29 JPEG validasi [HDR+](https://www.hdrplusdata.org/dataset.html) fase 9.11. Sebanyak 30 foto pengembangan HDR+ tetap dicadangkan. Indeks 18 tetap dikecualikan seperti fase sebelumnya.

Sampel tambahan berasal dari kategori [iPhone 15 Pro](https://commons.wikimedia.org/wiki/Category:Taken_with_iPhone_15_Pro) dan [Google Pixel 8](https://commons.wikimedia.org/wiki/Category:Taken_with_Google_Pixel_8) di Wikimedia Commons. Model kamera diperiksa lewat EXIF. Skrip memeriksa SHA-1 yang diterbitkan Commons dan menyimpan URL halaman berkas, atribusi, lisensi serta SHA-256 secara lokal. Untuk 14 berkas MPO iPhone, hanya gambar utama yang dikonversi ke RGB lalu PNG dalam memori. Jalur unggah aplikasi tetap menolak format yang tidak didukung. EXIF tidak memastikan riwayat penyuntingan. Foto yang diambil berurutan dapat memperlihatkan subjek serupa.

Skrip menyaring ID sumber, hash berkas, piksel RGB dan dHash dengan jarak Hamming maksimal lima bit. Foto Commons yang mirip data lama dikeluarkan dari evaluasi. Data latih tambahan diperiksa setelah seluruh set evaluasi terdaftar. Pemeriksaan ini belum menjamin pemisahan berdasarkan lokasi, subjek, pembuat atau prompt. Gambar asli dan versi JPEG kualitas 80 dihitung terpisah pada kelompok yang sama.

## Metode

Ekstraktor PyTorch menggunakan bobot beku yang diverifikasi dengan SHA-256. EfficientNet-B0 menghasilkan statistik tekstur dua skala. ConvNeXt-Tiny menghasilkan representasi dari potongan tengah 224 piksel. Kandidat ketiga menggabungkan kedua vektor. Setiap kandidat menggunakan StandardScaler dan regresi logistik berbobot kelas seimbang dengan alpha 100, dilatih hanya pada versi penampil. Label AI diberikan saat margin lebih besar dari nol. Tidak ada penyetelan pada hasil validasi.

Kandidat fase 9.10 menjadi pembanding dengan ambang awal. Model tersebut juga dilatih memakai augmentasi JPEG. Perubahan data latih dan augmentasi membuat perbandingan terhadap fase sebelumnya tidak dapat mengisolasi pengaruh jumlah data. Perbandingan antar ketiga kandidat baru menggunakan data dan aturan pelatihan yang sama.

## Hasil lokal

Dari 8.262 entri tambahan terdapat 8.259 berkas unik menurut SHA-256. Setelah penyaringan, 105 berkas lagi dikeluarkan. Sebanyak 8.154 gambar tambahan dan 2.207 gambar lama menghasilkan 10.361 gambar latih, terdiri dari 6.064 sintetis dari 74 label generator dan 4.297 referensi. Satu foto Pixel tersaring. Tidak ada foto Commons atau HDR+ dalam pelatihan.

Tabel menunjukkan jumlah gambar sebelum kompresi ulang. Kolom salah AI menghitung referensi yang keliru ditandai AI.

|Kandidat|OpenFake benar /48|AI terdeteksi /24|OpenFake salah AI /24|HDR+ salah AI /29|iPhone salah AI /15|Pixel salah AI /14|
|---|---:|---:|---:|---:|---:|---:|
|Fase 9.10|34|17|7|9|5|3|
|Tekstur|38|21|7|4|3|2|
|ConvNeXt|36|19|7|6|2|3|
|Gabungan|41|22|5|3|3|3|

Setelah JPEG kualitas 80, pembanding fase 9.10 benar 33/48 dengan 18/24 AI terdeteksi dan 9/24 positif palsu OpenFake. Kandidat tekstur menghasilkan dua positif palsu iPhone. Semua hitungan lainnya tetap sama. Kesamaan jumlah belum menjamin kesamaan label per gambar.

Gabungan mencapai akurasi 85,42% dan recall AI 91,67% pada set regresi OpenFake. Positif palsu masih 20,83% di OpenFake dan 20,69% pada ponsel modern. Kandidat tekstur dan ConvNeXt masing-masing salah menandai lima dari 29 foto ponsel modern. Tidak ada kandidat yang memenuhi seluruh target. CNN bawaan tidak diganti. Prioritas berikutnya adalah memperluas data latih foto nyata dengan keragaman perangkat dan pembuat, lalu menilai pada set independen yang belum dipakai untuk pemilihan model.

Manifest lokal memiliki SHA-256 `7f44860d12b4ccd4d00798d505b8cb4f2ffbbe31cb292e500747f0d0d18db641`. Ketiga berkas bobot telah diperiksa terhadap hash di report.json. Prediksi ini khusus validasi lokal, belum dikalibrasi untuk penggunaan umum.
