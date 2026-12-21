#!/usr/bin/env bash
# Copies Film Shelf into your home folder, installs mpv + Chrome (Flatpak) + PySide6, and adds the menu entry.
set -e
src="$(dirname "$(readlink -f "$0")")"
dest="$HOME/.local/share/film-shelf/app"
venv="$HOME/.local/share/film-shelf/venv"
menu="$HOME/.local/share/applications"
vdf_name="film-shelf-controller.vdf"

mkdir -p "$dest" "$menu"
if [ "$src" != "$dest" ]; then
  cp "$src/app.py" "$src/run.sh" "$src/input.conf" "$src/README.txt" "$src/install.sh" "$src/uninstall.sh" "$dest/"
  if [ -f "$src/$vdf_name" ]; then
    cp "$src/$vdf_name" "$dest/"
  fi
fi
chmod +x "$dest/run.sh" "$dest/install.sh" "$dest/uninstall.sh"

install_steam_vdf() {
  local vdf_src="$dest/$vdf_name"
  [ -f "$vdf_src" ] || return 0

  local steam_roots=(
    "$HOME/.steam/steam"
    "$HOME/.local/share/Steam"
    "$HOME/.var/app/com.valvesoftware.Steam/.local/share/Steam"
  )

  for root in "${steam_roots[@]}"; do
    [ -d "$root" ] || continue

    if [ -d "$root/controller_base/templates" ]; then
      cp -f "$vdf_src" "$root/controller_base/templates/$vdf_name" 2>/dev/null || true
    fi

    if [ -d "$root/userdata" ]; then
      for user_dir in "$root/userdata"/*; do
        [ -d "$user_dir" ] || continue
        mkdir -p "$user_dir/241100/remote"
        cp -f "$vdf_src" "$user_dir/241100/remote/$vdf_name" 2>/dev/null || true
      done
    fi
  done
}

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

echo "Installing Steam controller layout template..."
install_steam_vdf

echo "Installed. Find Film Shelf in your applications menu."