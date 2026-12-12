# Fase 9.6 — Pembanding tekstur untuk riset nonkomersial

CNN tetap menjadi keluaran utama. Pemetaan 0 ke REAL dan 1 ke AI_GENERATED sesuai manifest, checkpoint, API dan React. Transformasi CNN mengubah orientasi EXIF, mengonversi RGB dan mengecilkan gambar ke 32 × 32. Dua model bisa sama-sama keliru. Gambar asli pengguna dari tangkapan layar belum diuji.

## Metode

Gunakan [sumber dan pembagian fase 8.6](phase86.md). Sebanyak 755 gambar latih dan 158 validasi masing-masing memiliki tiga versi, yaitu asli, JPEG kualitas 80 dan resize Lanczos 320 × 320. Versi yang berasal dari satu gambar saling berkorelasi. Setiap versi menghasilkan tampilan tengah 224 px serta potongan tengah 224 px dari 448 px. EfficientNet-B0 ImageNet beku menghasilkan rata-rata dan simpangan baku spasial dari blok 1 sampai 5. StandardScaler dan regresi logistik seimbang alpha 10 dilatih hanya di data latih. Suhu 1,3773 dipilih di validasi. Ambang logit tetap nol. UI hanya menampilkan label pembanding. Brier pada uji berpasangan sedikit memburuk dari 0,04312 menjadi 0,04375 setelah kalibrasi.

## Hasil

| Kumpulan | Benar | AI dikenali | Referensi salah ditandai AI |
|---|---:|---:|---:|
| CNN fase 8.6 berpasangan | 147/237 | 67/141 | 16/96 |
| Tekstur berpasangan | 225/237 | 131/141 | 2/96 |
| Tekstur JPEG 80 | 223/237 | 132/141 | 5/96 |
| Tekstur resize | 222/237 | 131/141 | 5/96 |
| CNN eksternal fase 8 dan 8.5 | 20/47 | 3/24 | 6/23 |
| Tekstur eksternal fase 8 dan 8.5 | 22/47 | 13/24 | 14/23 |

Lihat [acuan CNN](paired_results.json) dan [hasil tekstur](texture_results.json). Pada Nano Banana, 5/8 terdeteksi dibanding 0/8 untuk CNN. Bing dan DALL-E masing-masing 4/8. Sampel kecil dan set uji pernah digunakan sebelumnya. Target eksternal 85% akurasi, 85% recall AI dan maksimal 10% positif palsu gagal. Perbedaan sumber dan pemrosesan gambar dapat memengaruhi model. Hindari pemakaian untuk keputusan autentisitas. Perlu foto sumber baru dan generator modern yang beragam termasuk hasil tangkapan layar serta validasi CIFAKE sebelum promosi.

[Uji AI tambahan](texture_holdout.json) dilakukan setelah parameter dibekukan. Dari partisi lokal dataset yang sama, ambil ID > 500, abaikan hash berkas dan deskripsi ternormalisasi berulang, pilih hingga 100 per generator menurut ID setelah penyaringan. SD 1.5 terdeteksi 90/93, SDXL 90/100, Kandinsky 91/100. Total recall 271/293. Tidak ada referensi foto baru untuk mengukur positif palsu. Pemeriksaan tidak menjamin bebas duplikat semantik.

## Reproduksi dari root

Ikuti pengaturan TEMP, TMP dan cache di README. Gunakan bobot lokal dan data fase 8.6. Parameter riset di models/phase96_research/texture.npz tidak masuk Git. Skrip tidak menimpa parameter yang sudah ada. API memeriksa SHA-256 artefak lokal tepercaya dan menolak berkas berbeda termasuk hasil latihan ulang bila hash berbeda.

```powershell
$env:OMP_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'
.\backend\venv\Scripts\python.exe -m scripts.texture_probe
$env:PYTHONPATH = "$PWD\.cache\phase86_lib"
.\backend\venv\Scripts\python.exe -m scripts.texture_holdout
```

Uji tambahan memerlukan PyArrow dan sebelas partisi lokal awal yang disebut dalam audit fase 8.6. Unduhan lima partisi dari skrip lama tidak mencakup semua ID tambahan. Tidak ada unduhan baru dalam eksperimen ini.
