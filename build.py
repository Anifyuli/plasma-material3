#!/usr/bin/env python3
"""Generate every palette-derived part of Material 3 into dist/.

Usage: ./build.py            (stdlib only; the Union style in union/ is hand-written)
"""
import configparser
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
ID = "Material3"

# The palette: any pair of KDE colour schemes in color-schemes/. Everything else derives from it.
SCHEMES = {
    "Dark": dict(source="PlasmaGroovbxDark", icons="PlasmaGroovbx"),
    "Light": dict(source="PlasmaGroovbxLight", icons="PlasmaGroovbxLight"),
}


def mix(a, b, t):
    return "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


def roles(source):
    """Material colour roles from a .colors file; `primary` uses the same mix as material.css."""
    ini = configparser.RawConfigParser(strict=False)
    ini.optionxform = str
    ini.read(ROOT / f"color-schemes/{source}.colors")

    def get(group, key):
        return "".join(f"{int(v):02x}" for v in ini[group][key].split(","))

    surface, on = get("Colors:Window", "BackgroundNormal"), get("Colors:Window", "ForegroundNormal")
    primary = mix(get("Colors:Window", "DecorationFocus"), on, .25)
    return dict(
        surface=surface, on=on, primary=primary, on_primary=get("Colors:View", "BackgroundNormal"),
        primary_box=mix(surface, primary, .28), error=get("Colors:View", "ForegroundNegative"),
        title=get("WM", "activeBackground"), title_off=get("WM", "inactiveBackground"),
        on_title=get("WM", "activeForeground"), on_title_off=get("WM", "inactiveForeground"),
        outline=mix(surface, on, .45))


def rgb(h):
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def contrast(a, b):
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def write(path, text):
    path = DIST / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


# ---------------------------------------------------------------- colour scheme
def color_scheme(mode, source, on):
    """The palette file itself under this theme's own id, so it never clashes with the original."""
    text = (ROOT / f"color-schemes/{source}.colors").read_text()
    text = re.sub(r"(?m)^ColorScheme=.*$", f"ColorScheme={ID}{mode}", text)
    text = re.sub(r"(?m)^Name\[.*\n", "", text)
    # Selections are pale tonal boxes here, so their text is the normal text colour. Kirigami takes it
    # from the scheme and ignores the style's own colour.
    text, n = re.subn(r"(?ms)^(\[Colors:Selection\]\n.*?^ForegroundNormal=)[^\n]*", rf"\g<1>{rgb(on)}", text, count=1)
    assert n, f"{source}: no selection text colour"
    return re.sub(r"(?m)^Name=.*$", f"Name=Material 3 {mode}", text)


# ---------------------------------------------------------------- SVG primitives
def ring(pad, r, line):
    """Top-left quarter outline as a filled path. Strokes would inflate QtSvg's element
    bounds, which makes KSvg rescale the tile and leaves visible seams."""
    full, inner = pad + r, r - line
    return (f"M{pad} {full}A{r} {r} 0 0 1 {full} {pad}V{pad + line}"
            f"A{inner} {inner} 0 0 0 {pad + line} {full}Z")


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
              cover=None, bar=None):
        """Nine-slice rounded rect. `edge` outlines it, `corners` selects the rounded ones.
        `cover` paints the area outside the corners, hiding what lies below the frame.
        `bar` = (side, paint) adds an indicator along that side, between the corners."""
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
            self.item(pre + name, r, r, f'<g transform="rotate({turn[c]} {r / 2} {r / 2})">{shape}</g>')
        for side, (w, h, lx, ly, lw, lh) in dict(
                top=(8, r, 0, 0, 8, line), bottom=(8, r, 0, r - line, 8, line),
                left=(r, 8, 0, 0, line, 8), right=(r, 8, r - line, 0, line, 8)).items():
            shape = f'<rect width="{w}" height="{h}" {paint}/>'
            if edge:
                shape += f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" {edge}/>'
            if bar and bar[0] == side:
                x, y = r - 3 if side == "right" else 0, r - 3 if side == "bottom" else 0
                shape += f'<rect x="{x}" y="{y}" width="{min(w, 3) if w == r else w}" height="{min(h, 3) if h == r else h}" {bar[1]}/>'
            self.item(pre + side, w, h, shape)
        self.item(pre + "center", 8, 8, f'<rect width="8" height="8" {paint}/>')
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
        # quadratic falloff from the shape's edge outwards
        stops = "".join(f'<stop offset="{(r + size * t / 8) / full:.4f}" '
                        f'stop-color="#000" stop-opacity="{alpha * (1 - t / 8) ** 2:.4f}"/>' for t in range(9))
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
        NeutralText="fabd2f", ButtonFocus="689d6a").items()) + "</style>"


def c(name, alpha=1):
    return f'class="ColorScheme-{name}" fill="currentColor" fill-opacity="{alpha}"'


def plasma_style():
    base = f"plasma/desktoptheme/{ID}/"

    def sheet(*paths):
        s = Svg(SHEET)
        sheets.append((paths, s))
        return s

    sheets = []
    bg, text, primary = c("Background"), c("Text", .12), c("Highlight")
    # Variants Plasma picks from: plain without blur, translucent with it, solid/opaque for opaque panels.
    glass = {"": .9, "translucent/": .72, "solid/": 1, "opaque/": 1}

    for path, r, margin, size in (("dialogs/background", 16, 8, 16), ("widgets/panel-background", 16, 4, 12),
                                  ("widgets/tooltip", 8, 8, 10), ("widgets/background", 16, 12, 12)):
        for variant, alpha in glass.items():
            s = sheet(variant + path)
            # Only the panel turns this clear; popups hold text and stay easier to read.
            s.frame("", r, c("Background", alpha if "panel" in path else max(alpha, .88)), margin, edge=c("Text", .10))
            s.frame("mask", r, 'fill="#000"')
            s.shadow("shadow", size, r, .28)
            if "panel" in path:
                s.hints("thick-", 8)

    s = sheet("widgets/button")
    s.frame("normal", 14, c("ButtonBackground"), (6, 14, 6, 14))
    s.frame("hover", 14, c("Highlight", .16), (6, 14, 6, 14))
    s.frame("focus", 14, c("Highlight", 0), (6, 14, 6, 14), edge=primary, line=2)
    s.frame("pressed", 14, c("Highlight", .38), (6, 14, 6, 14))
    for state, a in (("hover", .12), ("pressed", .28)):
        s.frame("toolbutton-" + state, 12, c("Highlight", a), 6)
    s.frame("toolbutton-focus", 12, c("Highlight", 0), 6, edge=primary, line=2)
    s.frame("mask-normal", 14, 'fill="#000"')

    s = sheet("widgets/lineedit")
    s.frame("base", 8, c("ViewBackground"), 6, edge=c("Text", .35))
    s.frame("hover", 8, c("Highlight", 0), 1, edge=c("Text", .7))
    s.frame("focus", 8, c("Highlight", 0), 1, edge=primary, line=2)
    s.frame("focusframe", 8, c("Highlight", 0), 2, edge=primary, line=2)
    s.mark("hint-focus-over-base")

    s = sheet("widgets/viewitem")
    for state, a in (("normal", 0), ("hover", .12), ("selected", .26), ("selected+hover", .36)):
        s.frame(state, 12, c("Highlight", a), 6)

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
            s.frame(where + state, 10, paint, 4, bar=(side, bars[state]) if state in bars else None)
    arrow = f'<path d="M1 3L4 6L7 3" fill="none" stroke-width="1.5" {c("Text").replace("fill", "stroke")}/>'
    for side, turn in (("top", 180), ("bottom", 0), ("left", 90), ("right", 270)):
        s.item("group-expander-" + side, 8, 8, f'<g transform="rotate({turn} 4 4)">{arrow}</g>')

    s = sheet("widgets/tabbar")
    for side in ("north", "south", "east", "west"):
        s.frame(side + "-active-tab", 10, c("Highlight", .24), 6)

    s = sheet("widgets/plasmoidheading")
    s.frame("header", 15, c("Text", .05), corners="tl tr")
    s.frame("footer", 15, c("Text", .05), corners="bl br")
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

    s = sheet("widgets/switch")
    s.frame("inactive", 10, c("Text", .12), edge=c("Text", .5), line=2)
    s.frame("active", 10, primary)
    s.item("hint-bar-size", 40, 20, "")
    s.mark("hint-stretch-borders")
    s.item("handle", 20, 20, f'<circle cx="10" cy="10" r="7" {c("Background")}/>'
           f'<circle cx="10" cy="10" r="6.5" fill="none" {c("Text", .5).replace("fill", "stroke")}/>')
    s.item("handle-shadow", 20, 20, "")
    for state, a in (("hover", .2), ("focus", .35), ("pressed", .35)):
        s.item("handle-" + state, 20, 20, f'<circle cx="10" cy="10" r="10" {c("Highlight", a)}/>')

    s = sheet("widgets/radiobutton")
    ring = '<circle cx="10" cy="10" r="8" fill="none" stroke-width="2" {}/>'
    s.item("normal", 20, 20, ring.format(c("Text", .6).replace("fill", "stroke")))
    s.item("checked", 20, 20, ring.format(primary.replace("fill", "stroke")))
    s.item("symbol", 20, 20, f'<circle cx="10" cy="10" r="4.5" {primary}/>')
    for state, a in (("hover", .14), ("focus", .28)):
        s.item(state, 20, 20, f'<circle cx="10" cy="10" r="10" {c("Highlight", a)}/>')
    s.item("shadow", 20, 20, "")
    s.item("hint-size", 20, 20, "")

    s = sheet("widgets/frame")
    s.frame("plain", 12, c("Text", 0), 6, edge=text)
    s.frame("raised", 12, c("ButtonBackground"), 6)
    s.frame("sunken", 12, c("Text", .06), 6)

    s = sheet("widgets/menubaritem")
    for state, a in (("normal", 0), ("hover", .14), ("pressed", .28)):
        s.frame(state, 8, c("Highlight", a), (4, 8, 4, 8))

    s = sheet("widgets/pager")
    for state, paint, edge in (("normal", c("Text", .08), None), ("hover", c("Highlight", .2), c("Highlight", .6)),
                               ("active", c("Highlight", .35), primary)):
        # Plasma draws square window outlines below this frame. Cover their corners in the panel's
        # colour and their outer border with an outline; the fill stays light so windows show through.
        # Empty desktops have nothing to cover, and the patches would show on a translucent panel.
        s.frame(state, 3, paint, 1, edge=edge, cover=bg if edge else None)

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


def decoration(mode, p):
    name = ID + mode
    base = f"aurorae/themes/{name}/"
    size, r, title = 24, 12, 40  # shadow padding, corner radius, title bar height
    # Aurorae cannot make KWin clip the client, so the frame must be wide enough for the client's
    # square bottom corners to fit inside the rounded ones.
    border = 4
    assert border >= r * (1 - .5 ** .5), "client corners would stick out of the rounded frame"

    s = Svg()
    for prefix, colour, alpha in (("decoration", p["title"], .34), ("decoration-inactive", p["title_off"], .18)):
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
TitleEdgeTop=8
TitleEdgeBottom=8
TitleEdgeLeft=12
TitleEdgeRight=12
TitleEdgeTopMaximized=8
TitleEdgeBottomMaximized=8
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
          f"[Desktop Entry]\nName=Material 3 {mode}\nX-KDE-PluginInfo-Name={name}\n"
          "X-KDE-PluginInfo-Version=1.0\nX-KDE-PluginInfo-License=GPL-3.0-or-later\n")


def decoration_frame(s, prefix, colour, outline, pad, r, title, alpha):
    """Nine-slice whose borders hold the shadow (pad px) plus the rounded window edge (r px)."""
    full = pad + r
    stops = "".join(f'<stop offset="{(r + pad * t / 8) / full:.4f}" stop-color="#000" '
                    f'stop-opacity="{alpha * (1 - t / 8) ** 2:.4f}"/>' for t in range(9))
    fill = f'fill="#{colour}"'
    line = f'fill="#{outline}" fill-opacity=".45"'
    for name, turn in (("topleft", 0), ("topright", 90), ("bottomright", 180), ("bottomleft", 270)):
        g = f"d{s.x}"
        s.body.append(f'<radialGradient id="{g}" gradientUnits="userSpaceOnUse" cx="{full}" cy="{full}" '
                      f'r="{full}">{stops}</radialGradient>')
        shape = (f'<path d="M{pad} {full}A{r} {r} 0 0 1 {full} {pad}V{full}Z" {fill}/>'
                 f'<path d="{ring(pad, r, 1)}" {line}/>')
        s.item(f"{prefix}-{name}", full, full, f'<g transform="rotate({turn} {full / 2} {full / 2})">'
               f'<rect width="{full}" height="{full}" fill="url(#{g})"/>{shape}</g>')
    for name, turn in (("top", 0), ("right", 90), ("bottom", 180), ("left", 270)):
        g = f"d{s.x}"
        s.body.append(f'<linearGradient id="{g}" gradientUnits="userSpaceOnUse" x1="0" y1="{full}" x2="0" y2="0">'
                      f'{stops}</linearGradient>')
        w, h = (8, full) if name in ("top", "bottom") else (full, 8)
        move = {0: "", 90: f"translate({full},0) rotate(90)", 180: f"translate(8,{full}) rotate(180)",
                270: "translate(0,8) rotate(270)"}[turn]
        edge = f'<rect y="{pad}" width="8" height="1" {line}/>'
        s.item(f"{prefix}-{name}", w, h, f'<g transform="{move}"><rect width="8" height="{full}" fill="url(#{g})"/>'
               f'<rect y="{pad}" width="8" height="{r}" {fill}/>{edge}</g>')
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


# ChromeOS-like shelf: launcher at the left, apps centred, status area at the right.
LAYOUT = """var panel = new Panel
panel.location = "bottom"
panel.height = 2 * Math.ceil(gridUnit * 2.9 / 2)
panel.floating = false

var launcher = panel.addWidget("org.kde.plasma.kickoff")
launcher.currentConfigGroup = ["General"]
launcher.writeConfig("icon", "start-here-kde-plasma")  // install.sh puts the distro's logo here
panel.addWidget("org.kde.plasma.panelspacer")
panel.addWidget("org.kde.plasma.icontasks")
panel.addWidget("org.kde.plasma.panelspacer")
panel.addWidget("org.kde.plasma.systemtray")
panel.addWidget("org.kde.plasma.digitalclock")

var all = desktopsForActivity(currentActivity())
for (var i = 0; i < all.length; i++) {
    all[i].wallpaperPlugin = "org.kde.image"
}
"""


def look_and_feel(mode, p):
    pkg = f"com.anifyuli.material3{mode.lower()}.desktop"
    base = f"plasma/look-and-feel/{pkg}/"
    write(base + "metadata.json", json.dumps({
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {"Id": pkg, "Name": f"Material 3 {mode}", "License": "GPL-3.0-or-later",
                    "Version": "1.0", "Description": "Material 3 design, in Gruvbox colours by default"},
        "X-Plasma-APIVersion": "2"}, indent=4) + "\n")
    write(base + "contents/defaults", f"""[kdeglobals][KDE]
widgetStyle=Union

[kdeglobals][General]
ColorScheme={ID}{mode}

[kdeglobals][Icons]
Theme={ID}{mode}

[plasmarc][Theme]
name={ID}

[kcminputrc][Mouse]
cursorTheme={p['icons']}

[Wallpaper]
Image=Material3

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__{ID}{mode}

[ksplashrc][KSplash]
Theme={pkg}
""")
    write(base + "contents/splash/Splash.qml", SPLASH % p)
    write(base + "contents/layouts/org.kde.plasma.desktop-layout.js", LAYOUT)
    preview = ROOT / f"previews/desktop-{mode.lower()}.png"
    if preview.exists():
        (DIST / base / "contents/previews").mkdir(parents=True, exist_ok=True)
        shutil.copy(preview, DIST / base / "contents/previews/preview.png")


def check(mode, p):
    """WCAG AA for text pairs; fails the build when a palette edit breaks readability."""
    for fg, bg in (("on", "surface"), ("on", "primary_box"), ("on_primary", "primary"), ("primary", "surface"),
                   ("on_title", "title")):
        ratio = contrast(p[fg], p[bg])
        assert ratio >= 4.5, f"{mode}: {fg} on {bg} is only {ratio:.2f}:1"


if __name__ == "__main__":
    shutil.rmtree(DIST, ignore_errors=True)
    for mode, scheme in SCHEMES.items():
        p = scheme | roles(scheme["source"])
        check(mode, p)
        write(f"color-schemes/{ID}{mode}.colors", color_scheme(mode, p["source"], p["on"]))
        decoration(mode, p)
        icon_theme(mode, p["icons"])
        look_and_feel(mode, p)
    plasma_style()
    shutil.copytree(ROOT / "union", DIST / "union/styles")
    shutil.copytree(ROOT / "wallpaper", DIST / "wallpapers", ignore=shutil.ignore_patterns("*.py"))
    print("built", sum(f.is_file() for f in DIST.rglob("*")), "files in", DIST)
