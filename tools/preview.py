#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Render the built theme offscreen, without touching the live session.

Usage: [PALETTE=nord] tools/preview.py dark|light out.png [menu.png]     (needs PyQt6 and plasma-union)
       QT=5 tools/preview.py ...     (needs PyQt5 and the plugin of qt5/)
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

mode, out = sys.argv[1].capitalize(), sys.argv[2]
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from palettes import suffix  # noqa: E402

name = "Material3" + suffix(os.environ.get("PALETTE", "baseline"))
dist = Path(__file__).resolve().parent.parent / "dist"
tmp = tempfile.mkdtemp()
shutil.copy(dist / f"color-schemes/{name}{mode}.colors", f"{tmp}/kdeglobals")
with open(f"{tmp}/kdeglobals", "a") as f:
    f.write("\n[Icons]\nTheme=%s\n" % ("breeze-dark" if mode == "Dark" else "breeze"))
os.environ.update(
    XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp + "/cache", XDG_DATA_HOME=tmp + "/data", XDG_CURRENT_DESKTOP="KDE", KDE_FULL_SESSION="true",
    XDG_DATA_DIRS=f"{dist}:/usr/local/share:/usr/share", QT_QPA_PLATFORM="offscreen", QT_QPA_PLATFORMTHEME="kde",
    UNION_STYLE_NAME="material-3", UNION_DISABLE_STYLE_CACHE="1", UNION_FORCE_PLATFORM="plasma")

if os.environ.get("QT") == "5":  # the plugin of qt5/
    from PyQt5.QtCore import Qt  # noqa: E402  (environment must be set first)
    from PyQt5.QtGui import QIcon  # noqa: E402
    from PyQt5.QtWidgets import *  # noqa: E402,F403
else:
    from PyQt6.QtCore import Qt  # noqa: E402
    from PyQt6.QtGui import QIcon  # noqa: E402
    from PyQt6.QtWidgets import *  # noqa: E402,F403

app = QApplication(["preview"])
style = QStyleFactory.create("Union")
assert style, "Union style plugin not found"
app.setStyle(style)
QIcon.setThemeName("breeze-dark" if mode == "Dark" else "breeze")

win = QMainWindow()
bar = win.addToolBar("main")
for icon, text in (("go-previous", "Back"), ("document-new", "New"), ("edit-find", "Find")):
    bar.addAction(QIcon.fromTheme(icon), text)
bar.addSeparator()
bar.addAction("Text action")
menu = win.menuBar().addMenu("File")
menu.addAction(QIcon.fromTheme("document-open"), "Open")
menu.addSeparator()
menu.addAction("Quit")
win.menuBar().addMenu("Edit")

tabs = QTabWidget()
page = QWidget()
grid = QGridLayout(page)
grid.setSpacing(12)


def box(layout, *widgets):
    for w in widgets:
        layout.addWidget(w)
    return layout


off, chk, flat = QPushButton("Disabled"), QPushButton("Checked"), QPushButton("Flat")
off.setEnabled(False)
chk.setCheckable(True)
chk.setChecked(True)
flat.setFlat(True)
grid.addLayout(box(QHBoxLayout(), QPushButton("Button"), QPushButton(QIcon.fromTheme("document-save"), "Save"),
                   chk, flat, off), 0, 0, 1, 2)

checks = [QCheckBox("Unchecked"), QCheckBox("Checked"), QCheckBox("Partial"),
          QRadioButton("Radio"), QRadioButton("Selected")]
checks[1].setChecked(True)
checks[2].setTristate(True)
checks[2].setCheckState(Qt.CheckState.PartiallyChecked)
checks[4].setChecked(True)
grid.addLayout(box(QHBoxLayout(), *checks), 1, 0, 1, 2)

line, combo, spin, edit = QLineEdit("Text field"), QComboBox(), QSpinBox(), QComboBox()
combo.addItems(["Combo box", "Two"])
edit.addItems(["Editable"])
edit.setEditable(True)
empty = QLineEdit()
empty.setPlaceholderText("Placeholder")
grid.addLayout(box(QVBoxLayout(), line, empty, combo, edit, spin), 2, 0)

items = QListWidget()
items.addItems(["First item", "Selected item", "Third item", *map(str, range(20))])
items.setCurrentRow(1)
grid.addWidget(items, 2, 1)

slider, prog = QSlider(Qt.Orientation.Horizontal), QProgressBar()
slider.setValue(45)
prog.setValue(int(os.environ.get("PROGRESS", 60)))
group = QGroupBox("Group")
box(QVBoxLayout(group), slider, QLabel("Label above progress"), prog, QLabel("Label below progress"))
grid.addWidget(group, 3, 0, 1, 2)
tabs.addTab(page, "Controls")
tabs.addTab(QWidget(), "Second")
tabs.addTab(QWidget(), "Third")
win.setCentralWidget(tabs)
win.resize(760, 620)
win.show()
app.processEvents()
win.grab().save(out)
if len(sys.argv) > 3:  # optional third path: the File menu on its own
    menu.popup(win.pos())
    app.processEvents()
    menu.grab().save(sys.argv[3])
shutil.rmtree(tmp, ignore_errors=True)
os._exit(0)
