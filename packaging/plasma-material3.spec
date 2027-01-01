# SPDX-License-Identifier: GPL-3.0-or-later
Name:           plasma-material3
Version:        1.0.0
Release:        2%{?dist}
Summary:        Material 3 theme for KDE Plasma 6
# The cursors come from Chromium, the accent-coloured folders from Papirus.
License:        GPL-3.0-or-later AND BSD-3-Clause AND GPL-3.0-only
URL:            https://github.com/Anifyuli/plasma-material3
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  bash
BuildRequires:  findutils
BuildRequires:  python3
BuildRequires:  papirus-icon-theme
%if 0%{?suse_version}
Group:          System/GUI/KDE
BuildRequires:  fdupes
BuildRequires:  python3-PyQt6
BuildRequires:  union6
Requires:       aurorae6
Requires:       kf6-kconfig
Requires:       plasma6-workspace
Requires:       union6
Recommends:     gtk3-metatheme-breeze6
Recommends:     gtk4-metatheme-breeze6
Recommends:     kde-gtk-config6
%else
BuildRequires:  plasma-union
BuildRequires:  python3-pyqt6
BuildRequires:  system-logos
Requires:       aurorae
Requires:       kf6-kconfig
Requires:       plasma-union
Requires:       plasma-workspace
Recommends:     breeze-gtk-gtk3
Recommends:     breeze-gtk-gtk4
Recommends:     kde-gtk-config
%endif
# Most folder icons link into it; without it KDE falls back to Breeze.
Recommends:     papirus-icon-theme

%description
Light and dark Global Themes in the style of Material 3 and ChromeOS with a
Gruvbox palette: application style for Union, Plasma style, window decoration,
icons, cursors, splash screen, Konsole colours and wallpapers.

Run "plasma-material3 --apply" to switch to it, and "plasma-material3 --gtk"
to style GTK applications as well.

%prep
%autosetup

%build
# install.sh builds the theme and puts it in place in one go.

%install
export HOME="$PWD/home" QT_QPA_PLATFORM=offscreen
mkdir -p "$HOME"
XDG_DATA_HOME=%{buildroot}%{_datadir} ./install.sh
install -Dpm755 install.sh %{buildroot}%{_datadir}/%{name}/install.sh
install -Dpm644 gtk/material-3.css %{buildroot}%{_datadir}/%{name}/gtk/material-3.css
sed -i '1s|.*|#!/usr/bin/bash|' %{buildroot}%{_datadir}/%{name}/install.sh
mkdir -p %{buildroot}%{_bindir}
ln -s ../share/%{name}/install.sh %{buildroot}%{_bindir}/%{name}
%if 0%{?suse_version}
%fdupes -s %{buildroot}%{_datadir}/icons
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
%dir %{_datadir}/color-schemes
%{_datadir}/color-schemes/Material3*.colors
%dir %{_datadir}/konsole
%{_datadir}/konsole/Material3*.colorscheme
%dir %{_datadir}/plasma
%dir %{_datadir}/plasma/desktoptheme
%{_datadir}/plasma/desktoptheme/Material3/
%dir %{_datadir}/plasma/look-and-feel
%{_datadir}/plasma/look-and-feel/com.anifyuli.material3*.desktop/
%dir %{_datadir}/aurorae
%dir %{_datadir}/aurorae/themes
%{_datadir}/aurorae/themes/Material3*/
%{_datadir}/icons/Material3*/
%dir %{_datadir}/union
%dir %{_datadir}/union/styles
%{_datadir}/union/styles/material-3/
%dir %{_datadir}/wallpapers
%{_datadir}/wallpapers/Material3*/

%changelog
* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.0.0-2
- Make Papirus optional

* Fri Jan 01 2027 Anifyuli <anifyuli007@outlook.co.id> - 1.0.0-1
- First package
