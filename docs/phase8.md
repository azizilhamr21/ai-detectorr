# Fase 8 — Validitas skor

Checkpoint best.pt dibekukan. Pada 19.740 gambar validasi, optimasi log loss mencari suhu T antara 0,1 dan 10. Peluang kelas AI dihitung sebagai sigmoid dari selisih logit AI dan REAL dibagi T. Nilai T positif mempertahankan urutan kedua kelas. T terpilih 0,842504 memperkuat keyakinan model. Data uji dan sampel eksternal tidak digunakan untuk menentukan T.

ECE mengukur rata-rata tertimbang selisih absolut skor AI dan proporsi AI per interval (15 interval sama lebar). Brier mengukur rata-rata kuadrat galat skor AI. NLL adalah log loss natural. Ketiganya lebih baik jika lebih rendah.

| Sampel | Benar | ECE mentah → kalibrasi | Brier mentah → kalibrasi | NLL mentah → kalibrasi |
|---|---:|---:|---:|---:|
| CIFAKE uji | 18.710/19.962 | 0,03086 → 0,02718 | 0,04719 → 0,04675 | 0,16294 → 0,15981 |
| Eksternal asli tanpa transformasi | 10/23 | 0,45781 → 0,47042 | 0,39786 → 0,42000 | 1,19248 → 1,35544 |
| Eksternal JPEG kualitas 75 | 10/23 | 0,45772 → 0,46995 | 0,39708 → 0,41908 | 1,19153 → 1,35440 |
| Eksternal 128 × 128 | 12/23 | 0,42840 → 0,44517 | 0,41079 → 0,43019 | 1,30182 → 1,48848 |

Sebelum transformasi, klasifikasi benar pada 8/11 gambar referensi non-AI, 2/4 DALL-E, 0/4 Bing dan 0/4 Nano Banana. Tiga positif palsu dan sepuluh negatif palsu. Karena Brier dan NLL eksternal memburuk, aplikasi tetap menampilkan skor mentah. Tidak ada penyesuaian kedua berdasarkan hasil uji.

## Sampel dan keterbatasan

- Empat prompt pertama p001–p004 untuk setiap generator dari [manual-gen-images](https://huggingface.co/DeepFakeDetector/manual-gen-images/tree/cd1be53a0d3c44ec064557550d4d414e65efdd3e/images). Label mengikuti nama folder penyedia.
- Sebelas gambar referensi dari [scikit-image v0.22.0](https://github.com/scikit-image/scikit-image/tree/v0.22.0/skimage/data). Ini termasuk tekstur dan citra astronomi. Label referensi berdasarkan sumber, tanpa autentikasi forensik.
- Sampel kecil dengan topik dan format yang tidak dipadankan antarkelas. Prompt berulang lintas generator. ECE sangat sensitif terhadap ukuran sampel ini. Varian JPEG dan resize memakai gambar yang sama, sehingga jumlah sampel independen tidak bertambah. Belum ada uji tangkapan layar. Jangan menafsirkan hasil sebagai akurasi populasi.
- Gunakan kumpulan baru yang lebih besar, berimbang dan terpisah untuk validasi lanjutan. Hindari menyetel model dengan sampel ini.

## Reproduksi

Jalankan dari root menggunakan pengaturan TEMP dan MPLCONFIGDIR di README. Data lokal tidak dimasukkan ke Git. Letakkan sampel di datasets/raw/phase8/{real,bing,dalle,nanobanana} sesuai nama berkas dan hash dalam external_eval.json.

```powershell
.\backend\venv\Scripts\python.exe scripts/calibrate.py
.\backend\venv\Scripts\python.exe scripts/external_eval.py
```

Perintah pertama mencetak hasil baru untuk dibandingkan dengan calibration.json. Perintah kedua menggunakan suhu beku dari laporan tersebut setelah memeriksa hash model. Kedua skrip hanya membaca input dan mencetak JSON. Periksa hash sampel terhadap laporan jika mengulangi pengukuran.
