# Fase 9.18 — Augmentasi dan pengujian foto HP

Kedua kandidat ditahan. Pada 32 foto HP fase 9.15, kandidat augmentasi memberi sembilan positif palsu (28,13%). Model 9.16 memberi lima (15,63%). Keduanya masih melampaui target 3%. Hasil ini mengukur klasifikator visual saja. Website juga mempertimbangkan petunjuk asal dan konflik dengan CNN.

## Metode

Lihat [langkah reproduksi](../README.md#fase-918--perbandingan-augmentasi). Fitur EfficientNet-B0 dan ConvNeXt-Tiny dibekukan. Dari 13.714 sumber latih seimbang, 1.000 memiliki satu versi tambahan pada eksperimen augmentasi. Bobot setiap pasangan dibagi dua. Pemeriksaan SHA memisahkan sumber latih dari validasi. Hanya perbandingan kontrol dan augmentasi yang mengisolasi dampak transformasi. Data dan bobot kelas berbeda dari eksperimen sebelumnya.

## Hasil

Setiap sel berisi jumlah benar, jumlah AI terdeteksi dan jumlah foto salah ditandai AI, dalam urutan tersebut. Validasi lama mencakup 82 referensi dan 24 AI. Validasi 9.15 mencakup 32 foto HP dan 23 AI. Versi olahan dalam kelompok yang sama memakai sumber identik.

|Kelompok|9.14|9.16|Kontrol 9.18|Augmentasi 9.18|
|---|---|---|---|---|
|Lama, asli|94 / 22 / 10|96 / 20 / 6|88 / 21 / 15|88 / 21 / 15|
|Lama, JPEG 80|94 / 22 / 10|96 / 20 / 6|88 / 21 / 15|88 / 21 / 15|
|9.15, asli|45 / 21 / 8|47 / 20 / 5|44 / 21 / 9|44 / 21 / 9|
|9.15, JPEG 70|44 / 21 / 9|45 / 20 / 7|43 / 20 / 9|43 / 20 / 9|
|9.15, skala layar|44 / 21 / 9|45 / 21 / 8|42 / 22 / 12|43 / 22 / 11|

Perbandingan per gambar antara kedua kandidat menemukan satu perubahan label yang memperbaiki satu kesalahan pada simulasi skala layar. Simulasi ini tidak mencakup tangkapan layar nyata, antarmuka aplikasi atau pengiriman melalui WhatsApp.

|Foto asli 9.15, delapan tiap perangkat|Salah AI 9.14|Salah AI 9.16|Salah AI 9.18 augmentasi|
|---|---:|---:|---:|
|Pixel 6|4|3|5|
|Galaxy S20 FE|1|1|0|
|Galaxy S23 Ultra|2|1|3|
|iPhone 11|1|0|1|

Pada validasi lama, 15 positif palsu terdiri dari enam referensi OpenFake, tiga HDR+ dan enam foto ponsel modern. Sampel kecil dan berulang antar eksperimen. Hasil tidak membuktikan performa pada perangkat baru atau tiga foto pengguna. Pillow memberi peringatan transparansi palet saat konversi RGB. Uji akhir tidak dibuka. Skor belum dikalibrasi dan video belum didukung.

Fokus lanjutan adalah foto latih dari lebih banyak perangkat dan kondisi kamera, lalu validasi pada sumber independen. Pertahankan status tidak pasti. SHA-256 laporan lokal report.json adalah e8edb663b29892215a6957b424de5e7cc134d9960496f6a1bb8747e6b37ea845.
