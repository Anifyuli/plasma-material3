#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks that need no Plasma session and change nothing outside a temporary folder: tests/check.py [NAME...]

Needs bash and kreadconfig6/kwriteconfig6. Without PyQt6, Fish or Zsh the checks for those are skipped, and say so.
"""
import json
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
    assert f'VERSION = "{version}"' in read("customize.py"), "the version in the window"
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
        for moving in ("", "Animated"):
            (share / f"wallpapers/Material3{suffix(name)}{moving}").mkdir(parents=True)
    for tool in ("plasma-apply-lookandfeel", "plasma-apply-wallpaperimage", "plasma-apply-desktoptheme", "dbus-send", "sudo", "pkexec", "dnf", "rpm"):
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
    if Path("/etc/plasmalogin.conf").exists():
        for mode, shown in (("auto", "day-night"), ("dark", "dark"), ("light", "light")):
            command(env, "--login", mode, "nord")
            assert f"Material3Nord /etc/plasmalogin.conf {shown} " in calls(), mode
    command(env, "--remove")
    css = (config / "gtk-3.0/gtk.css").read_text()
    assert "@import" not in css and "/* mine */" in css, css
    assert not list(config.glob("gtk-*/material-3*"))
    calls()


def customized():
    """A palette of one's own and another look go to the home folder, and the command can use them."""
    try:
        import PyQt6.QtSvg  # noqa: F401
    except ImportError:
        print("  PyQt6 with QtSvg is not installed: skipped")
        return
    from palettes import from_colour
    for seed in ("000000", "ffffff", "808080", "ffff00", "0000ff", "ff0000", "00ff88"):
        for tint in (0, .12, .3):
            PALETTES["mytest"] = ("Test", *from_colour(seed, tint))
            for mode in ("Dark", "Light"):
                build.check(f"#{seed}", mode, build.roles(scheme("mytest", mode)))
    colours = PALETTES.pop("mytest")[1:]
    env = packaged("baseline", "nord")
    home = Path(env["XDG_DATA_HOME"])
    file = Path(env["XDG_CONFIG_HOME"]) / "plasma-material3.json"
    file.parent.mkdir()

    def customize(*args, ok=True, **saved):
        file.write_text(json.dumps(saved))
        run = subprocess.run([sys.executable, ROOT / "customize.py", *args], env=env, capture_output=True, text=True)
        assert (run.returncode == 0) == ok, run.stderr
    bad = {"../evil": ["x", *colours], "myshort": ["x", "123456", colours[1]], "myok": ["Fine", *colours]}
    customize("palette", "../evil", ok=False, palettes=bad)
    customize("palette", "myshort", ok=False, palettes=bad)
    customize("palette", "myok", palettes=bad)
    assert command(env, "--list").split() == ["baseline", "nord", "myok"]
    for part in ("color-schemes/Material3MyokDark.colors", "icons/Material3MyokCursors/cursors/left_ptr",
                 "wallpapers/Material3Myok/contents/images_dark/3840x2160.png", "aurorae/themes/Material3MyokLight/close.svg",
                 "plasma/look-and-feel/com.anifyuli.material3myokdark.desktop/contents/previews/preview.png"):
        assert (home / part).exists(), part
    command(env, "--apply", "dark", "myok", "animated")  # it has no animated wallpaper
    done = calls()
    assert "com.anifyuli.material3myokdark.desktop" in done and f"{home}/wallpapers/Material3Myok\n" in done, done

    style, frame = home / "plasma/desktoptheme/Material3", home / "aurorae/themes/Material3NordDark"
    customize("look", "nord", look=dict(panel=20, title=48, popup="x", window_corner=999))
    for variant in ("", "translucent/"):  # Plasma takes the first while blur is off
        assert 'fill-opacity="0.2"' in (style / f"{variant}widgets/panel-background.svg").read_text(), variant
    assert "TitleEdgeTop=12" in (frame / "Material3NordDarkrc").read_text()
    # Without these Plasma takes its default theme instead.
    assert (style / "metadata.json").exists() and (frame / "metadata.desktop").exists()
    # Plasma still has to find the Global Theme's style afterwards, also where 1.9.0 to 1.9.2 had hidden it
    (TMP / "none").mkdir()
    (TMP / "none/plasmarc").write_text("[Theme]\nname=Material3\n")
    mine, tool = file.parent / "plasmarc", TMP / "bin/plasma-apply-desktoptheme"
    before = tool.read_text()
    tool.write_text(before + 'kwriteconfig6 --file plasmarc --group Theme --key name "$1"\n')
    for text in ("", "[Theme]\nname[$d]\n\n[Wallpapers]\nname=x\n"):
        mine.write_text(text)
        customize("look", "nord", look=dict(panel=30 if text else 25))
        assert "plasma-apply-desktoptheme Material3" in calls() and "[$d]" not in mine.read_text(), mine.read_text()
        assert subprocess.run(["kreadconfig6", "--file", "plasmarc", "--group", "Theme", "--key", "name"], env=env,
                              capture_output=True, text=True).stdout == "Material3\n"
        assert "name=Material3" not in mine.read_text() and ("name=x" in mine.read_text()) == bool(text)
    tool.write_text(before)
    mine.unlink()
    shutil.rmtree(TMP / "none")
    # The line around the panel, and only that: popups keep theirs
    customize("look", "nord", look=dict(panel_edge=0))
    assert 'fill-opacity="0.1"' not in (style / "widgets/panel-background.svg").read_text()
    assert 'fill-opacity="0.1"' in (style / "dialogs/background.svg").read_text()
    customize("look", "nord")
    assert not style.exists() and not frame.exists(), "the standard look leaves files behind"
    customize("forget", "myok")
    command(env, "--look", ok=False)  # without the package of the window
    gui = TMP / "share/plasma-material3-gui"
    gui.parent.mkdir(exist_ok=True)
    gui.symlink_to(ROOT)
    command(env, "--look", "panel=35", "blur=off", "animations=slow")
    shown = dict(line.split()[:2] for line in command(env, "--look").splitlines())
    assert (shown["panel"], shown["popup"], shown["blur"], shown["animations"]) == ("35", "88", "off", "slow"), shown
    for wrong in ("panel=101", "title=44", "panel", "nothing=1", "blur=maybe", "blur-strength=0", "accent=palette"):
        command(env, "--look", wrong, ok=False)
    assert json.loads(file.read_text())["look"]["panel"] == 35
    command(env, "--look", "standard")
    command(env, "--new", "Café Noir", "#E8467C", "20")
    command(env, "--edit", "mycafenoir", "dark.accent=00ff88")
    assert "#00ff88" in command(env, "--edit", "mycafenoir")
    for wrong in (["--new", "x", "red"], ["--new", "", "ffffff"], ["--edit", "nord"], ["--edit", "mycafenoir", "dark.x=ffffff"],
                  ["--edit", "mycafenoir", "light.bg=000000", "light.fg=000000", "light.view=ffffff"], ["--delete", "nord"]):
        command(env, *wrong, ok=False)
    command(env, "--delete", "mycafenoir")
    assert not [p for p in home.rglob("*") if p.is_file()] and command(env, "--list").split() == ["baseline", "nord"]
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
    bash = ('source "$1"; COMP_LINE="plasma-material3 ${*:2}"; COMP_POINT=${#COMP_LINE}; COMP_WORDS=(plasma-material3 "${@:2}"); COMP_CWORD=$((${#COMP_WORDS[@]} - 1));'
            '_plasma_material3; echo "${COMPREPLY[*]}"')

    def complete(*words):
        return subprocess.run(["bash", "-c", bash, "_", f"{script}.bash", *words], env=env, capture_output=True,
                              text=True, check=True).stdout.split()
    assert complete("--ap") == ["--apply"]
    assert complete("--apply", "dark", "n") == ["nord"]
    assert complete("--remove", "") == []
    assert complete("--look", "pa") == ["panel=", "panel-edge=", "panel-corner="]
    assert complete("--look", "blur=o") == ["on", "off"]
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
    for part in ("palettes.py", "build.py", "cursors.py", "customize.py"):
        shutil.copy(ROOT / part, gui)
    for part in ("chromium-cursors", "color-schemes"):
        shutil.copytree(ROOT / part, gui / part)
    (gui / "wallpaper").mkdir()
    shutil.copy(ROOT / "wallpaper/render.py", gui / "wallpaper")
    shutil.copytree(ROOT / "previews", gui / "previews", ignore=shutil.ignore_patterns("controls*", "palettes*"))
    test = r"""
import faulthandler, sys
faulthandler.dump_traceback_later(40, exit=True)  # say where, if it hangs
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
    while win.busy:
        app.processEvents()
win.mode.setCurrentIndex(2)
win.wallpaper.setCurrentIndex(1)
for box, flag in win.parts.items():
    box.setChecked(flag != "--login")
press("nord")
assert not warnings, warnings
press("dracula")  # dnf is a stand-in, so the package does not appear and applying it must say so
assert len(warnings) == 1 and "dracula" in warnings[0], warnings
import json, re
source = open(w.__file__).read()
texts = {json.loads(t) for t in re.findall(r'(?:\btr|heading|row|say)\(("[^"]*")', source)}
texts |= {json.loads(t) for t in re.findall(r'(?:icon_button|slider|link|self\.run)\([^"\n]*(?:"[a-z_-]+", )("[A-Z][^"]*")', source)}
texts |= {*w.MODES, *w.WALLPAPERS, *w.PARTS, *w.PANELS, *w.SPEEDS, *w.ROLES.values()}
assert texts <= set(w.INDONESIAN), texts - set(w.INDONESIAN)

# A palette of one's own, started from Gruvbox, whose colours are in files
def accept(editor):
    editor.name.setText("Café Noir")
    assert editor.save.isEnabled()
    editor.colours[0][w.KEYS.index("fg")] = editor.colours[0][w.KEYS.index("accent")] = "1d2021"
    editor.show_colours()  # made readable again
    editor.seed = "e8467c"
    editor.fill()
    assert editor.save.isEnabled()
    return 1
def wait():
    while win.busy:
        app.processEvents()
w.Editor.exec = accept
warnings.clear()
win.palettes.setCurrentRow(win.names.index("gruvbox"))
win.edit_palette()
wait()
assert not warnings and win.chosen() == "mycafenoir" in win.ready, (warnings, win.ready)
press("mycafenoir")
win.look["panel"].put(30)
win.strength.put(4)
win.blur.setChecked(False)
win.apply_look()
wait()
assert w.settings()["look"]["panel"] == 30
# What System Settings changes shows when the window is used again, but not over what was chosen here
def plasma(file, group, key, value):
    w.subprocess.run(["kwriteconfig6", "--file", file, "--group", group, "--key", key, value], check=True)
def back_to_it():
    app.sendEvent(win, w.QEvent(w.QEvent.Type.WindowActivate))
win.show_look()
plasma("kwinrc", "Effect-blur", "BlurStrength", "9")
plasma("kwinrc", "Plugins", "blurEnabled", "true")
plasma("kdeglobals", "KDE", "AnimationDurationFactor", "0.5")
plasma("kdeglobals", "KDE", "AutomaticLookAndFeel", "false")
plasma("kdeglobals", "General", "ColorScheme", "Material3NordLight")
plasma("kdeglobals", "General", "AccentColor", "1,2,3")
win.strength.put(2)
back_to_it()
assert win.plasma_values()["blur-strength"] == 2 and win.blur.isChecked() and win.speed.currentData() == "fast", win.plasma_values()
assert win.used == "nord" and win.mode.currentIndex() == 1 and not win.accent_row.isHidden(), (win.used, win.mode.currentIndex(), win.mode_before, w.accent_set())
plasma("kdeglobals", "General", "ColorScheme", "Material3NordDark")
plasma("kdeglobals", "General", "AccentColor", "")
back_to_it()
assert win.mode.currentIndex() == 2 and win.accent_row.isHidden()
# A click on a palette that is not installed gets its package at once, and shows how
import os
tool = os.path.join(os.environ["PATH"].split(":")[0], "pkexec")
before = open(tool).read()
with open(tool, "w") as file:
    file.write(before + 'echo "[ 3/12] Downloading"; /bin/sleep .3\n')
def choose(name):
    win.palettes.setCurrentRow(win.names.index(name))
    win.palettes.itemClicked.emit(win.palettes.currentItem())
win.show()
choose("nord")
assert not win.busy  # installed
choose("matcha")
assert win.busy and not win.log.isHidden() and not win.close()
while win.progress.maximum() != 12:
    app.processEvents()
assert win.progress.value() == 3 and "Downloading" in win.log.toPlainText()
wait()
assert win.status.text().startswith("Installed") and win.log.isHidden() and win.progress.isHidden(), win.status.text()
with open(tool, "w") as file:
    file.write("#!/bin/sh\nexit 126\n")
warnings.clear()
choose("kanagawa")
wait()
assert win.status.text() == "Cancelled." and not warnings, warnings
with open(tool, "w") as file:
    file.write(before)
# A click goes where it lands, every percent can be set, and typing works
slider = win.look["panel"]
win.sidebar.setCurrentRow(1)
win.show()
app.processEvents()
def click(part):
    at = w.QRectF(slider.rect()).center()
    at.setX(slider.width() * part)
    kind = w.QEvent.Type
    for event in (kind.MouseButtonPress, kind.MouseButtonRelease):
        app.sendEvent(slider, QMouseEvent(event, at, slider.mapToGlobal(at), w.Qt.MouseButton.LeftButton, w.Qt.MouseButton.LeftButton,
                                          w.Qt.KeyboardModifier.NoModifier))
    return slider.get()
from PyQt6.QtGui import QMouseEvent
assert [abs(click(x) - 100 * x) <= 6 for x in (.5, .3, .7, .1)] == [True] * 4 and click(0) == 0 and click(1) == 100, slider.get()
slider.number.setValue(37)
assert slider.get() == 37
win.look["title"].number.setValue(41)
assert win.look["title"].get() == win.look["title"].number.value() == 40
# The notes of the releases, from a file instead of GitHub
def news(text):
    with open(sys.argv[1] + "/releases", "w") as file:
        file.write(text)
    w.RELEASES = "file://" + sys.argv[1] + "/releases"
    dialog = w.News(win)
    while dialog.text.toPlainText() == "Loading…":
        app.processEvents()
    return dialog.text.toPlainText()
body = "**Fixed**\\n\\n- A thing\\n\\n![x](y.png)\\n\\n**Update**\\n\\nsudo"
text = news('[{"tag_name": "v%s", "published_at": "2027-01-02T03:04:05Z", "draft": false, "body": "%s"}]' % (w.VERSION, body))
assert "installed" in text and "A thing" in text and "sudo" not in text and "y.png" not in text, text
assert "could not be loaded" in news("nonsense") and "could not be loaded" in news('{"message": "limit"}')
win.sure = lambda *args: True
# An installed palette: its package goes, and what the look left of it in the home folder; not the one in use
left = w.customize.DATA / "aurorae/themes/Material3NordDark"
left.mkdir(parents=True, exist_ok=True)
# Each package manager by its own database, and none for what is not from a package
def system(*owns, suse=False):
    w.shutil.which = lambda tool: tool
    w.platform.freedesktop_os_release = lambda: {"ID_LIKE": "suse opensuse"} if suse else {"ID": "x"}
    w.subprocess.run = lambda command, **options: type("", (), {"returncode": int(command[0] not in owns)})
    return [" ".join(c or ["-"]) for c in (w.install_command("nord"), w.remove_command("nord"))]
real = w.shutil.which, w.platform.freedesktop_os_release, w.subprocess.run
n = "plasma-material3-nord"
assert system("rpm") == [f"pkexec dnf -y install {n}", f"pkexec dnf -y remove --no-autoremove {n}"]
assert system("rpm", suse=True) == [f"pkexec zypper --non-interactive install {n}", f"pkexec zypper --non-interactive remove {n}"]
assert system("dpkg-query") == [f"pkexec apt-get -y install {n}", f"pkexec apt-get -y remove {n}"]
assert system("pacman") == ["-", f"pkexec pacman -R --noconfirm {n}"]
assert system() == ["-", "-"]
win.used = None
win.palettes.setCurrentRow(win.names.index("nord"))
win.show_button()
assert win.delete.isHidden()  # from install.sh
w.shutil.which, w.platform.freedesktop_os_release, w.subprocess.run = real
win.used = "nord"
win.palettes.setCurrentRow(win.names.index("dracula"))
win.show_button()
assert win.delete.isHidden()  # not installed
win.palettes.setCurrentRow(win.names.index("nord"))
win.show_button()
assert not win.delete.isHidden() and not win.delete.isEnabled()
win.used = None
win.show_button()
assert win.delete.isEnabled()
win.delete.click()
wait()
assert not left.exists() and not warnings, warnings
left.mkdir()
(left / "close.svg").touch()
w.customize.forget("nord")
assert left.exists()  # a copy from install.sh
win.palettes.setCurrentRow(win.names.index("mycafenoir"))
win.used = None
win.delete_palette()
wait()
assert "mycafenoir" not in win.names and not w.own()
"""
    run = subprocess.run([sys.executable, "-c", test, gui], env=env, capture_output=True, text=True, timeout=80)
    assert run.returncode == 0, run.stderr
    done = calls()
    for wanted in ("com.anifyuli.material3norddark.desktop", "Material3NordAnimated",
                   "pkexec dnf -y install plasma-material3-dracula", "pkexec dnf -y install plasma-material3-matcha",
                   "pkexec dnf -y remove --no-autoremove plasma-material3-nord"):
        assert wanted in done, done
    assert (Path(env["XDG_CONFIG_HOME"]) / "gtk-3.0/material-3.css").exists()


try:
    for check in [c for c in (palettes, plasma_style, cli, customized, without_union, completion, window)
                  if not sys.argv[1:] or c.__name__ in sys.argv[1:]]:
        print(check.__name__)
        check()
    print("All checks passed.")
finally:
    shutil.rmtree(TMP)
