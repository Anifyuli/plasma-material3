# Material 3

Tema KDE Plasma 6 bergaya Material 3 (terinspirasi ChromeOS), gelap dan terang. Skema warna
bawaannya Gruvbox dari [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx).

| Gelap | Terang |
|---|---|
| ![Desktop gelap](previews/desktop-dark.png) | ![Desktop terang](previews/desktop-light.png) |
| ![Kontrol gelap](previews/controls-dark.png) | ![Kontrol terang](previews/controls-light.png) |

## Pasang

**Fedora 44 ke atas** ([Copr](https://copr.fedorainfracloud.org/coprs/anifyuliansyah/plasma-material3/)):

```sh
sudo dnf copr enable anifyuliansyah/plasma-material3
sudo dnf install plasma-material3
```

**openSUSE Tumbleweed** ([OBS](https://build.opensuse.org/package/show/home:shukaku/plasma-material3)):

```sh
sudo zypper addrepo https://download.opensuse.org/repositories/home:shukaku/openSUSE_Tumbleweed/home:shukaku.repo
sudo zypper install plasma-material3
```

Lalu terapkan dengan `plasma-material3 --apply` dan, untuk aplikasi GTK, `plasma-material3 --gtk`. Opsinya sama
dengan `install.sh` di bawah. Kalau tema ini pernah dipasang dari sumber, jalankan `./install.sh --remove` dulu,
karena salinan di folder home didahulukan.

**Dari sumber:**

```sh
./install.sh                 # pasang saja
./install.sh --apply         # pasang lalu terapkan; terang di siang hari, gelap di malam hari
./install.sh --apply dark    # satu mode saja (dark atau light)
./install.sh --gtk           # gaya dan warna tema untuk aplikasi GTK 3, GTK 4, libadwaita
./install.sh --lockscreen    # wallpaper tema di lock screen
./install.sh --login         # wallpaper tema di Plasma Login Manager (sudo)
./install.sh --remove        # hapus; kalau sedang aktif, kembali ke Breeze Dark
```

Butuh `plasma-union`, `aurorae`, dan Python 3. Dibuat dan diuji pada Plasma 6.8.

- **Ikon yang disarankan: [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme).**
  Pasang paketnya (Fedora: `sudo dnf install papirus-icon-theme{,-dark,-light}`), lalu
  `./install.sh --apply`. Papirus dipakai otomatis bila terpasang, termasuk varian Dark/Light bila ada.
- **Folder Papirus mengikuti warna skema**, seperti Breeze. `install.sh` membuat salinannya di tema ikon
  "Material 3"; Papirus sendiri tidak diubah. Jalankan `install.sh` lagi setelah Papirus diperbarui.
- **Tanpa Papirus:** ikon [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx) bila
  terpasang, selain itu Breeze. Ikon lain: `ICONS=Nama ./install.sh --apply`.
- **Tema ikon "Material 3":** berisi tombol jendela (dipakai Firefox) dan folder, lalu mewarisi sisanya
  dari ikon di atas. Kalau Anda memilih tema ikon lain di System Settings, tombol Firefox ikut berubah.
- **Panel:** Translucent, Opaque, dan Adaptive di pengaturan panel Plasma didukung.
- **Dua mode:** memakai sakelar otomatis bawaan Plasma; jadwalnya diatur di System Settings.
- **Ikon launcher:** logo distro dari `/etc/os-release`, atau ikon Plasma kalau tidak ditemukan.
  Dipakai oleh layout bawaan tema; ikon di panel yang sudah ada tidak diubah.
- **Konsole:** pilih skema warna "Material 3 Dark" atau "Material 3 Light" di profil Konsole Anda.
  Tema tidak mengubah profil sendiri.
- **Lewat System Settings:** pilih juga **Material 3** sebagai gaya Union di Application
  Style. Global Theme tidak bisa menyetelnya sendiri; `--apply` melakukannya.
- **Desktop layout:** opsi ini mengganti panel Anda dengan shelf ala ChromeOS.
- **Warna layar login:** System Settings > Login Screen > Apply Plasma Settings.

- **Kursor:** pointer ChromeOS asli dari Chromium. Aplikasi X11 butuh PyQt6 (dengan QtSvg) saat memasang;
  tanpa itu mereka memakai kursor Breeze.
- **Panel bening:** kalau efek Blur KWin mati, panel tetap bening tetapi tanpa blur.
- **Aplikasi GTK:** `--gtk` butuh `kde-gtk-config` dan `breeze-gtk`, dengan Breeze sebagai tema GTK. Warnanya
  ikut skema Plasma; aplikasi yang sedang berjalan perlu dibuka ulang setelah mode berganti. Aplikasi Flatpak
  perlu izin: `flatpak override --user --filesystem=xdg-config/gtk-3.0:ro --filesystem=xdg-config/gtk-4.0:ro`.
- **Wallpaper:** "Material 3" (diam) dan "Material 3 (animated)". Keduanya berganti gelap/terang mengikuti tema.
  Yang bergerak dijeda Plasma saat ada jendela dimaksimalkan, selebihnya terus memakai CPU. Di pengaturan
  wallpaper, biarkan "Switch dynamic wallpapers" pada pilihan pertama; "day-night cycle" membuatnya diam.

## Isi

| Bagian | Sumber |
|---|---|
| Application style (QtWidgets + QtQuick) | `union/material-3/` |
| Palet | `color-schemes/` |
| Plasma style, dekorasi jendela, Global Theme, splash, warna Konsole | `build.py` |
| Wallpaper | `wallpaper/render.py` (butuh PyQt6) |
| Kursor | `cursors.py`, sumber di `chromium-cursors/` |
| GTK 3, GTK 4, libadwaita | `gtk/material-3.css`; ikon tombol jendela di `gtk/material-3/` |

**Ganti palet:** taruh sepasang berkas `.colors` KDE di `color-schemes/`, lalu tulis namanya di
`SCHEMES` dalam `build.py`. Warna dekorasi dan splash diturunkan dari sana; build gagal kalau
kontras teks utamanya di bawah WCAG AA. Warna wallpaper diatur terpisah di `wallpaper/render.py`.

Pratinjau kontrol tanpa memasang: `tools/preview.py dark out.png` (butuh PyQt6).

## Lisensi

GPL-3.0-or-later, lihat [LICENSE](LICENSE). Bahan dari pihak lain:

- `chromium-cursors/`: The Chromium Authors, BSD-3-Clause (`chromium-cursors/LICENSE`, ikut terpasang bersama kursornya).
- `color-schemes/`: dari [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx), GPL-3.0-or-later.
- CSS Breeze untuk Union (BSD-2-Clause) diimpor dari sistem, dan folder Papirus (GPL-3.0) diwarnai di komputer Anda
  saat memasang. Keduanya tidak disertakan di repo ini.
