#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Add accent-coloured copies of Papirus's blue folders to this theme's icon theme, as Breeze has.

Usage: tools/accent-folders.py PAPIRUS_DIR MATERIAL_ICON_DIR COLORS_FILE     (install.sh runs it)
Papirus itself is not changed. Folders that papirus-folders switched to another colour are left alone.
"""
import re
import sys
from pathlib import Path

# directory -> sizes it serves; Papirus draws each of these separately
SIZES = {22: (19, 23), 24: (24, 31), 32: (32, 47), 48: (48, 63), 64: (64, 512)}
# KDE shortens names inside one theme before asking the next: a "network" icon here would also replace
# network-wireless, and "folder" would replace folder-red. So take only these names, and link every
# other folder-* to Papirus's own.
NAMES = re.compile(r"folder|inode-directory|user-(home|desktop)")
BLUE, BACK, GLYPH = "#5294e2", "#4877b1", "#1d344f"


def recolour(svg, accent):
    """Body in the accent colour; the darker back and the emblem become black laid over it."""
    def element(match):
        tag = match.group(0)
        paint = tag
        if BLUE in tag or BACK in tag:
            paint = re.sub(r"<(\w+)", r'<\1 class="ColorScheme-Accent"', tag, count=1)
            paint = paint.replace(BLUE, "currentColor").replace(BACK, "currentColor")
        if BACK in tag:
            paint += tag.replace(f"fill:{BACK}", "fill:#000000;fill-opacity:0.22")
        return re.sub(rf"(fill|stroke):{GLYPH}", r"\1:#000000;\1-opacity:0.6", paint)

    svg = re.sub(r"<(?:path|rect|circle|ellipse|polygon|g)\b[^>]*>", element, svg)
    style = f'<style id="current-color-scheme" type="text/css">.ColorScheme-Accent{{color:{accent};}}</style>'
    return re.sub(r"(<svg\b[^>]*>)", rf"\1{style}", svg, count=1)


def main(papirus, theme, colors):
    # What KDE paints them with; apps that do not recolour icons (GTK) show this value as is.
    r, g, b = re.search(r"(?s)\[Colors:Selection\]\n.*?\nBackgroundNormal=(\d+),(\d+),(\d+)",
                        Path(colors).read_text()).groups()
    accent = f"#{int(r):02x}{int(g):02x}{int(b):02x}"
    sections, made, names = [], 0, set()
    for size, (low, high) in SIZES.items():
        out = theme / f"places/{size}"
        for icon in sorted((papirus / f"{size}x{size}/places").glob("*.svg")):
            if not NAMES.match(icon.name) or not icon.exists():
                continue
            out.mkdir(parents=True, exist_ok=True)
            svg = icon.read_text()
            # folder-blue and friends promise a fixed colour.
            if BLUE not in svg or "-blue" in icon.name:
                (out / icon.name).symlink_to(icon)
                continue
            svg = recolour(svg, accent)
            assert not re.search(f"{BLUE}|{BACK}|{GLYPH}", svg), f"{icon}: blue left over"
            (out / icon.name).write_text(svg)
            made += 1
            names.add(icon.name)
        if out.exists():
            sections.append(f"\n[places/{size}]\nSize={size}\nMinSize={low}\nMaxSize={high}\n"
                            "Type=Scalable\nContext=Places\n")
    # At 16px these are line icons in the text colour. Keep them, or KDE would shrink the ones above.
    small = [papirus / "16x16/places" / n for n in sorted(names) if (papirus / "16x16/places" / n).exists()]
    if small:
        (theme / "places/16").mkdir(parents=True, exist_ok=True)
        for icon in small:
            (theme / "places/16" / icon.name).write_text(icon.read_text())
        sections.append("\n[places/16]\nSize=16\nMinSize=8\nMaxSize=18\nType=Scalable\nContext=Places\n")
    index = theme / "index.theme"
    text = index.read_text()
    dirs = "".join("," + s.split("]")[0].strip("\n[") for s in sections)
    index.write_text(re.sub(r"(?m)^(Directories=.*)$", rf"\1{dirs}", text) + "".join(sections))
    print(f"{theme.name}: {made} accent-coloured folder icons from {papirus.name}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
