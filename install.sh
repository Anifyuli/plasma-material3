#!/usr/bin/env bash
# Usage: ./install.sh [--apply auto|dark|light | --gtk | --lockscreen | --login | --remove]
#   --apply       install, then switch to the theme (auto, the default: light by day, dark by night)
#   --gtk         install, then add Material shapes to GTK 3/4 apps
#   --lockscreen  install, then use the wallpaper on the lock screen
#   --login       install, then use the wallpaper in Plasma Login Manager (asks for sudo)
# ICONS=Papirus ./install.sh ... uses another installed icon theme (default: Papirus if installed, then PlasmaGroovbx, then Breeze).
set -euo pipefail
cd "$(dirname "$0")"
data=${XDG_DATA_HOME:-$HOME/.local/share}
config=${XDG_CONFIG_HOME:-$HOME/.config}
import="@import 'material-3.css';"
image=(--group Greeter --group Wallpaper --group org.kde.image --group General --key)

paths=(
    color-schemes/Material3{Dark,Light}.colors
    plasma/desktoptheme/Material3
    plasma/look-and-feel/com.anifyuli.material3{dark,light}.desktop
    aurorae/themes/Material3{Dark,Light}
    icons/Material3{Dark,Light}
    union/styles/material-3
    wallpapers/Material3
)
usage() { sed -n 2,7p "$0"; exit 2; }
has_icons() {
    local d
    for d in "$data" "$HOME/.local/share" /usr/local/share /usr/share; do
        [[ -f $d/icons/$1/index.theme ]] && return
    done
    return 1
}
# The distro's logo if theme $1, hicolor or pixmaps has it, otherwise Plasma's.
launcher_icon() {
    local d name names
    names=$(. /etc/os-release && echo "${LOGO:-} distributor-logo-${ID:-linux} distributor-logo")
    for name in $names; do
        for d in "$data" "$HOME/.local/share" /usr/local/share /usr/share; do
            [[ $(find -L "$d/icons/$1" "$d/icons/hicolor" "$d/pixmaps" \
                \( -name "$name.svg" -o -name "$name.svgz" -o -name "$name.png" \) -print -quit 2>/dev/null) ]] &&
                { echo "$name"; return; }
        done
    done
    echo start-here-kde-plasma
}

case "${1:-}" in
"" | --apply | --gtk | --lockscreen | --login) ;;
--remove)
    if [[ $(kreadconfig6 --file kdeglobals --group KDE --key unionStyle) == material-3 ]]; then
        plasma-apply-lookandfeel -a org.kde.breezedark.desktop
        kwriteconfig6 --notify --file kdeglobals --group KDE --key unionStyle --delete
    fi
    for key in DefaultLightLookAndFeel DefaultDarkLookAndFeel; do
        [[ $(kreadconfig6 --file kdeglobals --group KDE --key $key) != com.anifyuli.material3* ]] ||
            kwriteconfig6 --notify --file kdeglobals --group KDE --key $key --delete
    done
    for v in 3.0 4.0; do
        [[ -f $config/gtk-$v/gtk.css ]] && sed -i "\|$import|d" "$config/gtk-$v/gtk.css"
        rm -rf "$config/gtk-$v/material-3.css" "$config/gtk-$v/material-3"
    done
    for p in "${paths[@]}"; do rm -rf -- "${data:?}/$p"; done
    echo "Removed. Lock screen and login wallpapers, if you set them, stay until you pick others."
    exit ;;
*) usage ;;
esac

mode=${2:-auto}
[[ $mode == auto || $mode == dark || $mode == light ]] || usage

# The style builds on Union's own Breeze CSS: find it instead of assuming /usr.
breeze=
IFS=: read -ra dirs <<<"${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
for d in "${dirs[@]}" /usr/share; do
    css=${d%/}/union/styles/breeze/contents/css/style.css
    [[ -f $css ]] && { breeze=$css; break; }
done
[[ $breeze ]] || { echo "plasma-union is not installed; the application style needs it." >&2; exit 1; }

python3 build.py
for p in "${paths[@]}"; do
    rm -rf -- "${data:?}/$p"
    mkdir -p "$(dirname "$data/$p")"
    cp -r "dist/$p" "$data/$p"
done
sed -i "s|/usr/share/union/styles/breeze/contents/css/style.css|$breeze|" \
    "$data/union/styles/material-3/contents/css/style.css"

# Papirus is the recommended set, so reinstalling never switches away from it.
[[ ${ICONS:-} ]] || ! has_icons Papirus || ICONS=Papirus
for m in dark light; do
    f=$data/plasma/look-and-feel/com.anifyuli.material3$m.desktop/contents/defaults
    theme=$data/icons/Material3${m^}/index.theme   # inherits the real icon theme
    default=$(sed -n 's/^Inherits=\([^,]*\),.*/\1/p' "$theme")
    icons=${ICONS:-$default}
    # Papirus and others ship a variant per mode: prefer Name-Dark / Name-Light.
    if [[ ${ICONS:-} ]] && has_icons "$ICONS-${m^}"; then icons=$ICONS-${m^}; fi
    if ! has_icons "$icons"; then
        icons=$([[ $m == dark ]] && echo breeze-dark || echo breeze)
        echo "Icon theme ${ICONS:-$default} not found, using $icons."
    fi
    sed -i "s/^Inherits=$default,/Inherits=$icons,/" "$theme"
    has_icons "$default" || sed -i "s/^cursorTheme=.*/cursorTheme=breeze_cursors/" "$f"
    sed -i "s/start-here-kde-plasma/$(launcher_icon "$icons")/" \
        "${f%defaults}layouts/org.kde.plasma.desktop-layout.js"
done
echo "Installed to $data"

if [[ ${1:-} == --apply ]]; then
    # Global Themes cannot carry unionStyle, so set it here.
    kwriteconfig6 --notify --file kdeglobals --group KDE --key unionStyle material-3
    if [[ $mode == auto ]]; then
        set_kde() { kwriteconfig6 --notify --file kdeglobals --group KDE --key "$@"; }
        set_kde DefaultLightLookAndFeel com.anifyuli.material3light.desktop
        set_kde DefaultDarkLookAndFeel com.anifyuli.material3dark.desktop
        plasma-apply-lookandfeel --keep-auto -a com.anifyuli.material3light.desktop
        # Plasma's own switcher picks the mode for the time of day when it is turned on.
        set_kde AutomaticLookAndFeel --type bool false
        sleep 1
        set_kde AutomaticLookAndFeel --type bool true
    else
        plasma-apply-lookandfeel -a "com.anifyuli.material3$mode.desktop"
    fi
    echo "Applied. Restart running applications to pick up the new style."
    echo "Wallpaper: plasma-apply-wallpaperimage $data/wallpapers/Material3"
fi

if [[ ${1:-} == --gtk ]]; then
    for v in 3.0 4.0; do
        mkdir -p "$config/gtk-$v"
        cp -r gtk/material-3.css gtk/material-3 "$config/gtk-$v/"
        css=$config/gtk-$v/gtk.css
        touch "$css"
        # @import only counts before other rules, so it goes first; the rest of the file is kept.
        grep -qF "$import" "$css" || printf '%s\n%s' "$import" "$(cat "$css")" >"$css.new"
        [[ -f $css.new ]] && mv "$css.new" "$css"
    done
    echo "GTK shapes added. Restart GTK applications."
fi

if [[ ${1:-} == --lockscreen ]]; then
    for key in Image PreviewImage; do
        kwriteconfig6 --file kscreenlockerrc "${image[@]}" $key "file://$data/wallpapers/Material3/"
    done
    echo "Lock screen wallpaper set."
fi

if [[ ${1:-} == --login ]]; then
    conf=/etc/plasmalogin.conf
    [[ -f $conf ]] || { echo "Plasma Login Manager is not installed." >&2; exit 1; }
    # The greeter runs as its own user and cannot read your home directory.
    sudo mkdir -p /usr/local/share/wallpapers
    sudo cp -rT dist/wallpapers/Material3 /usr/local/share/wallpapers/Material3
    sudo cp -n "$conf" "$conf.before-material-3"
    sudo kwriteconfig6 --file "$conf" "${image[@]}" Image file:///usr/local/share/wallpapers/Material3/
    echo "Login wallpaper set. For colours: System Settings > Login Screen > Apply Plasma Settings."
fi
