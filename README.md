# AI Detector

Aplikasi lokal dengan akun terpisah untuk membandingkan gambar dengan pola kelas CIFAKE. Jalankan dari PowerShell dengan lingkungan Python 3.12 yang tersedia di komputer pengembangan.

```powershell
Set-Location D:\ai-detector
New-Item -ItemType Directory -Force .cache | Out-Null
$env:TEMP = $env:TMP = "$PWD\.cache"
$env:MPLCONFIGDIR = "$PWD\.cache\mpl"
.\backend\venv\Scripts\python.exe -m uvicorn serve:local --factory --app-dir backend --host 127.0.0.1 --port 8001 --no-proxy-headers --no-access-log
```

Perintah di atas menjalankan backend dengan akun `aziz`. Untuk beberapa akun, gunakan alternatif `.\backend\venv\Scripts\python.exe backend\serve.py aziz` di terminal privat. Ganti `aziz` dengan nama akun tetap atau berikan beberapa nama dipisahkan spasi. Terminal menampilkan kata sandi acak baru untuk tiap akun setiap server dimulai. Gunakan nama dan kata sandi tersebut dalam dialog browser atau HTTP Basic untuk semua endpoint. Menjalankan Uvicorn langsung tanpa akun menghasilkan 503. Jangan gunakan ulang nama akun untuk orang lain karena nama menentukan akses ke riwayat lama akun itu. Gunakan profil browser terpisah dan tutup seluruh sesi privat setelah selesai.

## Frontend React dalam terminal kedua

Gunakan Node.js 24 dan npm. Dari PowerShell terpisah, jalankan langkah berikut. Instalasi dengan npm ci cukup saat penyiapan atau setelah dependensi berubah.

```powershell
Set-Location D:\ai-detector
$env:TEMP = $env:TMP = "$PWD\.cache"
$env:npm_config_cache = "$PWD\.cache\npm"
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Buka [Vite lokal](http://127.0.0.1:5173/). Vite menyajikan antarmuka pengembangan dan meneruskan /api/ ke port 8001 dengan Host asli. Autentikasi browser diminta saat memuat riwayat pertama kali. Jangan menyimpan kata sandi di kode atau variabel VITE_. Jika dialog ditutup, klik Muat ulang pada riwayat. Hentikan setiap proses dengan Ctrl+C. Opsi --reload pada Uvicorn mengganti kata sandi setiap proses dimuat ulang.

Untuk memakai satu server, jalankan `npm.cmd run build` di frontend, lalu buka [build lokal FastAPI](http://127.0.0.1:8001/app/). Mulai ulang backend versi fase 9 dahulu agar membaca frontend/dist. Hanya index.html, app.js dan app.css dari build yang diizinkan. Ulangi build setelah perubahan UI.

Di halaman analisis, pilih atau seret satu JPEG, PNG atau WebP statis. Pemilihan langsung mengirim gambar ke /api/upload untuk validasi lokal. Klik **Analisis gambar** untuk mengirim ulang ke /api/predict. Batas 10 MiB, 20 juta piksel dan 8192 piksel per sisi. Riwayat menampilkan maksimal 100 hasil terbaru. SQLite menyimpan metadata dan prediksi tanpa nama berkas atau gambar asli. Unggahan dapat memakai disk sementara.

[Dokumentasi API](http://127.0.0.1:8001/docs) dan [status](http://127.0.0.1:8001/api/health) tersedia di server yang sama. Model dimuat saat prediksi pertama. Untuk CPU tetapkan `$env:AI_DETECTOR_DEVICE = "cpu"` sebelum menjalankan server. Hentikan dengan Ctrl+C.

Git tidak menyertakan venv, dataset atau model. Pada mesin lain siapkan lingkungan sesuai backend/requirements.txt (termasuk build PyTorch cu124) dan checkpoint tepercaya models/cifake_cnn_v1/best.pt. Tanpa checkpoint prediksi mengembalikan 503. Lihat docs/phase3.md sampai docs/phase6.md untuk pipeline.

## Pengujian dari root

Gunakan pengaturan direktori sementara dan cache npm di atas. Instal dependensi frontend terlebih dahulu. Build menjalankan pemeriksaan tipe TypeScript sebelum pengujian aset.

```powershell
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend test
.\backend\venv\Scripts\python.exe -m unittest discover -s tests -v
.\backend\venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend run test:browser
```

Tes browser Windows membutuhkan Chrome, port 5174 kosong, checkpoint lokal terverifikasi, dan sampel train/REAL CIFAKE. Tes memakai profil browser dan SQLite sementara serta server API pada port acak.

Jangan buka server ke publik. Skor belum dikalibrasi. Video belum didukung. Lihat [status](PROJECT_STATUS.md) dan [roadmap](ROADMAP.md).

## Evaluasi skor

Baca [laporan fase 8](docs/phase8.md) untuk perintah reproduksi dan hasil lintas generator. Kalibrasi CIFAKE memperburuk skor eksternal pada sampel kecil. Aplikasi tetap menggunakan skor mentah.

[Percobaan transfer learning fase 8.5](docs/phase85.md) membandingkan CNN aplikasi dengan EfficientNet-B0 dan ConvNeXt-Tiny. CNN tetap aktif.

[Audit fase 1–8.5 dan eksperimen berpasangan](docs/phase86.md) mencakup reproduksi kandidat khusus riset nonkomersial. Jalankan scripts/audit_local.py dengan venv proyek untuk memeriksa artefak lokal dan prediksi pada SQLite sementara. GET /api/info menyertakan model_status (missing, unchecked, loaded).

## Fase 9 lokal

Gunakan satu proses di 127.0.0.1 tanpa proxy. Jangan teruskan port. HTTP Basic tanpa TLS hanya untuk loopback di mesin tepercaya. Siapa pun yang menguasai terminal atau berkas SQLite bisa mengakses data. Semua rute memeriksa Host dan menolak Origin asing serta permintaan browser lintas situs yang ditandai Fetch Metadata.

Setiap akun memiliki kuota 30 POST dan 120 permintaan lainnya dalam jendela bergulir 60 detik. Validasi dan prediksi masing-masing memakai satu POST. Maksimal dua POST aktif untuk seluruh proses. Setelah 20 kegagalan autentikasi per menit secara global, permintaan tanpa kredensial valid juga mendapat 429. Ikuti Retry-After. Penghitung direset saat proses berhenti.

Tabel account_history menyimpan 100 hasil terbaru per akun. Tombol Hapus riwayat saya memanggil DELETE /api/history untuk akun aktif. Tabel history lama tanpa pemilik tetap utuh dan tidak ditampilkan. Penghapusan logis tidak menjamin penghapusan fisik dari disk.

Untuk mengulang pengukuran Windows dengan checkpoint terverifikasi dan data latih lokal, gunakan pengaturan cache di atas lalu jalankan `.\backend\venv\Scripts\python.exe -m scripts.bench_local`. Dua klien TestClient masing-masing mengirim 10 prediksi setelah pemanasan ke SQLite sementara. Target awal p95 di bawah 500 ms dan PeakWorkingSet64 di bawah 2 GiB. Pengukuran tidak mencakup jaringan, VRAM, unggahan maksimum atau beban berkepanjangan.

## Fase 9.6 - Perbandingan opsional

Untuk riset pribadi nonkomersial, pilih **Tekstur 224 px · versi lama** pada menu **Pembanding visual** sebelum analisis. Mulai ulang backend jika masih memakai versi lama dan ulangi build bila memakai /app/. POST /api/predict?compare_texture=true menambahkan detection.research berisi model dan label pada hasil serta riwayat. Skor tetap milik CNN. Tanpa opsi ini respons lama tetap sama. Model pembanding salah menandai 14 dari 23 referensi eksternal sebagai AI. Jangan gunakan sebagai bukti. Lihat [evaluasi dan batas penggunaan](docs/phase96.md).

Perbandingan dan tes browser 375 px memerlukan models/phase96_research/texture.npz serta .cache/torch/hub/checkpoints/efficientnet_b0_rwightman-7f5810bc.pth dengan hash tepercaya. Bila berkas tidak tersedia, nonaktifkan perbandingan. Mode biasa hanya membutuhkan checkpoint CNN.

## Fase 9.7 - Pemeriksaan asal gambar

Gunakan backend/requirements.txt terbaru termasuk c2pa-python. Mulai ulang Uvicorn dan muat ulang UI. Unggah lagi file asli untuk analisis baru. Pemeriksaan lokal otomatis menambahkan detection.provenance (ai_declared, no_declaration, unverified atau unavailable) dan detection.corner_mark (boolean) pada prediksi dan riwayat baru. Nilai false termasuk kasus gambar terlalu kecil. Tidak ada bukti keaslian dari ketiadaan tanda. Identitas penerbit C2PA tidak diverifikasi. Skor mentah CNN hanya tersedia di Rincian model visual. Tes Chrome 375 px memerlukan datasets/raw/phase8/nanobanana/p001.png beserta model riset. Lihat [hasil dan batas fase 9.7](docs/phase97.md).


## Fase 9.8 - Interpretasi hasil

Panel dan riwayat menggunakan kesimpulan yang sama. Urutan tampilan mengutamakan deklarasi C2PA, petunjuk pola sudut, konflik model, lalu kemiripan visual. Skor 0 sampai 1 di Rincian model visual berasal dari CNN saja. Jangan membacanya sebagai peluang keaslian. Nilai API dan data SQLite tidak berubah. Untuk tes aturan tampilan dengan Node 24 jalankan `node --test frontend/conclusion.test.mjs` dari root.

## Fase 9.9 - Validasi awal foto

Dari root dengan cache di atas, jalankan sekali `.\scripts\fetch99.ps1` untuk mengambil salinan penampil [OpenFake](https://huggingface.co/datasets/ComplexDataLab/OpenFake) khusus riset lokal dari core/validation. Skrip membatasi 20 percobaan masing-masing 2 MiB, maksimal delapan per kelas. Urutan layanan dapat berubah. Simpan folder lokal datasets/raw/phase99 untuk mengulang pada sampel yang sama. Jalankan `.\backend\venv\Scripts\python.exe -m scripts.evaluate99` tanpa jaringan. Dua kolom terakhir menunjukkan pilihan AI oleh CNN (1 berarti AI) pada salinan penampil dan JPEG kualitas 80. Lihat PROJECT_STATUS.md untuk keterbatasan hash dan sampel.

Untuk perluasan jalankan `.\scripts\fetch99.ps1 -Extend` setelah pengambilan awal. Opsi ini memilih sampai 16 gambar per kelas dari baris 100–199 dengan maksimal 36 percobaan. Jalankan `.\backend\venv\Scripts\python.exe -m scripts.evaluate99 --compare` dengan bobot riset fase 9.6 untuk [perbandingan kumulatif](docs/phase99.md). Baris per gambar diikuti rekap per sumber dan total. Hanya untuk riset nonkomersial.

## Fase 9.10 - Kandidat foto untuk riset lokal

Gunakan cache D, venv proyek, 48 sampel validasi fase 9.9 dan bobot EfficientNet-B0 terverifikasi fase 9.6. Dua perintah pertama memerlukan jaringan dan hanya untuk penyiapan data latih. Unduhan mencakup maksimal 2.600 baris awal OpenFake core/train dengan batas 2 MiB per gambar. Opsi --recover mencoba halaman kosong dalam kelompok 25 baris. Untuk mengulang pelatihan pada data yang sama gunakan hanya perintah terakhir tanpa mengubah folder data.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.fetch910
.\backend\venv\Scripts\python.exe -m scripts.fetch910 --recover
.\backend\venv\Scripts\python.exe -m scripts.train910
```

Simpan datasets/raw/phase910 dan datasets/raw/phase99 secara lokal. Urutan data layanan dapat berubah. Bobot kepala klasifikasi, manifest dan laporan berada di models/phase910_research dalam subfolder berdasarkan hash manifest. Aplikasi tidak memuat kandidat ini.

## Fase 9.11 - Validasi ponsel

Gunakan pengaturan cache di atas, kandidat lokal fase 9.10 dan data OpenFake yang sesuai manifest. Perintah pertama mengambil 60 JPEG [HDR+ Google](https://www.hdrplusdata.org/dataset.html) ke datasets/raw/phase911, maksimal 10 MiB per gambar. Jalankan hanya saat penyiapan. Perintah kedua berjalan tanpa jaringan dan memeriksa kemiripan dengan data fase 9.10 sebelum membandingkan ambang. Dalam setiap pasangan hasil, angka pertama untuk JPEG HDR+ atau salinan OpenFake dan angka kedua untuk kompresi ulang JPEG kualitas 80.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.fetch911
.\backend\venv\Scripts\python.exe -m scripts.evaluate911
```

## Fase 9.12 - Perbandingan arsitektur foto

Untuk riset lokal nonkomersial, siapkan cache D, bobot EfficientNet-B0 dan ConvNeXt-Tiny fase 8.5 serta data dan model fase 9.9 sampai 9.11. Kedua perintah pertama memerlukan jaringan dan hanya digunakan untuk penyiapan awal. Sediakan ruang kosong minimal 24 GiB agar cukup bila setiap gambar OpenFake mencapai batas ukuran. Gunakan data lokal yang sama untuk reproduksi karena urutan layanan dapat berubah.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.fetch912
.\backend\venv\Scripts\python.exe -m scripts.phones912
.\backend\venv\Scripts\python.exe -m scripts.features912
.\backend\venv\Scripts\python.exe -m scripts.features912 --jpeg
.\backend\venv\Scripts\python.exe -m scripts.train912
```

OpenFake core/train dimulai pada offset 2600, maksimal 10.500 baris tambahan dan 2 MiB per gambar. Foto Commons disimpan bersama sumber, atribusi dan lisensi di datasets/raw/phones912. Foto ponsel tidak digunakan untuk melatih model. Cache fitur berada di .cache/phase912_v1. Opsi --jpeg hanya menyiapkan versi kompresi untuk evaluasi. Kandidat beserta manifest dan laporan lokal disimpan terpisah di models/phase912_research. Lihat [metode dan hasil](docs/phase912.md).

## Fase 9.13 - Sampel foto latih

Gunakan cache dan venv seperti di atas. Dua perintah pertama mengambil foto dari Wikimedia Commons dengan batas 12 MiB per perangkat dan 60 MiB foto per pemanggilan, di luar metadata. Lewati keduanya untuk memakai salinan lokal. Opsi --phones menambah lima model ponsel dari Samsung, Xiaomi, Huawei dan OnePlus.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.fetch913
.\backend\venv\Scripts\python.exe -m scripts.fetch913 --phones
.\backend\venv\Scripts\python.exe -m scripts.prepare913
```

Langkah terakhir membutuhkan manifest, metadata ponsel dan cache fitur asli fase 9.12. Hasilnya berupa manifest tambahan khusus latih di datasets/raw/phase913/manifests. Gunakan hash dalam [laporan fase 9.13](docs/phase913.md) untuk mengenali versi yang dilaporkan. Urutan dan isi Commons dapat berubah.

## Fase 9.14 - Perbandingan setelah penambahan foto

Untuk riset lokal nonkomersial, gunakan pengaturan cache di D dan venv di atas. Siapkan manifest, laporan, tiga bobot dan cache fitur asli serta JPEG 80 fase 9.12, dua ekstraktor terverifikasi, manifest kumulatif dan 60 JPEG fase 9.13. Jalankan dari root tanpa unduhan tambahan.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.train914
```

Fitur baru tersimpan di .cache/phase914_v1. Manifest, klasifikator dan laporan berada di models/phase914_research dalam direktori bernama hash manifest tambahan. [Hasil fase 9.14](docs/phase914.md) belum memenuhi target untuk mengganti CNN.

## Fase 9.14.1 - Pembanding gabungan di aplikasi

Mulai ulang backend lokal dan muat ulang frontend. Untuk /app/ gunakan build terbaru. Pilih **Pembanding visual → Gabungan 9.14 · eksperimen**, unggah berkas asli dan klik **Analisis gambar**. Hasil dan riwayat menampilkan dua label. Riwayat lama mengikuti aturan tampilan baru tanpa analisis ulang atau perubahan pada data tersimpan.

Untuk riset pribadi nonkomersial, POST /api/predict?compare_combined=true menambahkan detection.research dengan model combined914 dan label. Skor tetap milik CNN. Tanpa parameter, CNN tetap bawaan. Memilih dua pembanding sekaligus menghasilkan 400. Jika bobot tidak tersedia atau gagal diverifikasi, API mengembalikan 503. Mode gabungan dan tes browser memerlukan kedua ekstraktor fase 9.12 dan combined.npz terverifikasi dari fase 9.14 di models/phase914_research dalam direktori hash manifest kumulatif 9.13.

Deklarasi C2PA dan petunjuk pola sudut tetap diprioritaskan. Tanpa keduanya, hasil CNN saja, pembanding tekstur lama, atau konflik label ditampilkan sebagai **Tidak dapat dipastikan**. Jika CNN dan gabungan sepakat, tampilan menyebut kemiripan visual. Kesepakatan tidak membuktikan asal gambar. Aturan ini tidak memakai ambang probabilitas karena skor belum dikalibrasi. Lihat [batas validasi kandidat](docs/phase914.md).

## Fase 9.15 - Validasi terpisah

Gunakan Node 24, venv dan cache D seperti di atas. Siapkan artefak fase 9.14.1, manifest 9.12 dan 9.13, cache fitur 9.12 serta 9.14 dan metadata lokal OpenFake serta Commons sebelumnya. Perintah pertama memerlukan jaringan dan hanya untuk penyiapan awal. Lewati jika datasets/raw/phase915 sudah tersedia. Ketersediaan dan urutan sumber daring dapat berubah.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.fetch915
.\backend\venv\Scripts\python.exe -m scripts.evaluate915
```

Laporan per gambar disimpan di .cache/phase915. [Hasil dan batas fase 9.15](docs/phase915.md) mencakup 55 sumber dan dua simulasi JPEG. Tidak ada perubahan model atau aturan website.

## Fase 9.17 — Data latih seimbang

Gunakan venv dan cache D sesuai bagian pengujian. Siapkan manifest 9.12 dan 9.13, metadata beserta gambar validasi 9.15, serta indeks lokal .cache/phase915/prior.json atau semua artefak untuk menghitung ulang indeks dengan scripts.evaluate915.prior. Dua perintah pertama mengakses jaringan. Lewati bila sumber lokal sudah lengkap. Gunakan untuk riset lokal nonkomersial sesuai [ketentuan OpenFake](https://huggingface.co/datasets/ComplexDataLab/OpenFake) dan lisensi tiap foto Commons.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.phones917
.\backend\venv\Scripts\python.exe -m scripts.fetch917
.\backend\venv\Scripts\python.exe -m scripts.prepare917
```

Berkas mentah di datasets/raw/phase917 mencakup cadangan. Pakai hanya manifest di datasets/processed/phase917 untuk eksperimen. additions berisi data tambahan dengan jalur relatif ke direktori mentah, sumber, label (0 referensi, 1 AI) dan metadata. train memuat daftar gabungan, dengan part old, new dan extra mengikuti manifest fase 9.14 dan part phase917 merujuk ke additions melalui sha. Gunakan satu daftar per eksperimen agar data tambahan tidak terhitung dua kali. Jangan gunakan baris ini untuk evaluasi akhir. Isi unduhan dan urutan sumber daring bisa berubah.

## Fase 9.18 — Perbandingan augmentasi

Gunakan venv dan cache D di atas. Siapkan manifest dan sumber 9.17, cache 9.12 dan 9.14, bobot ekstraktor terverifikasi, model gabungan 9.14 dan 9.16, serta data dan laporan lokal fase 9.15. Perintah berikut hanya menggunakan data lokal.

```powershell
.\backend\venv\Scripts\python.exe -m scripts.pack918
.\backend\venv\Scripts\python.exe -u -m scripts.features918
.\backend\venv\Scripts\python.exe -u -m scripts.train918
```

Fitur tersimpan di .cache/phase918_v1 dan hasil di models/phase918_research. Control memakai sumber asli. Augmented menambahkan JPEG kualitas 70 dengan sisi maksimum 1.280 piksel dan simulasi skala dalam area 720 × 1.280. Skrip memakai 250 sumber per kelas per transformasi dari tambahan 9.17, dipilih menurut urutan SHA. Satu sumber berbobot total satu. Keduanya menggunakan StandardScaler dan regresi logistik alpha 100 dengan ambang margin nol. Hanya kepala linear yang dilatih. Lihat [hasil dan batas](docs/phase918.md).

## Fase 9.19 — Kamera ponsel dan CLIP

Gunakan cache D, venv dan CUDA. Siapkan sumber dan manifest 9.17, indeks sebelumnya, fase 9.15 beserta laporan, model 9.14, 9.16 dan 9.18, serta cache 9.18. Gunakan checkpoint [ViT-B/32 resmi](https://github.com/openai/CLIP/blob/main/clip/clip.py) di .cache/torch/hub/checkpoints/ViT-B-32.pt. Skrip memeriksa SHA-256 sebelum memuat TorchScript. Untuk riset lokal nonkomersial. Simpan atribusi dan lisensi beserta foto.

Tiga perintah pertama memakai jaringan dan hanya diperlukan saat menyiapkan sumber baru. Gunakan salinan lokal bila tersedia. Ketersediaan dan urutan foto Commons dapat berubah. Jangan gabungkan beberapa manifest dari percobaan berbeda.

```powershell
.\backend\venv\Scripts\python.exe -u -m scripts.commons919
.\backend\venv\Scripts\python.exe -u -m scripts.fetch919
.\backend\venv\Scripts\python.exe -u -m scripts.hdr919
.\backend\venv\Scripts\python.exe -u -m scripts.clip919
.\backend\venv\Scripts\python.exe -u -m scripts.clip919 --phones
.\backend\venv\Scripts\python.exe -u -m scripts.prepare919
```

Selanjutnya jalankan `.\backend\venv\Scripts\python.exe -u -m scripts.train919 HASH` dengan mengganti HASH memakai 64 karakter pada baris terakhir prepare919. Laporan tersimpan di models/phase919_research/HASH/report.json. Baca [laporan 9.19](docs/phase919.md) untuk komposisi dan batas pengukuran.

## Fase 9.20 — Gabungan model visual

Gunakan venv dan cache D seperti di atas. Siapkan manifest 9.12–9.14, tambahan 9.17, data dan laporan 9.15, manifest dan laporan 9.19, combined.npz 9.16, clip_phone.npz 9.19 serta cache fitur phase918_v1/source, phase919_clip dan phase919_comparison. Tanpa cache pembanding iPhone diperlukan GPU CUDA dan bobot ekstraktor 9.12 terverifikasi. Dari root jalankan `.\backend\venv\Scripts\python.exe -u -m scripts.train920`. Hasil lokal ada di models/phase920_research. stack.npz menyimpan penggabung terlatih dengan urutan masukan margin 9.16 lalu CLIP ponsel 9.19. Rata-rata margin tidak memerlukan bobot tambahan. Lihat [hasil dan batas riset](docs/phase920.md).
