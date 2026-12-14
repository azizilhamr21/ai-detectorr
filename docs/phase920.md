# Fase 9.20 — Gabungan model visual

Rata-rata margin memberi 51 jawaban benar dari 55 pada validasi 9.15. Pada iPhone 17 Pro, semua label rata-rata identik dengan CLIP 9.19. Kedua gabungan tetap untuk riset lokal karena target akurasi 95% dan batas positif palsu 3% belum tercapai.

## Metode

Kandidat menggabungkan margin model 9.16 (EfficientNet-B0 dan ConvNeXt-Tiny) dengan CLIP ponsel 9.19. Bobot dasar diverifikasi, dan semua label dasar pada 78 sumber cocok dengan laporan 9.19. Ambang AI tetap lebih besar dari nol. Margin belum dikalibrasi sebagai probabilitas.

1. Rata-rata aritmetika memakai dua margin mentah. Skala margin bisa berbeda, sehingga pengaruh keduanya tidak selalu sama.
2. Penggabung terlatih memakai StandardScaler dan regresi logistik dengan alpha 100 pada 5.000 tambahan fase 9.17. Data latih 9.16 terpisah dari tambahan ini. Untuk menghasilkan margin CLIP tanpa memprediksi gambar latihnya sendiri, setiap kepala CLIP sementara dilatih pada empat dari lima lipatan ditambah 1.068 foto latih fase 9.19. Prediksi lipatan tersisa menjadi masukan penggabung. Foto Commons dengan atribusi yang sama dikelompokkan. Untuk validasi digunakan kepala CLIP penuh. Koefisien setelah standardisasi sekitar 1,508 untuk 9.16 dan 1,522 untuk CLIP, dengan intersep −0,103.

## Hasil validasi

|Metode|Benar 9.15 /55|AI terdeteksi /23|Foto salah AI /32|iPhone 17 Pro salah AI /23|
|---|---:|---:|---:|---:|
|9.16|47|20|5|5|
|CLIP ponsel 9.19|49|20|3|4|
|Rata-rata margin|51|22|3|4|
|Penggabung terlatih|50|22|4|4|

Rata-rata mendeteksi dua sampel tambahan (ideogram-3.0 dan flux.2-dev) dibandingkan CLIP. Satu sampel sdxl-realvis-v5 terlewat. Dua prediksi Pixel 6 berubah berlawanan arah sehingga jumlah positif palsu tetap tiga, termasuk satu Galaxy S20 FE. Pada iPhone, empat dari delapan foto ISO ≥400 salah ditandai, sedangkan seluruh 15 foto ISO lebih rendah benar. Sampel terbatas dan tidak membuktikan ISO sebagai penyebab.

Jika hanya mengambil label saat kedua model dasar sepakat, 43/55 sumber 9.15 mendapat jawaban, 42 benar dan 12 tidak pasti. Dari seluruh 23 AI, hanya 18 diberi label AI. Pada iPhone, 17 benar, tiga salah AI dan tiga tidak pasti. Konflik tidak dianggap bukti keaslian.

Kelompok validasi telah dipakai berulang. Perbandingan ini tidak mengukur tiga foto pribadi, performa website dengan C2PA, atau data uji akhir. Uji berikutnya memerlukan foto iPhone 17 Pro dari fotografer baru pada berbagai ISO dan sumber AI independen. Model website tidak berubah.

SHA-256 laporan lokal fdf8bc9d72c29490f379742fa137f4a3f0a43d636a623468d918c107c3439e2a. SHA-256 stack.npz 6aa43ef332a8de7171d9be93e7a391b3e90f0c2d5243757fb004d295b5af16c3.
