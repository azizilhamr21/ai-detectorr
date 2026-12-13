# Fase 9.15 – Validasi foto ponsel dan konflik antarmodel

Pada 13 Desember 2026, 8 dari 32 foto ponsel menghasilkan pola yang dilaporkan pengguna. CNN memberi label foto asli dan Gabungan 9.14 memberi label AI. Tujuh foto lain menghasilkan konflik sebaliknya. Memilih CNN pada semua konflik akan mengoreksi delapan foto tetapi juga salah menandai tujuh foto dan melewatkan 16 gambar AI yang dikenali model gabungan.

## Sampel dan pemisahan

- Sebanyak 32 JPEG [Wikimedia Commons](https://commons.wikimedia.org/) dari empat kategori perangkat diperiksa berdasarkan model EXIF, SHA-1 dan SHA-256. Ada 18 teks atribusi berbeda, maksimal enam foto untuk satu teks. Sumber, lisensi dan atribusi disimpan bersama data lokal. Sampel mengutamakan berkas kecil dan bisa memuat foto yang telah diedit. EXIF tidak membuktikan keaslian.
- Dari [OpenFake core/train](https://huggingface.co/datasets/ComplexDataLab/OpenFake), skrip meminta baris 15000–15099 dan mencoba satu entri per label generator hingga 24 label. Tersedia 23 salinan penampil berlabel sintetis. Semua label generator sudah ada dalam data latih. Ini validasi gambar baru, bukan pengujian generator yang belum pernah dilihat. Satu gambar per label tidak cukup untuk mengukur keandalan suatu generator.
- Data baru diperiksa terhadap 10.557 entri manifest 9.14 dan antarberkas menggunakan SHA-256, hash piksel dan dHash dengan jarak maksimal lima bit. ID dan hash sumber OpenFake serta URL dan teks atribusi Commons dibandingkan dengan koleksi sebelumnya. Seluruh 55 gambar lolos. Pemeriksaan ini tidak menjamin pemisahan subjek, lokasi, pembuat atau prompt. Tidak ada penyesuaian model, ambang, pelatihan atau akses ke partisi uji akhir.
- Pemeriksaan memakai validator, CNN CIFAKE, Gabungan 9.14, pemeriksaan C2PA dan pola sudut dari backend serta fungsi conclusion asli di frontend. Setiap gambar diuji sebagai berkas sumber dan dua salinan JPEG tanpa metadata, sisi panjang maksimal 1.600 piksel kualitas 80 dan 1.280 piksel kualitas 70, tanpa pembesaran. Hasil dihitung berpasangan, tetap 55 sumber. Tidak ada deklarasi AI yang dikenali atau petunjuk sudut pada sampel ini. Ketiadaan deklarasi tidak membuktikan keaslian.

## Hasil saat pembanding gabungan dipilih

Kolom CNN dan gabungan menghitung label AI. Pada foto ponsel, angka itu adalah jumlah positif palsu. Tiga kolom terakhir menghitung kesimpulan website.

|Sumber|Jumlah|CNN AI|Gabungan AI|Pola foto|Pola AI|Tidak pasti|
|---|---:|---:|---:|---:|---:|---:|
|Pixel 6|8|2|4|2|0|6|
|Galaxy S23 Ultra|8|1|2|5|0|3|
|iPhone 11|8|3|1|4|0|4|
|Galaxy S20 FE|8|1|1|6|0|2|
|Semua ponsel|32|7|8|17|0|15|
|OpenFake AI|23|6|21|1|5|17|

Gabungan benar 45/55 (81,82%), recall AI 21/23 (91,30%) dan positif palsu ponsel 8/32 (25%). CNN benar 31/55 (56,36%), recall AI 6/23 dan positif palsu 7/32. Hanya recall gabungan memenuhi target riset. Komposisi sampel berbeda dari fase 9.14 sehingga persentase tidak dapat dibandingkan langsung.

Website memberi kesimpulan visual pada 23/55 sumber. Sebanyak 22 benar dan satu salah. Sisanya 32/55 (58,18%) tidak pasti. Tanpa deklarasi AI atau tanda sudut, syarat kedua model sepakat hanya menghasilkan kesimpulan pola AI pada 5/23 gambar sintetis. Tidak ada foto ponsel yang diberi kesimpulan pola AI, tetapi 15/32 tidak pasti.

Kedua model mengenali contoh flux-mvc5000, sdxl-epic-realism, cyberrealistic-pony-v14.1, sd-turbo dan dalle-3. Keduanya melewatkan sdxl-realvis-v5. Hanya CNN mengenali sd-1.5. Hanya gabungan mengenali 16 lainnya termasuk gpt-image-1 dan midjourney-6.

## Kompresi dan keputusan

Tidak ada perubahan label setelah simulasi JPEG 1.600. Pada 1.280, satu Pixel 6 berubah dari kesepakatan foto asli menjadi konflik. Positif palsu gabungan menjadi 9/32 dan website tidak pasti pada 16/32 foto. Semua label lain tetap. Ini simulasi lokal, bukan pengukuran WhatsApp atau tangkapan layar nyata. Dua foto pribadi pada screenshot tidak tersedia sebagai JPEG untuk pemeriksaan dan tidak masuk hitungan.

Pertahankan mode eksperimen. Langkah berikutnya adalah membandingkan ambang penolakan pada data pengembangan tersendiri, mengukur cakupan jawaban dan positif palsu bersama recall AI, lalu memeriksa hasil pada sumber terpisah. Jangan menjadikan kesepakatan antarmodel sebagai probabilitas keaslian. Skor belum dikalibrasi dan video belum didukung.

Laporan lokal berisi hasil per SHA-256 sumber, perangkat atau generator dan versi. SHA-256 laporan adalah `808a4c56b007d283f3f0066f4adcd58cee439de4a5d7234a89f70f9c09a545b8`.
