# SPDX-License-Identifier: GPL-3.0-or-later
"""The sample window in previews/desktop-*.png."""
from PyQt6.QtWidgets import QApplication, QMainWindow, QTabWidget, QTextEdit

app = QApplication(["window"])
win = QMainWindow()
win.setWindowTitle("Material window")
win.menuBar().addMenu("File")
tabs = QTabWidget()
tabs.addTab(QTextEdit("Hello"), "One")
tabs.addTab(QTextEdit(), "Two")
win.setCentralWidget(tabs)
win.resize(520, 320)
win.show()
app.exec()
