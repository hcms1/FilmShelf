#!/usr/bin/env bash
# Copies Film Shelf into your home folder, installs mpv + Chrome (Flatpak) + PySide6, and adds the menu entry.
set -e
src="$(dirname "$(readlink -f "$0")")"
dest="$HOME/.local/share/film-shelf/app"
venv="$HOME/.local/share/film-shelf/venv"
menu="$HOME/.local/share/applications"

mkdir -p "$dest" "$menu"
if [ "$src" != "$dest" ]; then
  cp "$src/app.py" "$src/run.sh" "$src/input.conf" "$src/README.txt" "$src/install.sh" "$src/uninstall.sh" "$dest/"
fi
chmod +x "$dest/run.sh" "$dest/install.sh" "$dest/uninstall.sh"

cat > "$menu/film-shelf.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Film Shelf
Exec="$dest/run.sh"
Icon=video-x-generic
Categories=AudioVideo;Video;
Terminal=false
DESKTOP

echo "Setting up mpv, Google Chrome, and Python environment (this can take a few minutes)..."
"$dest/run.sh" --setup

echo "Ensuring PySide6 is installed..."
"$venv/bin/pip" install --upgrade pip
"$venv/bin/pip" install PySide6
touch "$venv/.ready"

echo "Installed. Find Film Shelf in your applications menu."