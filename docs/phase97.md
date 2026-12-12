# Fase 9.7 — Petunjuk asal gambar

Kasus yang dilaporkan berupa JPEG yang dinilai foto asli oleh dua model. File sumber belum tersedia untuk pemeriksaan langsung. Bobot CNN dan tekstur tetap sama. Hanya CNN menghasilkan persentase di API dan UI proyek ini. Angka tersebut mengukur skor kelas CIFAKE dan tidak dikalibrasi untuk gambar modern.

## Perubahan

- Baca manifest aktif C2PA tertanam dengan c2pa-python. Periksa status validasi, tanda tangan klaim dan kecocokan hash data. Cari digitalSourceType IPTC trainedAlgorithmicMedia dalam aksi pembuatan atau penyuntingan. Tidak mengambil manifest jarak jauh atau OCSP. Kepercayaan identitas penerbit tidak diverifikasi. Lihat [pengaturan SDK](https://opensource.contentauthenticity.org/docs/manifest/json-ref/settings-schema/). Parser dibatasi pada penanda JUMBF dan bentuk klaim yang dikenal. Deklarasi bisa berasal dari pembuat yang tidak dipercaya.
- Secara terpisah, untuk sisi terpendek minimal 480 px, bandingkan detail luminans di sudut kanan bawah dengan pola geometris bintang empat ujung. Area 64 px dengan pusat 56 px dari kedua sisi diskalakan terhadap sisi pendek 1024 px. Bentuk pola disusun pada p001–p008. Ambang kemiripan 0,60 tetap untuk p009–p016. Ikon serupa dapat memberi kecocokan palsu. Ini tidak memeriksa SynthID dan tidak mengidentifikasi penerbit.
- Panel mengutamakan deklarasi AI, kemudian petunjuk tanda air. Skor tetap terpisah. Jika dua model memilih foto asli sekalipun, aplikasi tidak memastikan keaslian. Tidak menyimpan konten manifest, nama penerbit, nama berkas atau piksel. Riwayat lama tidak dianalisis ulang.

## Uji

Delapan [PNG Nano Banana p009–p016](https://huggingface.co/DeepFakeDetector/manual-gen-images/tree/cd1be53a0d3c44ec064557550d4d414e65efdd3e/images/nanobanana) terpisah dari delapan contoh pengembangan. Label mengikuti penyedia. Hash unduhan diperiksa terhadap LFS. Sumber ini sama dengan eksperimen lama sehingga hasil belum mewakili perangkat atau generator lainnya. [Angka dan hash](origin_results.json).

| Versi p009–p016 | CNN memilih AI | Tekstur memilih AI | Deklarasi C2PA | Pola bintang |
|---|---:|---:|---:|---:|
| PNG unduhan | 0/8 | 4/8 | 8/8 | 7/8 |
| JPEG kualitas 80 | 0/8 | 4/8 | 0/8 | 7/8 |
| PNG 512 px | 0/8 | 4/8 | 0/8 | 7/8 |
| Simulasi 768 px dengan bingkai 32 px | 0/8 | 3/8 | 0/8 | 0/8 |

Tiga dari empat JPEG yang luput dari kedua model memunculkan petunjuk bintang. Keempat versi berasal dari delapan gambar yang sama. Simulasi bukan tangkapan layar perangkat asli. Tidak ada kecocokan C2PA AI atau pola bintang pada 23 referensi lama maupun versi transformasinya. Sebagian berukuran di bawah batas deteksi. Ini bukan estimasi positif palsu pada foto ponsel. Perlu uji lebih luas dengan foto ponsel, gambar tanpa ikon dan konten berlogo.

## Reproduksi

Gunakan venv dan pengaturan cache README. Pasang dependensi backend, siapkan data fase 8 dan 8.5 serta bobot fase 9.6. Dari root jalankan perintah pertama hanya bila sampel baru belum tersedia.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.fetch_phase97
.\backend\venv\Scripts\python.exe -m scripts.evaluate97
```
