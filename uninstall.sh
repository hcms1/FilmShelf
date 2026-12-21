#!/usr/bin/env bash
# Removes Film Shelf. Your videos and mpv are left alone.
rm -f "$HOME/.local/share/applications/film-shelf.desktop"
rm -rf "$HOME/.local/share/film-shelf"
echo "Film Shelf removed."
