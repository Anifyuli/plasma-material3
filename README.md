# Material 3

Tema KDE Plasma 6 bergaya Material 3 (terinspirasi ChromeOS), gelap dan terang. Skema warna
bawaannya Gruvbox dari [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx).

| Gelap | Terang |
|---|---|
| ![Desktop gelap](previews/desktop-dark.png) | ![Desktop terang](previews/desktop-light.png) |
| ![Kontrol gelap](previews/controls-dark.png) | ![Kontrol terang](previews/controls-light.png) |

## Pasang

```sh
./install.sh                 # pasang saja
./install.sh --apply         # pasang lalu terapkan; terang di siang hari, gelap di malam hari
./install.sh --apply dark    # satu mode saja (dark atau light)
./install.sh --gtk           # bentuk Material untuk aplikasi GTK 3/4
./install.sh --lockscreen    # wallpaper tema di lock screen
./install.sh --login         # wallpaper tema di Plasma Login Manager (sudo)
./install.sh --remove        # hapus; kalau sedang aktif, kembali ke Breeze Dark
```

Butuh `plasma-union`, `aurorae`, dan Python 3. Dibuat dan diuji pada Plasma 6.8.

- **Ikon yang disarankan: [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme).**
  Pasang paketnya (Fedora: `sudo dnf install papirus-icon-theme{,-dark,-light}`), lalu
  `./install.sh --apply`. Papirus dipakai otomatis bila terpasang, termasuk varian Dark/Light bila ada.
- **Tanpa Papirus:** ikon [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx) bila
  terpasang, selain itu Breeze (kursor mengikuti urutan ini juga). Ikon lain: `ICONS=Nama ./install.sh --apply`.
- **Tema ikon "Material 3":** hanya berisi tombol jendela (dipakai Firefox) dan mewarisi sisanya
  dari ikon di atas. Kalau Anda memilih tema ikon lain di System Settings, tombol Firefox ikut berubah.
- **Panel:** Translucent, Opaque, dan Adaptive di pengaturan panel Plasma didukung.
- **Dua mode:** memakai sakelar otomatis bawaan Plasma; jadwalnya diatur di System Settings.
- **Ikon launcher:** logo distro dari `/etc/os-release`, atau ikon Plasma kalau tidak ditemukan.
  Dipakai oleh layout bawaan tema; ikon di panel yang sudah ada tidak diubah.
- **Lewat System Settings:** pilih juga **Material 3** sebagai gaya Union di Application
  Style. Global Theme tidak bisa menyetelnya sendiri; `--apply` melakukannya.
- **Desktop layout:** opsi ini mengganti panel Anda dengan shelf ala ChromeOS.
- **Warna layar login:** System Settings > Login Screen > Apply Plasma Settings.

## Isi

| Bagian | Sumber |
|---|---|
| Application style (QtWidgets + QtQuick) | `union/material-3/` |
| Palet | `color-schemes/` |
| Plasma style, dekorasi jendela, Global Theme, splash | `build.py` |
| Wallpaper | `wallpaper/render.py` (butuh PyQt6) |
| Bentuk GTK | `gtk/material-3.css` |

**Ganti palet:** taruh sepasang berkas `.colors` KDE di `color-schemes/`, lalu tulis namanya di
`SCHEMES` dalam `build.py`. Warna dekorasi dan splash diturunkan dari sana; build gagal kalau
kontras teks utamanya di bawah WCAG AA. Warna wallpaper diatur terpisah di `wallpaper/render.py`.

Pratinjau kontrol tanpa memasang: `tools/preview.py dark out.png` (butuh PyQt6).

Lisensi: GPL-3.0-or-later. CSS Breeze (BSD-2-Clause) diimpor dari sistem, tidak disalin.
