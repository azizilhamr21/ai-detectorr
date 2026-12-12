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
