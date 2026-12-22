# Laporan pengujian aktual

7 Desember 2026. Windows 11 build 26300, Python 3.14.3; Flask 3.1.3, Waitress 3.0.2, SQLite bawaan Python. Seluruh tes bank/ujian memakai data asli. Tidak ada bank sintetis.

## Pengujian Python

Perintah: `python -m unittest discover -v` dari direktori aplikasi, memakai virtual environment proyek. Hasil terakhir: **21 tes lulus, 0 gagal, 0 dilewati**. Node: **3 tes lulus, 0 gagal**. Pemeriksaan sintaks `node --check static/app.js` juga lulus. Hitung ulang TIU: **150/150 cocok**. Hasil ini berasal dari eksekusi aktual, bukan daftar target.

Tes mencakup impor, opsi/kunci/bobot rusak pada salinan sumber, kapitalisasi ejaan, deteksi referensi posisi, kuota kedua mode, paparan tiga standar/tujuh singkat, prioritas ID TKP tersisa, pemetaan opsi, kunci tidak bocor, seluruh jawaban optimal 550, kosong 0, lima bobot TKP, target per subtes, autosave/retry, revisi usang, resume/reinisialisasi engine, deadline terkontrol, timer OFF, finalisasi idempoten, versi historis, HTTP auth/CSRF/host, batas percobaan login, akses file privat, dan backup/restore ke database salinan.

## Antrean browser

Perintah: `node --test tests/test_queue.cjs`. Tiga skenario: ACK hilang/retry setelah memuat antrean tersimpan, konflik tanpa menghapus perubahan, dan browser HTTP LAN yang tidak menyediakan `crypto.randomUUID`. Data opsi diambil dari bank asli. Gangguan jaringan disimulasikan pada batas pengiriman; bukan pemutusan Wi-Fi fisik.

## Browser aktual

Browser in-app ChatGPT, pada `http://127.0.0.1:8767`, dengan bank 450 asli. Teramati:

- Mulai sesi 60 soal dengan timer ON; jawab satu soal, ragu-ragu, pindah nomor, tunggu ACK.
- Reload → beranda → lanjutkan; posisi, pilihan, ragu-ragu dan urutan opsi tetap; timer berkurang, tidak kembali ke 55 menit.
- Submit dengan konfirmasi eksplisit untuk 59 soal kosong → hasil 5/300; pembahasan sumber/halaman dan pilihan yang diacak sesuai.
- Filter TKP/kosong menghasilkan 20 soal; riwayat membuka kembali hasil.
- Sesi baru timer OFF menampilkan “Tanpa timer”; jawab satu soal dan submit → hasil 0/300 sesuai pilihan salah yang dipakai pada tes.
- Beranda/ujian/hasil diperiksa pada lebar 360/390/768/1440 px. Overflow filter pada hasil 360 px ditemukan, diperbaiki, lalu diperiksa ulang: tidak ada horizontal overflow di keempat ukuran.
- Log error browser setelah sesi kedua kosong. Ini tidak menggantikan pengujian Chrome/Edge/Android/Safari nyata.

Sesi browser tersebut hanya hasil tes software, bukan hasil belajar pengguna. Paket final menyediakan database baru berisi bank asli dengan riwayat kosong; database pengujian disimpan terpisah di folder kerja.

## Performa aktual

Perintah: `python tools/benchmark.py docs/benchmark.json`. Database sementara, bank asli, tiga klien HTTP bersamaan, 180 GET sesi dan 180 save. Kondisi: loopback pada PC yang sama, bukan Wi-Fi/LAN fisik. Intel64 Family 6 Model 158 Stepping 10; Windows 11; Python 3.14.3.

| Metrik | Hasil |
|---|---:|
| GET sesi p95 | 52,76 ms |
| Simpan jawaban p95 | 57,15 ms |
| GET maksimum | 76,03 ms |
| Simpan maksimum | 102,74 ms |
| RAM idle working set, dua proses termasuk launcher/interpreter | 50,78 MiB |
| RAM setelah beban working set | 53,40 MiB |
| Private memory idle | 33,87 MiB |
| Aset HTML/CSS/JS | 33.069 byte |

Angka RAM awal yang hanya mengukur launcher Windows digantikan pengukuran seluruh pohon proses Python; tidak digunakan sebagai hasil. Hasil performa bukan jaminan pada perangkat/jaringan lain.

## Review independen

Reviewer terpisah membaca PRD, domain, HTTP, importer, antrean, UI dan tes. Satu bug penting ditemukan: `crypto.randomUUID()` tidak tersedia pada HTTP LAN. Diganti dengan ID acak `crypto.getRandomValues()`; regresi yang semula gagal kini lulus. Tidak ada temuan Critical/Important lain yang dikonfirmasi reviewer. Minor yang ditunda: konfigurasi Secure cookie untuk deployment HTTPS yang belum didukung; penggunaan saat ini localhost/HTTP LAN tepercaya.

Pemeriksaan tambahan pengembang menemukan karantina opsi ejaan yang terlalu agresif, deteksi “atasan/terbatas”, dan opsi rusak yang diproses sebelum validasi PDF; semuanya direproduksi dan ditambahkan regresi. Tidak ada source bank yang diubah.

## Belum dibuktikan

Audit akademis penuh TWK/TKP; kualitas setiap pengecoh; penjelasan rinci setiap opsi TKP; kalibrasi kesulitan; uji keterbacaan anak; perangkat mobile fisik; browser Safari/Android/Edge khusus; HTTPS; jaringan LAN fisik; pemasangan service Windows atau firewall. P0 software diuji sesuai rincian di atas; Definition of Done yang mensyaratkan audit materi penuh belum terpenuhi seluruhnya.
