# Roadmap AI Detector

Prioritas tinggi mendahului perluasan penggunaan. Tahap setelah 8.6 adalah usulan.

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
|9|Keamanan dan kinerja|Sebagian|Batas unggahan per permintaan|Autentikasi, isolasi riwayat, retensi, batas laju dan konkurensi|Tinggi|Uji akses silang, beban, RAM dan latensi p95 sesuai anggaran yang ditetapkan|
|10|Video|Terbuka|Belum ada|Validasi kontainer, batas durasi, ekstraksi frame terisolasi, model temporal dan agregasi|Sedang|Uji video rusak, pembersihan sementara dan metrik per video pada data berlabel|
|11|Penjelasan model|Opsional|Skor per kelas|Uji Grad-CAM pada resolusi rendah|Rendah|Tampilkan hanya jika stabil dan lolos uji pengacakan bobot|
|12|QA dan rilis|Terbuka|Tes lokal|Uji browser, regresi, dependensi, HTTPS, pemantauan dan pemulihan|Tinggi sebelum publikasi|Lulus di staging, uji rollback dan tinjauan keamanan selesai|
