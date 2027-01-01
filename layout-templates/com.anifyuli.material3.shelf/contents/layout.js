// SPDX-License-Identifier: GPL-3.0-or-later
// ChromeOS's shelf: launcher and desks at the left, apps centred, date, status icons and time at the right.
var panel = new Panel
panel.location = "bottom"
panel.height = 2 * Math.ceil(gridUnit * 2.9 / 2)
panel.floating = false

var launcher = panel.addWidget("org.kde.plasma.kickoff")
launcher.currentConfigGroup = ["General"]
launcher.writeConfig("icon", "start-here-kde-plasma")  // install.sh puts the distro's logo here
panel.addWidget("org.kde.plasma.pager")  // hides itself while there is only one virtual desktop
panel.addWidget("org.kde.plasma.panelspacer")
panel.addWidget("org.kde.plasma.icontasks")
panel.addWidget("org.kde.plasma.panelspacer")
panel.addWidget("org.kde.plasma.systemtray")
var clock = panel.addWidget("org.kde.plasma.digitalclock")
clock.currentConfigGroup = ["Appearance"]
clock.writeConfig("dateDisplayFormat", "BesideTime")  // one line, as on ChromeOS
clock.writeConfig("dateFormat", "custom")
clock.writeConfig("customDateFormat", "d MMM")
clock.writeConfig("autoFontAndSize", false)  // on one line the automatic size fills the whole panel
clock.writeConfig("fontSize", 11)
clock.writeConfig("fontWeight", 500)
