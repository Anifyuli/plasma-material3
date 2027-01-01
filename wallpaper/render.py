#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw a palette's wallpaper package (needs PyQt6).

Usage: wallpaper/render.py PALETTE OUT_DIR        the still package
       wallpaper/render.py PALETTE OUT_DIR gif    the moving one, ...Animated (needs ffmpeg)
build.py runs it for every palette but Gruvbox, whose packages are kept here: for that one, rerun it by hand
with OUT_DIR wallpaper after changing colours or shapes.
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPainterPath, QPolygonF, QTransform  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent.parent))
from palettes import art, label, suffix  # noqa: E402

app = QGuiApplication([])
palette, moving = sys.argv[1], sys.argv[3:] == ["gif"]
pkg = Path(sys.argv[2]) / f"Material3{suffix(palette)}{'Animated' if moving else ''}"

# Flat shapes, no shadows or gradients. Where two shapes overlap, the overlap gets its own colour,
# named upper_lower. The colours are in palettes.py.

def circle(x, y, r):
    path = QPainterPath()
    path.addEllipse(QPointF(x, y), r, r)
    return path


def pill(x, y, length, thick, angle):
    path = QPainterPath()
    path.addRoundedRect(QRectF(-length / 2, -thick / 2, length, thick), thick / 2, thick / 2)
    return QTransform().translate(x, y).rotate(angle).map(path)


def flower(cx, cy, r, petals, depth, turn):
    path = QPainterPath()
    path.addPolygon(QPolygonF([
        QPointF(cx + r * (1 + depth * math.cos(petals * a)) * math.cos(a + turn),
                cy + r * (1 + depth * math.cos(petals * a)) * math.sin(a + turn))
        for a in (i * math.tau / 1440 for i in range(1440))]))
    path.closeSubpath()
    return path


def draw(art, w, h, t=0):
    """`t` is the position in the animation loop, 0 to 1; 0 is the still picture."""
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor("#" + art["sky"]))
    g = QPainter(img)
    g.setRenderHint(QPainter.RenderHint.Antialiasing)
    g.scale(h / 1000, h / 1000)          # 1000 units tall
    wide = w / h * 1000

    def sway(phase, reach):
        return reach * (math.sin(math.tau * (t + phase)) - math.sin(math.tau * phase))

    shapes = dict(
        blob=flower(wide * .10, 120, 430, 7, .055, .3 + math.tau / 7 * t),
        moon=circle(wide * .66 + sway(.1, 12), 400 + sway(.35, 16), 330),
        pill=pill(wide * .47 + sway(.5, 26), 500 - sway(.5, 16), 900, 270, -32),
        low=pill(wide * .80 + sway(0, 26), 800 - sway(0, 16), 760, 230, -32),
        hill=circle(wide * .97, 1130 + sway(.6, 14), 420),
        sun=circle(wide * .335 + sway(.2, 10), 215 + sway(.8, 22), 120),
        dot=circle(wide * .135 + sway(.7, 14), 800 + sway(.4, 26), 74))
    for name, path in shapes.items():
        g.fillPath(path, QColor("#" + art[name]))
        for other in shapes:
            if name + "_" + other in art:
                g.fillPath(path.intersected(shapes[other]), QColor("#" + art[name + "_" + other]))
    g.end()
    return img


def gif(art, out, w=1920, h=1080, seconds=10, fps=20):
    """Flat colours suit GIF: no dithering, and only what moved is stored per frame."""
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
         "-filter_complex", "split[a][b];[a]palettegen=max_colors=64:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
         "-loop", "0", str(out)], stdin=subprocess.PIPE)
    for n in range(seconds * fps):
        frame = draw(art, w, h, n / (seconds * fps))  # named, or its pixels are freed before they are read
        ffmpeg.stdin.write(frame.constBits().asstring(w * h * 4))
    ffmpeg.stdin.close()
    assert ffmpeg.wait() == 0, "ffmpeg failed"


for mode, folder in (("Light", "images"), ("Dark", "images_dark")):
    out = pkg / "contents" / folder
    out.mkdir(parents=True, exist_ok=True)
    if moving:
        gif(art(palette, mode), out / "1920x1080.gif")
        continue
    for w, h in ((1920, 1080), (3840, 2160)):
        draw(art(palette, mode), w, h).save(str(out / f"{w}x{h}.png"))
(pkg / "metadata.json").write_text(json.dumps({"KPlugin": {
    "Id": pkg.name, "Name": label(palette) + " (animated)" * moving, "License": "GPL-3.0-or-later",
    "Authors": [{"Name": "anifyuli"}]}}, indent=4) + "\n")
