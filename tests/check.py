#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks that need no Plasma session and change nothing outside a temporary folder: tests/check.py

Needs bash and kreadconfig6/kwriteconfig6. Without PyQt6, Fish or Zsh the checks for those are skipped, and say so.
"""
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import build  # noqa: E402
from palettes import PALETTES, scheme, suffix  # noqa: E402

TMP = Path(tempfile.mkdtemp())
SVG = "{http://www.w3.org/2000/svg}"


def read(path):
    return (ROOT / path).read_text()


def palettes():
    """Every palette is readable and listed everywhere."""
    for name in PALETTES:
        for mode in ("Dark", "Light"):
            build.check(name, mode, build.roles(scheme(name, mode)))
            assert (ROOT / f"previews/desktop-{name}-{mode.lower()}.png").exists(), f"no {mode} preview of {name}"
    names = set(PALETTES)
    assert set(re.search(r"^#   PALETTE +(.*)", read("install.sh"), re.M)[1].split()) == names, "install.sh"
    assert set(re.search(r"^_palettes=\((.*)\)", read("packaging/arch/PKGBUILD"), re.M)[1].split()) == names, "PKGBUILD"
    assert set(re.findall(r"^\| `(\w+)`", read("README.md"), re.M)) == names, "README.md"
    lines = re.findall(r"^%palette (\w+) (\w+) (\w+)$", read("packaging/plasma-material3.spec"), re.M)
    assert {n: (i, low) for n, i, low in lines} == {
        n: ("Material3" + suffix(n), ("Material3" + suffix(n)).lower()) for n in names}, "spec"
    control, dsc = read("packaging/debian/control"), read("packaging/obs/plasma-material3.dsc")
    packages = re.findall(r"^Package: (.+)", control, re.M)
    assert set(packages) == {"plasma-material3" + x for x in ("", "-gui", "-completion", *("-" + n for n in names))}, "Debian"
    assert re.search(r"^Binary: (.+)", dsc, re.M)[1].split(", ") == packages, "Debian's list of packages"
    assert re.search(r"^Build-Depends: .+", dsc, re.M)[0] in control, "Debian's build dependencies"
    version = re.search(r"^Version: +(.+)", read("packaging/plasma-material3.spec"), re.M)[1]
    assert f"Version: {version}-1\n" in dsc and f"-{version}.tar.gz\n" in dsc, "Debian's version"
    assert read("packaging/debian/changelog").startswith(f"plasma-material3 ({version}-1)"), "Debian's changelog"


def plasma_style():
    """The SVGs are complete, and the faults that were once in them are not back."""
    build.DIST = TMP / "dist"
    build.plasma_style()
    base = build.DIST / "plasma/desktoptheme/Material3"
    ids = {}
    for file in base.rglob("*.svg"):
        ids[str(file.relative_to(base))] = found = {e.get("id"): e for e in ET.parse(file).iter() if e.get("id")}
        for frame in {i.removesuffix("-topleft") for i in found if i.endswith("-topleft")}:
            for part in ("top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright"):
                assert f"{frame}-{part}" in found, f"{file.name}: {frame}-{part} is missing"
    panel = ids["widgets/panel-background.svg"]
    assert "thick-center" in panel, "the clock and tray would fill the panel"
    assert float(panel["thick-hint-left-margin"].get("width")) <= 4, "the tray highlight would cover its neighbours"
    assert "ColorScheme-Background" not in (base / "widgets/pager.svg").read_text().split("</style>")[1], \
        "the pager would flash while the desktop slides"
    switch = ids["widgets/switch.svg"]
    for handle in ("handle", "handle-active", "handle-hover", "handle-pressed"):
        circle = switch[handle].find(f".//{SVG}circle")
        assert float(circle.get("fill-opacity")) > .4, f"the switch would lose its {handle}"
    # A widget whose picture lacks an element shows nothing there.
    for name, wanted in dict(
            clock="ClockFace HourHand HourHandShadow MinuteHand MinuteHandShadow SecondHand SecondHandShadow HandCenterScrew",
            notes=" ".join(x + "-notes" for x in "white black red orange yellow green blue pink".split()),
            timer=" ".join(x + end for end in ("", "_1") for x in [*"0123456789", "separator"])).items():
        assert set(wanted.split()) <= set(ids[f"widgets/{name}.svg"]), name
    for hand in ("HourHand", "MinuteHand", "SecondHand"):
        box, shape = ids["widgets/clock.svg"][hand]
        r = float(shape.get("r", 0))
        left = float(shape.get("x", 0)) if not r else float(shape.get("cx")) - r
        right = left + float(shape.get("width", 2 * r))
        assert left >= 1 and right <= float(box.get("width")) - 1, f"{hand} would have jagged edges when turned"


# ---------------------------------------------------------------- the command, as a package installs it
def packaged(*names):
    """A stand-in for /usr/share with these palettes, and for the tools that would change the desktop."""
    share, home, tools = TMP / "share", TMP / "home", TMP / "bin"
    for folder in (share, home, tools):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
    (share / "plasma-material3/gtk").mkdir(parents=True)
    shutil.copy(ROOT / "install.sh", share / "plasma-material3")
    for css in (ROOT / "gtk").glob("*.css"):
        shutil.copy(css, share / "plasma-material3/gtk")
    for name in names:
        for mode in ("dark", "light"):
            (share / f"plasma/look-and-feel/com.anifyuli.material3{suffix(name).lower()}{mode}.desktop").mkdir(parents=True)
    for tool in ("plasma-apply-lookandfeel", "plasma-apply-wallpaperimage", "sudo", "pkexec", "dnf"):
        (tools / tool).write_text(f'#!/bin/sh\necho "{tool} $*" >> "{TMP}/calls"\n')
        (tools / tool).chmod(0o755)
    (tools / "sleep").symlink_to("/bin/true")
    (tools / "plasma-material3").symlink_to(share / "plasma-material3/install.sh")
    return dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"), XDG_DATA_HOME=str(home / ".local/share"),
                XDG_CONFIG_DIRS=str(TMP / "none"), PATH=f"{tools}:{os.environ['PATH']}", QT_QPA_PLATFORM="offscreen",
                DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent", LC_ALL="C.UTF-8")


def calls():
    file = TMP / "calls"
    text = file.read_text() if file.exists() else ""
    file.unlink(missing_ok=True)
    return text


def command(env, *args, ok=True):
    run = subprocess.run(["plasma-material3", *args], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    assert (run.returncode == 0) == ok, f"{args}: {run.stdout}{run.stderr}"
    return run.stdout


def answer(env, text, *args):
    """Run the command in a terminal and type `text`, a line for each question."""
    pid, fd = pty.fork()
    if pid == 0:
        os.execvpe("plasma-material3", ["plasma-material3", *args], env)
    out, lines = b"", text.splitlines(True)
    while select.select([fd], [], [], 10)[0]:
        try:
            data = os.read(fd, 4096)
        except OSError:
            break
        if not data:
            break
        out += data
        if out.rstrip().endswith(b"]:"):
            os.write(fd, (lines.pop(0) if lines else "\x04").encode())
    os.waitpid(pid, 0)
    return out.decode()


def cli():
    env = packaged("baseline", "gruvbox", "nord")
    config = Path(env["XDG_CONFIG_HOME"])
    assert command(env, "--list").split() == ["baseline", "gruvbox", "nord"]
    assert set(command(env, "--list", "all").split()) == set(PALETTES)
    command(env, "--apply", "nonsense", ok=False)
    command(env, "--apply", "auto", "dracula", ok=False)  # not installed
    assert not calls()

    for typed, wanted in (("3\n", "nord"), ("gruvbox\n", ""), ("\n", "baseline"), ("9\nnonsense\n1\n", "baseline")):
        answer(env, typed, "--apply", "dark")
        done = calls()
        assert f"-a com.anifyuli.material3{wanted}dark.desktop" in done, (typed, done)
    command(env, "--apply", "light", "nord", "animated")
    assert "wallpapers/Material3NordAnimated" in calls()
    command(env, "--apply", "light", "nord", "keep")
    assert "wallpaperimage" not in calls()

    for version in ("3.0", "4.0"):  # without these the window buttons of GTK applications disappear
        folder = config / f"gtk-{version}"
        assert "material-3-buttons.css" in (folder / "gtk.css").read_text()
        (folder / "gtk.css").write_text((folder / "gtk.css").read_text() + "\n/* mine */\n")
        assert not (folder / "material-3.css").exists()
    command(env, "--gtk")
    command(env, "--gtk")
    css = (config / "gtk-3.0/gtk.css").read_text()
    assert css.count("@import") == 2 and "/* mine */" in css, css
    command(env, "--remove")
    css = (config / "gtk-3.0/gtk.css").read_text()
    assert "@import" not in css and "/* mine */" in css, css
    assert not list(config.glob("gtk-*/material-3*"))
    calls()


def without_union():
    env = packaged("baseline")
    env["XDG_DATA_DIRS"] = str(TMP / "none")
    script = TMP / "share/plasma-material3/install.sh"
    text = script.read_text()
    assert text.count('"${dirs[@]}" /usr/share; do\n    for css') == 1
    script.write_text(text.replace('"${dirs[@]}" /usr/share; do\n    for css', '"${dirs[@]}"; do\n    for css'))
    command(env, "--apply", "dark")
    settings = Path(env["XDG_CONFIG_HOME"]) / "kdeglobals"
    assert not settings.exists() or "unionStyle" not in settings.read_text()
    assert "material3baselinedark" in calls()


def completion():
    env = packaged("baseline", "nord")
    script = ROOT / "completions/plasma-material3"
    bash = ('source "$1"; COMP_WORDS=(plasma-material3 "${@:2}"); COMP_CWORD=$((${#COMP_WORDS[@]} - 1));'
            '_plasma_material3; echo "${COMPREPLY[*]}"')

    def complete(*words):
        return subprocess.run(["bash", "-c", bash, "_", f"{script}.bash", *words], env=env, capture_output=True,
                              text=True, check=True).stdout.split()
    assert complete("--ap") == ["--apply"]
    assert complete("--apply", "dark", "n") == ["nord"]
    assert complete("--remove", "") == []
    if shutil.which("fish"):
        out = subprocess.run(["fish", "-N", "-c", f"source {script}.fish; complete -C 'plasma-material3 --apply dark n'"],
                             env=env, capture_output=True, text=True).stdout
        assert out.split()[:1] == ["nord"], out
    else:
        print("  Fish is not installed: skipped")
    if shutil.which("zsh"):
        subprocess.run(["zsh", "-n", ROOT / "completions/_plasma-material3"], check=True)
    else:
        print("  Zsh is not installed: skipped")


def window():
    """Press the buttons of the window; its commands go to the stand-ins."""
    try:
        import PyQt6.QtWidgets  # noqa: F401
    except ImportError:
        print("  PyQt6 is not installed: skipped")
        return
    env = packaged("baseline", "nord")
    gui = TMP / "gui"
    gui.mkdir()
    shutil.copy(ROOT / "gui/plasma-material3-gui", gui / "window.py")
    shutil.copy(ROOT / "palettes.py", gui)
    shutil.copytree(ROOT / "previews", gui / "previews", ignore=shutil.ignore_patterns("controls*", "palettes*"))
    test = """
import sys
sys.path.insert(0, sys.argv[1])
import window as w
app = w.QApplication([])
warnings = []
w.QMessageBox.warning = lambda *args: warnings.append(args[2])
win = w.Window()
assert win.ready == ["baseline", "nord"] and len(win.names) == len(w.PALETTES), win.names
assert not any(win.palettes.item(i).icon().isNull() for i in range(len(win.names)))
def press(name):
    win.palettes.setCurrentRow(win.names.index(name))
    win.button.click()
    while not win.isEnabled():
        app.processEvents()
win.mode.setCurrentIndex(2)
win.wallpaper.setCurrentIndex(1)
for box, flag in win.parts.items():
    box.setChecked(flag != "--login")
press("nord")
assert not warnings, warnings
press("dracula")  # dnf is a stand-in, so the package does not appear and applying it must say so
assert len(warnings) == 1 and "dracula" in warnings[0], warnings
assert all(w.INDONESIAN.get(text) for text in [*w.MODES, *w.WALLPAPERS, *w.PARTS])
"""
    run = subprocess.run([sys.executable, "-c", test, gui], env=env, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    done = calls()
    for wanted in ("com.anifyuli.material3norddark.desktop", "Material3NordAnimated",
                   "pkexec dnf -y install plasma-material3-dracula"):
        assert wanted in done, done
    assert (Path(env["XDG_CONFIG_HOME"]) / "gtk-3.0/material-3.css").exists()


try:
    for check in (palettes, plasma_style, cli, without_union, completion, window):
        print(check.__name__)
        check()
    print("All checks passed.")
finally:
    shutil.rmtree(TMP)
