# TODO

- [x] Terapkan di sesi asli, dua mode otomatis: `./install.sh --apply`
- [ ] Uji GTK di sesi asli (`--gtk`); sudah diuji di sesi virtual
- [ ] Uji wallpaper login Plasma Login Manager (`--login`, butuh sudo)
- [ ] Uji ikon Papirus di sesi asli (`papirus-icon-theme`, lalu `ICONS=Papirus ./install.sh --apply`)
- [x] Sudut bawah jendela membulat
- [x] Perbarui `previews/desktop-*.png` (`tools/preview-desktop.sh`)
- [x] Jadikan folder ini repo git
- [ ] Opsional: tema SDDM (belum dibuat; mesin ini memakai PLM)

# Catatan

## Jebakan Union (diuji pada plasma-union 6.8.4)

- Definisi variabel CSS yang PERTAMA menang, dan variabel dihitung saat dibaca. Karena itu
  `tokens.css` diimpor sebelum Breeze dan hanya boleh merujuk variabel yang sudah ada di atasnya.
  Kalau salah, aturan gugur tanpa pesan dan tampilan kembali seperti Breeze.
- Union tidak menyediakan ruang untuk teks persentase progress bar, jadi teks itu sengaja disembunyikan.
- Global Theme tidak menerapkan `unionStyle`; `install.sh --apply` yang menyetelnya.
- Bentuk singkat `margin: 0px 4px` tidak berlaku pada handle switch; tulis per sisi.
- Inset baris daftar harus sama saat diam dan hover. System Settings menaruh switch berdasarkan inset itu,
  jadi kalau berubah, baris Bluetooth membesar saat disentuh kursor.
- Garis tipis antar kolom pada baris terseleksi (skala 125%) punya dua sebab: tepi sel jatuh di tengah piksel
  (sel dilebarkan 1px ke **kedua** sisi), dan Qt mengecat latar selang-seling di atas tepi sel sebelumnya
  (`BackgroundAlternate` di View dibuat transparan).
- `union-ruleinspector --style` pernah menampilkan nilai Breeze; percayai hasil render.

## SVG

- Jangan pakai stroke untuk garis tepi frame: batas elemen QtSvg membesar dan muncul celah.
  Pakai bentuk terisi (`ring()` di `build.py`).

## Dekorasi (diuji pada aurorae 6.8.4)

- Aurorae tidak meneruskan radius sudut ke KWin, jadi isi jendela tetap siku. Sudut bawah membulat
  hanya karena ada bingkai 4px; bingkai minimal r x 0,293 (dijaga `assert` di `build.py`).

- Semua ukuran title bar kelipatan 4, supaya jatuh di piksel utuh pada skala 125%. Selain itu ikon tombol buram.

- Union mengecat latar menu bar dan toolbar per potongan, dan tepinya tembus di skala 125%. Karena itu
  warna header disamakan dengan warna jendela di `color_scheme()`.

## Ikon

- KDE memendekkan nama ikon di satu tema sebelum mencari di tema induknya. Ikon bernama umum (`network`)
  di tema ini akan menggantikan `network-wireless` milik Papirus; lihat `NAMES` di `tools/accent-folders.py`.

## Pager

- Plasma menggambar jendela sebagai kotak siku di bawah `widgets/pager`. Karena itu frame-nya memakai
  `cover=bg`: area di luar lengkungan sudut dicat warna panel supaya kotak itu tidak menyembul.

## Menguji

- `tools/preview.py dark out.png` merender QtWidgets tanpa menyentuh sesi aktif.
- Firefox mengambil tombol jendela dari tema ikon (`window-*-symbolic`), bukan dari CSS GTK.
- QtQuick, panel, dan dekorasi (`tools/preview-desktop.sh`) perlu `kwin_wayland --virtual` di dalam `dbus-run-session`, dengan
  direktori XDG sementara dan `XDG_CONFIG_DIRS` yang memuat `kdedefaults`.
- Preview untuk repo jangan memuat menu launcher: di sana ada nama dan foto pengguna.
