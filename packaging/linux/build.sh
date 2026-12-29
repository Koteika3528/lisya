#!/bin/bash
# Builds dist/lisya_VERSION_all.deb for Ubuntu with GNOME. Needs only dpkg-deb.
# Собирает пакет для Ubuntu с GNOME, библиотеки ставятся из самой системы.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd); cd "$root"
ver=$(sed -n "s/^__version__ = ['\"]\(.*\)['\"]/\1/p" lisya/__init__.py)
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; o=$d/opt/lisya; mkdir -p "$o" "$d/DEBIAN" "$d/usr/bin" "$d/usr/share/applications" "$d/usr/share/icons/hicolor/256x256/apps" dist
tar cf - --exclude=__pycache__ --exclude=os_windows.py --exclude=hands_windows.py --exclude=wapi.py lisya lisya.pyw gnome LICENSE LICENSE-ART.md THIRD_PARTY.md | tar xf - -C "$o"
cp lisya/sprites/icon.png "$d/usr/share/icons/hicolor/256x256/apps/lisya.png"
printf '#!/bin/sh\nexec python3 /opt/lisya/lisya.pyw "$@"\n' > "$d/usr/bin/lisya"
printf '#!/bin/sh\nexec sh /opt/lisya/gnome/install.sh\n' > "$d/usr/bin/lisya-gnome-setup"
cat > "$d/usr/share/applications/lisya-open.desktop" <<E
[Desktop Entry]
Type=Application
Name=Lisya
Name[ru]=Лися
Comment=Desktop assistant
Comment[ru]=Помощница на рабочем столе
Exec=lisya
Icon=lisya
Categories=Utility;
E
cat > "$d/DEBIAN/control" <<E
Package: lisya
Version: $ver
Architecture: all
Maintainer: Kotik <161935175+Koteika3528@users.noreply.github.com>
Section: utils
Priority: optional
Depends: python3 (>= 3.13), python3-pyside6.qtwidgets, python3-pyside6.qtnetwork, qt6-image-formats-plugins, python3-gi, gir1.2-secret-1, gir1.2-atspi-2.0, python3-evdev, python3-paramiko, python3-psutil, brightnessctl, curl
Homepage: https://github.com/Koteika3528/lisya
Description: Desktop fox that runs your computer by request
 Works with any OpenAI-compatible model, local or remote.
E
chmod 755 "$d/usr/bin/"*; chmod -R u=rwX,go=rX "$d/opt" "$d/usr"
dpkg-deb --root-owner-group -Zxz -b "$d" "dist/lisya_${ver}_all.deb"
ls -la dist
