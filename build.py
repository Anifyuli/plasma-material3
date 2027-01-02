#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate every palette-derived part of Material 3 into dist/.

Usage: ./build.py [PALETTE...|all]     (default: baseline; names in palettes.py. Union's style is hand-written.)
Only the wallpapers of the other palettes need more than the standard library: PyQt6 and ffmpeg.
"""
import configparser
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cursors
from palettes import CURRENT, PALETTES, contrast, label, mix, primary, rgb, scheme, suffix

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
ID = "Material3"

# What the window can change, in pixels and percent.
LOOK = dict(panel=50, popup=88, panel_edge=10, panel_corner=16, popup_corner=16, window_corner=12, title=40)
ICONS = {"Dark": "PlasmaGroovbx", "Light": "PlasmaGroovbxLight"}  # inherited unless ICONS is set in install.sh


def roles(source):
    """Material colour roles from the text of a .colors file."""
    ini = configparser.RawConfigParser(strict=False)
    ini.optionxform = str
    ini.read_string(source)

    def get(group, key):
        return "".join(f"{int(v):02x}" for v in ini[group][key].split(","))

    surface, on = get("Colors:Window", "BackgroundNormal"), get("Colors:Window", "ForegroundNormal")
    main = primary(get("Colors:Window", "DecorationFocus"), on)
    return dict(
        surface=surface, on=on, primary=main, on_primary=get("Colors:View", "BackgroundNormal"),
        primary_box=mix(surface, main, .28), current=mix(surface, get("Colors:View", "DecorationFocus"), CURRENT),
        error=get("Colors:View", "ForegroundNegative"),
        title=surface, title_off=surface,  # one surface with the header below; inactive only mutes the text
        on_title=get("WM", "activeForeground"), on_title_off=get("WM", "inactiveForeground"),
        outline=mix(surface, on, .45))


def palette_of(name, mode):
    """The colours of a palette that has files of its own, as in palettes.py."""
    ini = configparser.RawConfigParser(strict=False)
    ini.optionxform = str
    ini.read_string(scheme(name, mode))
    window, view = ini["Colors:Window"], ini["Colors:View"]
    wanted = [window["BackgroundNormal"], view["BackgroundNormal"], window["BackgroundAlternate"], *(view[k] for k in (
        "ForegroundNormal", "ForegroundInactive", "DecorationFocus", "ForegroundLink", "ForegroundNegative", "ForegroundNeutral",
        "ForegroundPositive", "ForegroundVisited")), "214,93,14", "104,157,106"]
    return " ".join(map(hexa, wanted))


def hexa(rgb_text):
    return "".join(f"{int(v):02x}" for v in rgb_text.split(",")[:3])


def readable(colour, text, bg):
    """Pull a text colour towards the normal text colour until it passes WCAG AA on bg."""
    return next((m for m in (mix(colour, text, t / 20) for t in range(21)) if contrast(m, bg) >= 4.5), text)


def write(path, text):
    path = DIST / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


# ---------------------------------------------------------------- colour scheme
def color_scheme(name, mode, text, on, surface):
    """The palette under this theme's own id, so it never clashes with the original."""
    source = f"{name} {mode}"
    text = re.sub(r"(?m)^ColorScheme=.*$", f"ColorScheme={ID}{suffix(name)}{mode}", text)
    text = re.sub(r"(?m)^Name\[.*\n", "", text)
    # Selections are pale tonal boxes here, so their text is the normal text colour. Kirigami takes it
    # from the scheme and ignores the style's own colour.
    text, n = re.subn(r"(?ms)^(\[Colors:Selection\]\n.*?^ForegroundNormal=)[^\n]*", rf"\g<1>{rgb(on)}", text, count=1)
    assert n, f"{source}: no selection text colour"
    # Headers share the window colour, as Material's top app bar does. Union paints menu and tool bars in
    # pieces whose edges let the window show through at 125% scale, so any other colour gets a faint grid.
    text, n = re.subn(r"(?ms)^(\[Colors:Header\](?:\[Inactive\])?\n.*?^BackgroundNormal=)[^\n]*", rf"\g<1>{rgb(surface)}", text)
    assert n == 2, f"{source}: expected an active and an inactive header colour"
    # No zebra rows: square stripes show behind the rounded selection. Transparent, because Qt paints each
    # cell's stripe over the edge of the selected cell before it, which leaves a line at 125% scale.
    view = re.search(r"(?ms)^\[Colors:View\]\n.*?^BackgroundNormal=([^\n]*)", text).group(1)
    text, n = re.subn(r"(?ms)^(\[Colors:View\]\n.*?^BackgroundAlternate=)[^\n]*", rf"\g<1>{view},0", text, count=1)
    assert n, f"{source}: no alternate row colour"
    # Secondary text, links and status colours are too pale to read on the light palette.
    def legible(group):
        body = group.group()
        value = lambda key: hexa(re.search(rf"(?m)^{key}=(.*)$", body).group(1))
        normal, bg = value("ForegroundNormal"), value("BackgroundNormal")
        return re.sub(r"(?m)^(Foreground(?!Normal)\w+=)(.*)$",
                      lambda m: m[1] + rgb(readable(hexa(m[2]), normal, bg)), body)
    text = re.sub(r"(?ms)^\[Colors:.*?(?=^\[|\Z)", legible, text)
    text, n = re.subn(r"(?m)^((?:in)?activeBackground=).*$", rf"\g<1>{rgb(surface)}", text)
    assert n == 2, f"{source}: expected two title bar colours"
    return re.sub(r"(?m)^Name=.*$", f"Name={label(name, mode)}", text)


def konsole_scheme(palette, mode, source):
    """Terminal colours from the same palette, each pulled towards the text colour until readable."""
    ini = configparser.RawConfigParser(strict=False)
    ini.optionxform = str
    ini.read_string(source)
    view = {k: "".join(f"{int(v):02x}" for v in val.split(",")) for k, val in ini["Colors:View"].items()}
    bg, fg = view["BackgroundNormal"], view["ForegroundNormal"]
    red, green, yellow, magenta, blue = (view["Foreground" + n] for n in (
        "Negative", "Positive", "Neutral", "Visited", "Link"))

    ansi = [readable(x, fg, bg) for x in (red, green, yellow, blue, magenta, mix(blue, green, .5))]
    dim, soft = mix(bg, fg, .25), mix(bg, fg, .8)  # ANSI black and white
    ansi = [dim, *ansi, soft] if mode == "Dark" else [soft, *ansi, dim]
    out = []
    for name, colour in [("Background", bg), ("Foreground", fg)] + [(f"Color{i}", a) for i, a in enumerate(ansi)]:
        # Bright black carries comments and suggestions, so it must be readable too.
        bright = mix(bg, fg, .6) if name == "Color0" else mix(colour, fg, .25) if name[-1].isdigit() else colour
        out += [f"[{name}]\nColor={rgb(colour)}\n", f"[{name}Faint]\nColor={rgb(mix(colour, bg, .25))}\n",
                f"[{name}Intense]\nColor={rgb(bright)}\n"]
    return "\n".join(out) + f"\n[General]\nDescription={label(palette, mode)}\nOpacity=1\n"


# ---------------------------------------------------------------- SVG primitives
def ring(pad, r, line):
    """Top-left quarter outline as a filled path. Strokes would inflate QtSvg's element
    bounds, which makes KSvg rescale the tile and leaves visible seams."""
    full, inner = pad + r, r - line
    return (f"M{pad} {full}A{r} {r} 0 0 1 {full} {pad}V{pad + line}"
            f"A{inner} {inner} 0 0 0 {pad + line} {full}Z")


def falloff(start, end, alpha):
    """Gradient stops for a soft shadow that fades out between two radii."""
    return "".join(f'<stop offset="{(start + (end - start) * t / 12) / end:.4f}" stop-color="#000" '
                   f'stop-opacity="{alpha * (1 - t / 12) ** 2.4:.4f}"/>' for t in range(13))


class Svg:
    """Collects elements left to right, so nothing overlaps on the sheet."""

    def __init__(self, css=""):
        self.css, self.body, self.x = css, [], 0

    def item(self, id, w, h, inner):
        """One element: an invisible w*h box pins its bounds, `inner` draws in it."""
        self.body.append(f'<g id="{id}" transform="translate({self.x},0)">'
                         f'<rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>{inner}</g>')
        self.x += w + 2

    def frame(self, prefix, r, paint, margins=None, edge=None, line=1, corners="tl tr bl br",
              cover=None, bar=None, gap=0, under=None):
        """Nine-slice rounded rect. `edge` outlines it, `corners` selects the rounded ones.
        `cover` paints the area outside the corners, hiding what lies below the frame.
        `bar` = (side, paint) adds an indicator along that side, between the corners.
        `gap` leaves that many transparent px around the shape, so neighbours do not touch.
        `under` is laid below `paint`, for a tint that must stay opaque."""
        start = len(self.body)
        full = r + gap
        pre = prefix + "-" if prefix else ""
        names = dict(tl="topleft", tr="topright", bl="bottomleft", br="bottomright")
        turn = dict(tl=0, tr=90, br=180, bl=270)
        for c, name in names.items():
            if cover:
                shape = f'<rect width="{r}" height="{r}" {paint}/>'
                if edge:
                    shape += f'<path d="{ring(0, r, line)}" {edge}/>'
                shape += f'<path d="M0 0H{r}A{r} {r} 0 0 0 0 {r}Z" {cover}/>'
            elif c in corners.split():
                shape = f'<path d="M0 {r}A{r} {r} 0 0 1 {r} 0V{r}Z" {paint}/>'
                if edge:
                    shape += f'<path d="{ring(0, r, line)}" {edge}/>'
            else:
                shape = f'<rect width="{r}" height="{r}" {paint}/>'
                if edge:
                    shape += f'<path d="M0 {r}V0H{r}V{line}H{line}V{r}Z" {edge}/>'
            self.item(pre + name, full, full, f'<g transform="rotate({turn[c]} {full / 2} {full / 2}) '
                                              f'translate({gap} {gap})">{shape}</g>')
        for side, (w, h, lx, ly, lw, lh) in dict(
                top=(8, r, 0, 0, 8, line), bottom=(8, r, 0, r - line, 8, line),
                left=(r, 8, 0, 0, line, 8), right=(r, 8, r - line, 0, line, 8)).items():
            shape = f'<rect width="{w}" height="{h}" {paint}/>'
            if edge:
                shape += f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" {edge}/>'
            if bar and bar[0] == side:
                x, y = r - 3 if side == "right" else 0, r - 3 if side == "bottom" else 0
                shape += f'<rect x="{x}" y="{y}" width="{min(w, 3) if w == r else w}" height="{min(h, 3) if h == r else h}" {bar[1]}/>'
            if gap:
                x, y = gap if side == "left" else 0, gap if side == "top" else 0
                shape = f'<g transform="translate({x} {y})">{shape}</g>'
                w, h = full if w == r else w, full if h == r else h
            self.item(pre + side, w, h, shape)
        self.item(pre + "center", 8, 8, f'<rect width="8" height="8" {paint}/>')
        if under:
            self.body[start:] = [re.sub(rf"<([^<>]*) {re.escape(paint)}/>", rf"<\1 {under}/>\g<0>", b) for b in self.body[start:]]
        if margins is not None:
            self.hints(pre, margins)

    def hints(self, pre, margins, kind="margin"):
        t, rgt, b, l = margins if isinstance(margins, tuple) else (margins,) * 4
        for side, w, h in (("top", 4, t), ("right", rgt, 4), ("bottom", 4, b), ("left", l, 4)):
            # KSvg ignores empty elements, so zero becomes "almost zero"
            self.body.append(f'<rect id="{pre}hint-{side}-{kind}" x="{self.x}" '
                             f'width="{max(w, 1e-4)}" height="{max(h, 1e-4)}" fill="#000" fill-opacity="0"/>')
            self.x += w + 2

    def shadow(self, prefix, size, r, alpha):
        """Soft elevation shadow: `size` px outside the shape, fading from under its corner radius."""
        pre, full = prefix + "-", size + r
        stops = falloff(r, full, alpha)
        # Nothing under the shape itself, or translucent panels would show it as a darker band.
        stops = f'<stop offset="{(r - 1) / full:.4f}" stop-color="#000" stop-opacity="0"/>' + stops
        for name, cx, cy in (("topleft", full, full), ("topright", 0, full),
                             ("bottomleft", full, 0), ("bottomright", 0, 0)):
            self.body.append(f'<radialGradient id="g{self.x}" gradientUnits="userSpaceOnUse" '
                             f'cx="{cx}" cy="{cy}" r="{full}">{stops}</radialGradient>')
            self.item(pre + name, full, full, f'<rect width="{full}" height="{full}" fill="url(#g{self.x})"/>')
        for name, x1, y1, x2, y2 in (("top", 0, full, 0, 0), ("bottom", 0, 0, 0, full),
                                     ("left", full, 0, 0, 0), ("right", 0, 0, full, 0)):
            w, h = (8, full) if x1 == x2 else (full, 8)
            self.body.append(f'<linearGradient id="g{self.x}" gradientUnits="userSpaceOnUse" '
                             f'x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops}</linearGradient>')
            self.item(pre + name, w, h, f'<rect width="{w}" height="{h}" fill="url(#g{self.x})"/>')
        self.item(pre + "center", 8, 8, "")
        self.hints(pre, size)

    def mark(self, id):
        self.item(id, 4, 4, "")

    def __str__(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.x}" height="128" '
                f'viewBox="0 0 {self.x} 128"><defs>{self.css}</defs>{"".join(self.body)}</svg>\n')


# ---------------------------------------------------------------- Plasma style
# Plasma substitutes the live colour scheme into this stylesheet, so one style serves both modes.
SHEET = '<style type="text/css" id="current-color-scheme">' + "".join(
    f".ColorScheme-{n}{{color:#{c};}}" for n, c in dict(
        Text="ebdbb2", Background="282828", Highlight="8ec07c", HighlightedText="1d2021",
        ButtonBackground="3c3836", ViewBackground="1d2021", NegativeText="fb4934",
        NeutralText="fabd2f", ButtonFocus="689d6a", ViewFocus="689d6a").items()) + "</style>"


def c(name, alpha=1):
    return f'class="ColorScheme-{name}" fill="currentColor" fill-opacity="{alpha}"'


def plasma_style(look=LOOK):
    base = f"plasma/desktoptheme/{ID}/"

    def sheet(*paths):
        s = Svg(SHEET)
        sheets.append((paths, s))
        return s

    sheets = []
    bg, text, primary = c("Background"), c("Text", .12), c("Highlight")
    # Variants Plasma picks from: plain without blur, translucent with it, solid/opaque for opaque panels.
    # Plain is also what "Translucent" means while KWin's blur effect is off.
    panel = look["panel"] / 100
    glass = {"": panel, "translucent/": panel, "solid/": 1, "opaque/": 1}
    popup = look["popup_corner"]

    for path, r, margin, size in (("dialogs/background", popup, 8, 16), ("widgets/panel-background", look["panel_corner"], 4, 12),
                                  ("widgets/tooltip", 8, 8, 10), ("widgets/background", popup, 12, 12), ("widgets/translucentbackground", popup, 12, 12)):
        for variant, alpha in glass.items():
            s = sheet(variant + path)
            # Only the panel and the widgets set to be see-through turn this clear; popups hold text and stay easier to read.
            clear = "panel" in path or "translucent" in path
            edge = look["panel_edge"] if "panel" in path else 10
            s.frame("", r, c("Background", alpha if clear else 1 if alpha == 1 and variant else look["popup"] / 100), margin,
                    edge=c("Text", edge / 100) if edge else None)
            s.frame("mask", r, 'fill="#000"')
            s.shadow("shadow", size, r, .2)
            if "panel" in path:
                s.hints("thick-", (8, 4, 8, 4))  # the tray widens its highlight by the side ones
                # Plasma ignores these margins, which keep the clock and tray from filling the panel, without it.
                s.item("thick-center", 4, 4, '<rect width="4" height="4" fill="#000" fill-opacity="0"/>')

    s = sheet("widgets/button")
    # Tonal capsules: half the height of a button, rounded up. Plasma also draws 16px checkboxes with these frames, where
    # the corners overlap. Opaque and without an outline, that just gives a tonal square.
    # The lock screen forces its unlock button square: wider side margins squeeze the icon to a few pixels.
    s.frame("normal", 16, c("ButtonFocus", .28), 6, under=c("ButtonBackground"))
    # Plasma grows these two outwards by their margins, so those must be 0. They are see-through: 15 never overlaps.
    s.frame("hover", 15, c("Highlight", .16), 0)
    s.frame("focus", 15, c("Highlight", 0), 0, edge=primary, line=2)
    s.frame("pressed", 16, c("ButtonFocus", .38), (6, 14, 6, 14), under=c("ButtonBackground"))
    for state, a in (("hover", .12), ("pressed", .28)):
        s.frame("toolbutton-" + state, 12, c("Highlight", a), 6)
    s.frame("toolbutton-focus", 12, c("Highlight", 0), 0, edge=primary, line=2)
    s.frame("mask-normal", 16, 'fill="#000"')

    s = sheet("widgets/lineedit")
    s.frame("base", 8, c("ViewBackground"), 6, edge=c("Text", .35))
    s.frame("hover", 8, c("Highlight", 0), 1, edge=c("Text", .7))
    s.frame("focus", 8, c("Highlight", 0), 1, edge=primary, line=2)
    s.frame("focusframe", 8, c("Highlight", 0), 2, edge=primary, line=2)
    s.mark("hint-focus-over-base")

    s = sheet("widgets/viewitem")
    # Plasma marks the current item of a menu with "hover", at 60% while the pointer is elsewhere.
    for state, a in (("normal", 0), ("hover", CURRENT), ("selected", CURRENT), ("selected+hover", .55)):
        s.frame(state, 12, c("ViewFocus", a), 6)

    s = sheet("widgets/listitem")
    for state, paint in (("normal", c("Text", 0)), ("hover", c("Highlight", .12)),
                         ("pressed", c("Highlight", .26)), ("section", c("Text", .06))):
        s.frame(state, 12, paint, 6)
    s.item("separator", 8, 1, f'<rect width="8" height="1" {text}/>')

    # Task manager: tonal pill, with Material's short active indicator on the screen edge side.
    s = sheet("widgets/tasks")
    states = dict(normal=c("Text", .08), hover=c("Highlight", .22), focus=c("Highlight", .55),
                  minimized=c("Text", 0), attention=c("NeutralText", .35), progress=c("Highlight", .45))
    # A minimised app has no fill, so its bar is what tells it from a pinned launcher.
    bars = dict(focus=c("ButtonFocus"), minimized=c("Text", .45))
    for where, side in (("", "bottom"), ("north-", "top"), ("east-", "right"), ("west-", "left")):
        for state, paint in states.items():
            s.frame(where + state, 10, paint, 4, bar=(side, bars[state]) if state in bars else None, gap=2)
    arrow = f'<path d="M1 3L4 6L7 3" fill="none" stroke-width="1.5" {c("Text").replace("fill", "stroke")}/>'
    for side, turn in (("top", 180), ("bottom", 0), ("left", 90), ("right", 270)):
        s.item("group-expander-" + side, 8, 8, f'<g transform="rotate({turn} 4 4)">{arrow}</g>')

    s = sheet("widgets/tabbar")
    for side in ("north", "south", "east", "west"):
        s.frame(side + "-active-tab", 10, c("ViewFocus", CURRENT), 6, gap=4)  # the tray's reaches 4px over its neighbours

    s = sheet("widgets/plasmoidheading")
    s.frame("header", popup - 1, c("Text", .05), corners="tl tr")
    # Plasma rounds the lower corners of a popup or not, as it floats or touches the panel, but never tells the footer.
    # So the footer has no colour of its own, just a line above it.
    for row, h in (("top", 4), ("", 8), ("bottom", 4)):
        for side, w in (("left", 4), ("", 8), ("right", 4)):
            line = f'<rect width="{w}" height="1" {c("Text", .12)}/>' if row == "top" else ""
            s.item("footer-" + (row + side or "center"), w, h, f'<rect width="{w}" height="{h}" {c("Text", 0)}/>' + line)
    s.hints("", 6)
    s.mark("hint-stretch-borders")

    s = sheet("widgets/scrollbar")
    for way in ("horizontal", "vertical"):
        s.frame("background-" + way, 3, c("Text", .06))
    s.frame("slider", 3, c("Text", .35))
    s.frame("mouseover-slider", 3, primary)
    # Same metrics as Breeze. Track and handle need equal insets, or the handle covers the track.
    for prefix in ("background-horizontal", "background-vertical", "slider", "mouseover-slider"):
        s.hints(prefix + "-", 6, "inset")
    s.item("hint-scrollbar-size", 6, 6, "")

    for way in ("horizontal", "vertical"):
        s = sheet("widgets/bar_meter_" + way)
        s.frame("bar-inactive", 2, c("Highlight", .24))
        s.frame("bar-active", 2, primary)
        s.item("hint-bar-size", 4, 4, "")

    s = sheet("widgets/slider")
    s.frame("groove", 2, c("Highlight", .24))
    s.frame("groove-highlight", 2, primary)
    for way in ("horizontal", "vertical"):
        s.item(way + "-slider-handle", 20, 20, f'<circle cx="10" cy="10" r="8" {primary}/>')
        s.item(way + "-slider-shadow", 20, 20, "")
        for state, a in (("hover", .14), ("focus", .28)):
            s.item(f"{way}-slider-{state}", 32, 32, f'<circle cx="16" cy="16" r="16" {c("Highlight", a)}/>')
    s.item("hint-handle-size", 20, 20, "")

    # The same as the switch in material.css: a 44x24 track, which Plasma insets by 1px at both ends.
    s = sheet("widgets/switch")
    outline, on = c("Text", .48), c("ViewBackground")
    s.frame("inactive", 12, c("Text", .18), edge=c("Text", .5), line=2)
    s.frame("active", 12, c("Text", .25), under=c("ButtonFocus"))
    s.item("hint-bar-size", 46, 24, "")
    s.mark("hint-stretch-borders")
    s.item("handle", 26, 26, f'<circle cx="13" cy="13" r="6" {outline}/>')
    s.item("handle-active", 26, 26, f'<circle cx="13" cy="13" r="8" {on}/>')
    s.item("handle-shadow", 26, 26, "")
    s.item("handle-focus", 26, 26, f'<circle cx="13" cy="13" r="13" {c("Highlight", .35)}/>')
    # Plasma shows these two instead of the handle, on or off alike, so they must stand out on both tracks.
    for state, r in (("hover", 8), ("pressed", 9)):
        s.item("handle-" + state, 26, 26, f'<circle cx="13" cy="13" r="{r}" {on}/><circle cx="13" cy="13" r="{r - .5}" '
               f'fill="none" stroke-width="1" {c("Text", .5).replace("fill", "stroke")}/>')

    s = sheet("widgets/radiobutton")
    ring = '<circle cx="10" cy="10" r="8" fill="none" stroke-width="2" {}/>'
    s.item("normal", 20, 20, ring.format(c("Text", .6).replace("fill", "stroke")))
    s.item("checked", 20, 20, ring.format(primary.replace("fill", "stroke")))
    s.item("symbol", 20, 20, f'<circle cx="10" cy="10" r="4.5" {primary}/>')
    for state, a in (("hover", .14), ("focus", .28)):
        s.item(state, 20, 20, f'<circle cx="10" cy="10" r="10" {c("Highlight", a)}/>')
    s.item("shadow", 20, 20, "")
    s.item("hint-size", 20, 20, "")

    s = sheet("widgets/actionbutton")
    for state, paint in (("normal", c("ButtonBackground")), ("pressed", c("Highlight", .38)), ("hover", c("Highlight", .16))):
        s.item(state, 32, 32, f'<circle cx="16" cy="16" r="16" {paint}/>')
    s.item("focus", 32, 32, f'<circle cx="16" cy="16" r="15" fill="none" stroke-width="2" {primary.replace("fill", "stroke")}/>')
    s.item("shadow", 32, 32, "")

    stroke = primary.replace("fill", "stroke") + ' fill="none" stroke-linecap="round"'
    s = sheet("widgets/checkmarks")
    s.item("checkbox", 16, 16, f'<path d="M4 8.5L7 11.5L12.5 5" stroke-width="2" stroke-linejoin="round" {stroke}/>')
    s.item("radiobutton", 16, 16, f'<circle cx="8" cy="8" r="4" {primary}/>')

    s = sheet("widgets/busywidget")  # Plasma rotates it: Material's open arc, no track
    for size in ("", "22-22-", "16-16-"):
        s.item(size + "busywidget", 32, 32, f'<path d="M16 3A13 13 0 1 1 3 16" stroke-width="3.5" {stroke}/>')

    s = sheet("widgets/frame")
    s.frame("plain", 12, c("Text", 0), 6, edge=text)
    s.frame("raised", 12, c("ButtonBackground"), 6)
    s.frame("sunken", 12, c("Text", .06), 6)

    # Analog clock: a scalloped face. Hands hang from the middle of their top, as far down as they are wide / 2.
    s = sheet("widgets/clock")
    turns = [math.radians(a) for a in range(360)]
    edge = "L".join(f"{100 + (94 + 4 * math.cos(12 * a)) * math.sin(a):.2f} "
                    f"{100 - (94 + 4 * math.cos(12 * a)) * math.cos(a):.2f}" for a in turns)
    dots = "".join(f'<circle cx="{100 + 80 * math.sin(a):.2f}" cy="{100 - 80 * math.cos(a):.2f}" '
                   f'r="{3 if a in turns[::90] else 1.8}" {c("Text", .55)}/>' for a in turns[::30])
    s.item("ClockFace", 200, 200, f'<path d="M{edge}Z" {c("Background")}/><path d="M{edge}Z" {c("ViewFocus", .2)}/>{dots}')
    # Empty 2 px around them: Plasma turns the picture, and its own edge would be jagged. Turning also blurs the edges,
    # so the shadow, which Plasma draws in the same place first, is the same picture at 70%. Stronger gets jagged when
    # slightly tilted. Being .1 px slimmer makes up for the two: of all tried, this is closest to a perfect hand.
    for end, a in (("", 1), ("Shadow", .7)):
        for hand, w, h, colour in (("HourHand", 16, 60, "ViewFocus"), ("MinuteHand", 10, 82, "Text")):
            s.item(hand + end, w + 4, h + 4, f'<rect x="2.1" y="2.1" width="{w - .2:g}" height="{h - .2:g}" '
                                             f'rx="{w / 2 - .1:g}" {c(colour, a)}/>')
        s.item("SecondHand" + end, 14, 89, f'<circle cx="7" cy="82" r="4.9" {c("ViewFocus", a)}/>')
    s.mark("Glass")
    s.item("HandCenterScrew", 8, 8, f'<circle cx="4" cy="4" r="3" {c("Background")}/>')

    # Timer: digits of one rounded stroke; those ending in _1 are shown when the time is up.
    s = sheet("widgets/timer")
    digits = ("M45 32A25 25 0 0 1 70 57V107A25 25 0 0 1 20 107V57A25 25 0 0 1 45 32Z", "M28 50L50 32V132",
              "M20 57A25 25 0 0 1 70 57C70 82 20 104 20 132H70", "M22 48A24 24 0 1 1 45 80A26 26 0 1 1 20 113",
              "M58 132V32L18 104H74", "M66 32H28L24 84A28 28 0 1 1 20 118",
              "M62 32C40 50 19 78 19 106A26 26 0 1 0 71 106A26 26 0 1 0 19 106", "M20 32H70L38 132",
              "M45 32A24 24 0 1 1 45 80A24 24 0 1 1 45 32ZM45 80A26 26 0 1 1 45 132A26 26 0 1 1 45 80Z",
              "M28 132C50 114 71 86 71 58A26 26 0 1 0 19 58A26 26 0 1 0 71 58")
    for end, colour in (("", "Text"), ("_1", "NegativeText")):
        for n, path in enumerate(digits):
            s.item(f"{n}{end}", 90, 164, f'<path d="{path}" fill="none" class="ColorScheme-{colour}" stroke="currentColor" '
                                         'stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>')
        s.item("separator" + end, 45, 164, f'<circle cx="22.5" cy="62" r="7" {c(colour)}/><circle cx="22.5" cy="102" r="7" {c(colour)}/>')

    # Sticky notes. Plasma writes on them in a fixed dark colour (light on black), so these do not follow the palette.
    # It stretches them, and keeps 7% free at the sides.
    s = sheet("widgets/notes")
    for name, colour in dict(white="f5f5f5", black="2b2b2e", red="ffb4ab", orange="ffcc9e", yellow="ffe58f",
                             green="b9e6a8", blue="aed4ff", pink="ffc2dc").items():
        s.item(name + "-notes", 200, 200, f'<rect width="200" height="200" rx="14" fill="#{colour}"/>')

    # Buttons on icons on the desktop. Not up to the edge, which cuts them off at 125% scale.
    s = sheet("widgets/action-overlays")
    for name, lines, on in (("add", "M8 4.5V11.5M4.5 8H11.5", "ViewFocus"), ("remove", "M4.5 8H11.5", "NegativeText"),
                            ("open", "M8 11.5V4.5M5 7.5L8 4.5L11 7.5", "ViewFocus")):
        for state, paint in (("normal", c("Text")), ("hover", c(on)), ("pressed", c(on))):
            s.item(f"{name}-{state}", 16, 16, f'<circle cx="8" cy="8" r="7.4" {paint}/><path d="{lines}" fill="none" '
                   'class="ColorScheme-Background" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
                   'stroke-linejoin="round"/>')

    s = sheet("widgets/menubaritem")
    for state, a in (("normal", 0), ("hover", .14), ("pressed", .28)):
        s.frame(state, 8, c("Highlight", a), (4, 8, 4, 8))

    s = sheet("widgets/pager")
    for state, paint, edge in (("normal", c("Text", .08), None), ("hover", c("Highlight", .2), c("Highlight", .6)),
                               ("active", c("Highlight", .35), primary)):
        # Plasma draws square windows below this frame, up to its edge, so the outline fills the corners to hide theirs.
        # Not with the panel's colour: that flashes while the panel is see-through, as when the desktop slides.
        s.frame(state, 2, paint, 1, edge=edge, cover=edge)

    s = sheet("widgets/line")
    s.item("vertical-line", 1, 8, f'<rect width="1" height="8" {text}/>')
    s.item("horizontal-line", 8, 1, f'<rect width="8" height="1" {text}/>')

    for paths, s in sheets:
        for path in paths:
            write(base + path + ".svg", str(s))
    write(base + "metadata.json", json.dumps({
        "KPlugin": {"Id": ID, "Name": "Material 3", "License": "GPL-3.0-or-later", "Version": "1.0",
                    "Description": "Material 3 surfaces; follows the active colour scheme"},
        "X-Plasma-API": "5.0"}, indent=4) + "\n")
    write(base + "plasmarc", "[AdaptiveTransparency]\nenabled=true\n")


# ---------------------------------------------------------------- window decoration
# Straight lines sit on multiples of .8 and strokes are 1.6 wide: whole pixels at 125% scale.
GLYPHS = {
    "close": "M8 8L16 16M16 8L8 16", "minimize": "M7.2 12H16.8",
    "maximize": "M8 8H16V16H8Z", "restore": "M7.2 10.4H13.6V16.8H7.2ZM10.4 10.4V7.2H16.8V13.6H13.6",
    "alldesktops": "M8.8 7.2H15.2M9.6 7.2V11.2L8 13.6H16L14.4 11.2V7.2M12 13.6V17.6", "keepabove": "M7 14L12 9L17 14", "keepbelow": "M7 10L12 15L17 10",
    "shade": "M7 8H17M8 15L12 11L16 15", "help": "M9.5 10A2.5 2.5 0 1 1 12 12.5V14M12 16V17",
    "appmenu": "M7.2 8H16.8M7.2 12H16.8M7.2 16H16.8",
}


def decoration(palette, mode, p, look=LOOK):
    name = ID + suffix(palette) + mode
    base = f"aurorae/themes/{name}/"
    size, r, title = 32, look["window_corner"], look["title"]  # shadow padding, corner radius, title bar height
    # Aurorae cannot make KWin clip the client, so the frame must be wide enough for the client's
    # square bottom corners to fit inside the rounded ones.
    border = 4 if r <= 12 else 8
    depth = .30 if mode == "Dark" else .15  # kept lighter than the outline, or light corners look dirty
    assert border >= r * (1 - .5 ** .5), "client corners would stick out of the rounded frame"

    s = Svg()
    for prefix, colour, alpha in (("decoration", p["title"], depth), ("decoration-inactive", p["title_off"], depth * .55)):
        decoration_frame(s, prefix, colour, p["outline"], size, r, title, alpha)
    for prefix, colour in (("decoration-maximized", p["title"]),
                           ("decoration-maximized-inactive", p["title_off"])):
        s.item(prefix + "-center", 8, 8, f'<rect width="8" height="8" fill="#{colour}"/>')
    write(base + "decoration.svg", str(s))

    for glyph, d in GLYPHS.items():
        s = Svg()
        hot, on_hot = (p["error"], p["on_primary"]) if glyph == "close" else (p["primary"], p["on_primary"])
        for state, colour, disc, alpha in (
                ("active", p["on_title"], p["on_title"], 0), ("inactive", p["on_title_off"], p["on_title"], 0),
                ("hover", on_hot if glyph == "close" else p["on_title"], hot, 1 if glyph == "close" else .28),
                ("pressed", on_hot, hot, .8), ("deactivated", p["outline"], p["on_title"], 0)):
            s.item(state + "-center", 24, 24,
                   f'<circle cx="12" cy="12" r="12" fill="#{disc}" fill-opacity="{alpha}"/>'
                   f'<path d="{d}" fill="none" stroke="#{colour}" stroke-width="1.6" '
                   'stroke-linecap="round" stroke-linejoin="round"/>')
        write(base + glyph + ".svg", str(s))

    edge = (title - 24) // 2
    # Every length is a multiple of 4, which fractional scales (125%, 150%) map to whole pixels.
    write(base + f"{name}rc", f"""[General]
ActiveTextColor={rgb(p['on_title'])},255
InactiveTextColor={rgb(p['on_title_off'])},255
UseTextShadow=false
TitleAlignment=Left
TitleVerticalAlignment=Center
Animation=150
Shadow=true

[Layout]
BorderLeft={border}
BorderRight={border}
BorderBottom={border}
TitleEdgeTop={edge}
TitleEdgeBottom={edge}
TitleEdgeLeft=12
TitleEdgeRight=12
TitleEdgeTopMaximized={edge}
TitleEdgeBottomMaximized={edge}
TitleEdgeLeftMaximized=12
TitleEdgeRightMaximized=12
TitleBorderLeft=8
TitleBorderRight=8
TitleHeight=24
ButtonWidth=24
ButtonHeight=24
ButtonSpacing=8
ButtonMarginTop=0
ExplicitButtonSpacer=8
PaddingLeft={size}
PaddingRight={size}
PaddingTop={size}
PaddingBottom={size}
""")
    write(base + "metadata.desktop",
          f"[Desktop Entry]\nName={label(palette, mode)}\nX-KDE-PluginInfo-Name={name}\n"
          "X-KDE-PluginInfo-Version=1.0\nX-KDE-PluginInfo-License=GPL-3.0-or-later\n")


def decoration_frame(s, prefix, colour, outline, pad, r, title, alpha, drop=8):
    """Nine-slice whose borders hold the shadow (pad px) plus the rounded window edge (r px).
    The shadow is the window's own shape moved down by `drop`, so light seems to come from above."""
    full, reach = pad + r, pad - drop + r
    stops = falloff(r, reach, alpha)
    fill = f'fill="#{colour}"'
    line = f'fill="#{outline}" fill-opacity=".45"'
    hair = .8  # one whole pixel at 125% scale
    for name, turn, cx in (("topleft", 0, full), ("topright", 90, 0), ("bottomright", 180, 0), ("bottomleft", 270, full)):
        g, top, left = f"d{s.x}", name.startswith("top"), name.endswith("left")
        s.body.append(f'<radialGradient id="{g}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{full + drop if top else drop}" '
                      f'r="{reach}">{stops}</radialGradient>')
        shape = (f'<path d="M{pad} {full}A{r} {r} 0 0 1 {full} {pad}V{full}Z" {fill}/>'
                 f'<path d="{ring(pad, r, hair)}" {line}/>')
        shape = f'<g transform="rotate({turn} {full / 2} {full / 2})">{shape}</g>'
        edge = f'<rect x="{pad if left else r - hair}" width="{hair}" height="{drop}" y="{full}" {line}/>'
        if top:  # tall enough to reach the lowered shadow's own corner centre
            s.item(f"{prefix}-{name}", full, full + drop,
                   f'<rect width="{full}" height="{full + drop}" fill="url(#{g})"/>{shape}'
                   f'<rect x="{pad if left else 0}" y="{full}" width="{r}" height="{drop}" {fill}/>{edge}')
        else:  # above that centre the shadow is still the straight side's
            s.body.append(f'<linearGradient id="{g}s" gradientUnits="userSpaceOnUse" x1="{cx}" y1="0" '
                          f'x2="{cx - reach if left else reach}" y2="0">{stops}</linearGradient>')
            s.item(f"{prefix}-{name}", full, full, f'<rect width="{full}" height="{drop}" fill="url(#{g}s)"/>'
                   f'<rect y="{drop}" width="{full}" height="{full - drop}" fill="url(#{g})"/>{shape}')
    for name, x1, y1, x2, y2 in (("top", 0, full + drop, 0, full + drop - reach), ("bottom", 0, drop, 0, drop + reach),
                                 ("left", full, 0, full - reach, 0), ("right", 0, 0, reach, 0)):
        g = f"d{s.x}"
        s.body.append(f'<linearGradient id="{g}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" '
                      f'x2="{x2}" y2="{y2}">{stops}</linearGradient>')
        w, h = (full, 8) if x1 != x2 else (8, full + drop if name == "top" else full)
        x, y = pad if name == "left" else 0, pad if name == "top" else 0
        lx, ly = r - hair if name == "right" else x, r - hair if name == "bottom" else y
        s.item(f"{prefix}-{name}", w, h, f'<rect width="{w}" height="{h}" fill="url(#{g})"/>'
               f'<rect x="{x}" y="{y}" width="{8 if w == 8 else r}" height="{h - y if name == "top" else r if w == 8 else 8}" {fill}/>'
               f'<rect x="{lx}" y="{ly}" width="{8 if w == 8 else hair}" height="{hair if w == 8 else 8}" {line}/>')
    s.item(prefix + "-center", 8, 8, f'<rect width="8" height="8" {fill}/>')


# ---------------------------------------------------------------- icon theme
def icon_theme(mode, parent):
    """Only the window buttons, which Firefox takes from the icon theme; the rest is inherited.
    KDE reads FollowsColorScheme from this file alone: without it, inherited tray icons stay white."""
    base = f"icons/{ID}{mode}/"
    write(base + "index.theme", f"""[Icon Theme]
Name=Material 3 {mode}
Comment=Window buttons only; other icons come from the inherited theme
Inherits={parent},{'breeze-dark' if mode == 'Dark' else 'breeze'},hicolor
FollowsColorScheme=true
Directories=actions/symbolic

[actions/symbolic]
Size=16
MinSize=8
MaxSize=512
Type=Scalable
Context=Actions
""")
    shutil.copytree(ROOT / "gtk/material-3", DIST / base / "actions/symbolic")


# ---------------------------------------------------------------- Global Theme
SPLASH = """import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    property int stage
    color: "#%(surface)s"

    // The colourful Plasma logo, taken from the installed icon theme.
    Kirigami.Icon {
        id: logo
        anchors.centerIn: parent
        width: 128; height: 128
        source: "start-here-kde-plasma"
    }

    Rectangle {
        anchors { top: logo.bottom; topMargin: 48; horizontalCenter: parent.horizontalCenter }
        width: 240; height: 4; radius: 2
        color: "#%(primary_box)s"

        Rectangle {
            width: parent.width * Math.min(1, root.stage / 6)
            height: parent.height; radius: 2
            color: "#%(primary)s"
            Behavior on width { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
        }
    }
}
"""


# The panel is a layout template of its own, so "Add Panel" offers it too.
LAYOUT = """loadTemplate("com.anifyuli.material3.shelf")

var all = desktopsForActivity(currentActivity())
for (var i = 0; i < all.length; i++) {
    all[i].wallpaperPlugin = "org.kde.image"
}
"""


def look_and_feel(name, mode, p):
    own = ID + suffix(name)
    pkg = f"com.anifyuli.{own.lower()}{mode.lower()}.desktop"
    base = f"plasma/look-and-feel/{pkg}/"
    write(base + "metadata.json", json.dumps({
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {"Id": pkg, "Name": label(name, mode), "License": "GPL-3.0-or-later",
                    "Version": "1.0", "Description": f"Material 3 design in {PALETTES[name][0]} colours"},
        "X-Plasma-APIVersion": "2"}, indent=4) + "\n")
    write(base + "contents/defaults", f"""[kdeglobals][KDE]
widgetStyle=Union

[kdeglobals][General]
ColorScheme={own}{mode}

[kdeglobals][Icons]
Theme={ID}{mode}

[plasmarc][Theme]
name={ID}

[kcminputrc][Mouse]
cursorTheme={own}Cursors

[Wallpaper]
Image={own}

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__{own}{mode}

[ksplashrc][KSplash]
Theme={pkg}
""")
    write(base + "contents/splash/Splash.qml", SPLASH % p)
    write(base + "contents/layouts/org.kde.plasma.desktop-layout.js", LAYOUT)
    preview = ROOT / f"previews/desktop-{name}-{mode.lower()}.png"
    if preview.exists():
        (DIST / base / "contents/previews").mkdir(parents=True, exist_ok=True)
        shutil.copy(preview, DIST / base / "contents/previews/preview.png")


def check(name, mode, p):
    """WCAG AA for text pairs; fails the build when a palette edit breaks readability."""
    for fg, bg in (("on", "surface"), ("on", "primary_box"), ("on", "current"), ("on_primary", "primary"), ("primary", "surface"),
                   ("on_title", "title")):
        ratio = contrast(p[fg], p[bg])
        assert ratio >= 4.5, f"{name} {mode}: {fg} on {bg} is only {ratio:.2f}:1"


def colours_of(name, look=LOOK):
    """Everything of a palette but its wallpapers."""
    own = ID + suffix(name)
    for mode in ("Dark", "Light"):
        source = scheme(name, mode)
        p = roles(source)
        check(name, mode, p)
        write(f"color-schemes/{own}{mode}.colors", color_scheme(name, mode, source, p["on"], p["surface"]))
        write(f"konsole/{own}{mode}.colorscheme", konsole_scheme(name, mode, source))
        decoration(name, mode, p, look)
        look_and_feel(name, mode, p)
    # the light primary shows on both modes
    cursors.build(DIST / f"icons/{own}Cursors", "#" + p["primary"], label(name))


def wallpapers(name):
    if name == "baseline":  # drawn once and kept in the repository
        shutil.copytree(ROOT / "wallpaper", DIST / "wallpapers", ignore=shutil.ignore_patterns("*.py", "__pycache__"),
                        dirs_exist_ok=True)
        return
    for kind in ([], ["gif"]):
        subprocess.run([sys.executable, ROOT / "wallpaper/render.py", name, DIST / "wallpapers", *kind], check=True)


if __name__ == "__main__":
    names = sys.argv[1:] or ["baseline"]
    names = list(PALETTES) if names == ["all"] else names
    assert set(names) <= set(PALETTES), f"palettes: {', '.join(PALETTES)}"
    shutil.rmtree(DIST, ignore_errors=True)
    for name in names:
        colours_of(name)
        wallpapers(name)
    # The rest follows the active colour scheme, so all palettes share it.
    for mode, parent in ICONS.items():
        icon_theme(mode, parent)
    plasma_style()
    shutil.copytree(ROOT / "union", DIST / "union/styles")
    shutil.copytree(ROOT / "layout-templates", DIST / "plasma/layout-templates")
    print("built", sum(f.is_file() for f in DIST.rglob("*")), "files in", DIST)
