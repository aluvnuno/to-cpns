# PRD — SKD CPNS Tryout Web App

| Identitas | Keterangan |
|---|---|
| Versi dokumen | 1.0 |
| Tanggal | 7 Desember 2026 |
| Status | Siap untuk implementasi dan verifikasi di Work mode |
| Produk | Aplikasi web latihan SKD CPNS pribadi |
| Platform | Browser desktop dan mobile; home server Windows |
| Bahasa | Bahasa Indonesia |
| Metode pengembangan | Ponytail (full) + Superpowers |
| Sumber bank soal | `Bank_Latihan_SKD_450.pdf` dan JSON pendamping |

## 1. Ringkasan dan latar belakang

Pengguna membutuhkan aplikasi tryout SKD CPNS yang dapat digunakan berulang kali tanpa pola urutan soal yang mudah ditebak. Aplikasi harus meniru alur ujian CAT, menyimpan jawaban dengan aman, dan memberikan hasil serta pembahasan hanya setelah ujian berakhir. Pengguna telah memiliki bank latihan 450 butir beserta kunci dan pembahasan dalam PDF. Gunakan bank tersebut, bukan membuat ulang soal secara massal.

Produk berjalan pada home server pribadi dan dapat dibuka melalui browser HP atau PC di jaringan lokal. Prioritaskan keandalan, kecepatan, kesederhanaan, dan biaya pemeliharaan yang rendah. Aplikasi adalah alat latihan independen, bukan produk resmi BKN dan bukan jaminan kelulusan CPNS.

## 2. Tujuan, indikator keberhasilan, dan ruang lingkup

### 2.1 Tujuan

- Menyediakan bank latihan 150 TIU, 150 TWK, dan 150 TKP yang berasal dari PDF yang tersedia.
- Menyediakan sesi SKD standar 110 soal dan sesi latihan singkat 60 soal.
- Menghasilkan paket bervariasi tanpa pengulangan ID dalam satu sesi dan dengan paparan soal lintas sesi yang terkendali.
- Menyajikan skor, evaluasi keseluruhan, evaluasi kompetensi, dan pembahasan tiap jawaban setelah submit.
- Memungkinkan pengguna memulai ujian di desktop atau mobile, menyimpan progres, serta melanjutkan sesi setelah refresh atau server restart.
- Menjaga instalasi sederhana dan tidak memerlukan layanan cloud, API berbayar, atau server database terpisah.

### 2.2 Ukuran keberhasilan (target penerimaan, belum terukur)

| Metrik | Target |
|---|---|
| Bank sumber | 450 ID, masing-masing 150 per kategori, atau laporkan selisih tanpa mengarang soal |
| Duplikasi ID dalam satu sesi | 0 |
| Ketepatan pemetaan kunci setelah pengacakan | 100% pada pengujian |
| Jawaban yang telah dikonfirmasi tersimpan | Tidak hilang setelah refresh atau restart |
| Kunci/pembahasan sebelum submit | Tidak tersedia di respons API maupun aset publik |
| Timer | Tidak kembali ke durasi awal saat refresh/restart |
| Kompatibilitas | Chrome/Edge desktop, Chrome Android, Safari mobile (uji atau catat jika tidak tersedia) |
| UI | Tidak ada scroll horizontal halaman pada lebar 360, 390, 768 dan 1440 px |
| Respons API LAN | Target p95 <300 ms untuk save/GET sesi pada 1–3 pengguna, diukur pada lingkungan uji |
| RAM backend idle | Target <100 MB, ukur dan laporkan kondisi pengukuran |
| Aset frontend | Target <150 KB total HTML/CSS/JS tanpa bank soal; tanpa CDN |

### 2.3 Ruang lingkup MVP (P0)

Impor dan validasi bank; mode standar dan singkat; timer opsional; pengacakan soal/opsi; navigasi; ragu-ragu; autosave; resume; konfirmasi submit; auto-submit saat waktu habis; penilaian server-side; evaluasi dan pembahasan; riwayat; backup SQLite; UI responsif; dokumentasi instalasi dan pengujian.

P1 hanya setelah P0 stabil: filter riwayat, grafik perkembangan antar sesi sejenis, pilihan durasi aksesibilitas, ekspor hasil JSON/CSV, latihan subtes tunggal. Pilihan durasi aksesibilitas 130 menit boleh disertakan sejak MVP jika sederhana. P2/defer: PWA offline, multiakun/leaderboard, panel admin bank soal, sinkronisasi cloud, rekomendasi AI, mode adaptif, pembayaran, aplikasi native. Jangan mengembangkan P2 tanpa permintaan baru.

## 3. Pengguna dan user stories

Persona utama: peserta latihan CPNS yang menggunakan HP dan PC sendiri dalam jaringan rumah. Tidak perlu pendaftaran atau data sensitif seperti NIK. Asumsi MVP: satu profil lokal bersama untuk semua perangkat yang memakai aplikasi. Untuk akses LAN, lindungi profil ini dengan autentikasi sederhana; multiakun tidak diperlukan.

- Sebagai peserta, saya ingin memilih jenis latihan dan timer sebelum mulai.
- Saya ingin mengerjakan soal tanpa mengetahui kunci atau nilai sementara.
- Saya ingin berpindah soal, menandai ragu-ragu, dan mengubah jawaban sebelum submit.
- Saya ingin jawaban tersimpan sehingga dapat melanjutkan sesi yang sama saat browser ditutup.
- Saya ingin paket berikutnya berisi soal berbeda sejauh kapasitas bank memungkinkan.
- Saya ingin mengetahui nilai setiap kategori, topik yang lemah, dan alasan jawaban saya kurang tepat.
- Saya ingin membuka riwayat dan pembahasan lama untuk belajar kembali.

## 4. Aturan ujian dan konfigurasi

Acuan resmi: Kepmen PANRB No. 674 Tahun 2026, Lampiran I bagian SKD (hlm. 18–19), Lampiran II (hlm. 23–24). Simpan konfigurasi ini dengan versi `SKD-2026`; periksa aturan terbaru sebelum rilis berikutnya. Jangan mengubah hasil sesi historis jika konfigurasi berubah.

| Parameter | TIU | TWK | TKP | Total |
|---|---:|---:|---:|---:|
| Bank awal | 150 | 150 | 150 | 450 |
| SKD standar | 35 | 30 | 45 | 110 |
| Skor maksimum standar | 175 | 150 | 225 | 550 |
| Ambang kebutuhan umum | 80 | 65 | 166 | — |
| Latihan singkat | 20 | 20 | 20 | 60 |
| Skor maksimum singkat | 100 | 100 | 100 | 300 |
| Target proporsional singkat | 50 | 45 | 74 | — |

- Durasi standar 100 menit; durasi 130 menit untuk penyandang disabilitas sensorik netra yang melamar kebutuhan khusus penyandang disabilitas. Opsi 130 menit di aplikasi adalah pilihan simulasi aksesibilitas, bukan penetapan kelayakan peserta.
- Durasi latihan singkat 55 menit adalah keputusan produk, bukan aturan BKN. Timer aktif secara default dan bisa dimatikan sebelum sesi mulai.
- TIU/TWK: benar 5, salah/kosong 0. TKP: pilihan berbobot 1–5, kosong 0. Untuk TKP gunakan istilah optimal (5 poin), belum optimal (1–4 poin), kosong (0), bukan benar/salah mutlak.
- Kebutuhan umum: memenuhi seluruh ambang subtes, bukan hanya total minimal 311. Memenuhi ambang tidak menjamin lolos ke SKB atau menjadi PNS.
- Target singkat diperoleh dengan skala proporsional dan pembulatan ke nilai minimum yang dapat dicapai: TIU ceil(80/175×100/5)×5 = 50; TWK ceil(65/150×100/5)×5 = 45; TKP ceil(166/225×100) = 74. Tampilkan sebagai target latihan, bukan ambang resmi.
- Jika menyediakan profil ambang khusus (P1): cum laude/diaspora total ≥311 dan TIU ≥85; disabilitas/putra-putri Papua total ≥286 dan TIU ≥60; olahragawan berprestasi bergantung pada nilai terendah pelamar kategori tersebut sehingga tidak dapat diputuskan otomatis tanpa data kelompok. Jangan mengumpulkan identitas atau data medis; cukup pilihan profil simulasi.

Urutan bagian default: TWK → TIU → TKP, dengan akses bebas antar bagian. Pilihan urutan ini adalah desain produk, bukan klaim urutan wajib BKN.

## 5. Sumber data dan migrasi bank

### 5.1 Artefak masukan

| Berkas | Fungsi |
|---|---|
| `Bank_Latihan_SKD_450.pdf` | Sumber acuan utama; berisi soal, pilihan, kunci/bobot, pembahasan |
| `Bank_Latihan_SKD_450.json` | Data terstruktur pendamping, gunakan untuk menghindari parsing PDF berulang |
| `SKD_Tryout_WebApp_v0.1.zip` | Referensi implementasi lama; audit sebelum memutuskan penggunaan ulang |

Cari file di percakapan asal, Library, atau direktori kerja yang diberikan pengguna. Jangan mengasumsikan path lokal yang belum diperiksa. Jika PDF tidak dapat diakses, dokumentasikan blocker; jangan berpura-pura telah mencocokkan JSON dengan PDF. Jangan mengambil ulang atau menyusun 450 soal pengganti tanpa persetujuan. PDF asli harus tetap tidak berubah dan tidak disajikan sebagai file statis publik aplikasi.

Catatan asal: versi sebelumnya melaporkan TIU 15 pola × 10 variasi, TWK 50 konsep × 3 formulasi, dan TKP 30 skenario × 5 konteks. Ini adalah 450 ID latihan, bukan 450 soal historis BKN independen. Verifikasi laporan tersebut terhadap data aktual. Pertahankan asal dan referensi Al Faiz, VIRACUN, Sang Tutor, Fandi AP, Dhedi R Ghazali jika memang ada pada PDF; jangan mengarang URL, tahun, transkrip, atau klaim bahwa soal pernah keluar dalam ujian.

### 5.2 Pipeline impor

1. Simpan PDF asli dan JSON asli di direktori sumber privat. Catat nama, ukuran, SHA-256, dan versi.
2. Ekstrak teks PDF dengan alat lokal yang sesuai. Jika PDF memiliki gambar figural, pertahankan aset gambar dan hubungan dengan ID. Gunakan OCR hanya bila benar-benar perlu; periksa hasilnya.
3. Cocokkan JSON dengan PDF per ID: kategori, soal, lima opsi, kunci/bobot, pembahasan, dan halaman sumber. Gunakan JSON jika sesuai; buat importer satu kali, bukan parser pada setiap request.
4. Validasi struktur seluruh 450 ID. Kelompokkan variasi dengan `family_id` berdasarkan metadata atau pemeriksaan substansi; jangan hanya mengganti nama untuk membuat seolah-olah unik.
5. Audit substansi: hitung ulang soal TIU, periksa TWK dengan sumber resmi yang relevan, periksa konsistensi bobot TKP. Tandai tingkat kesulitan sebagai estimasi jika tidak terkalibrasi.
6. Simpan daftar temuan: ID, halaman, jenis masalah, usulan perbaikan, bukti, status. Jangan diam-diam mengubah kunci. Koreksi yang terverifikasi harus ditulis ke versi bank baru dengan changelog; pertahankan data asli.
7. Impor soal valid dalam transaksi. Karantina soal dengan kunci ambigu atau opsi rusak; tampilkan jumlah aktif. Apabila jumlah aktif kurang dari kebutuhan sesi, blok pembuatan sesi dengan pesan yang jelas. Jangan menambahkan filler otomatis.

### 5.3 Kontrak data soal

Contoh berikut hanya ilustrasi skema, bukan klaim isi PDF:

```json
{
  "id": "TIU-001",
  "category": "TIU",
  "topic": "Deret angka",
  "family_id": "TIU-DERET-KUADRAT",
  "difficulty": "medium",
  "question": "2, 6, 15, 31, 56, ...",
  "options": [
    {"id": "a", "text": "92", "points": 5},
    {"id": "b", "text": "81", "points": 0},
    {"id": "c", "text": "86", "points": 0},
    {"id": "d", "text": "90", "points": 0},
    {"id": "e", "text": "98", "points": 0}
  ],
  "explanation": "Cari selisih setiap angka. Selisihnya 4, 9, 16, dan 25. Selisih berikutnya 6 × 6 = 36. Tambahkan 36 ke 56. Hasilnya 92.",
  "source": {"file": "Bank_Latihan_SKD_450.pdf", "page": null, "provenance": "illustration_only"},
  "shuffle_options": true,
  "active": true
}
```

Aturan validator: ID unik; tepat lima opsi dengan ID unik dan teks tidak duplikat setelah normalisasi; TIU/TWK tepat satu opsi bernilai 5, empat bernilai 0; TKP seluruh bobot bilangan bulat 1–5, tepat satu opsi terbaik untuk bank ini (jika dokumen berbeda, tandai untuk audit; jangan menetapkan bobot baru tanpa bukti). Soal dan pembahasan tidak kosong. Opsi yang merujuk pada huruf/posisi opsi lain tidak boleh diacak tanpa penyesuaian terverifikasi. Gunakan label A–E saat render, bukan ID kunci internal. Topik dan `family_id` tidak perlu tampil saat ujian. Jika pembahasan asli menyebut huruf jawaban, ubah secara terverifikasi menjadi isi jawaban atau label dinamis setelah pengacakan.

### 5.4 Pembahasan sederhana

Pertahankan makna pembahasan PDF. Terapkan adaptasi prinsip ASD-STE100 ke Bahasa Indonesia, bukan klaim kepatuhan formal terhadap standar bahasa Inggris. Target: penjelasan dapat diikuti pembaca usia sekitar 10 tahun, tanpa menghilangkan konsep. Gunakan kalimat pendek, kata umum, satu tindakan per langkah, istilah konsisten, dan contoh kecil jika perlu. TIU: tulis rumus, substitusi, hitung, hasil. TWK: jelaskan nilai/aturan dan alasan penerapannya. TKP: jelaskan alasan opsi terbaik, mengapa opsi pilihan pengguna kurang optimal, dan bobot masing-masing opsi. Jika PDF tidak menjelaskan opsi tertentu, buat penjelasan tambahan yang berbasis isi soal dan label sebagai tambahan; jangan mengarang fakta atau mengklaim bobot resmi BKN. Uji keterbacaan secara manual; jangan mengklaim telah diuji pada anak tanpa pengujian nyata.

## 6. Alur dan state ujian

```mermaid
flowchart TD
  A[Beranda] --> B[Pilih mode dan timer]
  B --> C[Server membuat sesi dan paket soal]
  C --> D[Kerjakan soal]
  D --> E[Autosave jawaban ke SQLite]
  E --> D
  D --> F{Selesai atau waktu habis?}
  F -->|Belum| D
  F -->|Selesai| G[Konfirmasi submit]
  G -->|Kembali| D
  G -->|Kirim| H[Server mengunci dan menilai]
  F -->|Waktu habis| H
  H --> I[Skor dan evaluasi keseluruhan]
  I --> J[Pembahasan setiap soal]
  J --> K[Riwayat atau mulai sesi baru]
  A -->|Ada sesi aktif| D
```

State persisten: `active` → `submitted` atau `expired`. Sesi final tidak dapat diedit. Satu sesi aktif per profil untuk mencegah konflik dan pemborosan paket. Jika pengguna ingin mengganti sesi, beri konfirmasi eksplisit; status `abandoned` opsional, tanpa hasil ujian resmi dan tanpa menghapus riwayat paparan.

## 7. Functional requirements (FR)

| ID | Prioritas | Kebutuhan | Kriteria penerimaan |
|---|---|---|---|
| FR-01 | P0 | Beranda dan status bank | Tampilkan jumlah soal aktif tiap kategori, mode, timer, sesi aktif, riwayat |
| FR-02 | P0 | Membuat sesi | Kuota sesuai mode; satu paket tetap; tidak ada ID duplikat |
| FR-03 | P0 | Timer opsional | Toggle sebelum mulai; durasi dan deadline tetap; mode tanpa waktu tidak auto-submit |
| FR-04 | P0 | Navigasi | Sebelumnya, berikutnya, nomor soal, kategori, cari soal kosong |
| FR-05 | P0 | Pilih jawaban | Satu opsi A–E per soal; dapat diganti/dikosongkan sebelum final |
| FR-06 | P0 | Ragu-ragu | Flag independen dari jawaban dan tersimpan setelah reload |
| FR-07 | P0 | Autosave | Simpan tiap perubahan; indikator menyimpan/tersimpan/gagal; retry pada jaringan putus |
| FR-08 | P0 | Resume | Sesi dan susunan opsi sama setelah reload, restart, atau pindah perangkat pada profil yang sama |
| FR-09 | P0 | Submit | Tinjau jumlah kosong/ragu; semua terisi secara default untuk submit manual; opsi akhiri dengan kosong hanya dengan konfirmasi eksplisit jika diaktifkan sebagai kebijakan produk |
| FR-10 | P0 | Timeout | Server mengunci pada deadline; kosong bernilai 0; hasil tersedia setelah timeout |
| FR-11 | P0 | Scoring | Nilai dihitung di backend; submit ulang mengembalikan hasil yang sama |
| FR-12 | P0 | Evaluasi keseluruhan | Total, skor subtes, ambang, jumlah optimal/kurang optimal/kosong, topik lemah |
| FR-13 | P0 | Evaluasi per soal | Pertanyaan, opsi dalam urutan sesi, pilihan pengguna, kunci, skor, pembahasan, bobot TKP |
| FR-14 | P0 | Riwayat | Daftar sesi, tanggal, mode, skor, status, durasi, buka kembali hasil |
| FR-15 | P0 | Pengacakan | Tanpa replacement, berbasis exposure dan family, mapping opsi persisten |
| FR-16 | P0 | Backup | PDF sumber privat dan backup SQLite konsisten; petunjuk restore dan uji restore |
| FR-17 | P1 | Grafik perkembangan | Bandingkan mode dan versi bank yang sama; tampilkan konteks untuk paket berbeda |
| FR-18 | P1 | Ekspor hasil | CSV/JSON hasil tanpa membocorkan soal untuk sesi aktif |

## 8. Algoritma pengacakan

Tujuan: paket seimbang, paparan merata, sedikit variasi pola berdekatan, dan biaya komputasi kecil. Jangan mengklaim pengacakan optimal mutlak atau tanpa pola statistik apa pun. Tidak perlu ML atau algoritma genetika.

### 8.1 Pemilihan soal

Gunakan sampling tanpa pengembalian dengan prioritas paparan. Pilih per kategori, bukan mengambil acak dari keseluruhan 450. Gunakan kuota topik yang disusun dari ketersediaan bank (target latihan, bukan distribusi resmi BKN). Untuk kuota tingkat kesulitan, gunakan hanya jika metadata telah cukup baik; fallback ke distribusi bank dengan label yang jujur.

Prioritas berurutan:

1. Kuota kategori dan keunikan ID adalah batas keras.
2. Utamakan ID belum pernah muncul. Jika cukup, jangan gunakan ID yang pernah muncul hanya demi target topik.
3. Dalam kumpulan yang belum muncul atau sisa kandidat, utamakan cakupan topik dan `family_id` berbeda.
4. Jika harus menggunakan kembali soal, utamakan `seen_count` lebih kecil, kemudian `last_seen_at` lebih lama. Kurangi prioritas soal dari sesi terakhir bila alternatif ada.
5. Gunakan tie-break acak dengan `random.SystemRandom`. Relaksasikan target topik/family jika bank tidak cukup; jangan relaksasikan kuota kategori atau keunikan ID.
6. Acak urutan terpilih di dalam tiap subtes. Upayakan pemisahan soal dari family yang sama bila memungkinkan, tanpa loop pencarian tak terbatas.

```text
for category, count in mode.quotas:
    candidates = active_questions(category)
    assert len(candidates) >= count
    selected = []
    while len(selected) < count:
        pool = candidates minus selected
        unseen = pool where seen_count == 0
        if unseen exists: pool = unseen
        choose from pool using:
            - desired topic coverage and new family preference
            - lower seen_count and older last_seen_at when reusing
            - random tie-break
        append chosen to selected
    shuffle selected using SystemRandom
    persist question IDs and each option permutation
commit session and exposure records atomically
```

Implementasi boleh menggunakan ranking sederhana, bucket, dan pemilihan greedy. Kompleksitas O(n × k) per kategori sudah sangat kecil untuk n=150, k≤45; jangan menambah algoritma rumit demi optimasi teoretis. Jika persyaratan paparan berbeda dari diversity, dahulukan cakupan ID baru. Hitung paparan saat paket dibuat, bukan hanya setelah submit, agar tidak mudah mengganti paket untuk mencari soal favorit. Simpan hasil pemilihan secara atomik dan gunakan riwayat lokal profil, bukan fingerprint perangkat.

### 8.2 Pengacakan pilihan

Gunakan shuffle Fisher–Yates melalui `SystemRandom.shuffle` atau mekanisme setara. Acak lima ID opsi sekali saat sesi dibuat. Simpan urutan itu dalam `session_questions`. Saat user memilih, simpan ID opsi asli, bukan indeks tampilan; server memvalidasi bahwa opsi merupakan anggota soal. Jangan mengirim poin, kunci, penjelasan, maupun metadata yang membocorkan jawaban sebelum final. Jika `shuffle_options=false`, gunakan urutan sumber dan catat alasannya.

### 8.3 Batas kapasitas dan evaluasi

| Mode | TIU tanpa ulang | TWK tanpa ulang | TKP tanpa ulang | Sesi lengkap tanpa ulang ID |
|---|---:|---:|---:|---:|
| Standar | 4 | 5 | 3 | 3 |
| Singkat | 7 | 7 | 7 | 7 |

Asumsi semua 150 per kategori aktif, riwayat kosong dan tidak ada sesi campuran/ditinggalkan. Sesi keempat standar perlu minimal 30 ID TKP yang pernah muncul karena hanya tersisa 15 ID baru. Soal dalam family sama masih dapat terasa mirip bahkan pada sesi tanpa pengulangan ID. Ukur persentase ID baru, overlap sesi berurutan, cakupan family, dan distribusi paparan. Uji beberapa seed deterministik dalam pengujian; gunakan randomness sistem pada produksi.

## 9. Timer, penyimpanan, dan scoring

### 9.1 Timer server-side

- Simpan `started_at`, `deadline_at`, dan `duration_seconds` dalam UTC; `deadline_at=null` jika timer OFF.
- Respons sesi memuat `server_now` dan deadline. Browser merender hitung mundur dengan jam monotonik dan resinkronisasi saat tab aktif/refresh. Jangan mempercayai jam browser untuk penerimaan jawaban.
- Pada setiap GET sesi, save, dan submit, server memeriksa deadline sebelum mutasi. Jika waktu habis, finalisasi transaksi memakai jawaban terakhir yang telah tersimpan. Tolak perubahan setelah deadline.
- Tanpa scheduler khusus, sesi yang kedaluwarsa saat semua tab ditutup dapat dimaterialisasi sebagai `expired` pada request berikutnya; secara logis terkunci sejak deadline. Frontend yang aktif memicu finalisasi saat hitung mundur nol.
- Server restart tidak memperpanjang deadline; timer tetap berjalan ketika browser ditutup. Gunakan jam sistem home server yang tersinkronisasi.

### 9.2 Autosave dan kegagalan jaringan

Setiap perubahan jawaban/flag dikirim melalui API. Antrekan perubahan per soal untuk menghindari respons terbalik. Gunakan versi/revisi pada mutasi atau kebijakan konflik yang jelas. Simpan jawaban hanya setelah server menerima perubahan yang valid. Saat offline, pertahankan perubahan tertunda di memori atau localStorage secara minimal; jangan menjanjikan penyimpanan server sebelum ACK. Retry dengan backoff sederhana, jangan overwrite jawaban terbaru dengan request lama. Jika deadline sudah lewat, tampilkan bahwa perubahan tertunda ditolak. Sebelum submit manual, tunggu ACK semua perubahan; tampilkan konfirmasi jika ada perubahan yang tidak tersimpan. Satu tab/perangkat aktif disarankan; cegah race dengan revisi dan transaksi.

### 9.3 Skor

`score(question) = points_of(selected_option_id) if answered else 0`. Jumlahkan per subtes dan total. Maksimum = jumlah soal × 5. `pct = score / max_score × 100`. Untuk kategori umum mode standar, `pass = TIU>=80 AND TWK>=65 AND TKP>=166`. Untuk latihan singkat gunakan target pada bagian 4. Gunakan snapshot versi bank dan aturan sesi sehingga hasil lama tidak berubah. Status akhir, skor, dan jawaban dikunci dalam satu transaksi; submit idempoten. Tidak perlu menghitung skor di frontend sebelum final.

Evaluasi topik: kelompokkan ID berdasarkan topik, hitung poin aktual/maksimum dan jumlah item; prioritaskan 3 topik dengan persentase terendah yang memiliki cukup soal. Tandai sampel kecil agar tidak terkesan sebagai diagnosis kuat. Berikan rekomendasi singkat sesuai topik. Riwayat antar mode harus memakai skala yang jelas dan tidak mengklaim peningkatan kemampuan hanya dari perbedaan skor paket yang tidak setara.

## 10. UI/UX dan halaman

Prinsip: mobile-first, sederhana, fokus pada isi soal, tanpa animasi berat. Gunakan HTML semantik, font sistem, warna netral, kontras cukup, area sentuh ≥44 px sebagai target, keyboard navigation, focus visible, radio berlabel, dan indikator status bukan warna saja. Gunakan lebar konten soal sekitar 720 px di desktop. Tidak ada CDN, webfont eksternal, iklan, atau UI framework berat. Jangan tampilkan kunci, skor sementara, atau topik yang dapat mengarahkan jawaban saat ujian.

### 10.1 Beranda

```text
SKD Tryout                     [Riwayat]
Bank aktif: TIU 150 · TWK 150 · TKP 150
[ Lanjutkan sesi aktif ]  (jika ada)
(●) SKD Standar   110 soal · 100 menit
( ) Latihan       60 soal · 55 menit
Gunakan timer [ON/OFF]
[ Mulai ujian ]
Riwayat terakhir ...
```

### 10.2 Halaman ujian

```text
TWK · 19/110                   84:32
Progres 18/110  [========--------]
[TWK] [TIU] [TKP]  [Navigasi nomor]
Soal 19
Pertanyaan ...
( ) A. ...
( ) B. ...
( ) C. ...
( ) D. ...
( ) E. ...
[ ] Ragu-ragu          Tersimpan ✓
[Sebelumnya] [Selanjutnya]
[Tinjau dan selesaikan ujian]
```

Desktop: panel navigasi dapat berada di samping. Mobile: panel nomor collapsible agar soal tetap terlihat. Jangan reset scroll atau fokus secara tidak terduga saat autosave. Timer nonaktif tampil sebagai “Tanpa timer”. Warnai peringatan sisa waktu 10 dan 5 menit dengan teks pendamping; tidak perlu audio. Sediakan konfirmasi submit dengan ringkasan jumlah terjawab/kosong/ragu.

### 10.3 Hasil dan pembahasan

Tampilkan skor total/maksimum, status target, nilai tiap kategori, jumlah jawaban benar/salah/kosong TIU/TWK dan optimal/belum optimal/kosong TKP, evaluasi kompetensi, serta rekomendasi topik. Tampilkan filter pembahasan: semua, kurang tepat, optimal, kosong; filter kategori. Setiap soal memperlihatkan urutan opsi aktual sesi, pilihan peserta, jawaban terbaik, bobot TKP tiap opsi, pembahasan langkah demi langkah, dan sumber/halaman bila tersedia. Tidak mengubah jawaban pada halaman hasil.

### 10.4 Riwayat

Daftar sesi terbaru dahulu. Tampilkan waktu lokal, mode, durasi, skor, status. Buka pembahasan sesi final atau lanjutkan sesi aktif. Tidak perlu leaderboard atau akun sosial.

## 11. Arsitektur teknis — pendekatan Ponytail

Default yang direkomendasikan: Python 3.11+, Flask, Waitress (server WSGI yang kompatibel Windows), SQLite bawaan Python, HTML/CSS/Vanilla JS. Alasan: Flask mengurangi kode routing/validasi HTTP manual; Waitress lebih layak untuk server LAN daripada development server; SQLite tidak memerlukan proses tambahan. Jika audit kode lama membuktikan solusi stdlib yang sama amannya, sederhana, dan teruji, boleh mempertahankannya. Catat keputusan dan trade-off. Jangan rewrite sekadar demi rewrite; hasil fungsional dan kemudahan pemeliharaan adalah tujuan.

- Satu proses aplikasi, satu file database, satu origin.
- Tidak memakai React/Next.js, Node runtime, Redis, Docker, ORM, message broker, microservices, atau cloud database kecuali kebutuhan nyata terbukti.
- Gunakan SQL parameterized, `sqlite3`, transaksi pendek, foreign keys, WAL jika cocok dengan lingkungan, dan busy timeout. Database berada di disk lokal, bukan network share.
- Pisahkan logika domain scoring/randomisasi dari HTTP agar dapat dites tanpa browser. Hindari class hierarchy, repository abstraction, service layer generik, dan dependency injection yang tidak diperlukan.
- Gunakan konfigurasi kecil untuk versi bank, aturan ujian, port, bind address. Jangan menyimpan rahasia di repository.

```mermaid
flowchart LR
  A[Browser PC/HP] -->|HTTP LAN / HTTPS jika tersedia| B[Waitress + Flask]
  B --> C[Exam engine: select, save, timer, score]
  C --> D[(SQLite privat)]
  E[PDF + JSON sumber privat] --> F[Import & validation CLI]
  F --> D
  D --> G[Backup lokal]
```

Struktur yang disarankan (boleh disederhanakan tanpa menghapus kebutuhan):

```text
skd-tryout/
  README.md
  requirements.txt
  app.py                 # HTTP routes, login, session access
  exam.py                # selection, time, scoring, domain logic
  db.py                  # schema/init/queries jika diperlukan
  import_bank.py         # impor dan validasi satu kali
  config.py              # mode, aturan versi
  static/
    index.html
    app.js
    style.css
  private/
    bank.json            # tidak dilayani oleh static route
    source.pdf           # opsional salinan kerja; tidak publik
    skd.sqlite3          # dibuat pada setup
  tests/
    test_bank.py
    test_exam.py
    test_api.py
  docs/
    bank-audit.md
    implementation-plan.md
    test-report.md
  start.bat
  .gitignore
```

## 12. Model penyimpanan

| Tabel | Kolom inti |
|---|---|
| `questions` | id, bank_version, category, topic, family_id, difficulty, body, explanation, source_page, source_ref, shuffle_options, active |
| `options` | question_id, bank_version, option_id, text, points |
| `sessions` | id (acak tak mudah ditebak), mode, rules_version, bank_version, timer_enabled, started_at, deadline_at, status, finalized_at, current_index, result_json |
| `session_questions` | session_id, ordinal, question_id, option_order_json, selected_option_id, flagged, revision, saved_at |

Primary/unique key untuk soal adalah `(bank_version,id)`. `options` mempunyai foreign key ke soal dan ID opsi yang unik per soal. `session_questions` memiliki UNIQUE `(session_id,ordinal)` dan `(session_id,question_id)`; relasi opsi harus divalidasi oleh server. Bank versi yang pernah dipakai tidak diubah; gunakan versi baru saat ada koreksi. Riwayat paparan dapat dihitung dari join session_questions/sessions dengan indeks question_id, bank_version, started_at; tidak perlu tabel exposure redundan untuk bank sekecil ini. Simpan skor final sebagai snapshot atau hasil terhitung dari data versi immutable. Gunakan UTC ISO-8601 atau integer epoch konsisten. Tambahkan migrasi sederhana dan backup sebelum perubahan skema.

## 13. API minimum

| Method | Endpoint | Fungsi |
|---|---|---|
| GET | `/api/config` | Mode, jumlah bank aktif, aturan, versi; tanpa kunci |
| GET | `/api/sessions` | Riwayat dan sesi aktif profil |
| POST | `/api/sessions` | Buat sesi; body mode, timer_enabled, durasi valid |
| GET | `/api/sessions/{id}` | State, progres, server_now, deadline, soal dan opsi aman |
| PATCH | `/api/sessions/{id}/answers/{ordinal}` | Simpan selected_option_id, flagged, expected_revision |
| POST | `/api/sessions/{id}/submit` | Finalisasi idempoten; server hitung skor |
| GET | `/api/sessions/{id}/result` | Skor dan ringkasan setelah final |
| GET | `/api/sessions/{id}/review` | Data pembahasan setelah final |
| POST | `/api/login` | Autentikasi profil lokal apabila LAN diaktifkan |

Endpoint tambahan untuk posisi terakhir atau abandon boleh digabung jika lebih sederhana. API mengembalikan 400 untuk input tidak valid, 401/403 untuk akses tidak sah, 404 untuk resource yang tidak ada, 409 untuk konflik/revisi usang atau sesi terkunci, dan pesan kesalahan aman. GET hasil/review sebelum final harus ditolak (misalnya 409). Jangan memuat bank lengkap beserta kunci pada JavaScript atau `localStorage`. Gunakan serializer allowlist untuk payload ujian; field kunci/points/explanation/source tidak pernah muncul. Semua operasi mutasi menggunakan transaksi yang konsisten dengan deadline.

## 14. Keamanan, deployment dan pemeliharaan

MVP untuk pengguna pribadi. Default bind `127.0.0.1:8767`. Mode LAN eksplisit bind ke `0.0.0.0` atau IP LAN, dengan autentikasi sederhana satu profil (password di-hash dengan fungsi yang aman, cookie HttpOnly/SameSite, CSRF untuk mutasi berbasis cookie, pembatasan percobaan login). Jika autentikasi LAN tidak selesai, jangan aktifkan bind LAN secara default. Cookie Secure ketika HTTPS tersedia. HTTP LAN tidak melindungi kredensial dari penyadapan; gunakan jaringan pribadi tepercaya atau HTTPS lokal bila perlu. Jangan membuka port router ke internet; akses luar jaringan bukan scope MVP. Validasi input dan ukuran body, render teks soal sebagai teks bukan `innerHTML`, hindari path traversal, dan jangan mengekspos folder private. Gunakan secret acak persisten di luar source code. Jangan mencatat kunci, password, atau token pada log.

Target setup Windows: Python 3.11+, direktori lokal, virtual environment, `pip install -r requirements.txt`, impor bank, inisialisasi DB, `start.bat`, buka localhost. Sediakan mode LAN yang memerlukan password dan pengaturan firewall private network. HP menggunakan `http://<IP-LAN-PC>:8767`. Dokumentasikan `ipconfig`, cara menghentikan proses, backup dengan SQLite backup API, restore pada salinan, dan restart. Jangan mengubah firewall, port forwarding, startup service, atau file PC pengguna tanpa otorisasi dan akses nyata. Ukur RAM, ukuran aset, dan waktu respons; sebutkan perangkat/kondisi uji. Data tidak dikirim ke pihak ketiga.

## 15. Acceptance criteria dan test plan

Gunakan `unittest` atau pytest jika sudah menjadi dependensi pengembangan yang beralasan. Buat test gagal terlebih dahulu untuk perilaku baru, implementasi minimum, lalu refactor. Gunakan DB sementara dan jam uji terkontrol; jangan menunggu 100 menit nyata.

| Test ID | Skenario | Hasil yang wajib |
|---|---|---|
| T01 | Impor PDF/JSON | Audit cocok per ID, 450 ID/150 kategori jika valid, provenance tercatat |
| T02 | Data rusak | ID duplikat, opsi kurang, kunci/bobot invalid ditolak/karantina |
| T03 | Mode standar/singkat | Tepat 35/30/45 atau 20/20/20; tidak ada duplikat |
| T04 | Paparan lintas sesi | Tiga sesi standar atau tujuh sesi singkat tanpa ulang ID dalam kondisi bank penuh dan histori kosong; sesi berikutnya memprioritaskan ID tersisa |
| T05 | Pengacakan opsi | Skor tetap sama untuk ID opsi yang sama meski posisi berbeda; semua opsi tetap ada |
| T06 | Family/topic | Distribusi dapat diperiksa; tidak mengorbankan kuota atau keunikan ID |
| T07 | Autosave/resume | Pilihan, flag, urutan soal/opsi, deadline bertahan setelah refresh/restart |
| T08 | Konflik save | Revisi usang tidak menimpa jawaban terbaru; submit menunggu save selesai |
| T09 | Timer ON/OFF | Deadline 100/55 menit atau null; 130 menit jika disediakan |
| T10 | Timeout | Save pada/ setelah deadline ditolak; sesi final; jawaban kosong 0 |
| T11 | Submit | Konfirmasi; finalisasi atomik/idempoten; edit setelah final ditolak |
| T12 | Scoring | Semua benar = 550/300; semua kosong = 0; setiap bobot TKP tepat; ambang per subtes benar |
| T13 | Kerahasiaan | GET sesi tidak berisi key, points, explanation; review sebelum final ditolak; file privat tidak terakses |
| T14 | Evaluasi | Skor/topik/filter pembahasan sesuai fixture; label TKP benar |
| T15 | Versi historis | Update versi bank tidak mengubah hasil/pembahasan sesi terdahulu |
| T16 | Backup/restore | Backup bisa direstore pada lokasi uji dan riwayat tetap benar |
| T17 | UI responsive | Uji viewport 360/390/768/1440; tidak overflow; navigasi keyboard dan touch |
| T18 | LAN/auth | Tanpa autentikasi, akses privat/mutasi ditolak pada mode LAN; default loopback |
| T19 | Gangguan jaringan | Indikator save gagal jelas, retry, perubahan lewat deadline tidak diterima |
| T20 | End-to-end | Mulai → jawab → reload → submit → hasil → review → sesi baru, baik timer ON maupun OFF |

Tambahkan test khusus untuk opsi referensial tidak diacak dan pembahasan tidak menampilkan huruf kunci lama. Laporkan hasil aktual, command, jumlah test lulus/gagal, browser yang dipakai, dan hal yang belum diuji. Jangan menulis “lulus” untuk pengujian yang belum dijalankan. Audit materi berbeda dari pengujian software; bedakan keduanya.

## 16. Rencana implementasi dengan Superpowers + Ponytail

1. **Discover skills dan aset.** Gunakan skill Ponytail entry/ponytail (full), Superpowers using-superpowers, brainstorming, writing-plans, TDD, systematic-debugging, requesting-code-review, verification-before-completion sesuai ketersediaan. Baca instruksi skill yang relevan. Jika plugin tidak tersedia, jelaskan dan ikuti prinsip kerja tanpa mengklaim telah menggunakan plugin.
2. **Audit existing project.** Periksa ZIP/struktur lama dan data PDF/JSON. Buat laporan audit dan pilih reuse/refactor/rebuild berdasarkan bukti. Gunakan workspace baru agar file lama tetap aman. Tidak perlu membuat ulang seluruh bank.
3. **Design & plan.** Gunakan PRD ini sebagai spesifikasi produk yang sudah disepakati. Tulis implementation plan dengan langkah kecil, file yang berubah, tes, dan dependency. Catat pilihan teknis nonesensial. Jangan meminta ulang persyaratan yang sudah jelas; tanyakan hanya jika ada blocker akses/data yang nyata.
4. **Bank import.** Buat test validator, parser/normalisasi, audit, import dan snapshot versi. Pastikan jumlah dan kunci sesuai sumber. Jika terdapat soal rusak, tandai dan laporkan.
5. **Domain engine.** Implementasi TDD untuk selection, mapping opsi, scoring, exposure, session state, deadline, autosave dan persistensi.
6. **HTTP/API.** Buat endpoint minimum, autentikasi LAN, proteksi kunci, dan test integrasi. Hindari menambahkan lapisan abstraksi tanpa kebutuhan.
7. **Frontend.** Bangun UI sederhana, mulai dari beranda/ujian/hasil/review/riwayat. Tambahkan responsivitas, keyboard, indikator save, dan error states. Uji dengan browser jika tersedia.
8. **Review & simplify.** Lakukan code review dan Ponytail audit terhadap bloat. Jalankan systematic-debugging jika ada test gagal. Perbaiki bug berdasarkan reproduksi, bukan dugaan.
9. **Verification.** Jalankan semua test, smoke test HTTP, simulasi browser mobile, benchmark sederhana, dan uji restore. Catat bukti aktual dan gap.
10. **Deliver & deploy.** Buat ZIP, README Windows, `start.bat`, bank terverifikasi, dan laporan test. Jalankan server di perangkat pengguna hanya bila akses tersedia. Laporkan URL yang benar-benar berhasil dibuka. Jangan klaim deployment jika hanya menjalankan di sandbox.

## 17. Deliverables dan Definition of Done

- Source code lengkap, bukan sekadar mockup; ZIP dan/atau repository kerja.
- Bank data terstruktur yang telah diperiksa terhadap PDF, PDF asli tetap tersedia sebagai backup, hash/changelog dan laporan audit.
- `README.md` dengan instruksi instalasi, startup, akses HP, backup/restore dan batas keamanan.
- `start.bat`, daftar dependensi minimal, script impor, skema SQLite dan test otomatis.
- Laporan hasil pengujian dan benchmark aktual; tangkapan layar desktop/mobile jika benar-benar diuji.
- Seluruh P0 berfungsi, semua test P0 lulus atau blocker ditulis secara eksplisit; tidak ada kunci di API aktif; bank aktif cukup untuk mode yang ditawarkan; restore berhasil diuji; tidak ada akses publik tanpa persetujuan.
- Jangan menyatakan 450 soal historis independen, kompatibilitas mobile fisik, akurasi materi penuh, atau deployment home server jika belum dibuktikan. Jika belum selesai, serahkan bagian yang nyata dan daftar pekerjaan tersisa.

## 18. Risiko dan keputusan desain

| Risiko | Mitigasi |
|---|---|
| Bank berisi banyak variasi template | Gunakan family diversity, tampilkan keterbatasan, perluas bank hanya pada tahap terpisah |
| PDF dan JSON berbeda | PDF acuan, audit per ID, versi baru untuk koreksi terverifikasi |
| Kunci/bobot keliru | Validasi matematis, audit TWK/TKP, karantina soal ambigu |
| Koneksi HP putus | ACK autosave, retry, resume, deadline server |
| Kunci bocor | File privat, payload allowlist, review terkunci hingga final |
| Over-engineering | Satu proses, SQLite, vanilla JS, fitur P0 dahulu |
| Peraturan berubah | Rule versioning dan referensi regulasi, hasil historis immutable |
| Home server terekspos | Loopback default, autentikasi LAN, tanpa port forwarding |
| Bias paket dan nilai | Cakupan topik/family, laporkan ukuran sampel dan mode, jangan klaim kalibrasi resmi |

Keputusan rancangan yang belum diuji: Flask/Waitress sebagai default stack, satu profil lokal, target performa, urutan subtes, kuota topik berbasis bank, dan mode singkat 55 menit. Semuanya adalah keputusan implementasi, bukan ketentuan resmi. Work mode boleh menyederhanakan stack setelah audit dengan alasan tertulis selama semua kebutuhan P0 tetap terpenuhi.

## 19. Referensi dan bahan awal

- Kepmen PANRB No. 674 Tahun 2026, salinan resmi, Lampiran I bagian SKD hlm. 18–19, Lampiran II hlm. 23–24: https://data-jdih.menpan.go.id/dokumen/2026kepmenpanrb674.pdf (diperiksa 7 Desember 2026).
- Halaman JDIH: https://jdih.menpan.go.id/dokumen-hukum/keputusan-menteri-pendayagunaan-aparatur-negara-dan-reformasi-birokrasi-nomor-674-tahun-2026-tentang-2140
- BKN, format SKD historis 2021: https://www.bkn.go.id/peserta-calon-pns-2021-akan-berkompetisi-dalam-100-menit-untuk-menjawab-110-soal-skd-dengan-cat-bkn-berita/
- Referensi bank internal: `Bank_Latihan_SKD_450.pdf`, `Bank_Latihan_SKD_450.json`; daftar sumber pada PDF harus dipertahankan, bukan dianggap sebagai bukti seluruh soal historis asli.
- ASD-STE100: gunakan prinsip penyederhanaan bahasa sebagai inspirasi, bukan sertifikasi kepatuhan Bahasa Indonesia.

## 20. Prompt siap pakai untuk Work mode

> Bangun ulang web app SKD CPNS berdasarkan PRD ini dan PDF `Bank_Latihan_SKD_450.pdf`. Gunakan JSON pendamping jika cocok dengan PDF dan audit ZIP lama sebelum memutuskan reuse atau rebuild. Aktifkan skill @Ponytail (full) dan Superpowers yang tersedia, terutama writing-plans, TDD, systematic-debugging, code review dan verification-before-completion. Kerjakan seluruh P0 dengan arsitektur minimal untuk Windows home server dan UI mobile-first. Jangan membuat 450 soal baru. Validasi isi bank, dokumentasikan soal bermasalah, implementasikan timer server-side opsional, autosave/resume, randomisasi berbasis paparan/family, scoring dan pembahasan setelah submit. Jalankan test dan verifikasi browser bila tersedia; hasilkan source code, ZIP, README, start.bat, laporan audit bank dan test. Jalankan pada PC pengguna hanya jika benar-benar memiliki akses; jika tidak, serahkan paket lokal siap instalasi dan jelaskan keterbatasan. Jangan mengklaim pengujian atau deployment yang belum dilakukan.

---

Akhir PRD. Dokumen ini mendefinisikan rancangan; belum merupakan implementasi aplikasi atau bukti pengujian.
