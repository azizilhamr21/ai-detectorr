# Roadmap AI Detector

Fokus saat ini adalah validasi deteksi foto. Pengembangan video ditunda.

| Fase | Tahap | Status | Tersedia | Sisa pekerjaan | Prioritas | Kriteria keberhasilan |
|---|---|---|---|---|---|---|
|1|Fondasi|Ada|Repo, venv, dependensi|Uji instalasi bersih|Sedang|Lingkungan kedua dapat menjalankan tes|
|2|API gambar|Ada|Validasi JPEG, PNG, WebP|Pertahankan tes regresi|Tinggi|Berkas rusak dan berlebih ditolak|
|3|Data|Terverifikasi dari manifest|118.664 sampel unik menurut laporan|Verifikasi ulang piksel jika sumber berubah|Sedang|Jumlah cocok dan split bebas duplikat piksel|
|4|Pelatihan|Artefak tersedia|CNN, checkpoint, resume|Uji pemulihan GPU saat pelatihan berikutnya|Sedang|Checkpoint terbaik bisa dimuat|
|5|Evaluasi CIFAKE|Laporan tersedia|Matriks kebingungan, ROC, F1|Evaluasi eksternal di fase 8|Tinggi|Hash model dan manifest uji cocok dengan laporan|
|6|Inferensi lokal|Diimplementasikan|Prediksi gambar dan riwayat SQLite|Verifikasi bersama UI|Tinggi|Prediksi asli masuk riwayat tanpa gambar|
|7|Web Midnight Navy|Selesai lokal|Unggah, pratinjau, skor dan riwayat|QA lintas browser di fase 12|Tinggi|UI memakai API nyata, menampilkan galat dan batas model|
|8|Validitas skor|Evaluasi selesai, kalibrasi tidak diterapkan|ECE, Brier, NLL dan uji 3 generator|Perluas uji eksternal sebelum klaim umum|Tinggi|Bandingkan sebelum dan sesudah pada data independen tanpa menyetel di data uji|
|8.5|Transfer learning|Eksperimen ringan selesai|Dua kandidat 224 px dan uji 24 gambar baru|Perluas data latih lintas generator sebelum mengganti CNN|Tinggi|Bandingkan deteksi AI, positif palsu dan kalibrasi pada sampel yang sama|
|8.6|Data berpasangan dan audit|Eksperimen selesai, kandidat ditahan|EfficientNet dengan SD 1.5 dan SDXL, uji Kandinsky|Perbaiki positif palsu dan regresi CIFAKE|Tinggi|Batas riset 10% positif palsu dan recall 80% tiap generator belum terpenuhi|
|9|Keamanan dan kinerja|Selesai untuk lokal|HTTP Basic, isolasi, retensi 100 hasil, hapus, kuota dan konkurensi|Uji ukuran maksimum, beban lama dan browser sebelum perluasan|Tinggi|Akses silang ditolak, p95 < 500 ms dan RAM < 2 GiB pada dua klien CIFAKE|
|9.5|Migrasi frontend Midnight Navy|Selesai lokal|React, Vite, TypeScript, Tailwind, Lucide, proxy dan build FastAPI|QA lintas browser dan perangkat fisik|Tinggi|Chrome 1280 dan 375 px lulus dengan API nyata dan SQLite sementara|
|9.6|Generalisasi gambar|Riset selesai, target eksternal gagal|Pembanding tekstur opsional, uji kompresi, resize dan ID baru|Tambah foto dan AI modern independen, cek regresi CIFAKE sebelum promosi|Tinggi|Akurasi dan recall AI eksternal minimal 85%, positif palsu maksimal 10%|
|9.7|Asal gambar modern|Pemeriksaan lokal dan ringkasan hasil serta riwayat teruji di Chrome|Deklarasi C2PA dan pola sudut terpisah dari CNN|Perlu uji foto ponsel, ikon serupa, tangkapan layar dan gambar tanpa tanda|Tinggi|8/8 PNG baru dengan deklarasi dan 7/8 JPEG dengan pola sudut, generalisasi belum teruji|
|9.8|Interpretasi skor|UI selesai, kalibrasi terbuka|Kesimpulan seragam dan skor mentah terpisah|Validasi independen foto ponsel dan generator modern sebelum persentase keaslian|Tinggi|Panel dan riwayat konsisten tanpa persentase semu|
|9.9|Validasi foto|[48 gambar OpenFake](docs/phase99.md), CNN mengenali 3/24 AI dan tekstur salah menandai 14/24 referensi|14 dari 23 foto referensi memenuhi batas ukuran pemeriksaan pola sudut|Periksa irisan DOCCI dan OpenFake, siapkan foto ponsel dan gambar AI modern independen, termasuk versi terkompresi dan tanpa tanda|Tinggi|Pisahkan validasi dan uji akhir berdasarkan gambar sumber. Laporkan positif palsu, recall per generator dan cakupan pemeriksaan|
|9.10|Transfer learning foto|[Kandidat dilatih](docs/phase910.md), belum dipromosikan|34/48 benar, positif palsu 7/24|Tambah foto ponsel berlabel dan evaluasi independen|Tinggi|Target riset akurasi dan recall AI minimal 90%, positif palsu maksimal 5%|
|9.11|Validasi ponsel|[Ambang diuji dan ditahan](docs/phase911.md)|2/29 positif palsu ponsel, 11/24 AI terdeteksi|Tambah data latih lintas perangkat dan generator terpisah dari validasi|Tinggi|Positif palsu maksimal 5% dan recall AI minimal 90%|
|9.12|Perbandingan arsitektur foto|[Tiga kandidat dilatih](docs/phase912.md), belum dipromosikan|10.361 gambar latih, gabungan benar 41/48 di OpenFake dan salah menandai 6/29 foto ponsel modern|Perluas foto latih lintas perangkat dan validasi independen|Tinggi|Akurasi dan recall AI minimal 90%, positif palsu maksimal 5%|
|9.13|Perluasan foto latih|[Perluasan sampel selesai](docs/phase913.md)|60 JPEG dari sembilan model, termasuk 45 foto ponsel dan 31 nilai atribusi keseluruhan|Dampak diukur pada fase 9.14|Tinggi|Manifest khusus latih dengan EXIF, lisensi dan pemeriksaan duplikat terhadap 9.12|
|9.14|Pelatihan dengan tambahan foto|[Eksperimen selesai](docs/phase914.md), kandidat ditahan|Gabungan benar 43/48, deteksi AI 22/24, positif palsu ponsel 5/29|Validasi perangkat dan generator independen serta kurangi positif palsu|Tinggi|Akurasi dan recall AI minimal 90%, positif palsu maksimal 5%|
|9.14.1|Integrasi opsional|[Selesai lokal](README.md#fase-9141---pembanding-gabungan-di-aplikasi)|Gabungan 9.14, dua label, hasil tidak pasti dan riwayat|Uji lima JPEG asli saat tersedia dan ukur aturan tampilan pada data independen|Tinggi|Hasil kandidat cocok pada regresi OpenFake dan tes Chrome dua ukuran lulus|
|9.15|Validasi foto dan konflik model|[Validasi awal selesai](docs/phase915.md), target belum terpenuhi|32 foto ponsel, 23 AI, dua simulasi JPEG, 32/55 hasil tidak pasti pada sumber|Uji pasangan WhatsApp nyata dan generator baru. Evaluasi ambang pada data pengembangan terpisah|Tinggi|Akurasi dan recall AI minimal 90%, positif palsu maksimal 5%, laporkan cakupan kesimpulan|
|9.16|Pembobotan foto asli|Kandidat ditahan|6/82 positif palsu dan 20/24 AI terdeteksi pada validasi lama|Perluas data latih dan validasi independen per perangkat dan generator|Tinggi|Positif palsu maksimal 5% dan recall minimal 90%|
|9.17|Penyeimbangan data latih|Selesai lokal|5.000 tambahan, gabungan 6.857 per kelas, 34 foto ponsel ber-EXIF baru|Uji dampak pada validasi terpisah per perangkat dan generator|Tinggi|Hash unik dan kelas seimbang tanpa sampel validasi yang teridentifikasi|
|9.18|Augmentasi dan pelatihan|[Selesai, kandidat ditahan](docs/phase918.md)|9/32 positif palsu HP, 21/23 AI terdeteksi|Perluas foto kamera dan validasi independen sebelum promosi|Tinggi|Target riset akurasi dan recall AI minimal 95%, positif palsu maksimal 3%|
|9.19|Kamera ponsel dan CLIP|[Selesai, kandidat ditahan](docs/phase919.md)|4/23 positif palsu iPhone 17 Pro, 3/32 positif palsu dan 20/23 AI terdeteksi pada 9.15|Perluas sampel lintas fotografer, ISO dan cahaya serta validasi independen|Tinggi|Akurasi dan recall AI minimal 95%, positif palsu maksimal 3%|
|9.20|Gabungan CLIP dan 9.16|[Selesai, kandidat ditahan](docs/phase920.md)|Rata-rata benar 51/55, 22/23 AI terdeteksi, 3/32 foto dan 4/23 iPhone 17 Pro salah AI|Validasi independen lintas ISO, perangkat dan generator baru|Tinggi|Akurasi dan recall AI minimal 95%, positif palsu maksimal 3%|
|10|Video|Ditunda|Belum ada|Validasi kontainer, batas durasi, ekstraksi frame terisolasi, model temporal dan agregasi|Ditunda|Uji video rusak, pembersihan sementara dan metrik per video pada data berlabel|
|11|Penjelasan model|Opsional|Skor per kelas|Uji Grad-CAM pada resolusi rendah|Rendah|Tampilkan hanya jika stabil dan lolos uji pengacakan bobot|
|12|QA dan rilis|Terbuka|Tes lokal|Uji browser, regresi, dependensi, HTTPS, pemantauan dan pemulihan|Tinggi sebelum publikasi|Lulus di staging, uji rollback dan tinjauan keamanan selesai|

### Tindak lanjut audit lokal 14 Desember 2026

Untuk QA fase 12, perbarui scripts/audit_local.py agar memakai host loopback, akun sementara, SQLite sementara dan sampel latih untuk pemeriksaan API. Tambahkan verifikasi SHA-256 CNN sebelum pemuatan dan tes penolakan bobot yang tidak cocok.
