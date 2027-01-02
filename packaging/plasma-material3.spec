# SPDX-License-Identifier: GPL-3.0-or-later
Name:           plasma-material3
Version:        1.9.6
Release:        1%{?dist}
Summary:        Material 3 theme for KDE Plasma 6
# The cursors come from Chromium, the accent-coloured folders from Papirus.
License:        GPL-3.0-or-later AND BSD-3-Clause AND GPL-3.0-only
URL:            https://github.com/Anifyuli/plasma-material3
Source0:        %{name}-%{version}.tar.gz
# Only -qt5 is compiled. This package cannot be noarch beside it, the other ones are.

BuildRequires:  bash
BuildRequires:  cmake >= 3.16
BuildRequires:  gcc-c++
BuildRequires:  cmake(KF5ConfigWidgets)
BuildRequires:  cmake(Qt5Widgets) >= 5.15
BuildRequires:  findutils
BuildRequires:  python3
BuildRequires:  papirus-icon-theme
%if 0%{?suse_version}
Group:          System/GUI/KDE
BuildRequires:  fdupes
BuildRequires:  ffmpeg-8
BuildRequires:  python3-PyQt6
BuildRequires:  union6
Requires:       aurorae6
Requires:       kf6-kconfig
Requires:       plasma6-workspace
Recommends:     union6
Recommends:     gtk3-metatheme-breeze6
Recommends:     gtk4-metatheme-breeze6
Recommends:     kde-gtk-config6
%else
BuildRequires:  plasma-union
BuildRequires:  python3-pyqt6
BuildRequires:  system-logos
BuildRequires:  /usr/bin/ffmpeg
Requires:       aurorae
Requires:       kf6-kconfig
Recommends:     plasma-union
Requires:       plasma-workspace
Recommends:     breeze-gtk-gtk3
Recommends:     breeze-gtk-gtk4
Recommends:     kde-gtk-config
%endif
# Most folder icons link into it; without it KDE falls back to Breeze.
Recommends:     papirus-icon-theme
# The colours: each palette is a package of its own, and at least one is needed.
Recommends:     %{name}-baseline
Requires:       %{name}-completion = %{version}-%{release}

%description
Light and dark Global Themes in the style of Material 3 and ChromeOS. This
package has what all palettes share: application style for Union, Plasma style,
icons, a ChromeOS-like panel layout and the plasma-material3 command. The
palettes, each with its own wallpaper, are in %{name}-baseline,
%{name}-nord and so on.

Run "plasma-material3 --apply" to switch to it, and "plasma-material3 --gtk"
to style GTK applications as well.

%package gui
Summary:        Window for choosing the colours and mode of the Material 3 theme
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
%if 0%{?suse_version}
Group:          System/GUI/KDE
Requires:       python3-PyQt6
%else
# Not only -base: cursors need QtSvg.
Requires:       python3-pyqt6
%endif
# Animated wallpapers of palettes made in the window
Recommends:     /usr/bin/ffmpeg

%description gui
Material 3 Theme shows the installed palettes with a preview of each, and
applies the chosen one to Plasma and, if wanted, to GTK applications, the lock
screen and the login screen. It also makes palettes of your own, and changes how
see-through and how round panels, popups and windows are.

%package completion
Summary:        Completion of plasma-material3 in Bash, Fish and Zsh
BuildArch:      noarch
%{?suse_version:Group:          System/Shells}

%description completion
Completes the options of the plasma-material3 command, and the names of the
installed palettes, in Bash, Fish and Zsh.

%package qt5
Summary:        Material 3 style for Qt5 applications
Requires:       %{name} = %{version}-%{release}
%if 0%{?suse_version}
Group:          System/GUI/KDE
Requires:       breeze6-style-qt5
Requires:       plasma6-integration-plugin-qt5
%else
Requires:       plasma-breeze-qt5
Requires:       plasma-integration-qt5
%endif

%description qt5
Plasma Union, which gives applications the shapes of Material 3, exists for Qt6
only. This plugin does the same for applications that still use Qt5. They pick
it up by themselves while the theme is active.

# %%palette NAME ID LOWERCASE_ID
%define palette() %{expand:
%package %1
Summary:        Material 3 theme for KDE Plasma 6: %1 colours
BuildArch:      noarch
%{?suse_version:Group:          System/GUI/KDE}
Requires:       %{name} = %{version}-%{release}

%description %1
Light and dark Global Themes, window decoration, cursors, Konsole colours and
wallpapers of the Material 3 theme in %1 colours.
Apply it with "plasma-material3 --apply auto %1".

%files %1
%dir %{_datadir}/color-schemes
%{_datadir}/color-schemes/%{2}Dark.colors
%{_datadir}/color-schemes/%{2}Light.colors
%dir %{_datadir}/konsole
%{_datadir}/konsole/%{2}Dark.colorscheme
%{_datadir}/konsole/%{2}Light.colorscheme
%dir %{_datadir}/plasma/look-and-feel
%{_datadir}/plasma/look-and-feel/com.anifyuli.%{3}dark.desktop/
%{_datadir}/plasma/look-and-feel/com.anifyuli.%{3}light.desktop/
%dir %{_datadir}/aurorae
%dir %{_datadir}/aurorae/themes
%{_datadir}/aurorae/themes/%{2}Dark/
%{_datadir}/aurorae/themes/%{2}Light/
%{_datadir}/icons/%{2}Cursors/
%dir %{_datadir}/wallpapers
%{_datadir}/wallpapers/%2/
%{_datadir}/wallpapers/%{2}Animated/
}

%prep
%autosetup

%build
# install.sh builds the theme and puts it in place in one go, below.
cmake -S qt5 -B qt5/build -DCMAKE_BUILD_TYPE=None -DCMAKE_INSTALL_PREFIX=%{_prefix} \
    -DCMAKE_INSTALL_LIBDIR=%{_lib} -DCMAKE_CXX_FLAGS="%{optflags}"
cmake --build qt5/build %{?_smp_mflags}

%install
export HOME="$PWD/home" QT_QPA_PLATFORM=offscreen
mkdir -p "$HOME"
XDG_DATA_HOME=%{buildroot}%{_datadir} ./install.sh all
DESTDIR=%{buildroot} cmake --install qt5/build
install -Dpm755 install.sh %{buildroot}%{_datadir}/%{name}/install.sh
install -Dpm644 -t %{buildroot}%{_datadir}/%{name}/gtk gtk/*.css
sed -i '1s|.*|#!/usr/bin/bash|' %{buildroot}%{_datadir}/%{name}/install.sh
mkdir -p %{buildroot}%{_bindir}
ln -s ../share/%{name}/install.sh %{buildroot}%{_bindir}/%{name}
install -Dpm755 gui/%{name}-gui %{buildroot}%{_datadir}/%{name}-gui/%{name}-gui
install -pm644 -t %{buildroot}%{_datadir}/%{name}-gui palettes.py build.py cursors.py customize.py
install -Dpm644 -t %{buildroot}%{_datadir}/%{name}-gui/chromium-cursors chromium-cursors/*
install -Dpm644 -t %{buildroot}%{_datadir}/%{name}-gui/wallpaper wallpaper/render.py
install -Dpm644 -t %{buildroot}%{_datadir}/%{name}-gui/color-schemes color-schemes/*.colors
install -Dpm644 -t %{buildroot}%{_datadir}/%{name}-gui/previews previews/desktop-*.png
ln -s ../share/%{name}-gui/%{name}-gui %{buildroot}%{_bindir}/%{name}-gui
install -Dpm644 gui/com.anifyuli.material3.desktop %{buildroot}%{_datadir}/applications/com.anifyuli.material3.desktop
install -Dpm644 -t %{buildroot}%{_datadir}/icons/hicolor/scalable/apps gui/com.anifyuli.material3.svg
install -Dpm644 completions/%{name}.bash %{buildroot}%{_datadir}/bash-completion/completions/%{name}
install -Dpm644 completions/%{name}.fish %{buildroot}%{_datadir}/fish/vendor_completions.d/%{name}.fish
install -Dpm644 completions/_%{name} %{buildroot}%{_datadir}/zsh/site-functions/_%{name}
%if 0%{?suse_version}
for d in %{buildroot}%{_datadir}/icons/*/; do  # one at a time: links must not cross packages
%fdupes -s "$d"
done
%endif

%check
# X11 cursors need PyQt6 at build time; without it they silently fall back to Breeze.
test -s %{buildroot}%{_datadir}/icons/Material3Cursors/cursors/left_ptr
grep -q '^Inherits=Papirus' %{buildroot}%{_datadir}/icons/Material3Light/index.theme
! grep -rIl "%{buildroot}" %{buildroot}

%files
%license LICENSE
%doc README.md
%{_bindir}/%{name}
%{_datadir}/%{name}/
%dir %{_datadir}/plasma
%dir %{_datadir}/plasma/desktoptheme
%{_datadir}/plasma/desktoptheme/Material3/
%dir %{_datadir}/plasma/layout-templates
%{_datadir}/plasma/layout-templates/com.anifyuli.material3.shelf/
%{_datadir}/icons/Material3Dark/
%{_datadir}/icons/Material3Light/
%dir %{_datadir}/union
%dir %{_datadir}/union/styles
%{_datadir}/union/styles/material-3/

%files gui
%{_bindir}/%{name}-gui
%{_datadir}/%{name}-gui/
%{_datadir}/applications/com.anifyuli.material3.desktop
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps
%{_datadir}/icons/hicolor/scalable/apps/com.anifyuli.material3.svg

%files completion
%dir %{_datadir}/bash-completion
%dir %{_datadir}/bash-completion/completions
%{_datadir}/bash-completion/completions/%{name}
%dir %{_datadir}/fish
%dir %{_datadir}/fish/vendor_completions.d
%{_datadir}/fish/vendor_completions.d/%{name}.fish
%dir %{_datadir}/zsh
%dir %{_datadir}/zsh/site-functions
%{_datadir}/zsh/site-functions/_%{name}

%files qt5
%license LICENSE
%dir %{_libdir}/qt5/plugins/styles
%{_libdir}/qt5/plugins/styles/libmaterial3qt5.so

%palette gruvbox Material3 material3
%palette baseline Material3Baseline material3baseline
%palette catppuccin Material3Catppuccin material3catppuccin
%palette nord Material3Nord material3nord
%palette tokyonight Material3Tokyonight material3tokyonight
%palette kanagawa Material3Kanagawa material3kanagawa
%palette rosepine Material3Rosepine material3rosepine
%palette onedark Material3Onedark material3onedark
%palette synthwave Material3Synthwave material3synthwave
%palette dracula Material3Dracula material3dracula
%palette ristretto Material3Ristretto material3ristretto
%palette pipboy Material3Pipboy material3pipboy
%palette matcha Material3Matcha material3matcha
%palette nightowl Material3Nightowl material3nightowl

%changelog
* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.9.6-1
- The light line around the panel can be made weaker or removed

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.9.5-1
- The colours of the login screen follow the palette, and day and night
- Titles of table columns in GTK applications are straight again

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.9.4-1
- The login screen wallpaper follows day and night, or the chosen mode

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.9.3-1
- Plasma keeps the theme's style after a restart when the look has been changed

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.9.2-1
- The window can remove installed palettes again

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.9.1-1
- The opacity of the panel is exactly what is set, also without blur
- Sliders go to the point that is clicked, and have a box to type the number in
- The window shows the notes of the releases itself
- A click on a palette that is not installed installs it, and shows the progress

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.9.0-1
- The window makes palettes of your own, from one colour or colour by colour
- It changes the opacity and corners of panels and popups, and the corners and title bars of windows
- It has Plasma's settings for floating panels, blur and animations too, and a page about the theme
- The command does the same with --look, --new, --edit and --delete

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.8.2-1
- Do not cut off the text of narrow combo boxes in Qt5 applications

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.8.1-1
- Keep the text of combo boxes in Qt5 applications off the arrow

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.8.0-1
- New package plasma-material3-qt5: Material 3 shapes in Qt5 applications

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.7.3-1
- Smoother hands on the analog clock when they are tilted

* Sat Jan 02 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.7.2-1
- Support the folder layout of Union 6.7
- Sharper hands on the analog clock
- The window can install palettes with apt

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.7.1-1
- Smooth the jagged hands of the analog clock
- Do not cut off the small buttons on desktop icons at fractional scales

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.7.0-1
- Draw the analog clock, notes, timer and the buttons on desktop icons in Material style
- Mark the current item in menus, tabs and the tray in a much stronger accent

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.6.1-1
- Mark the current item in menus, tabs and the tray clearly in the accent colour

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.6.0-1
- Add the Matcha and Night Owl palettes

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.5.0-1
- The window installs palettes, sets animated wallpapers and goes back to Breeze; also in Indonesian
- Plasma Union is optional; without it applications keep the shapes of Breeze
- Choose the wallpaper in the command too: still, animated or keep
- No more light corners at the bottom of popups that touch the panel
- Keep the window buttons of GTK 3 applications when only the theme is applied

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.4.0-1
- Add a window for choosing the palette, in plasma-material3-gui
- Add completion for Bash, Fish and Zsh, in plasma-material3-completion
- Keep the highlight in the system tray from covering the icons next to it
- Draw switches in Plasma like those in applications
- No more white corners in the pager while the desktop slides

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.3.0-1
- Add the Pip-Boy palette; Baseline is the default now
- Ask for the palette when applying the theme
- Animated wallpapers in 4K too, and smaller ones in 1080p
- Add plasma-material3 --full, which applies every part of the theme

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.2.0-1
- Tonal capsule buttons in notifications, popups and the lock screen

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.1.1-1
- Keep the clock and tray from filling the height of the panel

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.1.0-1
- Ten more palettes, each in a package with its own wallpaper
- ChromeOS-like panel as a layout template

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.0.0-2
- Make Papirus optional

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.0.0-1
- First package
