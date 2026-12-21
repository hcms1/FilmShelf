#!/usr/bin/env python3
"""Film Shelf: openly licensed Internet Archive films, local videos, and IMDb lookup."""
import html
import json
import logging
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

LIBRARY = Path.home() / "Videos"
DATA_DIR = Path.home() / ".local/share/film-shelf"
LOG = DATA_DIR / "debug.log"
RECENT_FILE = DATA_DIR / "recent.json"
USB_ROOT = Path("/run/media")
VIDEO_TYPES = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".m4v", ".ogv"}
UBLOCK_LITE_URL = (
    "https://chromewebstore.google.com/detail/ublock-origin-lite/"
    "ddkjiahejlhfcafbddmgiahcphecmpfh"
)
BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

APP_STYLE = """
QWidget {
    background: #0e1116;
    color: #e6ebf2;
    font-family: "Inter", "Noto Sans", "Segoe UI", sans-serif;
    font-size: 15px;
}
QMainWindow {
    background: #0e1116;
}
QFrame#navBar {
    background: #141923;
    border-bottom: 1px solid #232b3b;
}
QFrame#card {
    background: #151a24;
    border: 1px solid #252f40;
    border-radius: 14px;
}
QFrame#posterFrame {
    background: #10141c;
    border: 1px solid #252f40;
    border-radius: 12px;
}
QLabel#sectionTitle {
    font-size: 22px;
    font-weight: 700;
    color: #f4f7fb;
    padding: 4px 2px;
}
QLabel#brandLabel {
    font-size: 19px;
    font-weight: 800;
    color: #7cc4ff;
    padding-right: 12px;
}
QLabel#detailTitle {
    font-size: 26px;
    font-weight: 800;
    color: #ffffff;
}
QLabel#badge {
    background: #1f2b3d;
    color: #8cc8ff;
    border: 1px solid #2f4360;
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton {
    background: #1b2230;
    color: #e6ebf2;
    border: 2px solid #2b3548;
    border-radius: 10px;
    padding: 10px 16px;
    font-weight: 600;
}
QPushButton:hover {
    background: #242e42;
    border-color: #3d5170;
}
QPushButton:focus {
    background: #22354f;
    border: 2px solid #5cb3ff;
    color: #ffffff;
}
QPushButton#primaryBtn {
    background: #235991;
    border: 2px solid #3575b8;
    color: #ffffff;
}
QPushButton#primaryBtn:focus, QPushButton#primaryBtn:hover {
    background: #2b6cb0;
    border-color: #7cc4ff;
}
QLineEdit {
    background: #10141c;
    color: #ffffff;
    border: 2px solid #2b3548;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 15px;
    selection-background-color: #2f6fad;
}
QLineEdit:focus {
    border: 2px solid #5cb3ff;
    background: #121824;
}
QSpinBox {
    background: #10141c;
    color: #ffffff;
    border: 2px solid #2b3548;
    border-radius: 8px;
    padding: 6px 10px;
    min-width: 72px;
}
QSpinBox:focus {
    border: 2px solid #5cb3ff;
}
QListWidget {
    background: transparent;
    border: none;
    outline: none;
}
QListWidget::item {
    background: #151a24;
    border: 2px solid #232c3d;
    border-radius: 12px;
    padding: 12px;
    margin: 5px;
    color: #e6ebf2;
}
QListWidget::item:hover {
    background: #1c2433;
    border-color: #3b4d6b;
}
QListWidget::item:selected {
    background: #1e314a;
    border: 2px solid #5cb3ff;
    color: #ffffff;
}
QScrollArea {
    background: transparent;
    border: none;
}
QScrollBar:vertical {
    background: #0e1116;
    width: 10px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #2b3548;
    border-radius: 5px;
    min-height: 36px;
}
QScrollBar::handle:vertical:hover {
    background: #435470;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QStatusBar {
    background: #141923;
    color: #9aa7b8;
    border-top: 1px solid #232b3b;
    font-size: 13px;
    padding: 4px 10px;
}
"""


def find_log():
    for pattern in ("*/FilmShelfLogs", "*/*/FilmShelfLogs"):
        try:
            for folder in USB_ROOT.glob(pattern):
                path = folder / "debug.log"
                path.open("a").close()
                return path
        except OSError:
            pass
    return LOG


def start_logging():
    global LOG
    LOG = find_log()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=LOG,
        level=logging.INFO,
        force=True,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    logging.info(
        "Started. %s, Python %s, mpv on system: %s",
        platform.platform(),
        platform.python_version(),
        bool(shutil.which("mpv")),
    )
    sys.excepthook = lambda *e: logging.critical("Crash", exc_info=e)


def load_recent():
    try:
        if RECENT_FILE.exists():
            data = json.loads(RECENT_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    except Exception:
        logging.exception("Failed to read recent.json")
    return []


def save_recent(items):
    try:
        RECENT_FILE.parent.mkdir(parents=True, exist_ok=True)
        RECENT_FILE.write_text(json.dumps(items[:24], indent=2), encoding="utf-8")
    except Exception:
        logging.exception("Failed to write recent.json")


def is_tv_kind(kind):
    kind_lower = str(kind or "").lower()
    return "tv" in kind_lower or "series" in kind_lower


def format_recent_label(entry):
    kind = entry.get("kind")
    payload = entry.get("payload") or {}
    if kind == "imdb":
        base = f"{payload['title']}" + (f" ({payload['year']})" if payload.get("year") else "")
        if is_tv_kind(payload.get("kind")):
            season = int(payload.get("last_season") or 1)
            episode = int(payload.get("last_episode") or 1)
            return f"{base}\nLast: S{season:02d}E{episode:02d}"
        return base
    return entry.get("label", "")


def fetch(url, quiet=False):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": BROWSER_UA,
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read()
        except OSError as e:
            if attempt == 2 or getattr(e, "code", 500) < 500:
                if quiet:
                    return b""
                raise
            time.sleep(1 + attempt)


def search_archive(text):
    query = "collection:feature_films AND mediatype:movies AND licenseurl:*creativecommons.org*"
    words = "".join(c if c.isalnum() else " " for c in text).lower().split()
    if words:
        query += " AND title:(" + " AND ".join(words) + ")"
    params = [
        ("q", query),
        ("fl[]", "identifier"),
        ("fl[]", "title"),
        ("sort[]", "downloads desc"),
        ("rows", "60"),
        ("output", "json"),
    ]
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(params)
    return json.loads(fetch(url))["response"]["docs"]


def search_imdb(text):
    cleaned = text.strip()
    if not cleaned:
        return []
    slug = re.sub(r"[^a-z0-9_]+", "_", cleaned.lower()).strip("_")
    if not slug:
        return []
    first_char = slug[0]
    url = f"https://v3.sg.media-imdb.com/suggestion/{first_char}/{urllib.parse.quote(slug)}.json"
    payload = json.loads(fetch(url).decode("utf-8"))
    items = []
    for entry in payload.get("d", []):
        imdb_id = entry.get("id")
        title = entry.get("l")
        if not imdb_id or not title:
            continue
        image_info = entry.get("i") or {}
        items.append(
            {
                "imdb_id": str(imdb_id),
                "title": str(title),
                "year": entry.get("y", ""),
                "kind": str(entry.get("q") or entry.get("qid") or ""),
                "cast": str(entry.get("s") or ""),
                "poster_url": str(image_info.get("imageUrl") or ""),
            }
        )
    return items


def build_watch_url(imdb_id, kind="", season=1, episode=1, auto_play="true", sub="en"):
    clean_id = urllib.parse.quote(str(imdb_id).strip())
    if is_tv_kind(kind):
        base = f"https://vidcore.io/tv/{clean_id}/{int(season)}/{int(episode)}"
    else:
        base = f"https://vidcore.io/movie/{clean_id}"

    params = {}
    if auto_play is not None:
        params["autoPlay"] = str(auto_play)
    if sub:
        params["sub"] = str(sub)
    return f"{base}?{urllib.parse.urlencode(params)}" if params else base


def chrome_command(url):
    flatpak_bin = shutil.which("flatpak")
    if flatpak_bin:
        check = subprocess.run(
            [flatpak_bin, "info", "com.google.Chrome"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if check.returncode == 0:
            return [
                flatpak_bin,
                "run",
                "com.google.Chrome",
                "--new-window",
                url,
            ]

    for exe_name in ("google-chrome", "google-chrome-stable", "chrome"):
        exe = shutil.which(exe_name)
        if exe:
            return [exe, "--new-window", url]

    return None


def fetch_imdb_description(imdb_id):
    safe_id = urllib.parse.quote(imdb_id.strip())
    url = f"https://www.imdb.com/title/{safe_id}/"
    raw = fetch(url).decode("utf-8", errors="replace")

    ld_pattern = r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>'
    for match in re.finditer(ld_pattern, raw, flags=re.DOTALL | re.IGNORECASE):
        block = html.unescape(match.group(1)).strip()
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        candidates = data if isinstance(data, list) else [data]
        for obj in candidates:
            if isinstance(obj, dict) and obj.get("description"):
                desc = html.unescape(str(obj["description"])).strip()
                if desc:
                    return desc

    meta_pattern = r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']'
    meta_match = re.search(meta_pattern, raw, flags=re.IGNORECASE | re.DOTALL)
    if meta_match:
        desc = html.unescape(meta_match.group(1)).strip()
        if desc:
            return desc

    return "No description available from IMDb for this title."


def pick_video(files):
    videos = [f for f in files if Path(f["name"]).suffix.lower() in VIDEO_TYPES]
    if not videos:
        return None
    return max(
        videos,
        key=lambda f: (f["name"].lower().endswith(".mp4"), int(f.get("size", 0))),
    )["name"]


def archive_stream(identifier):
    meta = json.loads(
        fetch("https://archive.org/metadata/" + urllib.parse.quote(identifier))
    )
    name = pick_video(meta.get("files", []))
    if not name:
        raise ValueError("No playable video for this title")
    return (
        f"https://archive.org/download/{urllib.parse.quote(identifier)}/{urllib.parse.quote(name)}"
    )


def player_command(target):
    base = ["mpv"] if shutil.which("mpv") else ["flatpak", "run", "io.mpv.Mpv"]
    controls = Path(__file__).with_name("input.conf").resolve()
    return base + [
        "--fullscreen",
        "--quiet",
        "--cache=yes",
        "--cache-secs=120",
        "--cache-pause-initial=yes",
        "--cache-pause-wait=5",
        f"--input-conf={controls}",
        "--",
        target,
    ]


class FilmDetailPage(QWidget):
    back_requested = Signal()
    search_archive_requested = Signal(str)
    watch_now_requested = Signal(str, dict)
    episode_progress_changed = Signal(dict)
    status_message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_info = {}

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        top_bar = QFrame()
        top_bar.setObjectName("card")
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(12, 10, 12, 10)
        top_bar_layout.setSpacing(10)

        self.back_btn = QPushButton("← Back")
        self.back_btn.clicked.connect(self.back_requested.emit)

        self.watch_now_btn = QPushButton("▶ Watch Now in Chrome")
        self.watch_now_btn.setObjectName("primaryBtn")
        self.watch_now_btn.clicked.connect(self._emit_watch_now)

        self.archive_btn = QPushButton("Search Archive")
        self.archive_btn.clicked.connect(self._emit_archive_search)

        top_bar_layout.addWidget(self.back_btn)
        top_bar_layout.addWidget(self.watch_now_btn)
        top_bar_layout.addWidget(self.archive_btn)
        top_bar_layout.addStretch()

        outer_layout.addWidget(top_bar)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        outer_layout.addWidget(self.scroll, stretch=1)

        content = QWidget()
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(20, 16, 20, 28)
        self.content_layout.setSpacing(16)
        self.scroll.setWidget(content)

        self.header_card = QFrame()
        self.header_card.setObjectName("card")
        header_row = QHBoxLayout(self.header_card)
        header_row.setContentsMargins(18, 18, 18, 18)
        header_row.setSpacing(20)

        self.art_label = QLabel("Loading poster...")
        self.art_label.setObjectName("posterFrame")
        self.art_label.setFixedSize(190, 280)
        self.art_label.setAlignment(Qt.AlignCenter)

        meta_layout = QVBoxLayout()
        meta_layout.setSpacing(10)

        self.title_label = QLabel("")
        self.title_label.setObjectName("detailTitle")
        self.title_label.setWordWrap(True)

        badges_row = QHBoxLayout()
        badges_row.setSpacing(8)
        self.imdb_id_label = QLabel("")
        self.imdb_id_label.setObjectName("badge")
        self.imdb_id_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.meta_line_label = QLabel("")
        self.meta_line_label.setObjectName("badge")
        self.last_ep_badge = QLabel("")
        self.last_ep_badge.setObjectName("badge")
        self.watch_url_label = QLabel("")
        self.watch_url_label.setObjectName("badge")
        self.watch_url_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        badges_row.addWidget(self.imdb_id_label)
        badges_row.addWidget(self.meta_line_label)
        badges_row.addWidget(self.last_ep_badge)
        badges_row.addWidget(self.watch_url_label)
        badges_row.addStretch()

        self.cast_label = QLabel("")
        self.cast_label.setWordWrap(True)
        self.cast_label.setStyleSheet("color: #b8c4d4; font-size: 14px;")

        tv_row = QHBoxLayout()
        tv_row.setSpacing(10)
        self.season_label = QLabel("Season")
        self.season_spin = QSpinBox()
        self.season_spin.setRange(1, 100)
        self.season_spin.setValue(1)
        self.season_spin.valueChanged.connect(self._on_episode_changed)

        self.episode_label = QLabel("Episode")
        self.episode_spin = QSpinBox()
        self.episode_spin.setRange(1, 500)
        self.episode_spin.setValue(1)
        self.episode_spin.valueChanged.connect(self._on_episode_changed)

        tv_row.addWidget(self.season_label)
        tv_row.addWidget(self.season_spin)
        tv_row.addWidget(self.episode_label)
        tv_row.addWidget(self.episode_spin)
        tv_row.addStretch()

        self.desc_label = QLabel("Loading description...")
        self.desc_label.setWordWrap(True)
        self.desc_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.desc_label.setStyleSheet("color: #d6deeb; font-size: 15px; line-height: 1.4;")

        meta_layout.addWidget(self.title_label)
        meta_layout.addLayout(badges_row)
        meta_layout.addWidget(self.cast_label)
        meta_layout.addLayout(tv_row)
        meta_layout.addWidget(self.desc_label)
        meta_layout.addStretch()

        header_row.addWidget(self.art_label, alignment=Qt.AlignTop)
        header_row.addLayout(meta_layout, stretch=1)

        self.content_layout.addWidget(self.header_card)
        self.content_layout.addStretch()

    def current_watch_url(self):
        if not self.current_info:
            return ""
        return build_watch_url(
            self.current_info["imdb_id"],
            kind=self.current_info.get("kind", ""),
            season=self.season_spin.value(),
            episode=self.episode_spin.value(),
            auto_play="true",
            sub="en",
        )

    def _sync_episode_state(self, emit_change=False):
        if not self.current_info:
            return
        self.watch_url_label.setText(self.current_watch_url())
        if is_tv_kind(self.current_info.get("kind")):
            s = int(self.season_spin.value())
            e = int(self.episode_spin.value())
            self.current_info["last_season"] = s
            self.current_info["last_episode"] = e
            self.last_ep_badge.setText(f"Last watched: Season {s}, Episode {e}")
            self.last_ep_badge.setVisible(True)
            if emit_change:
                self.episode_progress_changed.emit(dict(self.current_info))
        else:
            self.last_ep_badge.setVisible(False)

    def _on_episode_changed(self):
        self._sync_episode_state(emit_change=True)

    def _emit_watch_now(self):
        url = self.current_watch_url()
        if url:
            self._sync_episode_state(emit_change=True)
            self.watch_now_requested.emit(url, dict(self.current_info))

    def _emit_archive_search(self):
        title = self.current_info.get("title", "")
        if title:
            self.search_archive_requested.emit(title)

    def load_film(self, info):
        self.current_info = dict(info)
        self.scroll.verticalScrollBar().setValue(0)

        year_text = f" ({info['year']})" if info.get("year") else ""
        self.title_label.setText(f"{info['title']}{year_text}")
        self.imdb_id_label.setText(f"IMDb: {info['imdb_id']}")
        if info.get("kind"):
            self.meta_line_label.setText(str(info["kind"]).title())
            self.meta_line_label.setVisible(True)
        else:
            self.meta_line_label.setVisible(False)

        cast_part = f"Cast: {info['cast']}" if info.get("cast") else "Cast: Not listed"
        self.cast_label.setText(cast_part)

        tv = is_tv_kind(info.get("kind"))
        for w in (self.season_label, self.season_spin, self.episode_label, self.episode_spin):
            w.setVisible(tv)
        saved_season = int(info.get("last_season") or 1)
        saved_episode = int(info.get("last_episode") or 1)
        self.season_spin.blockSignals(True)
        self.episode_spin.blockSignals(True)
        self.season_spin.setValue(saved_season)
        self.episode_spin.setValue(saved_episode)
        self.season_spin.blockSignals(False)
        self.episode_spin.blockSignals(False)
        self._sync_episode_state(emit_change=False)

        self.desc_label.setText("Loading description...")
        self.art_label.setPixmap(QPixmap())
        self.art_label.setText("Loading..." if info.get("poster_url") else "No poster")

    def set_poster(self, data):
        pix = QPixmap()
        if data and pix.loadFromData(data):
            scaled = pix.scaled(
                self.art_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self.art_label.setPixmap(scaled)
        else:
            self.art_label.setPixmap(QPixmap())
            self.art_label.setText("No poster")

    def set_description(self, text):
        self.desc_label.setText(text)


class Window(QMainWindow):
    finished = Signal(object, object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Film Shelf")
        self.pool = ThreadPoolExecutor(max_workers=8)
        self.finished.connect(self.deliver, Qt.QueuedConnection)
        self.generation = 0
        self.detail_generation = 0
        self.player = None
        self.recent_items = load_recent()

        nav = QFrame()
        nav.setObjectName("navBar")
        top = QHBoxLayout(nav)
        top.setContentsMargins(16, 12, 16, 12)
        top.setSpacing(10)

        brand = QLabel("FILM SHELF")
        brand.setObjectName("brandLabel")

        self.home_btn = QPushButton("Home")
        self.home_btn.clicked.connect(self.show_home)
        self.archive_btn = QPushButton("Archive")
        self.archive_btn.clicked.connect(self.show_archive)
        self.mine_btn = QPushButton("My Videos")
        self.mine_btn.clicked.connect(self.show_library)
        self.imdb_btn = QPushButton("Search IMDb")
        self.imdb_btn.setObjectName("primaryBtn")
        self.imdb_btn.clicked.connect(self.show_imdb)

        self.search = QLineEdit(placeholderText="Search films or shows...")
        self.search.returnPressed.connect(self.show_imdb)

        top.addWidget(brand)
        top.addWidget(self.home_btn)
        top.addWidget(self.archive_btn)
        top.addWidget(self.mine_btn)
        top.addWidget(self.search, stretch=1)
        top.addWidget(self.imdb_btn)

        self.home_page = QWidget()
        home_layout = QVBoxLayout(self.home_page)
        home_layout.setContentsMargins(22, 18, 22, 18)
        home_layout.setSpacing(14)

        self.welcome_card = QFrame()
        self.welcome_card.setObjectName("card")
        welcome_layout = QHBoxLayout(self.welcome_card)
        welcome_layout.setContentsMargins(18, 14, 18, 14)
        welcome_layout.setSpacing(16)

        welcome_text_col = QVBoxLayout()
        welcome_text_col.setSpacing(4)
        welcome_title = QLabel("Welcome to Film Shelf — Adblocker Recommended for Chrome")
        welcome_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #ffffff;")
        welcome_body = QLabel(
            "Playback opens in Google Chrome. Install an adblocker extension (such as uBlock Origin Lite) "
            "in Chrome first for smoother viewing, then close or switch back to Film Shelf when done."
        )
        welcome_body.setWordWrap(True)
        welcome_body.setStyleSheet("color: #c2cedf; font-size: 14px;")
        welcome_text_col.addWidget(welcome_title)
        welcome_text_col.addWidget(welcome_body)

        self.install_adblock_btn = QPushButton("Install uBlock Origin Lite in Chrome")
        self.install_adblock_btn.setObjectName("primaryBtn")
        self.install_adblock_btn.clicked.connect(self.open_adblocker_in_chrome)

        self.return_shelf_btn = QPushButton("Return to Shelf")
        self.return_shelf_btn.clicked.connect(self.return_from_welcome)

        welcome_layout.addLayout(welcome_text_col, stretch=1)
        welcome_layout.addWidget(self.install_adblock_btn)
        welcome_layout.addWidget(self.return_shelf_btn)

        home_header = QHBoxLayout()
        home_title = QLabel("Recently Loaded")
        home_title.setObjectName("sectionTitle")
        self.clear_recent_btn = QPushButton("Clear Recent")
        self.clear_recent_btn.clicked.connect(self.clear_recent)
        home_header.addWidget(home_title)
        home_header.addStretch()
        home_header.addWidget(self.clear_recent_btn)

        self.recent_grid = QListWidget()
        self.recent_grid.setViewMode(QListView.IconMode)
        self.recent_grid.setResizeMode(QListView.Adjust)
        self.recent_grid.setMovement(QListView.Static)
        self.recent_grid.setIconSize(QSize(130, 190))
        self.recent_grid.setGridSize(QSize(195, 275))
        self.recent_grid.setWordWrap(True)
        self.recent_grid.setSpacing(10)
        self.recent_grid.itemActivated.connect(self.activate_item)

        self.home_empty_label = QLabel(
            "Nothing here yet. Search IMDb or browse Archive to start building your shelf."
        )
        self.home_empty_label.setAlignment(Qt.AlignCenter)
        self.home_empty_label.setStyleSheet("color: #7c8aa0; font-size: 16px; padding: 40px;")

        home_layout.addWidget(self.welcome_card)
        home_layout.addLayout(home_header)
        home_layout.addWidget(self.home_empty_label)
        home_layout.addWidget(self.recent_grid, stretch=1)

        self.results_page = QWidget()
        res_layout = QVBoxLayout(self.results_page)
        res_layout.setContentsMargins(20, 14, 20, 14)
        res_layout.setSpacing(10)

        self.results_title = QLabel("Results")
        self.results_title.setObjectName("sectionTitle")

        self.grid = QListWidget()
        self.grid.setViewMode(QListView.ListMode)
        self.grid.setResizeMode(QListView.Adjust)
        self.grid.setMovement(QListView.Static)
        self.grid.setIconSize(QSize(84, 124))
        self.grid.setWordWrap(True)
        self.grid.setSpacing(4)
        self.grid.itemActivated.connect(self.activate_item)

        res_layout.addWidget(self.results_title)
        res_layout.addWidget(self.grid, stretch=1)

        self.detail_page = FilmDetailPage()
        self.detail_page.back_requested.connect(self.show_previous_or_home)
        self.detail_page.search_archive_requested.connect(self.search_archive_by_title)
        self.detail_page.watch_now_requested.connect(self._on_watch_now)
        self.detail_page.episode_progress_changed.connect(self._on_episode_progress_changed)
        self.detail_page.status_message.connect(self.statusBar().showMessage)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.results_page)
        self.stack.addWidget(self.detail_page)
        self.last_list_page = self.home_page

        root = QVBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(nav)
        root.addWidget(self.stack, stretch=1)

        body = QWidget()
        body.setLayout(root)
        self.setCentralWidget(body)

        self.setStatusBar(QStatusBar())
        hints = QLabel("F1 Home  •  F2 Archive  •  F3 Videos  •  F4 Search  •  Esc Back")
        hints.setStyleSheet("color: #7c8aa0; padding-right: 8px;")
        self.statusBar().addPermanentWidget(hints)

        QShortcut(QKeySequence("Escape"), self, self.handle_escape)
        QShortcut(QKeySequence("F1"), self, self.show_home)
        QShortcut(QKeySequence("F2"), self, self.show_archive)
        QShortcut(QKeySequence("F3"), self, self.show_library)
        QShortcut(QKeySequence("F4"), self, self.focus_search)

        self.setStyleSheet(APP_STYLE)

    def open_adblocker_in_chrome(self):
        self.open_in_chrome(
            UBLOCK_LITE_URL,
            status_text="Opened uBlock Origin Lite in Chrome. Install it, then click Return to Shelf.",
        )
        self.return_shelf_btn.setFocus()

    def return_from_welcome(self):
        self.show_home()
        if self.recent_grid.count():
            self.recent_grid.setCurrentRow(0)
            self.recent_grid.setFocus()
        else:
            self.search.setFocus()
        self.statusBar().showMessage("Returned to Film Shelf")

    def open_in_chrome(self, watch_url, status_text=None):
        cmd = chrome_command(watch_url)
        if not cmd:
            logging.warning("Google Chrome not found for %s", watch_url)
            self.statusBar().showMessage(
                "Google Chrome not found. Run ./run.sh --setup to install com.google.Chrome."
            )
            return
        logging.info("Launching Chrome: %s", cmd)
        try:
            LOG.parent.mkdir(parents=True, exist_ok=True)
            with LOG.open("a") as log:
                subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
            self.statusBar().showMessage(status_text or f"Opened in Chrome: {watch_url}")
        except OSError as e:
            logging.exception("Failed to launch Chrome")
            self.statusBar().showMessage(f"Could not launch Chrome: {e}")

    def _on_episode_progress_changed(self, info):
        self.add_recent("imdb", info)

    def _on_watch_now(self, watch_url, info):
        self.add_recent("imdb", info)
        self.open_in_chrome(watch_url)

    def handle_escape(self):
        if self.stack.currentWidget() is self.detail_page:
            self.show_previous_or_home()
        elif self.stack.currentWidget() is self.results_page:
            self.show_home()
        else:
            self.close()

    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def show_previous_or_home(self):
        self.stack.setCurrentWidget(self.last_list_page)
        if self.last_list_page is self.home_page:
            self.refresh_home()
            if self.recent_grid.count():
                self.recent_grid.setFocus()
        elif self.grid.count():
            self.grid.setFocus()

    def _get_saved_imdb_info(self, imdb_id):
        key = f"imdb:{imdb_id}"
        for entry in self.recent_items:
            if entry.get("key") == key and isinstance(entry.get("payload"), dict):
                return entry["payload"]
        return None

    def add_recent(self, kind, payload):
        if kind == "imdb":
            key = f"imdb:{payload['imdb_id']}"
            existing = self._get_saved_imdb_info(payload["imdb_id"]) or {}
            merged = dict(existing)
            merged.update(payload)
            if is_tv_kind(merged.get("kind")):
                merged["last_season"] = int(merged.get("last_season") or 1)
                merged["last_episode"] = int(merged.get("last_episode") or 1)
            payload = merged
            label = f"{payload['title']}" + (f" ({payload['year']})" if payload.get("year") else "")
            poster = payload.get("poster_url", "")
        elif kind == "archive":
            key = f"archive:{payload['identifier']}"
            label = payload.get("title", payload["identifier"])
            poster = f"https://archive.org/services/img/{urllib.parse.quote(payload['identifier'])}"
        else:
            key = f"file:{payload['path']}"
            label = payload.get("title", Path(payload["path"]).stem)
            poster = ""

        entry = {"key": key, "kind": kind, "label": label, "poster_url": poster, "payload": payload}
        entry["label"] = format_recent_label(entry)
        self.recent_items = [r for r in self.recent_items if r.get("key") != key]
        self.recent_items.insert(0, entry)
        save_recent(self.recent_items)

    def clear_recent(self):
        self.recent_items = []
        save_recent(self.recent_items)
        self.refresh_home()
        self.statusBar().showMessage("Cleared recently loaded titles")

    def show_home(self):
        self.last_list_page = self.home_page
        self.stack.setCurrentWidget(self.home_page)
        self.refresh_home()
        if self.recent_grid.count():
            self.recent_grid.setCurrentRow(0)
            self.recent_grid.setFocus()
        else:
            self.install_adblock_btn.setFocus()
        self.statusBar().showMessage(f"{len(self.recent_items)} recently loaded")

    def refresh_home(self):
        self.generation += 1
        gen = self.generation
        self.recent_grid.clear()
        has_items = bool(self.recent_items)
        self.home_empty_label.setVisible(not has_items)
        self.recent_grid.setVisible(has_items)
        self.clear_recent_btn.setVisible(has_items)

        for entry in self.recent_items:
            item = QListWidgetItem(format_recent_label(entry))
            item.setTextAlignment(Qt.AlignCenter)
            kind = entry["kind"]
            payload = entry["payload"]
            if kind == "imdb":
                item.setData(Qt.UserRole, ("imdb", payload))
            elif kind == "archive":
                item.setData(Qt.UserRole, ("archive", payload["identifier"], payload.get("title", "")))
            else:
                item.setData(Qt.UserRole, ("file", payload["path"]))
            self.recent_grid.addItem(item)

            if entry.get("poster_url"):
                self.run_job(
                    lambda data, i=item: self.set_art(i, data, gen),
                    lambda u=entry["poster_url"]: fetch(u, quiet=True),
                    quiet=True,
                )

    def run_job(self, done, fn, *args, quiet=False):
        def work():
            try:
                self.finished.emit(done, fn(*args))
            except Exception as e:
                if not quiet:
                    logging.exception("%s failed: %s", fn.__name__, args)
                self.finished.emit(self.show_error, str(e))

        self.pool.submit(work)

    def deliver(self, done, result):
        done(result)

    def show_error(self, message):
        self.statusBar().showMessage("Error: " + message)

    def closeEvent(self, event):
        self.pool.shutdown(wait=False, cancel_futures=True)
        super().closeEvent(event)

    def show_archive(self):
        self.last_list_page = self.results_page
        self.stack.setCurrentWidget(self.results_page)
        self.results_title.setText("Internet Archive")
        self.generation += 1
        current = self.generation
        self.grid.clear()
        self.statusBar().showMessage("Loading Internet Archive...")
        self.run_job(lambda docs: self.fill_archive(docs, current),
                     search_archive, self.search.text())

    def fill_archive(self, docs, generation):
        if generation != self.generation:
            return
        for d in docs:
            title = str(d.get("title", d["identifier"]))
            item = QListWidgetItem(title)
            item.setData(Qt.UserRole, ("archive", d["identifier"], title))
            self.grid.addItem(item)
            url = "https://archive.org/services/img/" + urllib.parse.quote(d["identifier"])
            self.run_job(
                lambda data, i=item: self.set_art(i, data, generation),
                lambda u=url: fetch(u, quiet=True),
                quiet=True,
            )
        self.statusBar().showMessage(f"{len(docs)} films")
        self.focus_first()

    def show_imdb(self):
        query = self.search.text().strip()
        if not query:
            self.statusBar().showMessage("Type a film or show title first")
            self.search.setFocus()
            return
        self.last_list_page = self.results_page
        self.stack.setCurrentWidget(self.results_page)
        self.results_title.setText(f'IMDb Results for "{query}"')
        self.generation += 1
        current = self.generation
        self.grid.clear()
        self.statusBar().showMessage("Searching IMDb...")
        self.run_job(lambda items: self.fill_imdb(items, current),
                     search_imdb, query)

    def fill_imdb(self, items, generation):
        if generation != self.generation:
            return
        for info in items:
            saved = self._get_saved_imdb_info(info["imdb_id"])
            merged = dict(info)
            if saved:
                if saved.get("last_season"):
                    merged["last_season"] = saved["last_season"]
                if saved.get("last_episode"):
                    merged["last_episode"] = saved["last_episode"]
            year_part = f" ({merged['year']})" if merged.get("year") else ""
            cast_part = f"\nCast: {merged['cast']}" if merged.get("cast") else ""
            ep_part = ""
            if is_tv_kind(merged.get("kind")) and merged.get("last_episode"):
                s_num = int(merged.get("last_season") or 1)
                e_num = int(merged.get("last_episode") or 1)
                ep_part = f"  •  Last: S{s_num:02d}E{e_num:02d}"
            label = f"{merged['title']}{year_part}  •  {merged['imdb_id']}{ep_part}{cast_part}"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, ("imdb", merged))
            self.grid.addItem(item)
            if merged.get("poster_url"):
                self.run_job(
                    lambda data, i=item: self.set_art(i, data, generation),
                    lambda u=merged["poster_url"]: fetch(u, quiet=True),
                    quiet=True,
                )
        self.statusBar().showMessage(f"{len(items)} IMDb matches")
        self.focus_first()

    def search_archive_by_title(self, title):
        self.search.setText(title)
        self.show_archive()

    def open_imdb_detail(self, info):
        saved = self._get_saved_imdb_info(info["imdb_id"])
        merged = dict(info)
        if saved:
            if saved.get("last_season"):
                merged["last_season"] = saved["last_season"]
            if saved.get("last_episode"):
                merged["last_episode"] = saved["last_episode"]
        self.add_recent("imdb", merged)
        self.detail_generation += 1
        gen = self.detail_generation
        self.detail_page.load_film(merged)
        self.stack.setCurrentWidget(self.detail_page)
        self.detail_page.watch_now_btn.setFocus()
        self.statusBar().showMessage(f"{merged['title']}  •  IMDb {merged['imdb_id']}")

        if merged.get("poster_url"):
            self.run_job(
                lambda data: self._apply_detail_poster(data, gen),
                lambda u=merged["poster_url"]: fetch(u, quiet=True),
                quiet=True,
            )
        else:
            self.detail_page.set_poster(b"")

        self.run_job(
            lambda desc: self._apply_detail_description(desc, gen),
            fetch_imdb_description,
            merged["imdb_id"],
        )

    def _apply_detail_poster(self, data, gen):
        if gen == self.detail_generation:
            self.detail_page.set_poster(data)

    def _apply_detail_description(self, desc, gen):
        if gen == self.detail_generation:
            self.detail_page.set_description(desc)

    def set_art(self, item, data, generation):
        pix = QPixmap()
        if generation == self.generation and data and pix.loadFromData(data):
            item.setIcon(QIcon(pix))

    def show_library(self):
        self.last_list_page = self.results_page
        self.stack.setCurrentWidget(self.results_page)
        self.results_title.setText("My Videos")
        self.generation += 1
        self.grid.clear()
        words = self.search.text().lower()
        files = sorted(
            p
            for p in LIBRARY.rglob("*")
            if p.suffix.lower() in VIDEO_TYPES and words in p.stem.lower()
        )
        for p in files:
            item = QListWidgetItem(p.stem)
            item.setData(Qt.UserRole, ("file", str(p)))
            self.grid.addItem(item)
        self.statusBar().showMessage(f"{len(files)} videos in {LIBRARY}")
        self.focus_first()

    def focus_first(self):
        if self.grid.count():
            self.grid.setCurrentRow(0)
            self.grid.setFocus()

    def activate_item(self, item):
        data = item.data(Qt.UserRole)
        kind = data[0]
        if kind == "imdb":
            self.open_imdb_detail(data[1])
        elif kind == "file":
            path = data[1]
            self.add_recent("file", {"path": path, "title": Path(path).stem})
            self.launch(path)
        else:
            identifier = data[1]
            title = data[2] if len(data) > 2 else identifier
            self.add_recent("archive", {"identifier": identifier, "title": title})
            self.statusBar().showMessage("Opening...")
            self.run_job(self.launch, archive_stream, identifier)

    def launch(self, target, retries=3):
        if self.player and self.player.poll() is None:
            return
        command = player_command(target)
        logging.info("Playing: %s", command)
        try:
            LOG.parent.mkdir(parents=True, exist_ok=True)
            with LOG.open("a") as log:
                self.player = player = subprocess.Popen(
                    command, stdout=log, stderr=subprocess.STDOUT
                )
            self.statusBar().showMessage("Starting player...")
            QTimer.singleShot(
                1000, lambda: self.check_player(player, target, retries)
            )
        except OSError as e:
            logging.exception("Could not start mpv")
            self.statusBar().showMessage(f"Could not start mpv: {e}")

    def check_player(self, player, target, retries):
        code = player.poll()
        if code is None:
            QTimer.singleShot(
                1000, lambda: self.check_player(player, target, retries)
            )
            return
        logging.info("Player exit code: %s", code)
        if code == 2 and retries:
            self.launch(target, retries - 1)
            self.statusBar().showMessage("Server error, trying again...")
        elif code:
            self.statusBar().showMessage(
                f"Couldn't play this film. Try again later. Log: {LOG}"
            )
        else:
            self.statusBar().showMessage("Ready")


if __name__ == "__main__":
    start_logging()
    app = QApplication(sys.argv)
    window = Window()
    window.showFullScreen()
    window.show_home()
    sys.exit(app.exec())