# Fase 9.11 – Validasi foto ponsel

Sumber data adalah [HDR+ Burst Photography Dataset](https://www.hdrplusdata.org/dataset.html), Samuel W. Hasinoff dan rekan, Google, CC BY-SA. Foto diambil dengan kamera Android Nexus dan Pixel, lalu diproses ulang di desktop. Sampel didominasi Nexus 6 dan Nexus 5 menurut EXIF (46 dari 60). Sampel ini belum mewakili ponsel modern, iPhone atau aplikasi pesan.

Di subset kurasi results_20171023, urutkan final.jpg berukuran maksimal 10 MiB menurut SHA-256 nama objek. Ambil 60 pertama, periksa ukuran dan MD5 penyedia, lalu simpan SHA-256 lokal. Manifest e1c874099a5ee8dda63d8d56370625e9a7dad6e60ebb12051b22c84d4d511a65. Tidak ada gambar yang dipublikasikan ulang.

Saring jarak Hamming dHash maksimal lima bit terhadap foto sebelumnya dan 2.255 gambar OpenFake fase 9.10. Foto indeks 18 (mulai dari nol) dikeluarkan karena mirip OpenFake. Kemiripan tidak membuktikan duplikasi. Ambil 30 pertama yang lolos untuk pengembangan dan 29 sisanya untuk validasi. Gunakan JPEG dari penyedia dan kompresi ulang kualitas 80. Kedua versi tetap satu kelompok.

Pada kandidat beku fase 9.10, pilih nilai terbesar dari nol dan margin tertinggi kedua pada masing-masing versi pengembangan. Prediksi AI bila margin melebihi ambang. Aturan ini membatasi kesalahan pengembangan menjadi maksimal satu per versi. Ambang terpilih 1,946909 adalah margin klasifikasi, bukan persentase.

|Kelompok|Awal|Ambang baru|Awal JPEG 80|Ambang baru JPEG 80|
|---|---:|---:|---:|---:|
|Ponsel pengembangan salah ditandai AI|8/30|1/30|8/30|1/30|
|Ponsel validasi salah ditandai AI|9/29|2/29|9/29|2/29|
|Referensi OpenFake salah ditandai AI|7/24|1/24|9/24|1/24|
|AI OpenFake terdeteksi|17/24|11/24|18/24|11/24|

Pada OpenFake, jumlah prediksi benar tetap 34/48 untuk salinan penampil dan naik dari 33 ke 34/48 untuk JPEG 80. OpenFake ini set regresi yang sudah pernah digunakan. Tidak ada akses ke uji akhir. Positif palsu ponsel 6,9% dan recall AI 45,8% belum memenuhi target 5% dan 90%. Ambang tidak diterapkan. Prioritas berikutnya adalah memperbaiki pemisahan kelas lewat data latih lintas perangkat dan generator, dengan set validasi ini tetap di luar pelatihan.
