# SPDX-License-Identifier: GPL-3.0-or-later
"""Turn Chromium's ChromeOS pointers (Lottie JSON in chromium-cursors/) into a KDE cursor theme.

build.py calls build(). Only the Lottie features those files use are handled; anything else fails the build.
"""
import json
import math
import os
import shutil
import struct
from pathlib import Path

SOURCE = Path(__file__).parent / "chromium-cursors"
# file: (hotspot from Chromium's cursor_util.cc, cursor name, aliases). The hashes are old X11 names.
CURSORS = {
    "left_ptr": ((6, 4), "default", "arrow left_ptr top_left_arrow size-bdiag size-fdiag size-hor size-ver x-cursor "
                 "wayland-cursor center_ptr right_ptr draft"),
    "hand2": ((9, 3), "pointer", "hand1 hand2 pointing_hand 9d800788f1b08800ae810202380a0822 "
              "e29285e634086352946a0e7090d73106"),
    "xterm": ((12, 12), "text", "ibeam xterm"),
    "xterm_horiz": ((12, 12), "vertical-text", ""),
    "crosshair": ((12, 12), "crosshair", "cross tcross color-picker"),
    "cell": ((12, 12), "cell", "plus"),
    "help": ((4, 4), "help", "left_ptr_help question_arrow whats_this 5c6cd98b3f3ebcb1f9c7f1c204630408 "
             "d9ce0ab605698f320427677b458ad60b"),
    "context_menu": ((3, 4), "context-menu", ""),
    "alias": ((6, 4), "alias", "link dnd-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f "
              "a2a266d0498c3104214a47bd64ab0fc8"),
    "copy": ((8, 7), "copy", "dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 "
             "b66166c04f8c3109214a4fbd64a50fc8"),
    "nodrop": ((8, 7), "not-allowed", "no-drop dnd-no-drop circle crossed_circle forbidden "
               "03b6e0fcb3499374a867c041f52298f0"),
    "fleur": ((8, 4), "openhand", "grab"),
    "hand3": ((8, 5), "closedhand", "grabbing dnd-move dnd-none 4498f0e0c1937ffe01fd06f973665830 "
              "9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff"),
    "move": ((12, 12), "fleur", "move all-scroll size_all"),
    "sb_horizontal_double_arrow": ((12, 12), "size_hor", "e-resize w-resize ew-resize col-resize split_h h_double_arrow "
                                   "sb_h_double_arrow left_side right_side"),
    "sb_vertical_double_arrow": ((12, 12), "size_ver", "n-resize s-resize ns-resize row-resize split_v v_double_arrow "
                                 "sb_v_double_arrow top_side bottom_side 00008160000006810000408080010102"),
    "top_left_corner": ((12, 12), "size_fdiag", "nw-resize se-resize nwse-resize top_left_corner bottom_right_corner"),
    "top_right_corner": ((12, 13), "size_bdiag", "ne-resize sw-resize nesw-resize top_right_corner bottom_left_corner"),
    "zoom_in": ((10, 10), "zoom-in", ""),
    "zoom_out": ((10, 10), "zoom-out", ""),
}
WAIT = "watch"
PROGRESS = "half-busy left_ptr_watch 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd " \
           "3ecb610c1bf2410f44200f48c40d3599"
FRAMES = 24


def value(prop):
    assert not prop.get("a"), "animated property"
    return prop["k"]


def outline(shape):
    k = value(shape["ks"])
    at = list(zip(k["v"], k["i"], k["o"]))
    d = "M{:g} {:g}".format(*at[0][0])
    for (v, _, o), (w, i, _) in zip(at, at[1:] + at[:1] * k["c"]):
        d += "C{:g} {:g} {:g} {:g} {:g} {:g}".format(v[0] + o[0], v[1] + o[1], w[0] + i[0], w[1] + i[1], *w)
    return d + "Z" * k["c"]


def transform(tr):
    (px, py), (ax, ay), (sx, sy) = (value(tr[n])[:2] for n in "pas")
    return f"translate({px:g} {py:g}) scale({sx / 100:g} {sy / 100:g}) translate({-ax:g} {-ay:g})"


def draw(shapes, tint=None):
    """Lottie lists the topmost shape first, SVG last. `tint` replaces every colour."""
    out = []
    for group in reversed(shapes):
        assert group["ty"] == "gr", group["ty"]
        d, paints, tr = "", "", None
        for it in group["it"]:
            kind = it["ty"]
            if kind == "sh":
                d += outline(it)
            elif kind == "el":
                (x, y), (w, h) = value(it["p"]), value(it["s"])
                d += f"M{x - w / 2:g} {y:g}a{w / 2:g} {h / 2:g} 0 1 0 {w:g} 0a{w / 2:g} {h / 2:g} 0 1 0 {-w:g} 0Z"
            elif kind in ("fl", "st"):
                if kind == "st" and not value(it["w"]):
                    continue
                name = "fill" if kind == "fl" else "stroke"
                colour = tint or "#" + "".join(f"{round(c * 255):02x}" for c in value(it["c"])[:3])
                paints += f' {name}="{colour}" {name}-opacity="{value(it["o"]) / 100:g}"'
                if kind == "st":
                    paints += f' stroke-width="{value(it["w"]):g}" stroke-linecap="{("butt", "round")[it["lc"] - 1]}"'
            elif kind == "tr":
                tr = transform(it)
            else:  # merging paths only joins them into one, as done above; empty groups hold nothing
                assert kind == "mm" or kind == "gr" and [x["ty"] for x in it["it"]] == ["tr"], kind
        if "fill=" not in paints:
            paints += ' fill="none"'
        if d:
            out.append(f'<path transform="{tr}" d="{d}"{paints}/>')
    return "".join(out)


def svg(body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="25" height="25" viewBox="0 0 25 25"><defs>'
            '<filter id="s" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation=".5"/></filter></defs>'
            f'{body}</svg>\n')


def build(theme, accent, title):
    shapes = {f.stem: json.loads(f.read_text())["layers"][0]["shapes"] for f in SOURCE.glob("*.json")}
    svgs = theme / "cursors_scalable"

    def cursor(name, aliases, hotspot, frames):
        (svgs / name).mkdir(parents=True)
        meta = []
        for i, body in enumerate(frames):
            file = f"{name}-{i + 1:02}.svg" if len(frames) > 1 else f"{name}.svg"
            (svgs / name / file).write_text(svg(body))
            meta.append({"filename": file, "hotspot_x": hotspot[0], "hotspot_y": hotspot[1], "nominal_size": 24}
                        | ({"delay": 40} if len(frames) > 1 else {}))
        (svgs / name / "metadata.json").write_text(json.dumps(meta, indent=4) + "\n")
        for alias in aliases.split():
            (svgs / alias).symlink_to(name)

    def shadowed(file):  # Chromium's own drop shadow: 1px down, 20%
        return f'<g transform="translate(0 1)" opacity=".3" filter="url(#s)">{draw(shapes[file], "#000000")}</g>' \
               + draw(shapes[file])

    for file, (hotspot, name, aliases) in CURSORS.items():
        cursor(name, aliases, hotspot, [shadowed(file)])

    arc = draw(shapes["throbber"], accent)
    spin = [f'<g transform="rotate({360 * i / FRAMES:g}) scale(.88) translate(-5.758 -16.208)">{arc}</g>'
            for i in range(FRAMES)]
    cursor("wait", WAIT, (12, 12), [f'<g transform="translate(12.5 12.5)">{s}</g>' for s in spin])
    # ChromeOS has no "busy but usable" pointer, so this is its arrow with a small throbber.
    cursor("progress", PROGRESS, CURSORS["left_ptr"][0],
           [shadowed("left_ptr") + f'<g transform="translate(20 19.5) scale(.45)">{s}</g>' for s in spin])

    (theme / "index.theme").write_text(f"[Icon Theme]\nName={title}\nComment=ChromeOS pointers from Chromium\n"
                                       "Inherits=breeze_cursors\n")
    shutil.copy(SOURCE / "LICENSE", theme / "LICENSE")
    # KWin draws the SVGs; X11 and some GTK apps need bitmaps. Without PyQt6 those fall back to Breeze.
    try:
        bitmaps(svgs, theme / "cursors")
    except ImportError:
        print("PyQt6 with QtSvg not found: X11 apps will show Breeze cursors")


def bitmaps(svgs, out):
    """Xcursor files: a table of contents, then one header and ARGB image per size and frame."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtSvg import QSvgRenderer

    out.mkdir()
    for folder in sorted(svgs.iterdir()):
        if folder.is_symlink():
            (out / folder.name).symlink_to(folder.readlink())
            continue
        meta = json.loads((folder / "metadata.json").read_text())
        chunks = []
        for size in (24, 30, 36, 48, 60, 72):
            for m in meta:
                side, scale = math.ceil(25 * size / 24), size / 24
                img = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(0)
                painter = QPainter(img)
                painter.scale(25 * scale / side, 25 * scale / side)
                QSvgRenderer(str(folder / m["filename"])).render(painter)
                painter.end()
                head = struct.pack("<9I", 36, 0xfffd0002, size, 1, side, side, round(m["hotspot_x"] * scale),
                                   round(m["hotspot_y"] * scale), m.get("delay", 0))
                chunks.append((size, head + img.constBits().asstring(side * side * 4)))
        at, toc = 16 + 12 * len(chunks), b""
        for size, chunk in chunks:
            toc += struct.pack("<3I", 0xfffd0002, size, at)
            at += len(chunk)
        (out / folder.name).write_bytes(struct.pack("<4s3I", b"Xcur", 16, 0x10000, len(chunks)) + toc
                                        + b"".join(c for _, c in chunks))
