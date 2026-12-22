# Hosting gratis di PythonAnywhere

Gunakan satu web app PythonAnywhere. Paket gratis memiliki satu worker dan perlu diperpanjang setiap bulan. Progres dan leaderboard tersimpan di SQLite di direktori akun PythonAnywhere. Waktu respons ketika banyak peserta menjawab bersama perlu diuji pada layanan cloud.

1. Di Bash PythonAnywhere, clone repositori publik dan buat virtualenv dengan versi Python yang sama dengan web app. Contoh berikut memakai Python 3.13.

   ```bash
   git clone https://github.com/aluvnuno/to-cpns.git
   python3.13 -m venv ~/skd-venv
   ~/skd-venv/bin/python -m pip install -r ~/to-cpns/requirements-lock.txt
   mkdir -p ~/skd-private
   ```

2. Gunakan tab **Files** untuk mengunggah database seed ke `~/skd-private` dengan nama `skd.sqlite3`. Seed berisi 900 soal dan riwayat kosong. Pada deployment selanjutnya, pertahankan database yang sudah berisi hasil peserta.
3. Pada tab **Web**, buat web app dengan **Manual configuration**. Pilih versi Python virtualenv tadi dan isi **Virtualenv** dengan jalur absolutnya.
4. Di berkas konfigurasi WSGI web app, pasang blok berikut. Ganti `USERNAME` dengan nama akun PythonAnywhere. Pakai hostname persis seperti yang ditampilkan di tab **Web**, termasuk subdomain regional bila ada.

   ```python
   import os
   import sys

   sys.path.insert(0, "/home/USERNAME/to-cpns")
   os.environ["SKD_PRIVATE_DIR"] = "/home/USERNAME/skd-private"
   os.environ["SKD_PUBLIC_HOST"] = "USERNAME.pythonanywhere.com"
   from wsgi import application
   ```

5. Aktifkan **Force HTTPS** di tab **Web**, lalu klik **Reload**. Uji pendaftaran dua profil browser yang berbeda, satu pengiriman jawaban, dan papan peringkat. Muat ulang web app dan periksa lagi bahwa hasil tetap dapat dibuka.

Saat memperbarui aplikasi, jalankan `git pull --ff-only` dari `~/to-cpns`, perbarui dependensi bila berubah, lalu klik **Reload**. Simpan cadangan database dan `secret.key` secara privat untuk memulihkan riwayat beserta akses profil.

## Frontend GitHub Pages

Di konfigurasi WSGI, setel `SKD_PAGES_ORIGIN` ke `https://aluvnuno.github.io` sebelum mengimpor `application`. Muat ulang server setelah mengubah konfigurasi. Branch `gh-pages` memuat frontend publik. Untuk memperbaruinya, jalankan `python tools/build_pages.py <folder-gh-pages> https://aluvnuno.pythonanywhere.com` dari repositori sumber, lalu commit dan push folder hasil build melalui checkout branch `gh-pages`.

Profil di alamat GitHub Pages disimpan secara terpisah di browser dari profil yang dibuat langsung di alamat PythonAnywhere. Keduanya berbagi data leaderboard di server.

- [Paket gratis PythonAnywhere](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/)
- [Panduan Flask di PythonAnywhere](https://help.pythonanywhere.com/pages/Flask/)
