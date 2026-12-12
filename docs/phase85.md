# Fase 8.5 — Eksperimen transfer learning

## Keputusan

Pertahankan CNN pada aplikasi. EfficientNet-B0 layak diuji lebih lanjut. Ia mengenali lebih banyak gambar AI eksternal, tetapi juga salah menandai separuh gambar referensi dan kehilangan 9,96 poin persentase pada sampel CIFAKE. ConvNeXt-Tiny menandai 23 dari 24 gambar eksternal sebagai AI.

| Model | Benar CIFAKE | Benar eksternal | AI dikenali | Referensi salah ditandai AI | Brier eksternal mentah → kalibrasi |
|---|---:|---:|---:|---:|---:|
| CNN lama | 484/512 | 10/24 | 1/12 | 3/12 | 0,4294 → 0,4523 |
| EfficientNet-B0 | 433/512 | 16/24 | 10/12 | 6/12 | 0,2674 → 0,2300 |
| ConvNeXt-Tiny | 454/512 | 13/24 | 12/12 | 11/12 | 0,4569 → 0,4360 |

Rincian hasil dan hash gambar tersedia di [transfer_probe.json](transfer_probe.json). Angka fase 8 memakai sampel lain. Hindari membandingkan persentase antarfase sebagai tren akurasi.

## Metode dan batas

- Perangkat uji GTX 1650 Ti 4 GiB, RAM terdeteksi 7,84 GiB. Satu model per giliran, 8 gambar per batch, hingga 16 setelah augmentasi.
- CNN memakai checkpoint lama yang dilatih pada 78.962 gambar. Dua kandidat memakai fitur ImageNet beku, transformasi bawaan torchvision 224 × 224, dan regresi logistik dengan alpha 1. Dari CIFAKE dipilih 512 gambar latih per kelas dengan seed 85. Pembalikan horizontal memberi 2.048 vektor fitur latih. Pembesaran gambar 32 × 32 tidak menghasilkan detail asli baru.
- Suhu kandidat dipasang pada 128 gambar validasi per kelas. CNN menggunakan suhu fase 8. Evaluasi CIFAKE mengambil 256 gambar uji per kelas. Ambang tetap 0,5. Perbedaan data latih dan pemrosesan membuat perbandingan ini hanya berlaku untuk konfigurasi yang diuji.
- Uji eksternal memakai 12 referensi dari [OpenCV 4.10.0](https://github.com/opencv/opencv/tree/4.10.0/samples/data) serta prompt p005 sampai p008 untuk Bing, DALL-E dan Nano Banana dari [manual-gen-images](https://huggingface.co/DeepFakeDetector/manual-gen-images/tree/cd1be53a0d3c44ec064557550d4d414e65efdd3e/images). Gambar eksternal hanya untuk evaluasi. Hash berkas diperiksa terhadap sampel fase 8 dan satu sama lain.
- Label berasal dari sumber. Topik, rasio aspek dan kompresi antarkelas tidak dipadankan. Empat prompt digunakan berulang pada tiga generator. Kemiripan visual dan kemungkinan tumpang tindih dengan prapelatihan belum diaudit. Sampel terlalu kecil untuk menyimpulkan kinerja populasi.
- Untuk eksperimen lanjutan gunakan data latih resolusi tinggi dari beberapa generator serta kumpulan baru dengan sumber dan prompt terpisah. Tetapkan batas salah positif dan sasaran recall sebelum membuka hasil uji berikutnya. Jangan menyetel ambang terhadap 24 gambar ini.

## Reproduksi lokal

Gunakan lingkungan dan pengaturan direktori sementara di README, disertai manifest CIFAKE, data mentah dan best.pt. Letakkan berkas eksternal di datasets/raw/phase85 mengikuti jalur relatif external_sha256 dalam laporan. Bobot tersedia di .cache/torch/hub/checkpoints pada mesin pengembangan. Untuk mesin lain, gunakan [EfficientNet-B0](https://download.pytorch.org/models/efficientnet_b0_rwightman-7f5810bc.pth) dan [ConvNeXt-Tiny](https://download.pytorch.org/models/convnext_tiny-983f1562.pth) dengan nama asli. Skrip memeriksa SHA-256 bobot sebelum pemuatan.

```powershell
$env:OMP_NUM_THREADS = '2'
.\backend\venv\Scripts\python.exe scripts/transfer_probe.py
```

Skrip mencetak JSON dan melatih ulang pengklasifikasi ringan di memori. Tidak ada penulisan checkpoint, perubahan API atau pemasangan model baru.
