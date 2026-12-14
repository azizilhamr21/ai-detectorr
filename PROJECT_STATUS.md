# Status 12 Desember 2026

Audit awal atas main ff3564e, bersih dan sama dengan origin/main. README kosong, docs fase 2–6 tersedia. Belum ada roadmap, AGENTS.md atau implementasi frontend. Midnight Navy diterapkan pertama kali pada fase 7 di branch development.

## Bukti lokal

- Hitung berkas mentah 120.000. Manifest 118.664, ditolak 1.336 karena piksel duplikat menurut laporan. Latih 78.962, validasi 19.740, uji 19.962. Piksel seluruh data tidak dihitung ulang.
- CNN RGB 32 × 32, epoch terbaik 4. SHA-256 best.pt dan test.csv cocok dengan evaluation_report.json. Laporan CIFAKE mencatat akurasi 93,73%, F1 kelas AI 93,56%, 377 foto asli salah ditandai AI dan 875 gambar AI terlewat. Evaluasi penuh tidak diulang.
- Fase 7 menyajikan tiga aset tetap di /app/ melalui FastAPI. API lama tetap tersedia. Pratinjau setelah validasi, dua skor, perangkat, status galat dan riwayat memakai server lokal.
- 51 tes unittest lulus termasuk integrasi, penolakan header MP4 dan pembatasan aset. pip check dan node --check lulus. Belum ada lint atau build frontend. Uji satu sampel CIFAKE melalui TestClient menghasilkan HTTP 200 untuk validasi dan prediksi CUDA serta entri SQLite sementara yang cocok.
- Chrome headless berhasil memilih berkas, menampilkan hasil dan riwayat menggunakan model asli dengan iframe 375 px, lebar konten dan area tampilan sama-sama 360 px. Hanya proses uji mengizinkan iframe sesama origin. Aplikasi memblokir iframe. Belum ada tes lintas browser atau evaluasi aksesibilitas lengkap.

## Batas dan utang teknis

Skor softmax belum dikalibrasi. Belum ada bukti generalisasi lintas generator atau video. Status model not_loaded normal sebelum prediksi pertama. /api/info melaporkan missing, unchecked atau loaded. Validasi isi terjadi saat pemuatan. Fallback CUDA saat pemindahan model tidak mencakup semua kegagalan inferensi.

Validasi dan prediksi mengirim berkas dua kali. Inferensi memakai satu kunci. Batas dua POST aktif mengurangi tekanan memori, namun belum ada kuota RAM keras. Jangan publikasikan. TestClient memberi peringatan deprekasi httpx. Belum dilakukan audit kerentanan paket. Lihat hasil fase 8 di bawah.

## Fase 8 — Evaluasi selesai

Kalibrasi suhu membantu CIFAKE tetapi memperburuk skor pada 23 sampel eksternal. Model melewatkan 10 dari 12 gambar AI eksternal. Keputusan saat ini adalah mempertahankan skor mentah dan menampilkan peringatan di UI. Lihat [metode dan batas interpretasi](docs/phase8.md). Checkpoint dan API tetap sama. 56 tes lulus, termasuk 5 tes baru. Fase 9 berikutnya mencakup keamanan dan kinerja. Perlu evaluasi eksternal lebih besar sebelum penggunaan umum.

## Fase 8.5 — Eksperimen ringan selesai

Dua kali pengujian CUDA menghasilkan JSON identik. EfficientNet-B0 mendeteksi 10/12 gambar AI eksternal tetapi salah menandai 6/12 referensi. ConvNeXt-Tiny salah menandai 11/12 referensi. Aplikasi tetap memakai CNN lama. 60 tes lulus. Lihat [metode dan hasil](docs/phase85.md). Pelatihan multi-generator skala besar dan penggantian model belum dilakukan. Fase 9 tetap berfokus pada keamanan dan kinerja.

## Fase 8.6 — Pilihan A dan audit

[Audit dan hasil](docs/phase86.md). Dua eksperimen CUDA menghasilkan laporan identik dan parameter kandidat cocok. EfficientNet-B0 benar pada 190/237 gambar berpasangan, namun 20/96 foto salah ditandai AI. Kandidat khusus riset nonkomersial tetap terpisah. CNN aktif tidak berubah. 65 tes lulus. Sebelum rilis perlu menekan positif palsu, memperluas uji independen, dan menyelesaikan kontrol akses serta kinerja fase 9.

## Fase 9 - Kontrol lokal dan pengukuran awal

Peluncur backend/serve.py mengikat 127.0.0.1 dengan HTTP Basic dan kata sandi sementara per akun. Nama akun tetap menentukan pemilik riwayat. Tabel lama tanpa pemilik tidak diubah. Tabel baru dibatasi 100 hasil per akun dan mendukung penghapusan per akun. Kuota per menit dan batas dua POST aktif berlaku untuk satu proses.

71 tes lulus termasuk isolasi baca dan hapus, retensi, aset, asal permintaan, unggahan serentak dan pemulihan. pip check dan node --check lulus. Benchmark CUDA dua klien setelah pemanasan menyimpan 20/20 prediksi dalam SQLite sementara. p95 99,72 ms dan puncak RAM proses 704 MiB memenuhi target lokal 500 ms dan 2 GiB untuk gambar latih CIFAKE kecil. Belum diuji melalui browser, jaringan, gambar maksimum atau beban lama. Belum siap publik. Model dan kalibrasi tidak berubah.

## Fase 9.5 - Migrasi frontend selesai lokal

React 19, Vite 7, TypeScript, Tailwind CSS 4 dan Lucide menggunakan palet Midnight Navy. Jalankan Uvicorn lewat factory serve:local dan npm run dev dalam terminal terpisah sesuai README. Vite di 127.0.0.1:5173 meneruskan /api/ ke backend 8001. Antarmuka pengembangan dapat dimuat tanpa login, sedangkan data API memerlukan autentikasi. FastAPI melayani tiga aset hasil build dari frontend/dist di /app/ setelah restart. Kontrak prediksi dan checkpoint tetap.

72 tes Python dan pip check lulus. Pemeriksaan tipe tsc dan build Vite lulus. npm audit melaporkan nol kerentanan saat pemeriksaan. Chrome headless 1280 px lewat Vite dan 375 px lewat build FastAPI lulus dengan HTTP Basic, penolakan berkas rusak, pratinjau, prediksi asli, dua skor, baca dan hapus riwayat di SQLite sementara. Sampel latih dipakai untuk pengujian fungsi saja. Belum menguji perangkat fisik atau browser lain.

## Fase 9.6 - Pembanding tekstur opsional

[Evaluasi](docs/phase96.md) mencatat 225/237 benar pada data berpasangan dibanding 147/237 untuk CNN. Recall tambahan AI saja 271/293. Pada 47 sampel eksternal, kandidat benar 22/47 dengan 14/23 referensi salah ditandai AI. Target eksternal gagal. CNN tetap bawaan dan skor mentahnya tetap ditampilkan. Pembanding tersedia khusus riset nonkomersial melalui pilihan eksplisit. Tidak ada data pribadi pengguna yang diuji.

76 tes Python, pip check, pemeriksaan tipe TypeScript, build dan uji Chrome 1280 px (CNN) serta 375 px (perbandingan dan riwayat) lulus dengan SQLite sementara. Belum ada uji baru berimbang untuk generator modern.

## Fase 9.7 - Petunjuk asal gambar

[Pengujian terpisah](docs/phase97.md) menemukan deklarasi penggunaan AI dalam 8/8 PNG Nano Banana baru dan pola bintang pada 7/8 versi JPEG kualitas 80. Simulasi dengan bingkai melewatkan semua tanda. Kedua pemeriksaan tidak mengubah model. Belum ada pengujian berkas asli pengguna atau set kamera smartphone baru. 79 tes Python, pip check, tipe TypeScript, build, Chrome 1280 dan 375 px lulus. Riwayat pengujian memakai SQLite sementara.

## Fase 9.8 - Interpretasi skor

Pada evaluasi deskriptif ulang 47 gambar eksternal fase 8 dan 8.5 (scripts.texture_probe.legacy, Detector.predict, scores.REAL >= 0,90), 22 mendapat skor foto asli tinggi termasuk 10 gambar AI. Tidak ada penyetelan dengan data uji. UI memisahkan kesimpulan dari rincian skor mentah. Persentase keaslian belum tervalidasi. Pelatihan ulang dan perluasan data belum dilakukan. Dua tes aturan Node mencakup empat kombinasi riwayat, 79 tes Python, pip check, pemeriksaan tipe, build dan Chrome 1280 serta 375 px lulus.

Ringkasan hasil dan riwayat memakai aturan yang sama. Skor mentah tersedia di Rincian model visual. Dua tes ringkasan, 79 tes Python, pip check, lint TypeScript, build dan Chrome 1280 serta 375 px lulus setelah perubahan tampilan. Uji Chrome mencakup PNG dengan deklarasi AI dan JPEG hasil konversi pada layar 375 px. Model tetap sama.

## Fase 9.9 - Validasi foto

Video ditunda. Dari 23 referensi berlabel real yang hash-nya diperiksa oleh scripts.texture_probe.legacy, 14 memiliki sisi terpendek minimal 480 px. visible_mark tidak menemukan pola sudut pada 14 foto tersebut. Sembilan foto terlalu kecil dan dikeluarkan dari hitungan. Hasil ini hanya mengukur pemeriksaan pola sudut pada data lama. Validasi independen dengan foto ponsel dan gambar AI modern masih terbuka.

Audit sumber fase 9.9 menemukan 120.000 berkas CIFAKE, 23 berkas fase 8, 24 fase 8.5, 11 partisi fase 8.6 dan 8 berkas fase 9.7 di datasets/raw. Jumlah berkas tidak menunjukkan jumlah gambar unik. Folder real dan ai_generated di akar data mentah masih kosong.

Kandidat untuk evaluasi lokal
- [DOCCI](https://google.github.io/docci/) untuk referensi foto berlisensi CC BY 4.0. Catat atribusi dan perubahan. Jangan menyimpulkan jenis perangkat tanpa bukti.
- [OpenFake](https://huggingface.co/datasets/ComplexDataLab/OpenFake) untuk riset deteksi gambar sintetis modern. Periksa ketentuan tiap sumber sebelum impor. Pilih baris dengan generator tercatat dan hindari label berbasis komunitas. Sebagian referensi uji berasal dari DOCCI sehingga kedua koleksi berpotensi tumpang tindih.

OpenFake menyediakan bagian validasi khusus sehingga bagian latih tidak diperlukan untuk audit ini. Simpan bagian uji resmi untuk evaluasi akhir. Kelompokkan menurut sumber, periksa hash piksel dan kemiripan sebelum pembagian. Semua versi kompresi dan tangkapan layar mengikuti kelompok gambar asal.

### Uji awal OpenFake core/validation

Dari 100 baris pertama dipilih delapan salinan penampil yang dapat diunduh per kelas sesuai urutan dan batas ukuran. Pilihan ini bias terhadap berkas kecil. Semua hash berkas berbeda dari image_sha256 sumber. Tidak ada duplikat ID, hash sumber, piksel RGB atau pasangan dHash berjarak maksimal lima bit di dalam sampel. Irisan dengan data lama belum diperiksa.

CNN benar 9/16 (56,25%). Positif palsu 0/8 pada enam LAION dan dua Pexels menurut label penyedia. Recall AI 1/8 (12,5%). SD-3.5 terdeteksi 1/2. Midjourney-6, FLUX.2-klein-4b, flux-mvc5000, animagine-xl-4.0, playground-v2.5-1024px-aesthetic dan wan-video-2.2 masing-masing 0/1. Semua masukan berupa gambar statis. Semua label prediksi tetap setelah kompresi JPEG 80. Kedua versi dihitung berpasangan. Ini belum mengukur kemampuan umum per generator atau asal kamera. Tidak ada pelatihan, perubahan ambang atau akses partisi uji akhir.

### Perluasan validasi OpenFake

[Hasil kumulatif 48 gambar](docs/phase99.md) mencakup 16 gambar awal. CNN benar 24/48 dan tekstur 25/48 pada salinan penampil. Tekstur salah menandai 14/24 referensi sehingga tetap opsional. Belum ada validasi kamera ponsel terkonfirmasi atau pelatihan baru. Sebanyak 79 tes Python, dua tes Node, pip check, lint, build dan Chrome 1280 serta 375 px lulus.

## Fase 9.10 - 13 Desember 2026

[Kandidat foto](docs/phase910.md) dilatih dari 2.207 gambar OpenFake dengan ekstraksi fitur CUDA pada GTX 1650 Ti. Validasi 34/48 benar, recall AI 17/24 dan positif palsu 7/24. Setelah JPEG 80, 33/48 benar. Target belum terpenuhi. CNN tetap bawaan. Manifest dan hash kepala klasifikasi terverifikasi. Sebanyak 82 tes Python, dua tes Node, pip check, lint, build serta Chrome 1280 dan 375 px lulus. Tidak ada evaluasi akhir, perubahan API atau SQLite pengguna.

## Fase 9.11 - 13 Desember 2026

[Validasi ponsel](docs/phase911.md) menggunakan 60 JPEG HDR+ Google. Satu gambar tersaring, 30 untuk pengembangan dan 29 untuk validasi. Ambang eksperimen menurunkan positif palsu ponsel dari 9/29 ke 2/29 tetapi deteksi AI OpenFake turun dari 17/24 ke 11/24. Aplikasi tetap menggunakan CNN, tanpa perubahan bobot, ambang, API atau SQLite pengguna. Sebanyak 85 tes Python, dua tes Node, pip check, lint, build dan Chrome 1280 serta 375 px lulus.

## Fase 9.12 - 13 Desember 2026

[Perbandingan tiga kandidat](docs/phase912.md) memakai 10.361 gambar latih dan dua ekstraktor beku pada GTX 1650 Ti. Gabungan benar 41/48 pada regresi OpenFake, mendeteksi 22/24 gambar AI tetapi salah menandai 5/24 referensi OpenFake dan 6/29 foto ponsel modern. CNN tetap bawaan. Manifest serta hash bobot kandidat terverifikasi. Sebanyak 88 tes Python, dua tes Node, pip check, lint, build, Chrome 1280 dan 375 px lulus. Tidak ada perubahan API atau database pengguna.

## Fase 9.13 - 13 Desember 2026

[Manifest tambahan](docs/phase913.md) memuat 23 foto latih dari empat model perangkat, termasuk delapan foto ponsel. Pemeriksaan terhadap 10.497 entri fase 9.12 selesai. Belum ada pelatihan, evaluasi akhir atau perubahan model aplikasi, API dan SQLite pengguna. Sebanyak 90 tes Python, dua tes Node, lint, build, pip check dan Chrome 1280 serta 375 px lulus.

Perluasan ponsel menambah 37 JPEG dari lima model. Manifest kumulatif terverifikasi mencakup 60 foto dari sembilan model, termasuk 45 foto ponsel. Seluruh 23 entri awal tetap identik. Sebanyak 91 tes Python, dua tes Node, lint, build, pip check dan Chrome 1280 serta 375 px lulus. Peringatan deprekasi httpx pada TestClient masih muncul. Model aktif tetap CNN CIFAKE.

## Fase 9.14 - 13 Desember 2026

[Tiga klasifikator](docs/phase914.md) dilatih pada 10.421 gambar. Gabungan benar 43/48 di OpenFake, mendeteksi 22/24 AI dan salah menandai 3/24 referensi OpenFake, 2/29 HDR+ dan 5/29 ponsel modern. Hasil dasar, manifest dan hash bobot terverifikasi. CNN tetap aktif. Tidak ada akses uji akhir atau perubahan API dan SQLite pengguna. Sebanyak 94 tes Python, dua tes Node, lint, build, pip check serta Chrome 1280 dan 375 px lulus. Peringatan deprekasi httpx masih muncul.

## Fase 9.14.1 - Pembanding gabungan lokal

Integrasi opsional 9.14 mempertahankan CNN, pembanding tekstur lama, C2PA dan struktur SQLite. Inferensi gabungan pada 48 gambar regresi OpenFake menghasilkan 43 benar, 22/24 AI terdeteksi dan 3/24 referensi salah ditandai AI. Ini hasil kandidat saja. Akurasi aturan tampilan baru belum diukur secara independen. Lima JPEG pengguna belum tersedia untuk analisis ulang.

Sebanyak 98 tes Python, tiga tes Node, lint TypeScript, build, pip check dan Chrome 1280 serta 375 px lulus. Tes browser menggunakan SQLite sementara dan mencakup unggahan rusak, CNN, kedua pembanding, riwayat dan penghapusan. Peringatan deprekasi httpx masih muncul. Tidak ada pelatihan ulang atau akses uji akhir.

## Fase 9.15 - 13 Desember 2026

[Validasi 55 sumber baru](docs/phase915.md) menemukan 8/32 positif palsu ponsel pada Gabungan 9.14 dan 21/23 AI terdeteksi. Website dengan pembanding gabungan menampilkan 15/32 foto dan 17/23 gambar AI sebagai tidak pasti. Simulasi JPEG 1.280 mengubah satu label. Belum ada pengujian berkas WhatsApp pengguna atau generator yang belum dikenal. Tidak ada perubahan bobot, API, SQLite pengguna atau evaluasi akhir. Sebanyak 101 tes Python, tiga tes Node, lint, build, pip check dan Chrome 1280 serta 375 px lulus.

## Audit lokal 14 Desember 2026

Pada development 96c5b76, 101 tes Python, tiga tes Node, lint TypeScript, build, pip check dan Chrome 1280 serta 375 px lulus. SHA-256 CNN dan laporan 9.15 cocok dengan referensi proyek. Tidak ada evaluasi ulang uji akhir. Pemeriksaan terpisah mereproduksi HTTP 403 pada GET /app/ dengan TestClient bawaan scripts/audit_local.py. Skrip lengkap tidak dijalankan. Loader CNN mencatat hash setelah pemuatan tanpa membandingkannya dengan referensi.

## Fase 9.16 — 14 Desember 2026

Latih ulang klasifikator gabungan pada 10.421 contoh lama dengan fitur beku. Bobot kelas referensi 1,6 kali setelah penyeimbangan, dengan pengali tambahan 4 untuk 60 foto fase 9.13. Bobot dinormalisasi, alpha 100 dan ambang nol tetap. Untuk reproduksi gunakan lingkungan README dan cache 9.14 lalu jalankan python -m scripts.train916 melalui venv.

Pada validasi lama 106 sumber, salah AI OpenFake turun 3 menjadi 2 dari 24, ponsel modern 5 menjadi 4 dari 29 dan HDR+ 2 menjadi 0 dari 29. AI terdeteksi turun 22 menjadi 20 dari 24. Total benar 94 menjadi 96 dari 106. JPEG kualitas 80 dari sumber yang sama juga menghasilkan 96 benar, 6 positif palsu dan 20 AI terdeteksi. Hasil kandidat saja, tanpa uji akhir atau perubahan aplikasi. Bobot dan report.json lokal di models/phase916_research, SHA-256 combined.npz 48707e5ec6c950fe72fd21b374adc35ec1b6d848f8d9e187e1f7ce30e6b50f35.

Lulus 102 tes Python, tiga tes Node, lint, build, pip check dan Chrome 1280 serta 375 px untuk aplikasi aktif.

## Fase 9.17 — 14 Desember 2026

Manifest latih lokal datasets/processed/phase917/2e62ab4a7e89f4f998ac16331b6b6cbf1b96222f467b8e68399ecc6e5b1ba7f3.json terverifikasi sesuai SHA-256. Dari 5.214 catatan, 94 tersisih karena kunci sumber, hash atau kemiripan dHash (jarak maksimal 5), 120 sisanya cadangan. Pembanding berasal dari indeks 9.12–9.14 yang dicocokkan ulang serta sampel validasi 9.15. Tidak ada akses uji akhir. Kemiripan visual tidak menjamin seluruh irisan sumber terdeteksi.

Tambahan terdiri dari 2.500 AI (71 label model OpenFake) dan 2.500 referensi (1.787 LAION, 679 Pexels, 34 Commons). Model EXIF sesuai pada Pixel 5, Pixel 7 Pro dan OnePlus 7 Pro masing-masing 8, Galaxy A53 5G 6, iPhone 12 dan 14 Pro masing-masing 2. Label penyedia dan EXIF bukan jaminan asal. Gambar palet transparan memicu peringatan Pillow saat konversi RGB. Gunakan hanya untuk riset lokal nonkomersial.

Gabungan berisi 6.857 per kelas, 13.714 SHA unik. Pemilihan bergiliran menurut sumber menyisihkan 1.707 AI lama tanpa menghapus berkas. Belum ada pelatihan atau perubahan aplikasi. Lulus 104 tes Python, tiga tes Node, lint, build, pip check dan Chrome dua ukuran.

## Fase 9.18 — Augmentasi

[Dua kandidat dilatih dan ditahan](docs/phase918.md). Sebanyak 13.714 sumber latih, 1.000 transformasi tambahan untuk kandidat augmentasi. Hasil pada sumber asli sama untuk kedua kandidat, 88/106 dan 44/55 benar. Pada 9.15 terdeteksi 21/23 AI dan 9/32 foto HP salah ditandai AI. Augmentasi memperbaiki satu label pada simulasi layar saja. Tidak ada promosi atau akses uji akhir. Lulus 107 tes Python, tiga tes Node, lint, build, pip check dan Chrome 1280 serta 375 px dengan SQLite sementara.

## Fase 9.19 — Kamera ponsel dan CLIP

[Hasil eksperimen](docs/phase919.md) mencakup 1.068 foto latih baru dan 23 JPEG iPhone 17 Pro validasi. Kedua CLIP salah menandai empat iPhone yang sama. Pada 9.15 penambahan foto ponsel menurunkan positif palsu 6 menjadi 3 dari 32, recall tetap 20/23. Kandidat ditahan. Model website dan database pengguna tetap. Lulus 109 tes Python, tiga tes Node, lint TypeScript, build, pip check dan Chrome 1280 serta 375 px dengan SQLite sementara.

## Fase 9.20 — Gabungan model visual

[Perbandingan dua gabungan](docs/phase920.md) memakai data lokal. Rata-rata margin 9.16 dan CLIP ponsel benar 51/55, penggabung terlatih benar 50/55 pada 9.15. Keduanya mendeteksi 22/23 AI dan salah menandai 4/23 iPhone 17 Pro. Kandidat ditahan. Tidak ada perubahan website, SQLite pengguna atau akses uji akhir. Lulus 111 tes Python, tiga tes Node, lint, build, pip check dan Chrome 1280 serta 375 px.
