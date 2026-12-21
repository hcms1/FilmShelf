#!/usr/bin/env bash
# Launches Film Shelf, setting up mpv, Google Chrome (Flatpak), and the Python venv if needed.
set -e
cd "$(dirname "$(readlink -f "$0")")"
chmod +x run.sh 2>/dev/null || true

if ! command -v flatpak >/dev/null; then
  echo "Warning: flatpak is not installed; cannot auto-install io.mpv.Mpv or com.google.Chrome." >&2
else
  if ! command -v mpv >/dev/null && ! flatpak info io.mpv.Mpv >/dev/null 2>&1; then
    flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
    flatpak install --user -y flathub io.mpv.Mpv
  fi

  if ! command -v google-chrome >/dev/null && ! command -v google-chrome-stable >/dev/null && ! flatpak info com.google.Chrome >/dev/null 2>&1; then
    flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
    flatpak install --user -y flathub com.google.Chrome
  fi
fi

venv="$HOME/.local/share/film-shelf/venv"
if [ ! -f "$venv/.ready" ]; then
  python3 -m venv --clear "$venv"
  "$venv/bin/pip" install --upgrade pip
  "$venv/bin/pip" install PySide6
  touch "$venv/.ready"
fi

[ "$1" = "--setup" ] && exit 0
exec "$venv/bin/python" app.py