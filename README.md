# AI Detector

Aplikasi lokal satu pengguna untuk membandingkan gambar dengan pola kelas CIFAKE. Jalankan dari PowerShell dengan lingkungan Python 3.12 yang tersedia di komputer pengembangan.

```powershell
Set-Location D:\ai-detector
New-Item -ItemType Directory -Force .cache | Out-Null
$env:TEMP = $env:TMP = "$PWD\.cache"
$env:MPLCONFIGDIR = "$PWD\.cache\mpl"
.\backend\venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001
```

Buka [aplikasi](http://127.0.0.1:8001/app/), pilih atau seret satu JPEG, PNG atau WebP statis. Pemilihan langsung mengirim gambar ke /api/upload untuk validasi lokal. Klik **Analisis gambar** untuk mengirim ulang ke /api/predict. Batas 10 MiB, 20 juta piksel dan 8192 piksel per sisi. Riwayat menampilkan maksimal 100 hasil terbaru. SQLite menyimpan metadata dan prediksi tanpa nama berkas atau gambar asli. Unggahan dapat memakai disk sementara.

[Dokumentasi API](http://127.0.0.1:8001/docs) dan [status](http://127.0.0.1:8001/api/health) tersedia di server yang sama. Model dimuat saat prediksi pertama. Untuk CPU tetapkan `$env:AI_DETECTOR_DEVICE = "cpu"` sebelum menjalankan server. Hentikan dengan Ctrl+C.

Git tidak menyertakan venv, dataset atau model. Pada mesin lain siapkan lingkungan sesuai backend/requirements.txt (termasuk build PyTorch cu124) dan checkpoint tepercaya models/cifake_cnn_v1/best.pt. Tanpa checkpoint prediksi mengembalikan 503. Lihat docs/phase3.md sampai docs/phase6.md untuk pipeline. Tidak ada instalasi npm atau build frontend.

## Pengujian dari root

Gunakan pengaturan direktori sementara di atas.

```powershell
.\backend\venv\Scripts\python.exe -m unittest discover -s tests -v
.\backend\venv\Scripts\python.exe -m pip check
node --check frontend/app.js
```

Jangan buka server ke publik. Skor belum dikalibrasi. Video belum didukung. Lihat [status](PROJECT_STATUS.md) dan [roadmap](ROADMAP.md).

## Evaluasi skor

Baca [laporan fase 8](docs/phase8.md) untuk perintah reproduksi dan hasil lintas generator. Kalibrasi CIFAKE memperburuk skor eksternal pada sampel kecil. Aplikasi tetap menggunakan skor mentah.

[Percobaan transfer learning fase 8.5](docs/phase85.md) membandingkan CNN aplikasi dengan EfficientNet-B0 dan ConvNeXt-Tiny. CNN tetap aktif.

[Audit fase 1–8.5 dan eksperimen berpasangan](docs/phase86.md) mencakup reproduksi kandidat khusus riset nonkomersial. Jalankan scripts/audit_local.py dengan venv proyek untuk memeriksa artefak lokal dan prediksi pada SQLite sementara. GET /api/info menyertakan model_status (missing, unchecked, loaded).
