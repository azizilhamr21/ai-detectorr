# Fase 8.6 — Pilihan A dan audit fase 1–8.5

## Keputusan

Kandidat riset belum layak dipasang. Pada uji berpasangan, EfficientNet-B0 benar pada 190/237 gambar, dibandingkan CNN 147/237. Ia mengurangi jumlah gambar AI yang lolos dari 74 menjadi 27 tetapi menandai 20/96 foto sebagai AI (CNN 16/96). Sebelum pengujian ditetapkan batas eksploratif maksimal 10% positif palsu dan minimal 80% recall **per generator**. Dua dari tiga generator gagal memenuhi batas recall. Data riset juga dibatasi untuk penggunaan nonkomersial.

| Kelompok | CNN benar | EfficientNet benar |
|---|---:|---:|
| Referensi | 80/96 | 76/96 |
| Stable Diffusion 1.5 | 52/96 | 82/96 |
| SDXL | 10/24 | 16/24 |
| Kandinsky 2.2, hanya uji | 5/21 | 16/21 |
| Sampel historis fase 8 dan 8.5 | 20/47 | 22/47 |
| CIFAKE, sampel fase 8.5 | 484/512 | 325/512 |

Pada 47 gambar historis, 12/23 referensi salah ditandai kandidat dan 6/23 oleh CNN. Sampel ini sudah pernah dibahas sehingga hanya dipakai untuk uji regresi. Selisih antardataset menunjukkan ketergantungan pada distribusi data. Hindari menjumlahkan angka menjadi satu akurasi umum.

## Audit

| Fase | Pemeriksaan dan hasil | Kekurangan dan tindak lanjut |
|---|---|---|
| 1 | Git development, venv dan pip check berfungsi. Cache dan artefak diabaikan Git. | Instalasi bersih di mesin kedua belum diuji. Build PyTorch CUDA perlu panduan sumber paket. Tidak ada CI terlacak. |
| 2 | Tes MIME, dimensi, ukuran, file rusak, animasi dan penolakan header video lulus. | Middleware menampung body di memori. Batasi konkurensi dan laju sebelum membuka akses jaringan. |
| 3 | 120.000 berkas mentah, 118.664 baris bersih. Validasi duplikat dan jalur manifest. Hash piksel cocok untuk 128 gambar acak tiap split, seed 86. | Sisa piksel tidak dibaca ulang. Belum ada audit gambar hampir identik. |
| 4 | Sidik manifest latih dan validasi cocok dengan laporan, best.pt dapat dimuat di CUDA. Tes resume sintetis lulus. | Pemulihan sesudah GPU kehabisan memori dan resume data penuh belum diuji. |
| 5 | Hash checkpoint dan test.csv cocok. Label serta urutan 19.962 prediksi tersimpan cocok. Hitung ulang akurasi 18.710/19.962. | Ini pemeriksaan hasil tersimpan, bukan inferensi ulang seluruh CIFAKE. |
| 6 | Prediksi nyata, validasi dan riwayat diuji dengan SQLite sementara. /api/info sekarang membedakan missing, unchecked dan loaded. | Keberadaan file tidak menjamin validitas. Tidak ada autentikasi, isolasi pengguna dan retensi. |
| 7 | Halaman, CSS dan JS berhasil dimuat lewat TestClient. Pemeriksaan sintaks JS lulus. | UI mengirim gambar dua kali. Belum ada lint, build, uji browser otomatis permanen atau audit aksesibilitas. |
| 8 | 23 hash eksternal cocok. Kalibrasi CIFAKE lama memperburuk Brier eksternal. | Sampel kecil dan topik tidak dipadankan. Pertahankan peringatan skor mentah. |
| 8.5 | 24 hash eksternal cocok. CNN direproduksi pada 512 sampel yang sama. | Eksperimen lama hanya belajar dari CIFAKE. Kedua kandidat lama tidak dilatih ulang. |
| 8.6 | Data berpasangan dan generator cadangan, bobot kandidat disimpan terpisah. | Tambah sumber foto, generator, dan uji baru lintas kompresi. Prioritaskan pengurangan positif palsu. |

## Data dan metode

[Dataset Shanmuk4622 v2](https://huggingface.co/datasets/Shanmuk4622/ai-detection-dataset-v2/tree/fcf133e203bb70ed3ec4c6daedf7180b426f72f8) digunakan untuk riset nonkomersial sesuai kartu dataset. Sebelas partisi awal berukuran 772.330.830 byte diperiksa terhadap hash LFS. Hanya lima partisi memuat ID 1–500. Skrip unduh kini memilih lima partisi tersebut. Jangan mengunggah ulang data atau menggunakan kandidat secara komersial.

- Pemeriksaan PNG RGB 512 × 512, SHA-256 berkas dan duplikasi piksel menghasilkan 1.250 gambar dari 500 ID sumber. Deskripsi dinormalisasi dengan huruf kecil dan spasi tunggal. Delapan digit pertama SHA-256 deskripsi modulo 100 menentukan latih 0–64, validasi 65–79 atau uji 80–99. Deskripsi identik dikelompokkan dan pasangan tetap bersama.
- Semua 100 gambar Kandinsky di luar uji dikecualikan. Latih 755 gambar (334 real, 334 SD 1.5, 87 SDXL), validasi 158 dan uji 237. Generator cadangan tidak digunakan untuk kalibrasi. Data berasal dari bagian awal dataset, sehingga belum mewakili semua sumber. Gambar satu sumber berkorelasi. Belum ada pemeriksaan kemiripan semantik atau irisan dengan prapelatihan.
- EfficientNet-B0 beku memakai transformasi ImageNet 224 × 224, pembalikan horizontal saat latih dan regresi logistik berbobot seimbang. Hanya lapisan klasifikasi dilatih. Suhu 2,8253 dari validasi memperbaiki Brier uji dari 0,1461 menjadi 0,1380. Ambang tetap 0,5. Lihat [hasil lengkap](paired_results.json).
- Untuk percobaan selanjutnya, gunakan campuran data resolusi tinggi dan rendah, variasi kompresi yang sama untuk kedua kelas, dan generator baru. Pilih ambang pada validasi saja. Gunakan set uji baru untuk keputusan rilis.

## Reproduksi di D

Dari root, ikuti pengaturan TEMP dan MPLCONFIGDIR di README. Gunakan data CIFAKE, sampel fase 8 dan 8.5, serta bobot EfficientNet-B0 lokal sesuai phase85.md. Audit tidak membaca database pengguna.

```powershell
$env:OMP_NUM_THREADS = '2'
.\backend\venv\Scripts\python.exe scripts/audit_local.py
.\backend\venv\Scripts\python.exe scripts/train_pairs.py
```

Pasangan sudah tersedia pada mesin pengembangan. Pada mesin baru saja, siapkan data sebelum menjalankan train_pairs.py. Instal PyArrow terpisah dari aplikasi dan jalankan unduhan hanya jika diizinkan.

```powershell
$env:PIP_CACHE_DIR = "$PWD\.cache\pip"
.\backend\venv\Scripts\python.exe -m pip install --target .cache/phase86_lib --only-binary=:all: --no-deps pyarrow==26.0.1
.\backend\venv\Scripts\python.exe scripts/fetch_pairs.py
$env:PYTHONPATH = "$PWD\.cache\phase86_lib"
.\backend\venv\Scripts\python.exe scripts/prepare_pairs.py
```

Skrip pelatihan memeriksa hash manifest dan gambar terpakai. Parameter riset berada di models/phase86_research/head.npz dan memerlukan bobot EfficientNet yang cocok. Jika sudah tersedia, skrip membandingkan hasil baru tanpa menimpa berkas. API tetap memakai models/cifake_cnn_v1/best.pt.
