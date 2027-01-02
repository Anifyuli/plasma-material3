#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Installs the newest release of Material 3 for Plasma into your home folder: no root, no package manager.
# Usage: bash get.sh [OPTIONS]    install or update; OPTIONS are those of plasma-material3 (default: --apply)
#        bash get.sh --remove     undo all of it
# Afterwards this script is in ~/.local/share/plasma-material3.
set -euo pipefail
url=https://github.com/Anifyuli/plasma-material3
data=${XDG_DATA_HOME:-$HOME/.local/share} bin=$HOME/.local/bin
dir=$data/plasma-material3
links=("$bin/plasma-material3" "$bin/plasma-material3-gui"
    "$data/bash-completion/completions/plasma-material3" "$data/fish/vendor_completions.d/plasma-material3.fish"
    "$data/icons/hicolor/scalable/apps/com.anifyuli.material3.svg")
targets=(install.sh gui/plasma-material3-gui
    completions/plasma-material3.bash completions/plasma-material3.fish gui/com.anifyuli.material3.svg)
menu=$data/applications/com.anifyuli.material3.desktop
die() { echo "$*" >&2; exit 1; }

case ${1:-} in
-h | --help) sed -n '3,6p' "$0"; exit ;;
--remove)
    [[ -f $dir/install.sh ]] || die "Nothing to remove: $dir is not there."
    "$dir/install.sh" --remove
    for i in "${!links[@]}"; do
        [[ $(readlink "${links[i]}") != "$dir/${targets[i]}" ]] || rm -- "${links[i]}"
    done
    rm -f -- "$menu"
    rm -rf -- "${dir:?}"
    exit ;;
esac

[[ -f $0 ]] || die "Save this script to a file first, so that it can ask for the palette."
[[ ! -e $dir || -f $dir/get.sh && ! -e $dir/.git ]] || die "$dir already exists and was not made by this script."
((EUID)) || die "Run this as yourself, not as root."
[[ ! -e /usr/share/plasma-material3/install.sh ]] ||
    die "The package plasma-material3 is installed. Remove it first: the copies in your home folder would hide its updates."
missing=()
for tool in curl tar python3 kwriteconfig6 plasma-apply-lookandfeel; do
    command -v $tool >/dev/null || missing+=($tool)
done
[[ ! ${missing[*]} ]] || die "Missing: ${missing[*]}. This theme needs KDE Plasma 6."
command -v ffmpeg >/dev/null && python3 -c 'import PyQt6.QtSvg' 2>/dev/null ||
    die "Missing: PyQt6 with QtSvg, or ffmpeg. They draw the wallpapers and cursors. Install them with your package manager:
  Fedora:          sudo dnf install python3-pyqt6 /usr/bin/ffmpeg
  openSUSE:        sudo zypper install python3-PyQt6 ffmpeg-8
  Debian, Ubuntu:  sudo apt install python3-pyqt6 python3-pyqt6.qtsvg ffmpeg
  Arch:            sudo pacman -S python-pyqt6 qt6-svg ffmpeg"

tag=$(curl -fsSLo /dev/null -w '%{url_effective}' "$url/releases/latest")
tag=${tag##*/}
[[ $tag =~ ^v[0-9.]+$ ]] || die "Could not find the newest release."
echo "Downloading Material 3 for Plasma ${tag#v}"
mkdir -p "$data"
new=$(mktemp -d "$data/plasma-material3.XXXXXX")
trap 'rm -rf -- "$new"' EXIT
curl -fsSL "$url/archive/refs/tags/$tag.tar.gz" | tar xz --strip-components=1 -C "$new"
cp -- "$0" "$new/get.sh"
chmod 755 "$new"
rm -rf -- "${dir:?}"
mv -T -- "$new" "$dir"

for i in "${!links[@]}"; do
    mkdir -p "${links[i]%/*}"
    ln -sfn "$dir/${targets[i]}" "${links[i]}"
done
mkdir -p "${menu%/*}"
sed "s|^Exec=.*|Exec=\"$dir/gui/plasma-material3-gui\"|" "$dir/gui/com.anifyuli.material3.desktop" >"$menu"
[[ :$PATH: == *":$bin:"* ]] || echo "Add $bin to your PATH to use the command plasma-material3."
(($#)) || set -- --apply
"$dir/install.sh" "$@"
echo "To update: bash $dir/get.sh    To remove: bash $dir/get.sh --remove"
