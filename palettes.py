# SPDX-License-Identifier: GPL-3.0-or-later
"""The colour palettes, and the KDE colour scheme and wallpaper colours made from each.

Gruvbox has its own files in color-schemes/ and its own wallpaper colours.
"""
import json
import os
import re
from pathlib import Path

KEYS = "bg view alt fg muted accent blue red yellow green magenta orange cyan".split()
# name -> label, dark, light. `view` is the background of lists and text, `alt` that of side panels.
PALETTES = {
    "gruvbox": ("Gruvbox", None, None),
    "baseline": ("Baseline",  # Material's own default; it has no blue, yellow or green, so those are close tones
        "141218 0f0d13 211f26 e6e0e9 cac4d0 d0bcff 9ecaff f2b8b5 f5bf48 9cd67d efb8c8 ffb787 82d3e0",
        "fef7ff fef7ff f3edf7 1d1b20 49454f 6750a4 00629d b3261e 7c5800 386a20 7d5260 964900 006874"),
    "catppuccin": ("Catppuccin",  # Mocha, Latte
        "1e1e2e 181825 313244 cdd6f4 a6adc8 cba6f7 89b4fa f38ba8 f9e2af a6e3a1 f5c2e7 fab387 94e2d5",
        "eff1f5 eff1f5 e6e9ef 4c4f69 6c6f85 8839ef 1e66f5 d20f39 df8e1d 40a02b ea76cb fe640b 179299"),
    "nord": ("Nord",  # Polar Night, Snow Storm
        "2e3440 292e39 3b4252 eceff4 d8dee9 88c0d0 81a1c1 bf616a ebcb8b a3be8c b48ead d08770 8fbcbb",
        "eceff4 eceff4 e5e9f0 2e3440 4c566a 5e81ac 5e81ac bf616a ebcb8b a3be8c b48ead d08770 8fbcbb"),
    "tokyonight": ("Tokyo Night",  # Night, Day
        "1a1b26 16161e 292e42 c0caf5 a9b1d6 7aa2f7 7dcfff f7768e e0af68 9ece6a bb9af7 ff9e64 73daca",
        "e1e2e7 e1e2e7 d0d5e3 3760bf 6172b0 2e7de9 007197 f52a65 8c6c3e 587539 9854f1 b15c00 387068"),
    "kanagawa": ("Kanagawa",  # Wave, Lotus
        "1f1f28 1a1a22 2a2a37 dcd7ba c8c093 7e9cd8 7fb4ca e46876 e6c384 98bb6c 957fb8 ffa066 7aa89f",
        "f2ecbc f2ecbc e7dba0 545464 716e61 4d699b 4e8ca2 c84053 de9800 6f894e 624c83 cc6d00 597b75"),
    "rosepine": ("Rosé Pine",  # main, Dawn
        "1f1d2e 191724 26233a e0def4 908caa c4a7e7 9ccfd8 eb6f92 f6c177 31748f ebbcba ebbcba 9ccfd8",
        "faf4ed faf4ed f2e9e1 464261 797593 907aa9 286983 b4637a ea9d34 286983 d7827e d7827e 56949f"),
    "onedark": ("One Dark",  # One Dark, One Light
        "282c34 21252b 2c313a abb2bf 828997 61afef 61afef e06c75 e5c07b 98c379 c678dd d19a66 56b6c2",
        "fafafa fafafa eaeaeb 383a42 696c77 4078f2 4078f2 e45649 c18401 50a14f a626a4 986801 0184bc"),
    "synthwave": ("Synthwave",  # '84; it has no light version, so that one is ours
        "262335 241b2f 34294f ffffff b6b1b1 ff7edb 36f9f6 fe4450 fede5d 72f1b8 ff7edb ff8b39 36f9f6",
        "fdf1fb fdf1fb f3e0f3 2a2139 6d5f85 c2269c 007f9c d41f35 9a6a00 0a7d57 c2269c c2510a 007f9c"),
    "dracula": ("Dracula",  # Dracula, Alucard
        "282a36 21222c 343746 f8f8f2 b4b9d2 bd93f9 8be9fd ff5555 f1fa8c 50fa7b ff79c6 ffb86c 8be9fd",
        "fffbeb fffbeb f0ebd8 1f1f1f 6c664b 644ac9 036a96 cb3a2a 846e15 14710a a3144d a34d14 036a96"),
    "ristretto": ("Ristretto",  # Monokai Pro Ristretto, Monokai Pro Light
        "2c2525 211c1c 403838 fff1f3 c3b7b8 f38d70 85dacc fd6883 f9cc6c adda78 a8a9eb f38d70 85dacc",
        "faf4f2 faf4f2 ede7e5 29242a 706b6e e16032 1c8ca8 e14775 cc7a0a 269d69 7058be e16032 1c8ca8"),
    "pipboy": ("Pip-Boy",  # greens of the Fallout PipBoy terminal scheme; its red, yellow and a light version are ours
        "071009 000000 10221a 99ff99 4d9154 32cd32 4dffb8 ff7a59 e0b83a 59ff59 20755e c98f1e 009151",
        "eef7ea eef7ea dfecd9 0f2a14 47684c 1d7a2b 00705a a83a1c 7a6200 1f7a1f 20755e a86a00 007a46"),
    "matcha": ("Matcha",  # Matcha Sea Dark, Matcha Sea, for KDE; darker text and accents where those are hard to read
        "1b2224 222b2e 2b3639 d3dae3 9aa3ad 2eb398 5aa9e6 f0717d f2b14b 4fc27f 5adccf f67400 41ffd6",
        "f7f7f7 f7f7f7 e9efed 303d41 5f6b6f 1a7f6b 1f66d1 bf0303 8a6400 006e28 a72bbd b35400 14786a"),
    "nightowl": ("Night Owl",  # Night Owl, Light Owl
        "011627 01111d 0b253a d6deeb 89a4bb 82aaff 7fdbca ef5350 ffeb95 22da6e c792ea f78c6c 21c7a8",
        "fbfbfb fbfbfb f0f0f0 403f53 6a6a80 4876d6 288ed7 de3d3b daaa01 08916a 994cc3 c96765 0c969b"),
}


def mix(a, b, t):
    return "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


def rgb(h):
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def contrast(a, b):
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


# ---------------------------------------------------------------- what the user made in the window
def settings_file():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "plasma-material3.json"


def settings():
    try:
        return json.loads(settings_file().read_text())
    except (OSError, ValueError):
        return {}


def save(**changes):
    file = settings_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    new = file.with_suffix(".new")
    new.write_text(json.dumps(settings() | changes, indent=4, ensure_ascii=False) + "\n")
    new.replace(file)


def own():
    """The user's own palettes. Their names start with "my" and end up in paths, so anything else is left out."""
    return {name: tuple(p) for name, p in settings().get("palettes", {}).items()
            if re.fullmatch("my[a-z0-9]+", name) and len(p) == 3 and p[0].isprintable()
            and all(re.fullmatch(r"[0-9a-f]{6}( [0-9a-f]{6}){%d}" % (len(KEYS) - 1), c) for c in p[1:])}


def from_colour(seed, tint=.12):
    """Dark and light colours around one colour; `tint` is how much of it the backgrounds take."""
    def one(mode, grounds, inks, towards, wanted):
        others = PALETTES["baseline"][1 if mode == "Dark" else 2].split()[6:]
        soft = mix(seed, "000000" if mode == "Dark" else "ffffff", .5)
        # The glaring ones need a duller accent or less tint for text on them to be readable.
        for part, dull in ((p / 4, d / 10) for p in range(4, -1, -1) for d in range(6)):
            bg, view, alt = (mix(g, soft, min(1, tint * part * more)) for g, more in zip(grounds, (1, 1, 1.6)))
            accent = next(a for a in (mix(seed, towards, t / 20) for t in range(21)) if contrast(a, bg) >= wanted)
            text = " ".join([bg, view, alt, mix(inks[0], seed, .06), mix(inks[1], seed, .1), mix(accent, bg, dull)]
                            + [mix(c, seed, .1) for c in others])
            try:
                adjusted(text, mode)
                return text
            except ValueError:
                pass
        raise ValueError(seed)
    return (one("Dark", ("121214", "0c0c0e", "212124"), ("ececf0", "c4c4cc"), "ffffff", 7),
            one("Light", ("fdfdff", "fdfdff", "f0f0f3"), ("1b1b1f", "4a4a52"), "000000", 4.5))


def suffix(name):
    """Gruvbox came first and keeps the plain ids."""
    return "" if name == "gruvbox" else name.capitalize()


def label(name, mode=""):
    return " ".join(["Material 3"] + [PALETTES[name][0]] + [mode] * bool(mode))


CURRENT = .45  # how much accent marks the current item in Plasma


def primary(accent, fg):
    return mix(accent, fg, .25)  # as in material.css


def colours(name, mode):
    return adjusted(PALETTES[name][1 if mode == "Dark" else 2], mode, name)


def adjusted(text, mode, name=""):
    c = dict(zip(KEYS, text.split(), strict=True))
    # Only as far as needed: text darker (or lighter) for the tonal boxes and the current item, then the accent for its labels.
    far = "ffffff" if mode == "Dark" else "000000"
    fg, accent = c["fg"], c["accent"]
    for t in range(21):
        c["fg"], ok = mix(fg, far, t / 20), False
        for u in range(21):
            c["accent"] = mix(accent, c["fg"], u / 20)
            p = primary(c["accent"], c["fg"])
            if min(contrast(p, c["bg"]), contrast(p, c["view"])) >= 4.5:
                ok = min(contrast(c["fg"], mix(c["bg"], p, .28)),
                         contrast(c["fg"], mix(c["bg"], c["accent"], CURRENT))) >= 4.5
                break
        if ok:
            return c
    raise ValueError(f"{name} {mode}: no readable accent")


def scheme(name, mode):
    """Text of a KDE .colors file."""
    if name == "gruvbox":
        return (Path(__file__).parent / f"color-schemes/PlasmaGroovbx{mode}.colors").read_text()
    c, dark = colours(name, mode), colours(name, "Dark")

    def group(title, c, bg, alt):
        pairs = dict(
            BackgroundAlternate=alt, BackgroundNormal=bg, DecorationFocus=c["accent"], DecorationHover=c["accent"],
            ForegroundActive=c["accent"], ForegroundInactive=c["muted"], ForegroundLink=c["blue"],
            ForegroundNegative=c["red"], ForegroundNeutral=c["yellow"], ForegroundNormal=c["fg"],
            ForegroundPositive=c["green"], ForegroundVisited=c["magenta"])
        return f"[{title}]\n" + "".join(f"{k}={rgb(v)}\n" for k, v in pairs.items())

    grey = rgb(c["muted"])
    return "\n".join([
        f"[ColorEffects:Disabled]\nColor={grey}\nColorAmount=0\nColorEffect=0\nContrastAmount=0.25\nContrastEffect=1\n"
        "IntensityAmount=0.05\nIntensityEffect=2\n",
        f"[ColorEffects:Inactive]\nChangeSelectionColor=true\nColor={grey}\nColorAmount=0.025\nColorEffect=2\n"
        "ContrastAmount=0.05\nContrastEffect=2\nEnable=false\nIntensityAmount=0\nIntensityEffect=0\n",
        group("Colors:Button", c, c["bg"], c["alt"]),
        group("Colors:Complementary", dark, dark["alt"], dark["bg"]),  # lock and logout screens: always dark
        group("Colors:Header", c, c["alt"], c["alt"]),
        group("Colors:Header][Inactive", c, c["bg"], c["alt"]),
        group("Colors:Selection", c, c["accent"], c["alt"]),
        group("Colors:Tooltip", c, c["alt"], c["alt"]),
        group("Colors:View", c, c["view"], c["alt"]),
        group("Colors:Window", c, c["bg"], c["alt"]),
        f"[General]\nAccentColor={rgb(c['accent'])}\nAccentColorFromWallpaper=false\nColorScheme=\nName=\n"
        "shadeSortColumn=true\n",
        "[KDE]\ncontrast=4\n",
        f"[WM]\nactiveBackground={rgb(c['bg'])}\nactiveBlend={rgb(c['fg'])}\nactiveForeground={rgb(c['fg'])}\n"
        f"inactiveBackground={rgb(c['bg'])}\ninactiveBlend={grey}\ninactiveForeground={grey}\n"])


def art(name, mode):
    """Wallpaper colours, named as in wallpaper/render.py."""
    if name == "gruvbox":
        return {
            "Dark": dict(sky="282828", blob="3f4a3a", moon="7c6f64", pill="3d6b66", pill_moon="24403f",
                         low="2f5350", hill="1d2021", hill_low="18302f", sun="d65d0e", sun_blob="a8531d", dot="d79921"),
            "Light": dict(sky="f2e5bc", blob="d5cf8f", moon="fbf1c7", pill="7daea3", pill_moon="427b76",
                          low="a5c5ae", hill="3c5a50", hill_low="2c443d", sun="e78a4e", sun_blob="d8703a", dot="d8a657"),
        }[mode]
    c = dict(zip(KEYS, PALETTES[name][1 if mode == "Dark" else 2].split()))
    bg = c["bg"]
    if mode == "Dark":
        a = dict(sky=bg, blob=mix(bg, c["magenta"], .2), moon=mix(mix(bg, c["fg"], .42), c["accent"], .22), pill=mix(bg, c["accent"], .5),
                 low=mix(bg, c["blue"], .36), hill=mix(bg, "000000", .3), sun=mix(bg, c["orange"], .9),
                 dot=mix(bg, c["yellow"], .9))
        return a | dict(pill_moon=mix(a["pill"], bg, .45), hill_low=mix(a["hill"], a["low"], .35),
                        sun_blob=mix(a["sun"], a["blob"], .35))
    sky = mix(bg, c["accent"], .1)
    a = dict(sky=sky, blob=mix(sky, c["magenta"], .25), moon=mix(bg, "ffffff", .6), pill=mix(sky, c["accent"], .55),
             low=mix(sky, c["blue"], .35), hill=mix(mix(c["fg"], c["accent"], .35), sky, .12),
             sun=mix(sky, c["orange"], .8), dot=mix(sky, c["yellow"], .8))
    return a | dict(pill_moon=mix(a["pill"], c["fg"], .35), hill_low=mix(a["hill"], "000000", .25),
                    sun_blob=mix(a["sun"], a["blob"], .3))
