#!/usr/bin/env bash
# Builds Starfield_Genesis_Linux-x86_64.AppImage. PyInstaller puts Python, PyQt6 and the app in
# one folder, and appimagetool packs that folder.
#
#   bash tools/build_appimage.sh [version] [output folder]
#
# version is shown in the window (default: dev). The output folder defaults to dist.
# The build workflow runs this too, and it works the same on any x86_64 Linux.
set -euo pipefail
shopt -s inherit_errexit

version=${1:-dev}
out=${2:-dist}
app=starfield-genesis-linux
name=Starfield_Genesis_Linux-x86_64.AppImage

say() { printf '==> %s\n' "$*"; }
die() {
    printf '%s\n' "$*" >&2
    exit 1
}

missing=()
for tool in chmod cp curl find ln mkdir mktemp python3 rm; do
    command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
done
[ "${#missing[@]}" -eq 0 ] || die "These commands are missing: ${missing[*]}"
case "$version" in
    *[!A-Za-z0-9._-]*) die "The version can only have letters, numbers, dots, hyphens and underscores." ;;
esac

repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p -- "$out"
out=$(cd -- "$out" && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/genesis_build.XXXXXX")
trap 'rm -rf -- "${work:?}"' EXIT

say "Installing the Python packages in their own folder"
python3 -m venv "$work/venv"
"$work/venv/bin/python" -m pip install --quiet --upgrade pip
"$work/venv/bin/python" -m pip install --quiet -r "$repo/requirements.txt" pyinstaller
# this plugin would pull all of GTK 3 in, and the app draws its own style anyway
find "$work/venv" -path '*/platformthemes/libqgtk3.so' -exec rm -f -- {} +

mkdir -- "$work/src"
cp -R -- "$repo/genesis_linux" "$work/src/"
printf '"""Written by tools/build_appimage.sh."""\n\n__version__ = "%s"\n' "$version" >"$work/src/genesis_linux/version.py"
printf 'import sys\n\nfrom genesis_linux.app import main\n\nsys.exit(main())\n' >"$work/start.py"

say "Bundling with PyInstaller"
"$work/venv/bin/python" -m PyInstaller --noconfirm --clean --log-level WARN \
    --name "$app" --paths "$work/src" \
    --distpath "$work/dist" --workpath "$work/build" --specpath "$work" \
    --add-data "$work/src/genesis_linux/data:genesis_linux/data" \
    "$work/start.py"

# The system's own copies have to win. An older libstdc++ in here stops newer Mesa drivers from
# loading, and AppImage's list of libraries to leave out has both of these on it.
rm -f -- "$work/dist/$app/_internal/libstdc++.so.6" "$work/dist/$app/_internal/libgcc_s.so.1"

say "Putting the AppDir together"
appdir=$work/AppDir
mkdir -p -- "$appdir/usr/bin"
cp -R -- "$work/dist/$app" "$appdir/usr/bin/"
cp -- "$repo/packaging/$app.desktop" "$appdir/$app.desktop"
cp -- "$repo/genesis_linux/data/icon.png" "$appdir/$app.png"
ln -s "$app.png" "$appdir/.DirIcon"
cat >"$appdir/AppRun" <<'EOF'
#!/bin/sh
here=$(dirname "$(readlink -f "$0")")
exec "$here/usr/bin/starfield-genesis-linux/starfield-genesis-linux" "$@"
EOF
chmod +x "$appdir/AppRun"

tool=$(command -v appimagetool || true)
if [ -z "$tool" ]; then
    say "Fetching appimagetool"
    tool=$work/appimagetool
    curl -fsSL --retry 3 -o "$tool" \
        https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x "$tool"
fi

say "Packing"
# build machines often have no FUSE, so the tool unpacks itself first
APPIMAGE_EXTRACT_AND_RUN=1 ARCH=x86_64 "$tool" --no-appstream "$appdir" "$out/$name" >"$work/pack.log" 2>&1 || {
    cat -- "$work/pack.log" >&2
    die "appimagetool failed."
}

say "Opening every page once"
APPIMAGE_EXTRACT_AND_RUN=1 HOME="$work" "$out/$name" --self-test
say "Built $out/$name ($version)"
