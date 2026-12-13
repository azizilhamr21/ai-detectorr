# Fase 9.14 – Dampak 60 foto tambahan

Eksperimen lokal nonkomersial 13 Desember 2026 membandingkan tiga klasifikator dari [fase 9.12](phase912.md) dengan versi yang dilatih menggunakan [sampel kumulatif 9.13](phase913.md). Hasil dasar direproduksi dari bobot terverifikasi dan cocok dengan hitungan laporan lama untuk setiap kelompok dan versi JPEG.

## Metode

Data latih bertambah dari 10.361 menjadi 10.421 gambar, terdiri dari 6.064 sintetis dan 4.357 referensi. Sebanyak 45 foto ponsel dan 15 foto kamera baru hanya masuk pelatihan. Fitur lama memakai cache lokal tepercaya. Ekstraksi tambahan memakai EfficientNet-B0 dan ConvNeXt-Tiny beku pada GTX 1650 Ti. StandardScaler dan regresi logistik dengan alpha 100 dan bobot kelas seimbang dihitung ulang dari data latih. Ambang margin tetap lebih besar dari nol untuk AI.

Validasi berpasangan menggunakan 48 gambar OpenFake, 29 foto HDR+ dan 29 foto Commons dari iPhone 15 Pro serta Pixel 8. Sebanyak 30 foto pengembangan tetap terpisah. JPEG kualitas 80 memakai gambar sumber yang sama dan dihitung terpisah. Partisi uji akhir tidak dibuka.

## Hasil

Angka kiri menunjukkan fase 9.12 dan angka kanan fase 9.14. Kolom salah AI menghitung foto referensi yang keliru ditandai AI.

|Kandidat|OpenFake benar /48|AI terdeteksi /24|OpenFake salah AI /24|HDR+ salah AI /29|Ponsel modern salah AI /29|
|---|---:|---:|---:|---:|---:|
|Tekstur|38 → 38|21 → 21|7 → 7|4 → 4|5 → 5|
|ConvNeXt|36 → 36|19 → 19|7 → 7|6 → 6|5 → 4|
|Gabungan|41 → 43|22 → 22|5 → 3|3 → 2|6 → 5|

Gabungan memperbaiki dua referensi OpenFake, satu HDR+ dan satu Pixel 8 tanpa kesalahan baru pada 106 gambar sebelum kompresi ulang. Masih ada 3/15 kesalahan iPhone dan 2/14 Pixel. Setelah kompresi, gabungan benar 42/48 di OpenFake, mendeteksi 22/24 AI dan salah menandai 4/24 referensi, 1/29 HDR+ serta 5/29 ponsel modern. Tekstur setelah kompresi benar 38/48 dengan 3 kesalahan HDR+ dan 4 ponsel modern. Hitungan ConvNeXt tetap sama setelah kompresi.

Akurasi gabungan 89,58% masih di bawah 90%. Recall AI 91,67% mencapai target. Positif palsu OpenFake 12,50%, HDR+ 6,90% serta ponsel modern 17,24% melampaui batas 5%. ConvNeXt lebih sedikit salah menandai ponsel modern tetapi melewatkan lima gambar AI. Tidak ada kandidat yang memenuhi seluruh target.

Validasi kecil ini sudah dipakai pada fase sebelumnya. Perubahan beberapa gambar belum memastikan peningkatan pada perangkat dan generator baru. Perlu validasi independen. Skor belum dikalibrasi. CNN CIFAKE tetap aktif dan hasil ini tidak mengukur kinerja aplikasi atau video.

## Artefak

Lihat [README](../README.md#fase-914---perbandingan-setelah-penambahan-foto) untuk reproduksi. Manifest gabungan memiliki SHA-256 `4161d20964f61d9860c146eb043edb620e9a40bcb898a7a52a0c245f6cfacaf7`. Seluruh hash gambar dalam manifest unik. Hash tiga berkas bobot cocok dengan report.json lokal yang juga menyimpan jumlah perbaikan dan kesalahan baru.
