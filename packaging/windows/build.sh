#!/bin/bash
# Builds dist/Lisya-Setup-VERSION.exe on Linux. Needs: nsis, curl, python3 with Pillow.
# Собирает установщик для Windows на Linux: внутри свой Python и библиотеки, ставить больше ничего не нужно.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../.." && pwd); cd "$here"
ver=$(sed -n "s/^__version__ = ['\"]\(.*\)['\"]/\1/p" "$root/lisya/__init__.py"); py=3.13.9
cache=${CACHE:-$root/build/cache}; out=$root/build/windows; mkdir -p "$cache" "$root/dist"; rm -rf "$out"; mkdir -p "$out"
[ -f "$cache/py.zip" ] || curl -sfLo "$cache/py.zip" "https://www.python.org/ftp/python/$py/python-$py-embed-amd64.zip"
[ -f "$cache/pip.pyz" ] || curl -sfLo "$cache/pip.pyz" https://bootstrap.pypa.io/pip/pip.pyz
python3 -c "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$cache/py.zip" "$out"
printf 'python313.zip\n.\nlib\nimport site\n' > "$out/python313._pth"
[ -d "$cache/lib" ] || python3 "$cache/pip.pyz" install -q --no-cache-dir --break-system-packages --target "$cache/lib" \
  --platform win_amd64 --python-version 3.13 --only-binary=:all: -r "$root/requirements-windows.txt"
python3 pick.py "$cache/lib" "$out/lib"
(cd "$root" && tar cf - --exclude=__pycache__ --exclude=os_linux.py --exclude=hands_linux.py --exclude=xshape.py lisya lisya.pyw LICENSE LICENSE-ART.md THIRD_PARTY.md) | tar xf - -C "$out"
python3 -c "from PIL import Image; import sys; Image.open(sys.argv[1]).convert('RGBA').save(sys.argv[2], sizes=[(s,s) for s in (16,24,32,48,64,128,256)])" "$root/lisya/sprites/icon.png" "$out/lisya.ico"
makensis -V2 -DVER="$ver" -DSRC="$out" -DOUT="$root/dist/Lisya-Setup-$ver.exe" lisya.nsi
ls -la "$root/dist"
