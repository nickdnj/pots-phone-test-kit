#!/bin/bash
# Builds dist/pots-exhibit/ : everything for an offline install from a USB stick.
# Needs vendor/python/*.zip,*.exe and vendor/docs/*.pdf (downloaded by hand, git-ignored):
#   https://www.python.org/ftp/python/3.8.10/python-3.8.10-embed-{amd64,win32}.zip
#   https://www.python.org/ftp/python/3.12.10/python-3.12.10{-amd64,}.exe
#   Grandstream HT80x V2 Administration Guide + User Guide (documentation.grandstream.com)
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=dist/pots-exhibit
crlf() { perl -pe 's/\r?\n/\r\n/' "$1" > "$2"; }
for a in amd64 win32; do
  test -f vendor/python/python-3.8.10-embed-$a.zip || { echo "missing vendor/python/python-3.8.10-embed-$a.zip"; exit 1; }
done
rm -rf "$OUT"; mkdir -p "$OUT"/{python,exhibit/native,exhibit/audio,extras/docs,extras/source}
for a in amd64 win32; do mkdir "$OUT/python/$a"; unzip -q vendor/python/python-3.8.10-embed-$a.zip -d "$OUT/python/$a"; done
cp native/sipplay.py native/testcall.py "$OUT/exhibit/native/"
cp audio/{dial-tone,dial-clicks,pickup,modem-bell103,story}.wav "$OUT/exhibit/audio/"
for f in INSTALL.bat UNINSTALL.bat install.ps1 uninstall.ps1 README.txt; do crlf usb/$f "$OUT/$f"; done
for f in start-exhibit.bat show-log.bat test-call.bat; do crlf usb/$f "$OUT/exhibit/$f"; done
cp vendor/python/*.exe "$OUT/extras/" 2>/dev/null || true
cp vendor/docs/*.pdf "$OUT/extras/docs/" 2>/dev/null || true
# full source incl. the git-ignored audio and scripts, minus secrets
git archive --format=tar HEAD | tar -x -C "$OUT/extras/source"
mkdir -p "$OUT/extras/source/audio"; cp audio/*.wav "$OUT/extras/source/audio/"
cp native/sipplay.py native/testcall.py "$OUT/extras/source/native/"; cp -R usb tools "$OUT/extras/source/"
{ echo "POTS exhibit phone USB bundle"; echo "built $(date '+%Y-%m-%d %H:%M') from commit $(git rev-parse --short HEAD)$(git diff --quiet || echo ' +uncommitted changes')"; echo;
  (cd "$OUT" && find . -type f ! -name MANIFEST.txt | sort | xargs shasum -a 256); } > "$OUT/MANIFEST.txt.tmp"
crlf "$OUT/MANIFEST.txt.tmp" "$OUT/MANIFEST.txt"; rm "$OUT/MANIFEST.txt.tmp"
(cd dist && rm -f pots-exhibit.zip && zip -qr pots-exhibit.zip pots-exhibit)
du -sh "$OUT" dist/pots-exhibit.zip
