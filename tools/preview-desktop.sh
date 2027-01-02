#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Screenshot a whole desktop with the built theme, in a virtual session that never touches yours.
# Usage: [PALETTE=nord] tools/preview-desktop.sh dark|light out.png [client command]    (run ./install.sh or ./build.py first)
set -euo pipefail
id=Material3; [[ ${PALETTE:=baseline} == gruvbox ]] || id+=${PALETTE^}
mode=${1^} out=$(realpath -m "$2")
client=${3:-'dolphin "$HOME"'}
dist=$(realpath "$(dirname "$0")/../dist")
# One at a time: each session uses dozens of inotify instances, of which a user has 128 by default. When they run out,
# the D-Bus daemon of the real session quits and takes the whole desktop with it.
exec 9>"${XDG_RUNTIME_DIR:-/tmp}/preview-desktop.lock"; flock 9
used=$({ find /proc/[0-9]*/fd -lname anon_inode:inotify -user "$USER" 2>/dev/null || true; } | wc -l)
(( used + 60 < $(</proc/sys/fs/inotify/max_user_instances) )) ||
    { echo "Too few free inotify instances ($used in use): raise fs.inotify.max_user_instances first." >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{config,cache,data,home/{Documents,Downloads,Music,Pictures,Videos}}
mkdir -m 700 "$tmp/run"
pkg=com.anifyuli.${id,,}${mode,,}.desktop
{ cat "$dist/color-schemes/$id$mode.colors"
  printf '\n[KDE]\nwidgetStyle=Union\nunionStyle=material-3\nLookAndFeelPackage=%s\n[Icons]\nTheme=Material3%s\n' "$pkg" "$mode"
} >"$tmp/config/kdeglobals"
printf '[org.kde.kdecoration2]\nlibrary=org.kde.kwin.aurorae\ntheme=__aurorae__svg__%s\n' "$id$mode" >"$tmp/config/kwinrc"
printf '[Theme]\nname=Material3\n' >"$tmp/config/plasmarc"
printf '[General]\nLastSeenVersion=99.0.0\n' >"$tmp/config/plasma-welcomerc"
cat >"$tmp/session.sh" <<I
dbus-update-activation-environment --all
plasmashell --no-respawn & shell=\$!
sleep 7
plasma-apply-wallpaperimage "$dist/wallpapers/$id"
$client & client=\$!
sleep 5
timeout 15 spectacle -b -n -f -o "$out"
kill \$client \$shell
I
env -u WAYLAND_DISPLAY -u DISPLAY HOME="$tmp/home" XDG_CONFIG_HOME="$tmp/config" XDG_CACHE_HOME="$tmp/cache" \
    XDG_DATA_HOME="$tmp/data" XDG_CONFIG_DIRS="$tmp/config/kdedefaults:/etc/xdg" XDG_RUNTIME_DIR="$tmp/run" XDG_DATA_DIRS="$dist:${ICONS_DIR:+$ICONS_DIR:}/usr/share" \
    XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 \
    UNION_STYLE_NAME=material-3 UNION_DISABLE_STYLE_CACHE=1 QT_QPA_PLATFORM= \
    timeout 50 dbus-run-session kwin_wayland --virtual --no-lockscreen --width 1280 --height 720 \
    --socket "preview-${id,,}-${mode,,}" --exit-with-session "bash $tmp/session.sh" >"${LOG:-/dev/null}" 2>&1 || true
[[ -s $out ]] && echo "wrote $out"
