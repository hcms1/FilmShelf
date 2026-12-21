# Film Shelf

A standalone desktop and gaming-mode media library launcher built with Python and PySide6 for Linux (optimized for Steam Deck and SteamOS). Browse openly licensed Internet Archive films, local videos in `~/Videos`, and IMDb titles, launch playback in Google Chrome or `mpv`, and track recently loaded items and last-watched TV episodes.

## Installation

You can either use the easy self-extracting installer or build/install directly from source.

### Option 1: Easy Installer (Recommended for Steam Deck & Gaming Mode)

1. Download `film-shelf-installer.run` from the **Releases** page.
2. Open a terminal (in Desktop Mode on Steam Deck) where the file was downloaded, make it executable, and run it:

   ```bash
   chmod +x film-shelf-installer.run
   ./film-shelf-installer.run
   ```

3. The installer unpacks into a temporary directory, copies the app files (including `film-shelf-controller.vdf`) to `~/.local/share/film-shelf/app`, sets up the Python virtual environment with `PySide6`, installs `mpv` (`io.mpv.Mpv`) and Google Chrome (`com.google.Chrome`) via Flatpak if needed, places the Steam controller layout template where available, creates a desktop entry, and cleans up temporary installer files automatically.
4. Restart Steam if it was already open so it picks up the controller template, then add **Film Shelf** as a Non-Steam Game in Steam and apply the `Film Shelf (Keyboard Controls)` layout.

### Option 2: Install from Source

An active internet connection is required during setup.

1. Clone the repository or extract the source archive:

   ```bash
   git clone https://github.com/your-username/film-shelf.git
   cd film-shelf
   ```

2. Run the installer script:

   ```bash
   bash install.sh
   ```

3. Restart Steam if needed, add **Film Shelf** as a Non-Steam Game, and select the controller layout. You can delete the cloned/extracted folder afterward once installed.

### Updating & Uninstalling

* **Update:** Run the latest `film-shelf-installer.run` or run `bash install.sh` from an updated source folder.
* **Uninstall:** Run:

  ```bash
  bash ~/.local/share/film-shelf/app/uninstall.sh
  ```

## Watching & Adblocker Setup

* **Adblocker in Chrome:** Because web playback uses **Watch Now in Chrome**, installing an adblocker extension (such as **uBlock Origin Lite**) in Chrome is strongly recommended. You can open the extension page directly from the welcome/adblocker card on the Home screen.
* **Returning to Film Shelf:** Close the Chrome window or switch back to Film Shelf when finished watching. In Gaming Mode, make sure a button or shortcut is mapped to close or switch windows if your back key only navigates browser history.
* **Last Watched Episodes:** Film Shelf saves your last-watched season and episode (`last_season` and `last_episode`) for TV shows so you can jump right back in.

## Controller & Keyboard Controls

`install.sh` places `film-shelf-controller.vdf` in detected Steam controller template/config directories. Select it in Steam Input (or map manually) to send these keys:

| Controller Input | Key / Action | Notes |
| :--- | :--- | :--- |
| **D-pad** | Arrow keys | Navigate lists and menus |
| **A** | `Enter` | Select / activate item |
| **B** | `Escape` | Go back or close Film Shelf |
| **X** | `Space` | Included in template (`film-shelf-controller.vdf`) |
| **Y** | `F4` | Focus search bar (`Steam + X` for on-screen keyboard) |
| **L1** | `F1` | Home |
| **R1** | `F2` | Internet Archive |

## Notes

* **Local Library:** Put your local video files in `~/Videos`.
* **Archive Licenses:** Internet Archive license labels are set by uploaders and may occasionally be inaccurate.