# Material 3 for Plasma

A KDE Plasma 6 theme in the style of Material 3 and ChromeOS, with a dark and a light mode and fourteen
colour palettes. Each palette has its own wallpaper, still and animated.

| Dark | Light |
|---|---|
| ![Dark desktop](previews/desktop-baseline-dark.png) | ![Light desktop](previews/desktop-baseline-light.png) |
| ![Dark controls](previews/controls-dark.png) | ![Light controls](previews/controls-light.png) |

## Palettes

![All palettes](previews/palettes.png)

| Name | Dark | Light |
|---|---|---|
| `baseline` (default) | Material 3 baseline | Material 3 baseline |
| `gruvbox` | Gruvbox Dark | Gruvbox Light |
| `catppuccin` | Mocha | Latte |
| `nord` | Polar Night | Snow Storm |
| `tokyonight` | Night | Day |
| `kanagawa` | Wave | Lotus |
| `rosepine` | Rosé Pine | Dawn |
| `onedark` | One Dark | One Light |
| `synthwave` | Synthwave '84 | made for this theme |
| `dracula` | Dracula | Alucard |
| `ristretto` | Monokai Pro Ristretto | Monokai Pro Light |
| `pipboy` | Fallout Pip-Boy | made for this theme |
| `matcha` | Matcha Sea Dark | Matcha Sea |
| `nightowl` | Night Owl | Light Owl |

A few colours are shifted slightly from the originals, so that text always meets WCAG AA contrast.

## Install

**Fedora 44 and later** ([Copr](https://copr.fedorainfracloud.org/coprs/anifyuliansyah/plasma-material3/)):

```sh
sudo dnf copr enable anifyuliansyah/plasma-material3
sudo dnf install plasma-material3
```

**openSUSE Tumbleweed** ([OBS](https://build.opensuse.org/package/show/home:shukaku/plasma-material3)):

```sh
sudo zypper addrepo https://download.opensuse.org/repositories/home:shukaku/openSUSE_Tumbleweed/home:shukaku.repo
sudo zypper install plasma-material3
```

**Debian Testing and Unstable, Ubuntu 26.10** ([OBS](https://build.opensuse.org/package/show/home:shukaku/plasma-material3)).
Set `repo` to `Debian_Testing`, `Debian_Unstable` or `xUbuntu_26.10`:

```sh
repo=Debian_Testing
url=https://download.opensuse.org/repositories/home:/shukaku/$repo
sudo apt install curl gpg
curl -fsSL $url/Release.key | gpg --dearmor | sudo tee /etc/apt/keyrings/shukaku.gpg >/dev/null
echo "deb [signed-by=/etc/apt/keyrings/shukaku.gpg] $url/ /" | sudo tee /etc/apt/sources.list.d/shukaku.list
sudo apt update
sudo apt install plasma-material3
```

**Arch Linux** ([PKGBUILD](packaging/arch/PKGBUILD)), which builds and installs all palettes:

```sh
git clone https://github.com/Anifyuli/plasma-material3.git
cd plasma-material3/packaging/arch
makepkg -si
```

On all but Arch this installs the Baseline palette. The others are separate packages, such as `plasma-material3-nord`.
Then apply the theme:

```sh
plasma-material3 --apply              # asks for the palette; light by day, dark by night
plasma-material3 --apply auto nord    # the same without asking
plasma-material3 --gtk                # style GTK applications too
plasma-material3 --full auto nord     # all of it, with the lock screen and login screen wallpapers (sudo)
```

Installing never changes your desktop by itself: package scripts run as root, outside your session, and again on every
update, so they could not tell whose settings to change and would undo your later choices. To do everything in one go:

```sh
sudo dnf install plasma-material3 && plasma-material3 --full
```

**With a window instead of commands:** install `plasma-material3-gui` and open **Material 3 Theme**. Choose a palette, the
mode and the wallpaper there; a click on a palette that is not installed yet installs it, after asking for your password, and **Delete** removes it again. Both use the package manager that the theme was installed with. **Back to Breeze** undoes it all.

![The Material 3 Theme window](previews/gui.png)

The window also takes the theme further than Plasma's own settings:

| Page | What you can change |
|---|---|
| **Palette** | **New from this…** starts a palette of your own from any other. Pick one colour and the rest follows, or set each colour for dark and light. It gets its own wallpaper, window decoration, cursors and Konsole colours. |
| **Look** | Opacity and corners of the panel and of popups, corners and title bar height of windows. Beside them are Plasma's settings for the panel (adaptive, translucent, opaque, floating), blur and the speed of animations. |
| **About** | Version, links, credits, and the versions of your system for a bug report. |

- The command has the same options:

  ```sh
  plasma-material3 --look                                  # show the look and Plasma's settings for it
  plasma-material3 --look panel=30 popup=70 floating=on    # change them; "--look standard" goes back
  plasma-material3 --new "Café Noir" e8467c                # a palette around one colour
  plasma-material3 --edit mycafenoir dark.accent=ffb4ab    # one colour of it; without one, show them all
  plasma-material3 --apply auto mycafenoir
  plasma-material3 --delete mycafenoir
  ```
- Settings that are Plasma's own stay Plasma's: what you change here shows in System Settings, and the other way round.
- Your choices are kept in `~/.config/plasma-material3.json`, and the files made from them in `~/.local/share`.
  **Standard look** and **Delete** remove those files again; do that before you uninstall the theme.
- Animated wallpapers for your own palettes need `ffmpeg` and take about half a minute.

**Completion** for Bash, Fish and Zsh is installed with the theme.

If you installed the theme from source before, run `./install.sh --remove` first: copies in your home
folder take precedence over the package.

### Qt5 applications

They get the colours, icons and cursors, but the shapes of Breeze, because Plasma Union exists for Qt6 only. On Fedora and
openSUSE the package `plasma-material3-qt5` gives them the shapes of Material 3 too. Restart the applications afterwards.

- Flatpak applications cannot use it.
- Debian and Ubuntu no longer have the Qt5 version of Breeze that it builds on.
- From a clone, install the development files of Qt5 and KConfigWidgets for KF5, and then:

  ```sh
  cmake -S qt5 -B build/qt5 -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr && cmake --build build/qt5
  sudo cmake --install build/qt5
  ```

### Standalone, without a package

This installs into your home folder (`~/.local/share`), only for your user and without root.

```sh
curl -fsSLO https://raw.githubusercontent.com/Anifyuli/plasma-material3/main/get.sh
bash get.sh
```

It downloads the newest release, asks for the palette and applies it. The command `plasma-material3`, its completion for Bash
and Fish and the **Material 3 Theme** window are installed too. If PyQt6 or `ffmpeg` is missing, it tells you what to install.

```sh
bash ~/.local/share/plasma-material3/get.sh             # update
bash ~/.local/share/plasma-material3/get.sh --remove    # undo all of it
```

The theme is made for Plasma 6.8 with Plasma Union. Union 6.7, as on Debian Testing and Ubuntu 26.10, styles Qt Quick
applications such as System Settings, but of other applications, such as Dolphin, little more than the buttons. Without Union, as on Debian 13 and Ubuntu 26.04, applications get the
colours but keep the shapes of Breeze. It installs on Debian 13, but nobody has checked how it looks on its Plasma 6.3.

### From a clone of this repository

1. Install what it needs. PyQt6 and `ffmpeg` draw the wallpapers of palettes other than Baseline.

   ```sh
   # Fedora
   sudo dnf install git plasma-union aurorae python3-pyqt6 /usr/bin/ffmpeg papirus-icon-theme
   # openSUSE Tumbleweed
   sudo zypper install git union6 aurorae6 python3-PyQt6 ffmpeg-8 papirus-icon-theme
   # Debian, Ubuntu
   sudo apt install git python3-pyqt6 python3-pyqt6.qtsvg ffmpeg papirus-icon-theme
   sudo apt install kde-style-union kwin-style-aurorae    # not on Debian 13; on Ubuntu 26.04 only kwin-style-aurorae
   ```

2. Get the theme and apply it. It asks for the palette.

   ```sh
   git clone --depth 1 https://github.com/Anifyuli/plasma-material3.git
   cd plasma-material3
   ./install.sh --apply
   ```

Keep the folder: you need it to update (`git pull`, then `./install.sh`), to change the palette and to uninstall.

All commands:

```sh
./install.sh                        # install only
./install.sh --apply                # asks for the palette, installs and applies it; light by day, dark by night
./install.sh --apply dark nord      # one mode only, in another palette
./install.sh all                    # install every palette
./install.sh --gtk                  # style GTK 3, GTK 4 and libadwaita applications
./install.sh --lockscreen           # use the wallpaper on the lock screen
./install.sh --login                # use the wallpaper in Plasma Login Manager (sudo)
./install.sh --full                 # all of the above
gui/plasma-material3-gui            # the same choices in a window; needs PyQt6
./install.sh --remove               # uninstall; goes back to Breeze Dark if the theme is in use
```

Without a palette name, `--apply` and `--full` show a list to choose from, and the other commands use the palette that is
active now. A newly chosen palette brings its own wallpaper; add `still`, `animated` or `keep` to decide that yourself.

Made for and tested on Plasma 6.8.

## The panel

**Material 3 Shelf** is a panel modelled on ChromeOS: launcher and desks at the left, applications centred, and
status icons, date and time at the right.

- Add it next to your current panel: right-click the desktop, then **Add Panel > Material 3 Shelf**.
- Replace your current panels: apply the Global Theme in System Settings with the **Desktop layout** option on.

The launcher shows your distribution's logo, or Plasma's if there is none. The desk switcher appears once you have
more than one virtual desktop. Plasma's Translucent, Opaque and Adaptive panel settings all work. Without KWin's
Blur effect the panel is still see-through, but not blurred.

## Notes

- **Icons: [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) is recommended** and used
  automatically if it is installed. Its folders take the colour of the palette, as Breeze's do; Papirus itself is not
  changed. GTK applications show folders in the colour of the palette the icons were built with, which is Baseline in the
  packages. When installing from source, run `install.sh` again after Papirus is updated.
- **Without Papirus**, the icons are those of [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx) if installed,
  otherwise Breeze. To use another set from source: `ICONS=Name ./install.sh --apply`.
- **The "Material 3" icon theme** holds the window buttons that Firefox uses and the folders, and inherits the rest. If
  you pick another icon theme, Firefox's buttons change too.
- **Light and dark** are switched by Plasma itself; set the schedule in System Settings.
- **Applying from System Settings:** also choose **Material 3** as the Union style under Application Style. A Global
  Theme cannot set it; `--apply` does.
- **Konsole:** pick the "Material 3" colour scheme in your profile. The theme does not change your profiles.
- **Wallpapers** follow light and dark mode. Still and animated ones come in 1920×1080 and 3840×2160, as PNG and GIF, and
  Plasma picks the size that suits the screen. Plasma pauses the animated ones while a window is maximised; otherwise they
  keep using some CPU. In the wallpaper settings, leave "Switch dynamic wallpapers" on its first choice: the day-night
  cycle stops the animation.
- **Cursors** are ChromeOS's own, from Chromium. When installing from source, X11 applications need PyQt6 with
  QtSvg; without it they show Breeze cursors.
- **Window buttons of GTK applications** are styled by `--apply` too. Applications that were open at that time may show
  none until you restart them.
- **GTK:** `--gtk` needs `kde-gtk-config` and `breeze-gtk`, with Breeze as the GTK theme. Colours follow the Plasma
  colour scheme; restart running applications after the mode changes. Flatpak applications need permission:
  `flatpak override --user --filesystem=xdg-config/gtk-3.0:ro --filesystem=xdg-config/gtk-4.0:ro`
- **Login screen:** the wallpaper and the colours follow day and night with `--login auto`, and stay with `--login dark` or
  `light`. To undo it, delete `/etc/systemd/user/plasma-login.service.d/material-3.conf` and choose another wallpaper in
  System Settings > Login Screen.

## Source

| Part | Where |
|---|---|
| Application style (QtWidgets and Qt Quick) | `union/material-3/` |
| Palettes | `palettes.py`; Gruvbox in `color-schemes/` |
| Plasma style, window decoration, Global Themes, splash screen, Konsole colours | `build.py` |
| Panel layout | `layout-templates/` |
| Wallpapers | `wallpaper/render.py` |
| Cursors | `cursors.py`, from the shapes in `chromium-cursors/` |
| GTK 3, GTK 4, libadwaita | `gtk/`; window button icons in `gtk/material-3/` |
| Window and shell completion | `gui/`, `completions/` |
| Checks, run on every push | `tests/check.py` |
| Style for Qt5 applications | `qt5/` |
| Fedora and openSUSE packages | `packaging/plasma-material3.spec` |
| Debian and Ubuntu packages | `packaging/debian/` |
| Standalone installer | `get.sh` |

**To add a palette**, add a row to `PALETTES` in `palettes.py`, its name to the list at the top of `install.sh`, a
`%palette` line to the spec and a package to `packaging/debian/control` and the `.dsc` in `packaging/obs/`. Everything
else, including the wallpaper, is derived from it. The build fails if the main text colours are not readable.

Previews without installing anything: run `./build.py nord`, then `PALETTE=nord tools/preview.py dark out.png` for the controls
or `PALETTE=nord tools/preview-desktop.sh dark out.png` for a whole desktop.

## Licence

GPL-3.0-or-later, see [LICENSE](LICENSE). Material from others:

- `chromium-cursors/`: The Chromium Authors, BSD-3-Clause (`chromium-cursors/LICENSE`, installed with the cursors).
- `color-schemes/`: from [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx), GPL-3.0-or-later.
- Colour values in `palettes.py`: [Material Design](https://m3.material.io), [Catppuccin](https://github.com/catppuccin/palette),
  [Nord](https://github.com/nordtheme/nord), [Tokyo Night](https://github.com/folke/tokyonight.nvim),
  [Kanagawa](https://github.com/rebelot/kanagawa.nvim), [Rosé Pine](https://github.com/rose-pine/palette),
  [One Dark and One Light](https://github.com/atom/atom), [Synthwave '84](https://github.com/robb0wen/synthwave-vscode),
  [Dracula](https://draculatheme.com/spec), [Monokai Pro](https://github.com/loctvl842/monokai-pro.nvim),
  [Matcha](https://github.com/vinceliuice/Matcha-kde), [Night Owl](https://github.com/sdras/night-owl-vscode-theme) and
  [Fallout PipBoy](https://github.com/rjcarneiro/windows-terminals/blob/master/themes/Fallout-PipBoy.md).
  Fallout and Pip-Boy are trademarks of Bethesda Softworks; this theme is not affiliated with them.
- Union's Breeze CSS (BSD-2-Clause) is imported from your system. Papirus folders (GPL-3.0) are recoloured when the theme
  is installed or packaged. Neither is in this repository.
