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

Validasi dan prediksi mengirim berkas dua kali. Inferensi memakai satu kunci. Batas unggahan per permintaan belum membatasi total memori saat banyak permintaan. SQLite belum memiliki retensi, autentikasi atau isolasi pengguna. Jangan publikasikan. TestClient memberi peringatan deprekasi httpx. Belum dilakukan audit kerentanan paket. Lihat hasil fase 8 di bawah.

## Fase 8 — Evaluasi selesai

Kalibrasi suhu membantu CIFAKE tetapi memperburuk skor pada 23 sampel eksternal. Model melewatkan 10 dari 12 gambar AI eksternal. Keputusan saat ini adalah mempertahankan skor mentah dan menampilkan peringatan di UI. Lihat [metode dan batas interpretasi](docs/phase8.md). Checkpoint dan API tetap sama. 56 tes lulus, termasuk 5 tes baru. Fase 9 berikutnya mencakup keamanan dan kinerja. Perlu evaluasi eksternal lebih besar sebelum penggunaan umum.

## Fase 8.5 — Eksperimen ringan selesai

Dua kali pengujian CUDA menghasilkan JSON identik. EfficientNet-B0 mendeteksi 10/12 gambar AI eksternal tetapi salah menandai 6/12 referensi. ConvNeXt-Tiny salah menandai 11/12 referensi. Aplikasi tetap memakai CNN lama. 60 tes lulus. Lihat [metode dan hasil](docs/phase85.md). Pelatihan multi-generator skala besar dan penggantian model belum dilakukan. Fase 9 tetap berfokus pada keamanan dan kinerja.

## Fase 8.6 — Pilihan A dan audit

[Audit dan hasil](docs/phase86.md). Dua eksperimen CUDA menghasilkan laporan identik dan parameter kandidat cocok. EfficientNet-B0 benar pada 190/237 gambar berpasangan, namun 20/96 foto salah ditandai AI. Kandidat khusus riset nonkomersial tetap terpisah. CNN aktif tidak berubah. 65 tes lulus. Sebelum rilis perlu menekan positif palsu, memperluas uji independen, dan menyelesaikan kontrol akses serta kinerja fase 9.
