#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Put what the user chose in the window in place, in the home folder (needs PyQt6 with QtSvg).

Usage: customize.py palette NAME [animated]   build one of the user's own palettes
       customize.py forget NAME               remove its files
       customize.py look [PALETTE...]         see-through panels, corners, title bars; for the window frames of these palettes
The options --look, --new, --edit and --delete of the command come here too: see install.sh.
The choices are in ~/.config/plasma-material3.json; palettes.py reads them.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "wallpaper")]
import build  # noqa: E402
from palettes import KEYS, PALETTES, art, from_colour, own, save, scheme, settings, suffix  # noqa: E402

PALETTES |= own()
VERSION = "1.9.6"
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
STYLE = "plasma/desktoptheme/Material3"
# What the look changes in the Plasma style. Plasma takes every other file from the installed theme.
# It does need the description of the theme, or it falls back to its default one.
PARTS = ["dialogs/background", "widgets/panel-background", "widgets/background", "widgets/translucentbackground",
         "widgets/plasmoidheading"]


def look():
    """The chosen look; anything odd in the file counts as the default."""
    chosen = settings().get("look", {})
    limits = dict(panel=(0, 100), popup=(40, 100), panel_edge=(0, 30), panel_corner=(4, 20), popup_corner=(4, 24), window_corner=(4, 20), title=(32, 48))
    return {k: v if type(v := chosen.get(k)) is int and limits[k][0] <= v <= limits[k][1] else default
            for k, default in build.LOOK.items()}


# ---------------------------------------------------------------- Plasma's own settings
def setting(file, *groups, key, default=""):
    """A setting of Plasma's."""
    args = [x for group in groups for x in ("--group", group)]
    return subprocess.run(["kreadconfig6", "--file", file, *args, "--key", key, "--default", default],
                          capture_output=True, text=True).stdout.strip()


def change(file, *groups, key, value):
    """The command that changes one."""
    return ["kwriteconfig6", "--notify", "--file", file, *(x for group in groups for x in ("--group", group)), "--key", key, value]


def unset(file, group, key, delete=True):
    """Take a setting out of the user's file, so that the Global Theme decides again. Tells whether it had been marked as deleted.
    KConfig deletes one that the Global Theme has too by writing `key[$d]`, and that hides the Global Theme's as well."""
    if delete:
        subprocess.run(["kwriteconfig6", "--file", file, "--group", group, "--key", key, "--delete"])
    path = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / file
    if not path.exists():
        return False
    text = path.read_text()
    clean = re.sub(rf"(?m)(^\[{re.escape(group)}\]\n(?:(?!\[).*\n)*?){re.escape(key)}\[\$d\]\n", r"\1", text)
    if clean != text:
        path.write_text(clean)
    return clean != text


def call(service, path, method, *args):
    return ["dbus-send", "--session", "--reply-timeout=3000", "--print-reply=literal", "--dest=" + service, path, method, *args]


def script(text):
    return call("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", "string:" + text)


def palette_in_use():
    scheme = setting("kdeglobals", "General", key="ColorScheme")
    return next((n for n in PALETTES for mode in ("Dark", "Light") if scheme == "Material3" + suffix(n) + mode), None)


def mode_in_use():
    """Auto, light or dark, as a number."""
    if setting("kdeglobals", "KDE", key="AutomaticLookAndFeel") == "true":
        return 0
    return 2 if setting("kdeglobals", "General", key="ColorScheme").endswith("Dark") else 1


def accent_set():
    """Whether an accent colour chosen in System Settings covers that of the palette."""
    return bool(setting("kdeglobals", "General", key="AccentColor")) or \
        setting("kdeglobals", "General", key="AccentColorFromWallpaper") == "true"


ANIMATIONS = {"off": 0, "fast": .5, "normal": 1, "slow": 2}


def plasma():
    """Plasma's settings that the window and the command can change. Those of the panel are None if there is none."""
    reply = subprocess.run(script("var p = panels()[0]; if (p) print(p.opacity + ' ' + p.floating)"), capture_output=True, text=True)
    panel = re.search(r"(adaptive|opaque|translucent) (true|false)", reply.stdout)

    def number(*args, **options):
        text = setting(*args, **options)
        return float(text if re.fullmatch(r"\d+(\.\d+)?", text) else options["default"])
    speed = number("kdeglobals", "KDE", key="AnimationDurationFactor", default="1")
    return {"background": panel and panel[1], "floating": panel and panel[2] == "true",
            "blur": setting("kwinrc", "Plugins", key="blurEnabled", default="true") == "true",
            "blur-strength": int(number("kwinrc", "Effect-blur", key="BlurStrength", default="10")),
            "animations": min(ANIMATIONS, key=lambda name: abs(ANIMATIONS[name] - speed))}


def plasma_commands(new):
    """The commands that change these of them."""
    lines = [f"p.opacity = '{new['background']}';"] if "background" in new else []
    lines += [f"p.floating = {str(new['floating']).lower()};"] if "floating" in new else []
    queue = [script("panels().forEach(function (p) {" + " ".join(lines) + "})")] if lines else []
    effects = ("org.kde.KWin", "/Effects")
    if "blur-strength" in new:
        queue += [change("kwinrc", "Effect-blur", key="BlurStrength", value=str(new["blur-strength"])),
                  call(*effects, "org.kde.kwin.Effects.reconfigureEffect", "string:blur")]
    if "blur" in new:
        queue += [change("kwinrc", "Plugins", key="blurEnabled", value=str(new["blur"]).lower()),
                  call(*effects, f"org.kde.kwin.Effects.{'load' if new['blur'] else 'unload'}Effect", "string:blur")]
    if "animations" in new:
        queue.append(change("kdeglobals", "KDE", key="AnimationDurationFactor", value=str(ANIMATIONS[new["animations"]])))
    return queue


def palette_accent(command):
    """Without Plasma's own accent; applying the theme then brings that of the palette."""
    group = ["--notify", "--file", "kdeglobals", "--group", "General", "--key"]
    return [["kwriteconfig6", *group, "AccentColor", "--delete"], ["kwriteconfig6", *group, "AccentColorFromWallpaper", "--delete"],
            [command, "--apply", ("auto", "light", "dark")[mode_in_use()], palette_in_use(), "keep"]]


# ---------------------------------------------------------------- the user's palettes and look
def new_name(title):
    """What the palette is called in the command and in file names."""
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    name = "my" + (re.sub("[^a-z0-9]", "", plain)[:20] or "palette")
    return next(n for n in (name + (str(i) if i else "") for i in range(1000)) if n not in PALETTES)


def paths(name):
    i = "Material3" + suffix(name)
    return [f"{x}{mode}{end}" for mode in ("Dark", "Light") for x, end in (
        (f"color-schemes/{i}", ".colors"), (f"konsole/{i}", ".colorscheme"), (f"aurorae/themes/{i}", ""))] + [
        f"plasma/look-and-feel/com.anifyuli.{i.lower()}{mode}.desktop" for mode in ("dark", "light")] + [
        f"icons/{i}Cursors", f"wallpapers/{i}", f"wallpapers/{i}Animated"]


def drop(path):
    shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink(missing_ok=True)


def place(source, target):
    """Two renames, so that running applications never find it missing for longer than an instant."""
    new, old = target.with_name(target.name + ".new"), target.with_name(target.name + ".old")
    target.parent.mkdir(parents=True, exist_ok=True)
    drop(new)
    drop(old)
    shutil.move(source, new)
    if target.exists():
        target.rename(old)
    new.rename(target)
    drop(old)


def palette(name, animated=False):
    assert name in own(), f"{name} is not one of your palettes"
    build.colours_of(name, look())
    for mode in ("Dark", "Light"):
        folder = build.DIST / f"plasma/look-and-feel/com.anifyuli.material3{suffix(name)}{mode}.desktop".lower()
        (folder / "contents/previews").mkdir()
        sketch(name, mode, look()).save(str(folder / "contents/previews/preview.png"))
    for kind in ([], ["gif"])[:1 + animated]:
        subprocess.run([sys.executable, ROOT / "wallpaper/render.py", name, build.DIST / "wallpapers", *kind], check=True)
    for path in paths(name):
        if (build.DIST / path).exists():
            place(build.DIST / path, DATA / path)
        elif path.endswith("Animated"):  # its colours are the old ones
            drop(DATA / path)
    link = Path.home() / f".icons/Material3{suffix(name)}Cursors"  # Plasma 6.8 only lists cursors that are in there
    link.parent.mkdir(exist_ok=True)
    if link.is_symlink() or not link.exists():
        link.unlink(missing_ok=True)
        link.symlink_to(DATA / f"icons/{link.name}")


def forget(name):
    if name in PALETTES and not name.startswith("my"):  # its package is gone; take what the look put over it, but not a copy from install.sh
        for folder in [DATA / f"aurorae/themes/Material3{suffix(name)}{mode}" for mode in ("Dark", "Light")]:
            if not (folder / "close.svg").exists():
                drop(folder)
        return
    assert name.startswith("my") and name.isalnum(), name
    for path in paths(name):
        drop(DATA / path)
    link = Path.home() / f".icons/Material3{suffix(name)}Cursors"
    if link.is_symlink():
        link.unlink()


def put(folder, files, changed, whole):
    """Files of a theme over those of its package. A theme that is `whole` in the home folder always gets them.
    Tells whether that made a difference."""
    def content():
        return [(DATA / folder / f).read_bytes() if (DATA / folder / f).exists() else None for f in files]
    before = content()
    for file in files:
        if changed or (DATA / folder / whole).exists():
            place(build.DIST / folder / file, DATA / folder / file)
        else:
            (DATA / folder / file).unlink(missing_ok=True)
    after = content()
    for path in sorted((DATA / folder).rglob("*/"), reverse=True) + [DATA / folder]:
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    return before != after


def reload(style, frames):
    """Running programs read a theme again only when they come to it from another one."""
    def config(*args, **env):
        return subprocess.run(["kreadconfig6", *args], capture_output=True, text=True, env=os.environ | env).stdout.strip()

    def leave(file, group, key):
        """Going back writes down what the Global Theme had decided. Take that out again, unless the user had written it."""
        if not config("--file", file, "--group", group, "--key", key, XDG_CONFIG_DIRS="/nonexistent"):
            return lambda: unset(file, group, key)
        return lambda: None
    if style and config("--file", "plasmarc", "--group", "Theme", "--key", "name") == "Material3":
        tidy = leave("plasmarc", "Theme", "name")
        try:
            subprocess.run(["plasma-apply-desktoptheme", "default"], stdout=subprocess.DEVNULL)
            time.sleep(.3)
        finally:
            subprocess.run(["plasma-apply-desktoptheme", "Material3"], stdout=subprocess.DEVNULL)
            tidy()
    group = ["--file", "kwinrc", "--group", "org.kde.kdecoration2", "--key", "library"]
    if config(*group[:-1], "theme").removeprefix("__aurorae__svg__") in frames:
        library, tidy = config(*group), leave("kwinrc", "org.kde.kdecoration2", "library")
        for value in ("org.kde.breeze", library):
            subprocess.run(["kwriteconfig6", *group, value])
            subprocess.run(["dbus-send", "--session", "--print-reply", "--dest=org.kde.KWin", "/KWin",
                            "org.kde.KWin.reconfigure"], capture_output=True)
            time.sleep(.5 if value != library else 0)
        tidy()


def put_look(names):
    now, standard = look(), build.LOOK
    build.plasma_style(now)
    files = [f"{variant}{part}.svg" for variant in ("", "translucent/", "solid/", "opaque/") for part in PARTS]
    style = put(STYLE, [f for f in files if (build.DIST / STYLE / f).exists()] + ["metadata.json", "plasmarc"], any(
        now[k] != standard[k] for k in ("panel", "popup", "panel_edge", "panel_corner", "popup_corner")), "widgets/button.svg")
    frames = []
    for name in names:
        for mode in ("Dark", "Light"):
            i = f"Material3{suffix(name)}{mode}"
            build.decoration(name, mode, build.roles(scheme(name, mode)), now)
            if put(f"aurorae/themes/{i}", ["decoration.svg", i + "rc", "metadata.desktop"],
                   any(now[k] != standard[k] for k in ("window_corner", "title")), "close.svg"):
                frames.append(i)
    # 1.9.0 to 1.9.2 left these hidden, and Plasma then started with Breeze's style
    style |= unset("plasmarc", "Theme", "name", delete=False)
    unset("kwinrc", "org.kde.kdecoration2", "library", delete=False)
    reload(style, frames)


def sketch(name, mode, look, w=640, h=360):
    """A small drawing of a desktop in these colours."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath
    from render import draw
    c = build.roles(scheme(name, mode))
    img = QImage(draw(art(name, mode), w, h))
    g = QPainter(img)
    g.setRenderHint(QPainter.RenderHint.Antialiasing)
    g.setPen(Qt.PenStyle.NoPen)
    g.scale(w / 640, h / 360)

    def box(x, y, width, height, r, colour, alpha=1.):
        fill = QColor("#" + colour)
        fill.setAlphaF(alpha)
        g.setBrush(fill)
        g.drawRoundedRect(QRectF(x, y, width, height), min(r, height / 2), min(r, height / 2))

    title, r = look["title"] * .7, look["window_corner"]
    box(49, 33, 342, 242, r + 1, c["on"], .25)
    box(50, 34, 340, 240, r, c["surface"])
    box(66, 34 + title / 2 - 3, 70, 6, 3, c["on"])
    for i, colour in enumerate((c["outline"], c["outline"], c["error"])):
        box(330 + 18 * i, 34 + title / 2 - 5, 10, 10, 5, colour)
    top = 34 + title
    clip = QPainterPath()
    clip.addRoundedRect(QRectF(50, 34, 340, 240), r, r)
    g.setClipPath(clip)
    box(150, top, 240, 240 - title, 0, c["on_primary"])
    g.setClipping(False)
    for i in range(4):
        if i == 1:
            box(58, top + 8 + 24 * i, 84, 20, 8, c["primary_box"])
        box(66, top + 15 + 24 * i, 50 + 7 * (i % 3), 6, 3, c["on"], .8)
        box(166, top + 15 + 24 * i, 190 - 31 * (i % 3), 6, 3, c["on"], .7)
    box(166, 234, 84, 24, 12, c["primary"])
    box(262, 234, 84, 24, 12, c["primary_box"])

    box(440, 86, 176, 212, look["popup_corner"], c["surface"], look["popup"] / 100)
    for i in range(4):
        box(456 + 38 * i, 104, 30, 30, 15, c["primary"] if i % 2 else c["primary_box"])
    for i, part in enumerate((.7, .4)):
        box(456, 156 + 24 * i, 144, 6, 3, c["primary_box"])
        box(456, 156 + 24 * i, 144 * part, 6, 3, c["primary"])
    for i in range(3):
        box(456, 208 + 24 * i, 120 - 28 * i, 6, 3, c["on"], .8)

    box(12, 312, 616, 38, look["panel_corner"], c["surface"], look["panel"] / 100)
    line = QColor("#" + c["on"])
    line.setAlphaF(look["panel_edge"] / 100)
    g.setPen(line)
    g.setBrush(Qt.BrushStyle.NoBrush)
    g.drawRoundedRect(QRectF(12.5, 312.5, 615, 37), look["panel_corner"], look["panel_corner"])
    g.setPen(Qt.PenStyle.NoPen)
    box(24, 320, 22, 22, 11, c["primary"])
    for i in range(5):
        box(234 + 36 * i, 319, 24, 24, 7, c["primary"] if i == 1 else c["primary_box"])
    box(238 + 36, 346, 16, 3, 1.5, c["primary"])
    box(552, 328, 60, 6, 3, c["on"])
    g.end()
    return img


# ---------------------------------------------------------------- the command
STEPS = dict(panel=range(0, 101), popup=range(40, 101), panel_edge=range(0, 31), panel_corner=range(4, 21), popup_corner=range(4, 25),
             window_corner=range(4, 21, 4), title=range(32, 49, 8))
WORDS = {"background": ["adaptive", "translucent", "opaque"], "floating": ["on", "off"], "blur": ["on", "off"],
         "animations": list(ANIMATIONS), "accent": ["palette"]}


def spoken(value):
    return {True: "on", False: "off", None: "-"}.get(value, value) if not isinstance(value, int) or isinstance(value, bool) else value


def pairs(args):
    for arg in args:
        key, _, value = arg.partition("=")
        if not value:
            sys.exit(f"{arg}: write KEY=VALUE")
        yield key, value


def look_command(args, names):
    """--look: show what is set, or change it."""
    if not args:
        rows = [(k.replace("_", "-"), v, f"{STEPS[k][0]} to {STEPS[k][-1]}" + f", in steps of {STEPS[k].step}" * (STEPS[k].step > 1))
                for k, v in look().items()]
        rows += [(k, spoken(v), " ".join(WORDS[k]) if k in WORDS else "1 to 15") for k, v in plasma().items()]
        rows.append(("accent", "plasma" if accent_set() else "palette", "palette: drop the accent colour set in System Settings"))
        for row in rows:
            print("{:15}{:<13}{}".format(*row))
        return
    now, new, accent = look(), {}, False
    if args == ["standard"]:
        now, args = dict(build.LOOK), []
    for key, value in pairs(args):
        part = key.replace("-", "_")
        if part in STEPS:
            if not value.isdecimal() or int(value) not in STEPS[part]:
                sys.exit(f"{key}: {STEPS[part][0]} to {STEPS[part][-1]}" + f", in steps of {STEPS[part].step}" * (STEPS[part].step > 1))
            now[part] = int(value)
        elif key == "blur-strength":
            if not value.isdecimal() or not 1 <= int(value) <= 15:
                sys.exit(f"{key}: 1 to 15")
            new[key] = int(value)
        elif value not in WORDS.get(key, []):
            sys.exit(f"{key}: {' '.join(WORDS[key])}" if key in WORDS else
                     f"{key}: there are {' '.join(k.replace('_', '-') for k in STEPS)} blur-strength {' '.join(WORDS)}")
        elif key == "accent":
            accent = True
        else:
            new[key] = {"on": True, "off": False}.get(value, value)
    if accent and not palette_in_use():
        sys.exit("accent: apply the theme first")
    save(version=VERSION, look=now)
    queue = plasma_commands(new) + (palette_accent(os.environ.get("COMMAND", "plasma-material3")) if accent else [])
    for command in queue:
        run = subprocess.run(command, capture_output=True, text=True)
        if run.returncode:
            sys.exit(run.stderr or run.stdout)
    put_look(names)
    print("Done.")


def colour(text):
    text = text.removeprefix("#").lower()
    if not re.fullmatch("[0-9a-f]{6}", text):
        sys.exit(f"{text}: write a colour as RRGGBB")
    return text


def keep(name, title, colours):
    for mode, text in zip(("Dark", "Light"), colours):
        PALETTES[name] = (title, *colours)
        try:
            build.check(name, mode, build.roles(scheme(name, mode)))
        except (ValueError, AssertionError):
            sys.exit("These colours are too close to each other to be readable.")
    save(version=VERSION, palettes=own() | {name: (title, *colours)})
    palette(name, (DATA / f"wallpapers/Material3{suffix(name)}Animated").exists())
    print(f"Saved. Use it with: plasma-material3 --apply auto {name}")


def new_command(title="", seed="", tint="12", *rest):
    """--new: a palette around one colour."""
    title = " ".join(title.split())
    if rest or not title.isprintable() or not 0 < len(title) <= 40 or not tint.isdecimal() or int(tint) > 30:
        sys.exit("--new TITLE RRGGBB [TINT of the backgrounds, 0 to 30]")
    keep(new_name(title), title, from_colour(colour(seed), int(tint) / 100))


def edit_command(name="", *args):
    """--edit: single colours of a palette."""
    if name not in own():
        sys.exit(f"Your palettes: {' '.join(own()) or 'none yet, make one with --new'}")
    title, *colours = own()[name]
    colours = [c.split() for c in colours]
    if not args:
        for i, key in enumerate(KEYS):
            print(f"{key:9} dark #{colours[0][i]}   light #{colours[1][i]}")
    for key, value in pairs(args):
        mode, _, part = key.partition(".")
        if mode not in ("dark", "light") or part not in KEYS:
            sys.exit(f"{key}: write dark. or light. and one of {' '.join(KEYS)}")
        colours[mode == "light"][KEYS.index(part)] = colour(value)
    if args:
        keep(name, title, [" ".join(c) for c in colours])


def delete_command(name="", *rest):
    if name not in own() or rest:
        sys.exit(f"Your palettes: {' '.join(own()) or 'none'}")
    if name == palette_in_use():
        sys.exit("Palette in use. Apply another one to delete it.")
    save(palettes={n: p for n, p in own().items() if n != name})
    forget(name)
    print("Deleted.")


if __name__ == "__main__":
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtGui import QGuiApplication
    import PyQt6.QtSvg  # noqa: F401  without it there would be no cursors for X11 applications
    app = QGuiApplication([])
    what, *names = sys.argv[1:] or [""]
    DATA.mkdir(parents=True, exist_ok=True)
    # Beside the target, so that moving it there is only a rename.
    with tempfile.TemporaryDirectory(prefix=".plasma-material3-", dir=DATA) as tmp:
        build.DIST = Path(tmp)
        if what == "palette":
            palette(names[0], "animated" in names[1:])
        elif what == "forget":
            forget(names[0])
        elif what == "look":
            put_look([n for n in names if n in PALETTES])
        elif what == "--look":
            look_command(names, [*os.environ.get("READY", "").split(), *own()])
        elif what in ("--new", "--edit", "--delete"):
            {"--new": new_command, "--edit": edit_command, "--delete": delete_command}[what](*names)
        else:
            sys.exit(__doc__)
