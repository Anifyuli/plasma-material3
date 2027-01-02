#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Usage: ./install.sh [--apply | --gtk | --lockscreen | --login | --full | --list | --remove] [auto|dark|light] [PALETTE|all] [still|animated|keep]
#        ./install.sh --look [KEY=VALUE...] | --new TITLE RRGGBB [TINT] | --edit NAME [KEY=RRGGBB...] | --delete NAME
#   --apply       install, then switch to the theme (auto, the default: light by day, dark by night)
#   --gtk         install, then style GTK 3, GTK 4 and libadwaita apps too
#   --lockscreen  install, then use the wallpaper on the lock screen
#   --login       install, then use the wallpaper and colours in Plasma Login Manager (asks for sudo)
#   --full        all four of the above
#   --list        only print the palettes that can be used ("--list all": those not installed too)
#   --look        show the look and Plasma's settings for it; change them with KEY=VALUE..., or "standard" for the theme's own:
#                 panel popup panel-edge (opacity in percent) panel-corner popup-corner window-corner title (pixels)
#                 background floating blur blur-strength animations accent (Plasma's)
#   --new         a palette of your own: TITLE RRGGBB [TINT]
#   --edit        show its colours: NAME; change them: NAME dark.accent=RRGGBB light.bg=RRGGBB ...
#   --delete      remove it: NAME
#   PALETTE       baseline gruvbox catppuccin nord tokyonight kanagawa rosepine onedark synthwave dracula ristretto pipboy matcha nightowl
#                 (default: the one in use, otherwise baseline; --apply and --full ask)
#   still ...     the wallpaper (default: a new palette brings its own; "keep" leaves yours alone)
# Installed from a package this is the command plasma-material3, which skips the install step.
# ICONS=Papirus ./install.sh ... uses another installed icon theme (default: Papirus if installed, then PlasmaGroovbx, then Breeze).
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
packaged=; [[ -f build.py ]] || packaged=1
data=${XDG_DATA_HOME:-$HOME/.local/share}
[[ ! $packaged ]] || data=$(realpath ..)
config=${XDG_CONFIG_HOME:-$HOME/.config}
image=(--group Greeter --group Wallpaper --group org.kde.image --group General --key)

[[ ${1:-} == --* ]] || set -- "" "$@"  # a palette alone: just install it
all=($(sed -n 's/^#   PALETTE *//p' "$0"))
# Gruvbox came first and keeps the plain ids.
id() { [[ $1 == gruvbox ]] && echo Material3 || echo "Material3${1^}"; }
# Palettes that can be used: every one from source, the installed packages otherwise.
# The ones made in the window live in the home folder and have names that start with "my".
home=${XDG_DATA_HOME:-$HOME/.local/share} mine=()
for p in "$home"/plasma/look-and-feel/com.anifyuli.material3my*dark.desktop; do
    [[ ! -d $p ]] || { p=${p##*material3}; mine+=("${p%dark.desktop}"); }
done
ready=()
for p in "${all[@]}"; do
    i=$(id "$p")
    [[ $packaged && ! -d $data/plasma/look-and-feel/com.anifyuli.${i,,}dark.desktop ]] || ready+=("$p")
done
case ${1:-} in
--look | --new | --edit | --delete)
    for p in customize.py ../plasma-material3-gui/customize.py; do
        [[ ! -f $p ]] || READY="${ready[*]}" COMMAND=$PWD/install.sh exec "$(command -v /usr/bin/python3 || echo python3)" "$p" "$@"
    done
    echo "This needs the package plasma-material3-gui." >&2
    exit 1 ;;
esac
mode=auto palette= wallpaper= palettes=()
for arg in "${@:2}"; do
    case $arg in
    auto | dark | light) mode=$arg ;;
    still | animated | keep) wallpaper=$arg ;;
    *) [[ " all ${all[*]} ${mine[*]} " == *" $arg "* ]] && palette=$arg || set -- --help ;;
    esac
done
[[ $palette != all || ${1:-} != --list ]] || ready=("${all[@]}")
ready+=("${mine[@]}")
[[ ${1:-} != --list ]] || { [[ ! ${ready[*]} ]] || printf '%s\n' "${ready[@]}"; exit; }
chosen=$palette used=
if [[ ! $palette ]]; then
    scheme=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme 2>/dev/null || true)
    for p in "${ready[@]}"; do [[ $scheme != "$(id "$p")"@(Dark|Light) ]] || used=$p; done
    palette=${used:-${ready[0]:-baseline}}
    if [[ ${1:-} == --apply || ${1:-} == --full ]] && [[ -t 0 && -t 1 && ${#ready[@]} -gt 1 ]]; then
        echo "Palettes:"
        for n in "${!ready[@]}"; do printf '%4d  %s\n' $((n + 1)) "${ready[n]}"; done
        while read -rp "Number or name [$palette]: " answer || exit 1; do
            [[ $answer ]] || answer=$palette
            [[ ! $answer =~ ^[1-9][0-9]?$ ]] || answer=${ready[answer - 1]:-}
            [[ ! $answer || " ${ready[*]} " != *" $answer "* ]] || break
        done
        palette=$answer
        [[ $palette == "$used" ]] || chosen=$palette  # keeping the same palette keeps your wallpaper
    fi
fi
[[ $palette == all ]] && { palettes=("${all[@]}"); palette=baseline; } || palettes=("$palette")
share=$data made=dist
if [[ " ${mine[*]} " == *" $palette "* ]]; then  # the window has put it in place already
    share=$home made=$home
    palettes=(baseline)
fi
[[ ${1:-} != --remove ]] || palettes=("${all[@]}" "${mine[@]}")
own=$(id "$palette") pkg=com.anifyuli.$(id "$palette" | tr '[:upper:]' '[:lower:]')

paths=(
    plasma/desktoptheme/Material3
    plasma/layout-templates/com.anifyuli.material3.shelf
    icons/Material3{Dark,Light}
)
# Union draws the controls in applications, on top of its own Breeze CSS. Without it they keep Breeze's shapes.
breeze=
IFS=: read -ra dirs <<<"${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
for d in "${dirs[@]}" /usr/share; do
    for css in union/styles/breeze/contents/css union/css/styles/breeze; do  # the second is Union 6.7
        [[ -f ${d%/}/$css/style.css ]] && { breeze=${d%/}/$css/style.css; break 2; }
    done
done
[[ $breeze != */contents/css/style.css && $1 != --remove ]] || paths+=(union/styles/material-3)
[[ $breeze != */css/styles/* && $1 != --remove ]] || paths+=(union/css/styles/material-3)
for p in "${palettes[@]}"; do
    i=$(id "$p")
    paths+=(
        {color-schemes/"$i"{Dark,Light}.colors,konsole/"$i"{Dark,Light}.colorscheme}
        plasma/look-and-feel/com.anifyuli."${i,,}"{dark,light}.desktop
        aurorae/themes/"$i"{Dark,Light}
        icons/"$i"Cursors
        wallpapers/"$i"{,Animated}
    )
done
want() { [[ $1 == "$action" || $action == --full ]]; }
# Adds the GTK style $1 to both GTK versions and keeps the rest of gtk.css.
gtk_style() {
    local v css line="@import '$1';"
    for v in 3.0 4.0; do
        css=$config/gtk-$v/gtk.css
        mkdir -p "${css%/*}"
        cp "gtk/$1" "${css%/*}/"
        touch "$css"
        # @import only counts before other rules, so it goes first.
        grep -qF "$line" "$css" || { printf '%s\n%s' "$line" "$(cat "$css")" >"$css.new"; mv "$css.new" "$css"; }
    done
}
usage() { sed -n '3,/^# ICONS/p' "$0"; exit 2; }
has_icons() {
    local d
    for d in "$data" "$HOME/.local/share" /usr/local/share /usr/share; do
        [[ -f $d/icons/$1/index.theme ]] && { icon_dir=$d/icons/$1; return; }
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

[[ ! $packaged || $1 ]] || usage
action=$1
case "${1:-}" in
"" | --apply | --gtk | --lockscreen | --login | --full) ;;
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
        [[ ! -f $config/gtk-$v/gtk.css ]] || sed -i "/^@import 'material-3.*css';$/d" "$config/gtk-$v/gtk.css"
        rm -rf "$config/gtk-$v"/material-3{,-buttons}.css "$config/gtk-$v/material-3"
    done
    [[ ! $packaged ]] || { echo "Settings reverted. Remove the files with your package manager."; exit; }
    for p in "${paths[@]}"; do rm -rf -- "${data:?}/$p"; done
    if [[ $data == "$HOME/.local/share" ]]; then
        for p in "${palettes[@]}"; do
            link=$HOME/.icons/$(id "$p")Cursors
            [[ ! -L $link ]] || rm -- "$link"
        done
        [[ ! -d $HOME/.icons ]] || rmdir --ignore-fail-on-non-empty "$HOME/.icons"
    fi
    echo "Removed. Lock screen and login wallpapers, if you set them, stay until you pick others."
    exit ;;
*) usage ;;
esac

if [[ $packaged && ! -d $share/plasma/look-and-feel/${pkg}dark.desktop ]]; then
    echo "The $palette palette is not installed; its package is plasma-material3-$palette." >&2
    exit 1
fi

if [[ ! $packaged ]]; then
python3 build.py "${palettes[@]}"
# Finish everything in dist/ first: running apps reload a theme as soon as its files change.
if [[ $breeze ]]; then
    sed -i "s|/usr/share/union/styles/breeze/contents/css/style.css|$breeze|" \
        dist/union/styles/material-3/contents/css/style.css
    if [[ $breeze == */css/styles/* ]]; then
        mkdir -p dist/union/css/styles
        cp -r dist/union/styles/material-3/contents/css dist/union/css/styles/material-3
        cp -r dist/union/styles/material-3/contents/images dist/union/css/styles/material-3
        sed -i 's|"../images/|"images/|' dist/union/css/styles/material-3/material.css
        # One variable of Breeze's that 6.7 does not have yet.
        sed -i 's/^:root {/&\n    --delegate-spacing: 4px;/' dist/union/css/styles/material-3/tokens.css
    fi
else
    sed -i 's/^widgetStyle=Union$/widgetStyle=Breeze/' dist/plasma/look-and-feel/*/contents/defaults
    echo "Plasma Union is not installed: applications get the colours, but keep Breeze's shapes."
fi

# Papirus is the recommended set, so reinstalling never switches away from it.
[[ ${ICONS:-} ]] || ! has_icons Papirus || ICONS=Papirus
for m in dark light; do
    theme=dist/icons/Material3${m^}/index.theme   # inherits the real icon theme
    default=$(sed -n 's/^Inherits=\([^,]*\),.*/\1/p' "$theme")
    icons=${ICONS:-$default}
    # Papirus and others ship a variant per mode: prefer Name-Dark / Name-Light.
    if [[ ${ICONS:-} ]] && has_icons "$ICONS-${m^}"; then icons=$ICONS-${m^}; fi
    if ! has_icons "$icons"; then
        icons=$([[ $m == dark ]] && echo breeze-dark || echo breeze)
        echo "Icon theme ${ICONS:-$default} not found, using $icons."
    fi
    sed -i "s/^Inherits=$default,/Inherits=$icons,/" "$theme"
    if [[ $icons == Papirus* ]] && has_icons "$icons"; then
        python3 tools/accent-folders.py "$icon_dir" "${theme%/*}" "$made/color-schemes/$own${m^}.colors"
    fi
    sed -i "s/start-here-kde-plasma/$(launcher_icon "$icons")/" \
        dist/plasma/layout-templates/com.anifyuli.material3.shelf/contents/layout.js
done
for p in "${paths[@]}"; do
    new=$data/$p.new old=$data/$p.old
    rm -rf -- "$new" "$old"
    mkdir -p "$(dirname "$new")"
    cp -r "dist/$p" "$new"
    # Two renames, so the theme is never missing for longer than an instant.
    [[ ! -e $data/$p ]] || mv -T -- "$data/$p" "$old"
    mv -T -- "$new" "$data/$p"
    rm -rf -- "$old"
done
# Plasma 6.8 uses cursors from ~/.local/share/icons but only lists those in ~/.icons.
if [[ $data == "$HOME/.local/share" ]]; then
    mkdir -p "$HOME/.icons"
    for p in "${palettes[@]}"; do
        link=$HOME/.icons/$(id "$p")Cursors
        [[ -e $link && ! -L $link ]] || ln -sfn "$data/icons/${link##*/}" "$link"
    done
fi
# Ask running KDE apps to load their icons again.
dbus-send --session --type=signal /KIconLoader org.kde.KIconLoader.iconChanged int32:0 2>/dev/null || true
echo "Installed to $data"
fi

if want --apply; then
    # Global Themes cannot carry unionStyle, so set it here.
    [[ ! $breeze ]] || kwriteconfig6 --notify --file kdeglobals --group KDE --key unionStyle material-3
    if [[ $mode == auto ]]; then
        set_kde() { kwriteconfig6 --notify --file kdeglobals --group KDE --key "$@"; }
        set_kde DefaultLightLookAndFeel "${pkg}light.desktop"
        set_kde DefaultDarkLookAndFeel "${pkg}dark.desktop"
        plasma-apply-lookandfeel --keep-auto -a "${pkg}light.desktop"
        # Plasma's own switcher picks the mode for the time of day when it is turned on.
        set_kde AutomaticLookAndFeel --type bool false
        sleep 1
        set_kde AutomaticLookAndFeel --type bool true
    else
        plasma-apply-lookandfeel -a "$pkg$mode.desktop"
    fi
    gtk_style material-3-buttons.css
    echo "Applied. Restart running applications to pick up the new style; GTK ones may lack window buttons until then."
    if [[ $wallpaper != keep && $chosen$wallpaper ]]; then  # keep the moving one if that was in use
        moving=; ! grep -qs 'wallpapers/Material3.*Animated' "$config/plasma-org.kde.plasma.desktop-appletsrc" || moving=Animated
        case $wallpaper in still) moving= ;; animated) moving=Animated ;; esac
        [[ -d $share/wallpapers/$own$moving ]] || moving=  # one made in the window may have no moving one
        plasma-apply-wallpaperimage "$share/wallpapers/$own$moving"
    else
        echo "Wallpaper: plasma-apply-wallpaperimage $share/wallpapers/$own"
    fi
fi

if want --gtk; then
    gtk_style material-3-buttons.css
    gtk_style material-3.css
    echo "GTK style added. Restart GTK applications."
fi

if want --lockscreen; then
    for key in Image PreviewImage; do
        kwriteconfig6 --file kscreenlockerrc "${image[@]}" $key "file://$share/wallpapers/$own/"
    done
    echo "Lock screen wallpaper set."
fi

if want --login; then
    conf=/etc/plasmalogin.conf
    [[ -f $conf ]] || { echo "Plasma Login Manager is not installed." >&2; exit 1; }
    # The greeter runs as its own user and cannot read your home directory.
    root=sudo; [[ -t 0 ]] || root=pkexec  # the GUI has no terminal to ask for a password in
    # It has colours of its own too, and would always show the light picture: say which one it should be.
    show=$mode; [[ $mode != auto ]] || show=day-night
    # Its colours are chosen each time it starts. Light from sunrise to sunset: the 2nd and 4th of each five times
    # in Plasma's own schedule. The "-" and the timeout: whatever goes wrong there, one can still log in.
    case $mode in
    dark) scheme=${own}Dark ;;
    light) scheme=${own}Light ;;
    *) scheme=$own'$$(busctl --user call org.kde.NightTime /org/kde/NightTime/Manager org.kde.NightTime.Manager Subscribe a{sv} 0 |'
        scheme+=" awk -v RS=' ' -v n=\$\$(date +%%s)000 '\$\$1+0>1e11{c++; if(c%%5==2)a=\$\$1; if(c%%5==4&&n>=a&&n<\$\$1)l=1}"
        scheme+=" END{print l?\\\"Light\\\":\\\"Dark\\\"}')" ;;
    esac
    unit="# Written by plasma-material3 --login. Delete this file to have the colours of Plasma Login Manager back.
[Service]
ExecStartPre=-/usr/bin/timeout 5 /bin/sh -c \"QT_QPA_PLATFORM=offscreen plasma-apply-colorscheme $scheme\""
    $root bash -euc '
        from=$1 to=/usr/local/share/wallpapers/$2 conf=$3 show=$4
        mkdir -p "${to%/*}"
        cp -rT "$from" "$to"
        cp -n "$conf" "$conf.before-material-3"
        kwriteconfig6 --file "$conf" "${@:6}" Image "file://$to/#$show"
        if [[ $from != /usr/share/* ]]; then
            mkdir -p /usr/local/share/color-schemes
            cp "${from%/*/*}/color-schemes/$2"{Dark,Light}.colors /usr/local/share/color-schemes
        fi
        mkdir -p /etc/systemd/user/plasma-login.service.d
        printf "%s\n" "$5" > /etc/systemd/user/plasma-login.service.d/material-3.conf
    ' - "$share/wallpapers/$own" "$own" "$conf" "$show" "$unit" "${image[@]}"
    echo "Login wallpaper and colours set."
fi
