# Film Shelf

Browse openly licensed Internet Archive films, play local videos from `~/Videos`, look up titles on IMDb, and launch playback in Google Chrome.

## Installation (Desktop Mode)

An active internet connection is required during setup.

1. Extract the release zip or clone the repository.
2. Open a terminal in the `film-shelf` folder and run:

   ```bash
   bash install.sh
   ```

   This copies the app files (including `film-shelf-controller.vdf`) to `~/.local/share/film-shelf/app`, sets up the Python virtual environment with `PySide6`, installs `mpv` and Google Chrome (`com.google.Chrome`) via Flatpak if needed, places the Steam controller layout template where available, and creates a desktop entry.
3. Restart Steam if it was already open so it picks up the controller layout template, then in Steam (for Gaming Mode) select **Add a Non-Steam Game** and add **Film Shelf**.
4. Once installed, you can delete the downloaded folder if you no longer need it.

### Updating & Uninstalling

* **Update:** Run `bash install.sh` from the folder of the newer release.
* **Uninstall:** Run:

  ```bash
  bash ~/.local/share/film-shelf/app/uninstall.sh
  ```

## Watching & Adblocker Setup

* **Adblocker in Chrome:** Because playback opens in Google Chrome, installing an adblocker extension (such as **uBlock Origin Lite**) in Chrome is strongly recommended for smoother viewing. You can open the extension page directly from the welcome banner on the Home screen.
* **Returning to Film Shelf:** When you finish watching in Chrome, close the Chrome window or switch back to Film Shelf. In Gaming Mode, make sure you have a button or shortcut mapped to close or switch windows if your controller's back key only navigates browser history.
* **Last Watched Episodes:** For TV shows and series, Film Shelf remembers your last selected season and episode (`SxxExx`) so you can pick up where you left off.

## Controller & Keyboard Controls

`install.sh` places `film-shelf-controller.vdf` in Steam's controller template/config directories when present. Select it in Steam Input (or configure your layout manually) to send these keys:

| Controller Input | Key / Action | Notes |
| --- | --- | --- |
| **D-pad** | Arrow keys | Navigate lists and menus |
| **A** | `Enter` | Select / activate item |
| **B** | `Escape` | Go back or close Film Shelf |
| **X** | `Space` | Included in template (`film-shelf-controller.vdf`) |
| **Y** | `F4` | Focus search bar (`Steam + X` for on-screen keyboard) |
| **L1** | `F1` | Home |
| **R1** | `F2` | Internet Archive |

## Notes

* **Local Library:** Place your own video files inside `~/Videos`.
* **Archive Licenses:** License labels on the Internet Archive are set by uploaders and may occasionally be inaccurate.