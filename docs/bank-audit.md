# Audit bank asli

Tanggal: 7 Desember 2026. Sumber diunduh melalui tombol unduhan percakapan asli Simulasi Soal CPNS setelah izin pengguna. Tautan share hanya menampilkan PRD/handoff, sehingga sumber diambil dari percakapan asli yang diizinkan.

| Pemeriksaan | Hasil aktual |
|---|---|
| PDF | 267.420 byte, 149 halaman |
| PDF SHA-256 | `00c79954070140e0a99100751ae19fb7cfdd023aa07e5277c78d5c95480e43de` |
| JSON | 377.408 byte |
| JSON SHA-256 | `cf326b8ba2064d4e74fab0bc9b0ada1d50761f2ad63b36a8b980a22af415ad27` |
| ID | 450 unik; TIU/TWK/TKP masing-masing 150 |
| Opsi dan bobot | Lima per butir; TIU/TWK satu 5 dan empat 0; TKP bobot 1–5 dengan satu nilai optimal |
| PDF terhadap JSON | Seluruh 450 ID, pertanyaan, topik/family, opsi, kunci, bobot TKP dan pembahasan cocok setelah normalisasi spasi |
| Hitung ulang TIU | 150/150 kunci sesuai, melalui 15 keluarga yang diamati pada sumber |
| Family | 15 TIU ×10, 50 TWK ×3, 30 TKP ×5; total 95 family |
| Bank aktif final | 450; tidak ada soal baru atau penggantian kunci |

Pencocokan teks otomatis bukan inspeksi visual seluruh halaman. Halaman 2 dirender dan diperiksa sebagai sampel tata letak. Figural pada sumber adalah deskripsi teks, bukan gambar yang dihilangkan aplikasi. Metadata asal/referensi sumber dipertahankan; pranala mentor tidak membuktikan setiap soal pernah muncul dalam ujian.

## Koreksi validator selama pengembangan

Validator awal menggunakan casefold untuk opsi. Hal itu salah untuk TWK-145 sampai TWK-150 karena `diKantor`/`dikantor` dan `diPeriksa`/`diperiksa` memang pilihan yang berbeda. Koreksi hanya pada validator: NFKC dan spasi dinormalisasi, kapitalisasi opsi dipertahankan. Tidak ada perubahan berkas, soal, kunci atau bobot sumber.

Deteksi rujukan posisi juga dipersempit agar kata `atasan` dan `terbatas` tidak dianggap rujukan “di atas”. Regresi diuji dengan soal TKP asli. Semua opsi pada bank ini aman untuk diacak menurut pemeriksaan rujukan teks tersebut; audit manusia tetap diperlukan bila sumber baru memakai rujukan lebih rumit.

## Pemeriksaan substansi dan batas

Seluruh TIU dihitung ulang dari soal, termasuk aritmetika, deret, pekerjaan, kejar-menyusul, diskon, rasio, campuran, aljabar, pecahan, rata-rata; penalaran urutan diperiksa dengan enumerasi susunan yang memenuhi syarat. Kunci yang cocok belum membuktikan pengecoh berkualitas atau tingkat kesulitan sesuai ujian nyata.

Sampel TWK tentang pasal konstitusi, ejaan, integritas dan sejarah ditelaah terhadap rujukan resmi yang relevan: [UUD 1945 JDIH DPR](https://jdih.dpr.go.id/index/uu1945), [EYD V](https://ejaan.kemendikdasmen.go.id/), [KPK tentang gratifikasi dan konflik kepentingan](https://aclc.kpk.go.id/aksi-informasi/Eksplorasi/20220513-hubungan-antara-gratifikasi-dan-konflik-kepentingan), [Museum Sumpah Pemuda](https://muspada.kemenbud.go.id/sejarah-sumpah-pemuda/). Ini pemeriksaan sampel, bukan sertifikasi seluruh 150 soal TWK. TKP diperiksa untuk struktur, konsistensi bobot dan kesesuaian PDF/JSON; tidak ada klaim bobot tersebut resmi BKN.

Pembahasan sumber dipertahankan agar maknanya tidak berubah. Belum dilakukan penulisan ulang seluruh pembahasan atau penjelasan rinci alasan setiap pengecoh TKP. Prinsip kalimat pendek digunakan sebagai adaptasi ASD-STE100, tanpa klaim kepatuhan formal atau uji anak usia 10 tahun. Audit akademis penuh TWK/TKP dan kalibrasi kesulitan tetap pekerjaan lanjutan.

Kapasitas tanpa ulang ID: tiga sesi standar atau tujuh sesi singkat dari riwayat kosong tanpa campuran sesi. Family sama masih dapat terasa mirip. Paket keempat standar menggunakan seluruh 15 ID TKP yang belum muncul lalu 30 ID TKP yang pernah muncul.
