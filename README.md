# Material 3 for Plasma

A KDE Plasma 6 theme in the style of Material 3 and ChromeOS, with a dark and a light mode and eleven
colour palettes. Each palette has its own wallpaper, still and animated.

| Dark | Light |
|---|---|
| ![Dark desktop](previews/desktop-gruvbox-dark.png) | ![Light desktop](previews/desktop-gruvbox-light.png) |
| ![Dark controls](previews/controls-dark.png) | ![Light controls](previews/controls-light.png) |

## Palettes

![All palettes](previews/palettes.png)

| Name | Dark | Light |
|---|---|---|
| `gruvbox` (default) | Gruvbox Dark | Gruvbox Light |
| `baseline` | Material 3 baseline | Material 3 baseline |
| `catppuccin` | Mocha | Latte |
| `nord` | Polar Night | Snow Storm |
| `tokyonight` | Night | Day |
| `kanagawa` | Wave | Lotus |
| `rosepine` | Rosé Pine | Dawn |
| `onedark` | One Dark | One Light |
| `synthwave` | Synthwave '84 | made for this theme |
| `dracula` | Dracula | Alucard |
| `ristretto` | Monokai Pro Ristretto | Monokai Pro Light |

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

This installs the Gruvbox palette. The others are separate packages, such as `plasma-material3-nord`.
Then apply the theme:

```sh
plasma-material3 --apply              # light by day, dark by night
plasma-material3 --apply auto nord    # the same in another palette, with its wallpaper
plasma-material3 --gtk                # style GTK applications too
```

If you installed the theme from source before, run `./install.sh --remove` first: copies in your home
folder take precedence over the package.

**From source:**

```sh
./install.sh                        # install only
./install.sh --apply                # install and apply; light by day, dark by night
./install.sh --apply dark nord      # one mode only, in another palette
./install.sh all                    # install every palette
./install.sh --gtk                  # style GTK 3, GTK 4 and libadwaita applications
./install.sh --lockscreen           # use the wallpaper on the lock screen
./install.sh --login                # use the wallpaper in Plasma Login Manager (sudo)
./install.sh --remove               # uninstall; goes back to Breeze Dark if the theme is in use
```

Without a palette name, the commands use the palette that is active now.

Requires `plasma-union`, `aurorae` and Python 3. Palettes other than Gruvbox also need PyQt6 and `ffmpeg`
to draw their wallpapers; the packages come with these ready. Made for and tested on Plasma 6.8.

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
  changed. GTK applications show folders in the colour of the palette the icons were built with, which is Gruvbox in the
  packages. When installing from source, run `install.sh` again after Papirus is updated.
- **Without Papirus**, the icons are those of [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx) if installed,
  otherwise Breeze. To use another set from source: `ICONS=Name ./install.sh --apply`.
- **The "Material 3" icon theme** holds the window buttons that Firefox uses and the folders, and inherits the rest. If
  you pick another icon theme, Firefox's buttons change too.
- **Light and dark** are switched by Plasma itself; set the schedule in System Settings.
- **Applying from System Settings:** also choose **Material 3** as the Union style under Application Style. A Global
  Theme cannot set it; `--apply` does.
- **Konsole:** pick the "Material 3" colour scheme in your profile. The theme does not change your profiles.
- **Wallpapers** follow light and dark mode. Plasma pauses the animated ones while a window is maximised; otherwise they
  keep using some CPU. In the wallpaper settings, leave "Switch dynamic wallpapers" on its first choice: the day-night
  cycle stops the animation.
- **Cursors** are ChromeOS's own, from Chromium. When installing from source, X11 applications need PyQt6 with
  QtSvg; without it they show Breeze cursors.
- **GTK:** `--gtk` needs `kde-gtk-config` and `breeze-gtk`, with Breeze as the GTK theme. Colours follow the Plasma
  colour scheme; restart running applications after the mode changes. Flatpak applications need permission:
  `flatpak override --user --filesystem=xdg-config/gtk-3.0:ro --filesystem=xdg-config/gtk-4.0:ro`
- **Login screen colours:** System Settings > Login Screen > Apply Plasma Settings.

## Source

| Part | Where |
|---|---|
| Application style (QtWidgets and Qt Quick) | `union/material-3/` |
| Palettes | `palettes.py`; Gruvbox in `color-schemes/` |
| Plasma style, window decoration, Global Themes, splash screen, Konsole colours | `build.py` |
| Panel layout | `layout-templates/` |
| Wallpapers | `wallpaper/render.py` |
| Cursors | `cursors.py`, from the shapes in `chromium-cursors/` |
| GTK 3, GTK 4, libadwaita | `gtk/material-3.css`; window button icons in `gtk/material-3/` |
| Fedora and openSUSE packages | `packaging/plasma-material3.spec` |

**To add a palette**, add a row to `PALETTES` in `palettes.py`, its name to the list at the top of `install.sh` and a
`%palette` line to the spec. Everything else, including the wallpaper, is derived from it. The build fails if the main
text colours are not readable.

Previews without installing anything: run `./build.py gruvbox nord`, then `tools/preview.py dark out.png` for the Gruvbox controls or
`PALETTE=nord tools/preview-desktop.sh dark out.png` for a whole desktop.

## Licence

GPL-3.0-or-later, see [LICENSE](LICENSE). Material from others:

- `chromium-cursors/`: The Chromium Authors, BSD-3-Clause (`chromium-cursors/LICENSE`, installed with the cursors).
- `color-schemes/`: from [Plasma Groovbx](https://github.com/Anifyuli/plasma-groovbx), GPL-3.0-or-later.
- Colour values in `palettes.py`: [Material Design](https://m3.material.io), [Catppuccin](https://github.com/catppuccin/palette),
  [Nord](https://github.com/nordtheme/nord), [Tokyo Night](https://github.com/folke/tokyonight.nvim),
  [Kanagawa](https://github.com/rebelot/kanagawa.nvim), [Rosé Pine](https://github.com/rose-pine/palette),
  [One Dark and One Light](https://github.com/atom/atom), [Synthwave '84](https://github.com/robb0wen/synthwave-vscode),
  [Dracula](https://draculatheme.com/spec) and [Monokai Pro](https://github.com/loctvl842/monokai-pro.nvim).
- Union's Breeze CSS (BSD-2-Clause) is imported from your system. Papirus folders (GPL-3.0) are recoloured when the theme
  is installed or packaged. Neither is in this repository.
