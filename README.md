# Film Shelf

A simple media launcher built with Python and PySide6 for Bazzite, Steam Deck, and Linux. Browse local videos in `~/Videos`, openly licensed Internet Archive films, and IMDb titles, launch playback in Google Chrome or `mpv`, and keep track of recent items and last-watched TV episodes.

## Install (One File)

1. Download **`film-shelf.sh`** from the **Releases** page.
2. Run it:

   ```bash
   chmod +x film-shelf.sh && ./film-shelf.sh
   ```

That single file sets everything up under `~/.local/share/film-shelf/`, installs `PySide6` and Flatpak dependencies (`com.google.Chrome` and `io.mpv.Mpv`) when available, adds the controller mapping template and app shortcut, and opens Film Shelf.

## Install From Source

1. Clone or download the repository files into a folder and open a terminal there:

   ```bash
   chmod +x install.sh run.sh
   ./install.sh
   ```

2. Launch Film Shelf:

   ```bash
   ./run.sh
   ```

## Tips & Controls

* **Chrome Playback:** Enable an adblocker extension in Google Chrome before using **Watch Now in Chrome**.
* **Local Videos:** Drop video files into `~/Videos` to see them in the library.
* **Controller Mapping:** Maps D-pad to Arrow keys, `A` to `Enter`, `B` to `Escape`, `X` to `Space`, `Y` to `F4`, `L1` to `F1`, and `R1` to `F2` (restart Steam if it was already open before picking the layout).