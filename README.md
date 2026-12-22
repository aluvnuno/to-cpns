# SKD · Ruang Latihan

Aplikasi latihan pribadi berdasarkan PRD pengguna: Python/Flask/Waitress, SQLite, HTML/CSS/JavaScript. Seluruh soal berasal dari **PDF dan JSON asli yang diunduh dari percakapan Simulasi Soal CPNS**. Tidak ada bank sintetis atau soal pengganti.

## Jalankan pada Windows

Ekstrak ZIP ke direktori lokal, misalnya `C:\SKD-Tryout`. Buka PowerShell di direktori yang memuat `app.py`.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\start.bat
```

Python minimal 3.11. Jika perintah `python` tidak dikenali, instal Python dari python.org atau gunakan launcher `py -3` untuk dua perintah pertama. Dependensi perlu diunduh sekali; aplikasi tidak memerlukan koneksi internet saat digunakan. Virtual environment tidak perlu diaktifkan.

Buka **http://127.0.0.1:8767**. Database pada paket sudah berisi 450 soal dan riwayat kosong. `start.bat` memakai Waitress dan bind loopback secara default. Hentikan dengan Ctrl+C di jendela server. Tidak ada service startup, firewall atau port forwarding yang diubah otomatis.

## Fitur

- Standar: TWK 30 → TIU 35 → TKP 45, 100 menit, maksimum 550.
- Singkat: 20 soal tiap subtes, 55 menit, maksimum 300.
- Timer dapat dimatikan sebelum mulai. Simulasi aksesibilitas 130 menit tersedia untuk mode standar.
- Setiap profil browser memiliki satu sesi aktif. Jawaban, ragu-ragu, posisi, urutan soal/opsi serta deadline tersimpan di SQLite.
- Kunci, nilai dan pembahasan hanya tersedia setelah submit atau timeout. TIU/TWK 5/0; TKP mengikuti bobot 1–5 dari sumber, kosong 0.
- Pengacakan memprioritaskan ID belum muncul, paparan rendah/lama, serta topik/family. Opsi dipetakan pada ID asli dan urutan disimpan. Pengulangan tetap mungkin setelah kapasitas bank terpakai.
- Hasil per subtes/topik, prioritas belajar, filter pembahasan, dan riwayat.

Jika ingin submit manual dengan soal kosong, centang konfirmasi eksplisit pada dialog. Timeout memakai jawaban terakhir yang sudah diterima server; perubahan setelah deadline ditolak.

## Autosave dan pindah perangkat

Tunggu **Tersimpan ✓** sebelum menutup tab. Perubahan yang belum dikonfirmasi hanya disimpan sebagai ID opsi/flag di browser; kunci dan pembahasan tidak disimpan di localStorage. Jika jaringan putus, aplikasi mencoba ulang. Perubahan sebelum deadline yang baru tiba sesudah deadline tidak dihitung.

Gunakan satu tab untuk mengedit sesi aktif. Cookie `skd_browser` mengenali profil browser selama 365 hari sejak penggunaan terakhir. Server menyimpan sesi dan hasil di SQLite. Pakai alamat server dan profil browser yang sama untuk membuka riwayat. Menghapus cookie atau mengganti browser membuat profil baru. Keluar dari akun LAN mempertahankan cookie profil.

Pilih paket dan tekan **Reset & mulai sesi baru** untuk mengganti sesi aktif setelah konfirmasi. Riwayat selesai tetap tersedia dan sesi yang direset tidak masuk analisis. Analisis memakai persentase skor terhadap skor maksimum masing-masing paket, sehingga paket 60 dan 110 soal dapat diringkas bersama.

Setelah pembaruan dari versi profil bersama, browser pertama yang terautentikasi saat server berjalan dalam mode lokal menerima riwayat lama. Bila menjalankan server dalam mode LAN, lakukan langkah ini terlebih dahulu dalam mode lokal.

Timer terus berjalan saat tab ditutup atau server dihentikan. Server mengunci sesi berdasarkan deadline yang tersimpan; sesi kedaluwarsa dimaterialisasikan pada request berikutnya. Jam Windows perlu benar.

## Akses HP melalui Wi-Fi rumah

Jalankan server agar perangkat di jaringan lokal yang sama bisa mengaksesnya:

```powershell
.\start.bat --host 0.0.0.0 --port 8767
```

Gunakan alamat IPv4 PC host dari `ipconfig`. Misalnya, jika alamatnya `192.168.1.10`, buka `http://192.168.1.10:8767` di browser perangkat. Peserta langsung melihat dasbor dan memasukkan nama sebelum ujian pertama. Tiap profil browser memiliki sesi dan riwayat sendiri.

Jika Windows Firewall meminta izin, pilih profil jaringan **Private**. Gunakan jaringan lokal tepercaya dan biarkan port forwarding router nonaktif. Untuk mengaktifkan kembali akses dengan kata sandi, jalankan `manage.py password` dengan Python aplikasi, lalu tambahkan `--require-password` saat menjalankan server.

## Peserta dan papan peringkat

Pada ujian pertama, isi nama yang akan ditampilkan kepada peserta lain. Nama tersimpan pada profil browser. Semua peserta di server yang sama dapat melihat papan peringkat. Pilih paket **SKD standar** atau **Latihan singkat**, lalu tekan **Perbarui** untuk memuat hasil terbaru. Papan menampilkan satu skor terbaik per profil untuk paket tersebut, termasuk sesi yang selesai karena waktu habis. Skor seri mendapat peringkat yang sama. Profil lama dapat mendaftarkan nama untuk memasukkan hasil terdahulu ke papan.

## Bank asli dan audit

Bank aktif `gabungan-900-v1` berisi 900 soal, masing-masing 300 TIU, TWK, dan TKP. Lampiran kedua (450 soal) diarsipkan di `private/sources/gabungan-900-v1/`. Laporan perbandingan ada di `private/audits/gabungan-900-v1.json`. Ujian baru memilih soal dari bank gabungan. Sesi yang sudah dibuat memakai salinan soal saat sesi dimulai. Urutan opsi lampiran kedua mengikuti PDF karena pembahasan dan gambar merujuk huruf pilihan.


Sumber privat ada di `private/sources/Bank_Latihan_SKD_450.pdf` dan `.json`; jangan memindahkannya ke `static`. PDF sumber 149 halaman dipertahankan byte-for-byte. Lihat [laporan audit](docs/bank-audit.md), [audit mesin](docs/source-audit.json). Laporan hitung ulang TIU tersedia di paket distribusi karena memuat kunci soal.

450 ID/150 tiap kategori dan seluruh teks, lima opsi, kunci, bobot TKP serta pembahasan cocok dengan PDF setelah normalisasi spasi. Seluruh 150 kunci TIU cocok dengan hitung ulang. Bank memiliki **95 family** (TIU 15/TWK 50/TKP 30); banyak soal adalah variasi pola. Ini bank latihan sumber, bukan klaim 450 soal historis independen atau kunci resmi BKN. Audit akademis lengkap TWK/TKP, kalibrasi kesulitan dan uji keterbacaan anak belum dilakukan.

Impor versi bank baru setelah melakukan pemeriksaan isi:

```powershell
.\.venv\Scripts\python.exe manage.py import --json "C:\path\bank.json" --pdf "C:\path\bank.pdf" --version bank-v2
```

Importer mendukung skema sumber asli (`section`, `stem`, array `options` dan `weights`) dan skema normalisasi PRD. Tidak menebak kunci/bobot yang hilang. Butir rusak dikarantina, temuan dicatat pada `private/audits/<versi>.json`; sumber diarsipkan. Versi yang sama tidak dapat ditimpa. Jangan memperbaiki soal dengan mengedit database langsung. Impor versi baru tidak mengubah snapshot dan hasil sesi lama. Jika butir aktif kurang dari kuota kategori, pembuatan sesi diblokir.

## Backup dan restore

Backup SQLite konsisten memakai backup API, termasuk saat server aktif:

```powershell
.\.venv\Scripts\python.exe manage.py backup "C:\SKD-Backup\skd-2026-12-07.sqlite3"
```

Nama tujuan harus baru. Salin juga folder `private/sources`, `private/audits`, `private/auth.json` jika ada, dan `private/secret.key` ke tempat privat. File tersebut tidak tersedia melalui HTTP. Jangan memasukkan backup/kata sandi ke repository publik.

Uji restore pada folder salinan sebelum mengganti data aktif. Hentikan server; simpan seluruh folder `private` lama sebagai cadangan; buat folder `private` baru; salin backup database dengan nama `skd.sqlite3`, lalu salin folder sumber/audit dan file autentikasi/secret. Jangan menyalin file WAL/SHM lama ke database hasil restore. Jalankan server dan periksa riwayat serta jawaban. Jika tidak menyalin secret, sesi login browser lama tidak berlaku, tetapi data ujian tetap ada. Gunakan disk lokal, bukan network share.

## Pengujian

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
node --test tests/test_queue.cjs
.\.venv\Scripts\python.exe tools\audit_tiu.py private\sources\Bank_Latihan_SKD_450.json docs\tiu-audit.json
.\.venv\Scripts\python.exe tools\benchmark.py docs\benchmark.json
```

Node hanya dibutuhkan untuk tes antrean JavaScript; aplikasi tidak memakai runtime Node. Tes memakai salinan bank asli dan database sementara. Tes penolakan data merusak salinan butir asli di memori atau folder sementara, tanpa mengubah sumber. Tidak ada pertanyaan sintetis. Benchmark membuat server loopback dan database sementara; tidak mengukur jaringan LAN fisik.

Lihat [laporan pengujian](docs/test-report.md) untuk perintah, hasil, metrik dan batas verifikasi. Instalasi menetap, pengujian HP fisik, Chrome Android, Safari dan akses LAN pengguna belum diklaim.

## Acuan aturan

Konfigurasi `SKD-2026` dan ambang umum mengikuti [Kepmen PANRB 674/2026, Lampiran I dan II](https://data-jdih.menpan.go.id/dokumen/2026kepmenpanrb674.pdf), diperiksa 7 Desember 2026. Standar memerlukan **semua** subtes mencapai ambang, bukan hanya total 311. Target singkat 45/50/74 adalah konversi latihan; memenuhi target bukan keputusan kelulusan resmi.
