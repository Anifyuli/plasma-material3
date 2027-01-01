#!/usr/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Source script of two Copr projects, papirus-icon-theme (channel=stable) and papirus-icon-theme-git (channel=git):
# writes the spec and the tarball of the newest Papirus to the current folder. A rebuild is all an update takes.
# With --version it only prints that version; .github/workflows/papirus.yml uses this to start rebuilds.
channel=stable
set -euo pipefail
name=papirus-icon-theme url=https://github.com/PapirusDevelopmentTeam/papirus-icon-theme
version=$(git ls-remote --tags --refs "$url" | sed -nE 's|.*refs/tags/([0-9]{8})$|\1|p' | sort | tail -1)
[[ $version ]]
ref=$version
if [[ $channel == git ]]; then
    tmp=$(mktemp -d)
    git clone -q --depth 1 --filter=blob:none --no-checkout "$url" "$tmp"
    ref=$(git -C "$tmp" rev-parse HEAD)
    # "^" sorts after the release it follows and before the next one
    version+=^$(TZ=UTC git -C "$tmp" show -s --format=%cd --date=format-local:%Y%m%d)git${ref:0:7}
    rm -rf "$tmp"
fi
[[ ${1:-} != --version ]] || { echo "$version"; exit; }
curl -sSfL --retry 3 -o "$name-$ref.tar.gz" "$url/archive/$ref.tar.gz"

cat > "$name.spec" <<SPEC
Name:           $name
Version:        $version
Release:        1%{?dist}
Summary:        Papirus icon theme
# Some icons come from Paper (CC-BY-SA-4.0) and Breeze (LGPL-3.0-or-later)
License:        GPL-3.0-only AND CC-BY-SA-4.0 AND LGPL-3.0-or-later
URL:            $url
Source0:        $name-$ref.tar.gz
BuildArch:      noarch
BuildRequires:  make
Recommends:     %{name}-dark = %{version}-%{release}
Recommends:     %{name}-light = %{version}-%{release}

%description
Papirus is an SVG icon theme for Linux, based on Paper, with many new icons.

%package dark
Summary:        Papirus icon theme for dark desktops
Requires:       %{name} = %{version}-%{release}

%description dark
The Papirus-Dark variant of the Papirus icon theme.

%package light
Summary:        Papirus icon theme for light desktops
Requires:       %{name} = %{version}-%{release}

%description light
The Papirus-Light variant of the Papirus icon theme.

%prep
%autosetup -n $name-$ref

%build

%install
%make_install
for t in Papirus Papirus-Dark Papirus-Light; do
    touch %{buildroot}%{_datadir}/icons/\$t/icon-theme.cache
done

%posttrans
gtk-update-icon-cache -q %{_datadir}/icons/Papirus &>/dev/null || :

%posttrans dark
gtk-update-icon-cache -q %{_datadir}/icons/Papirus-Dark &>/dev/null || :

%posttrans light
gtk-update-icon-cache -q %{_datadir}/icons/Papirus-Light &>/dev/null || :

%files
%license LICENSE
%doc AUTHORS README.md
%dir %{_datadir}/icons/Papirus
%{_datadir}/icons/Papirus/[!i]*
%{_datadir}/icons/Papirus/index.theme
%ghost %{_datadir}/icons/Papirus/icon-theme.cache

%files dark
%license LICENSE
%dir %{_datadir}/icons/Papirus-Dark
%{_datadir}/icons/Papirus-Dark/[!i]*
%{_datadir}/icons/Papirus-Dark/index.theme
%ghost %{_datadir}/icons/Papirus-Dark/icon-theme.cache

%files light
%license LICENSE
%dir %{_datadir}/icons/Papirus-Light
%{_datadir}/icons/Papirus-Light/[!i]*
%{_datadir}/icons/Papirus-Light/index.theme
%ghost %{_datadir}/icons/Papirus-Light/icon-theme.cache
SPEC
