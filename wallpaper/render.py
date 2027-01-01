#!/usr/bin/env python3
"""Draw the wallpaper package (needs PyQt6). Only rerun after changing colours or shapes."""
import json
import math
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPainterPath, QPolygonF, QTransform  # noqa: E402

app = QGuiApplication([])
pkg = Path(__file__).parent / "Material3"

# Flat shapes, no shadows or gradients. Where two shapes overlap, the overlap gets its own colour,
# named upper_lower.
ART = {
    "Dark": dict(sky="282828", blob="3f4a3a", moon="7c6f64", pill="3d6b66", pill_moon="24403f",
                 low="2f5350", hill="1d2021", hill_low="18302f", sun="d65d0e", sun_blob="a8531d", dot="d79921"),
    "Light": dict(sky="f2e5bc", blob="d5cf8f", moon="fbf1c7", pill="7daea3", pill_moon="427b76",
                  low="a5c5ae", hill="3c5a50", hill_low="2c443d", sun="e78a4e", sun_blob="d8703a", dot="d8a657"),
}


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


def draw(art, w, h):
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor("#" + art["sky"]))
    g = QPainter(img)
    g.setRenderHint(QPainter.RenderHint.Antialiasing)
    g.scale(h / 1000, h / 1000)          # 1000 units tall
    wide = w / h * 1000

    shapes = dict(
        blob=flower(wide * .10, 120, 430, 7, .055, .3),
        moon=circle(wide * .66, 400, 330),
        pill=pill(wide * .47, 500, 900, 270, -32),
        low=pill(wide * .80, 800, 760, 230, -32),
        hill=circle(wide * .97, 1130, 420),
        sun=circle(wide * .335, 215, 120),
        dot=circle(wide * .135, 800, 74))
    for name, path in shapes.items():
        g.fillPath(path, QColor("#" + art[name]))
        for other in shapes:
            if name + "_" + other in art:
                g.fillPath(path.intersected(shapes[other]), QColor("#" + art[name + "_" + other]))
    g.end()
    return img


for mode, folder in (("Light", "images"), ("Dark", "images_dark")):
    out = pkg / "contents" / folder
    out.mkdir(parents=True, exist_ok=True)
    for w, h in ((1920, 1080), (3840, 2160)):
        draw(ART[mode], w, h).save(str(out / f"{w}x{h}.png"))
(pkg / "metadata.json").write_text(json.dumps({"KPlugin": {
    "Id": "Material3", "Name": "Material 3", "License": "GPL-3.0-or-later",
    "Authors": [{"Name": "anifyuli"}]}}, indent=4) + "\n")
