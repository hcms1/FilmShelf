# Film Shelf

A media launcher built with Python and PySide6 for Bazzite, Steam Deck, and Linux. Browse local videos in `~/Videos`, openly licensed Internet Archive films, and IMDb titles, launch playback in Google Chrome or `mpv`, and track recently loaded items and last-watched TV episodes.

## Installation

1. Download the `.zip` archive from the repository or **Releases** page and extract it to a folder of your choice.
2. Open a terminal inside that extracted folder and run the installer:

   ```bash
   chmod +x install.sh run.sh
   ./install.sh
   ```

3. Launch Film Shelf:

   ```bash
   ./run.sh
   ```

## Notes & Controls

* **Chrome Playback:** Enable a trusted adblocker extension in Google Chrome before using **Watch Now in Chrome**.
* **Local Videos:** Place video files inside `~/Videos` so they appear in your library.
* **Controller Mapping:** Maps D-pad to Arrow keys, `A` to `Enter`, `B` to `Escape`, `X` to `Space`, `Y` to `F4`, `L1` to `F1`, and `R1` to `F2` (restart Steam if it was already open before selecting the layout).

Pressing enter while having the Launch chrome button selected for some reason doesn't work, map your controller to regular mouse and keyboard and control it like that
