# Fase 9.9 – Validasi foto OpenFake

Sampel kumulatif 48 gambar mencakup 16 gambar pertama dan 32 tambahan dari baris 100–199 [OpenFake core/validation](https://huggingface.co/datasets/ComplexDataLab/OpenFake). Pemilihan mengikuti urutan, batas ukuran dan keberhasilan unduh. Label mengikuti penyedia. Tidak semua gambar bergaya fotografi. Tidak ada pelatihan atau perubahan ambang. Partisi test tetap terpisah.

Hanya 1 dari 48 hash salinan cocok dengan hash sumber. Pemeriksaan ID, hash sumber, piksel RGB dan jarak dHash sampai lima bit tidak menemukan duplikasi dalam sampel. Irisan dengan koleksi lain belum diperiksa. JPEG kualitas 80 dibuat dari salinan penampil yang sama sehingga tidak menambah jumlah sampel independen.

|Model dan masukan|AI terdeteksi|Referensi salah ditandai AI|Benar|
|---|---:|---:|---:|
|CNN penampil|3/24|3/24|24/48|
|CNN JPEG 80|3/24|3/24|24/48|
|Tekstur penampil|15/24|14/24|25/48|
|Tekstur JPEG 80|17/24|15/24|26/48|

Kompresi mengubah tiga label tekstur dan nol label CNN. Model tekstur tetap khusus riset nonkomersial karena banyak positif palsu. C2PA dan pola sudut tidak ikut menentukan prediksi ini.

## Jumlah yang ditandai AI menurut sumber

Untuk kelas real, angka menunjukkan kesalahan. Tiap generator hanya memiliki satu sampai tiga sampel sehingga hasil ini belum cukup untuk membandingkan generator.

|Kelas|Sumber|Jumlah|CNN|CNN JPEG 80|Tekstur|Tekstur JPEG 80|
|---|---|---:|---:|---:|---:|---:|
|real|pexels|6|0|0|5|5|
|fake|wan-video-2.2|1|0|0|0|0|
|real|laion|18|3|3|9|10|
|fake|flux.2-dev|2|0|0|1|1|
|fake|animagine-xl-4.0|2|0|0|1|1|
|fake|animagine-xl-3.1|1|0|0|1|1|
|fake|studio-ghibli-wan2.1-t2v-14b-v1.0|1|0|0|1|1|
|fake|grok-2-image-1212|1|0|0|1|1|
|fake|sdxl-touchofrealism|2|1|1|2|2|
|fake|flux.1-schnell|1|0|0|1|1|
|fake|sdxl-juggernaut|1|1|1|0|1|
|fake|seedream-v4.0|1|0|0|1|1|
|fake|sdxl-turbo|1|0|0|1|1|
|fake|ideogram-3.0|1|0|0|1|1|
|fake|sd-3.5|3|1|1|2|3|
|fake|midjourney-6|2|0|0|0|0|
|fake|stable-diffusion-xl-base-1.0|1|0|0|1|1|
|fake|flux.2-klein-4b|1|0|0|0|0|
|fake|playground-v2.5-1024px-aesthetic|1|0|0|1|1|
|fake|flux-mvc5000|1|0|0|0|0|
