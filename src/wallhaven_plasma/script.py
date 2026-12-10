#!/usr/bin/env python3
"""
Interactive terminal wallpaper generator for KDE Plasma.
Downloads random wallpapers from Wallhaven into a folder.
KDE Plasma's existing slideshow feature picks them up automatically.
"""

import curses
import json
import os
import time
import threading
import requests
from pathlib import Path

# Config
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "wallhaven-wallpaper"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "wallpaper_dir": str(CONFIG_DIR / "wallpapers"),
    "category": "general",     # general | anime | people | any
    "purity": "sfw",           # sfw | sketchy | any
    "min_resolution": "1920x1080",
    "interval_seconds": 60,
    "api_key": "",              # It is not mandatory, but you can get one at https://wallhaven.cc/settings/account
    "search_query": "",         # Empty means no keyword filter
}

CATEGORY_MAP = {
    "general": "100",
    "anime": "010",
    "people": "001",
    "any": "111",
}

PURITY_MAP = {
    "sfw": "100",
    "sketchy": "110",
    "any": "111",
}

RESOLUTION_OPTIONS = ["1920x1080", "2560x1440", "3840x2160", "any"]


def load_config():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r") as f:
                cfg = json.load(f)
            # Merge with defaults so new keys are handled
            return {**DEFAULT_CONFIG, **cfg}, True
        except (json.JSONDecodeError, OSError):
            return dict(DEFAULT_CONFIG), False
    return dict(DEFAULT_CONFIG), True


def save_config(cfg):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)


# Download logic
def fetch_wallpaper(cfg):
    """Fetch one random wallpaper. Returns (filename, error_message)."""
    os.makedirs(cfg["wallpaper_dir"], exist_ok=True)

    params = {
        "sorting": "random",
        "purity": PURITY_MAP.get(cfg["purity"], "100"),
        "categories": CATEGORY_MAP.get(cfg["category"], "100"),
    }
    if cfg["min_resolution"] != "any":
        params["atleast"] = cfg["min_resolution"]
    if cfg["api_key"]:
        params["apikey"] = cfg["api_key"]
    if cfg["search_query"]:
        params["q"] = cfg["search_query"]

    try:
        r = requests.get(
            "https://wallhaven.cc/api/v1/search",
            params=params,
            timeout=30,
        )
        r.raise_for_status() 
        data = r.json()
    except requests.RequestException as e:
        return None, f"API error: {e}"

    if not data.get("data"):
        return None, "No wallpapers matched your filters."

    info = data["data"][0]
    image_url = info["path"]
    wallpaper_id = info["id"]
    ext = info.get("file_type", "image/jpeg").split("/")[-1]
    if ext == "jpeg":
        ext = "jpg"
    filename = f"wallhaven-{wallpaper_id}.{ext}"
    save_path = os.path.join(cfg["wallpaper_dir"], filename)

    if os.path.exists(save_path):
        return filename, "already exists (skipped download)"

    try:
        img = requests.get(image_url, timeout=60)
        img.raise_for_status()
        with open(save_path, "wb") as f:
            f.write(img.content)
    except requests.RequestException as e:
        return None, f"Download error: {e}"

    return filename, None


# UI helpers
def prompt_text(stdscr, prompt, default=""):
    """Simple line-input prompt on the curses screen."""
    curses.echo()
    stdscr.addstr(f"{prompt} [{default}]: ")
    stdscr.refresh()
    s = stdscr.getstr().decode().strip()
    curses.noecho()
    return s or default


def prompt_choice(stdscr, title, options, default_idx=0):
    """Arrow-key menu. Returns the chosen option string."""
    idx = default_idx
    while True:
        stdscr.clear()
        stdscr.addstr(0, 0, title)
        for i, opt in enumerate(options):
            marker = "->" if i == idx else "  "
            stdscr.addstr(i + 2, 2, f"{marker} {opt}")
        stdscr.addstr(len(options) + 4, 0,
                      "Up/Down to move, Enter to select")
        stdscr.refresh()

        key = stdscr.getch()
        if key in (curses.KEY_UP, ord("k")):
            idx = (idx - 1) % len(options)
        elif key in (curses.KEY_DOWN, ord("j")):
            idx = (idx + 1) % len(options)
        elif key in (curses.KEY_ENTER, 10, 13):
            return options[idx]

def safe_addstr(win, y, x, text, attr=0):
    """addstr that silently ignores out-of-bounds writes."""
    h, w = win.getmaxyx()
    if y < 0 or y >= h or x < 0 or x >= w:
        return
    # Truncate so we never write past the last column on the last row
    max_len = w - x - 1
    if max_len <= 0:
        return
    try:
        win.addstr(y, x, text[:max_len], attr)
    except curses.error:
        pass


def setup_wizard(stdscr, cfg):
    TITLE = "=== Keyword / Tag Inspiration ==="
    """Ask the user for all preferences. Returns updated cfg dict."""
    stdscr.clear()
    stdscr.addstr(0, 0, "=== Wallpaper Setup Wizard ===")
    stdscr.addstr(1, 0, "(Press Ctrl+C to abort at any time)")
    stdscr.refresh()

    cfg["wallpaper_dir"] = prompt_text(
        stdscr, "Wallpaper folder", cfg["wallpaper_dir"])

    cats = list(CATEGORY_MAP.keys())
    cfg["category"] = prompt_choice(
        stdscr, "Category:", cats,
        cats.index(cfg["category"]) if cfg["category"] in cats else 0)

    purs = list(PURITY_MAP.keys())
    cfg["purity"] = prompt_choice(
        stdscr, "Purity:", purs,
        purs.index(cfg["purity"]) if cfg["purity"] in purs else 0)

    res = RESOLUTION_OPTIONS
    cfg["min_resolution"] = prompt_choice(
        stdscr, "Minimum resolution:", res,
        res.index(cfg["min_resolution"]) if cfg["min_resolution"] in res else 0)
    stdscr.clear()

    iv = prompt_text(stdscr, "Download interval (seconds)",
                     str(cfg["interval_seconds"]))
    try:
        cfg["interval_seconds"] = max(5, int(iv))
    except ValueError:
        cfg["interval_seconds"] = DEFAULT_CONFIG["interval_seconds"]

    # Keyword inspiration
    stdscr.clear()
    stdscr.addstr(0, 0, "=== Keyword / Tag Inspiration ===", curses.A_BOLD)
    stdscr.addstr(2, 0, "Use +tag to require, -tag to exclude. Examples:")
    examples = [
        ("Clean Minimal",   "+minimalism -text -logo"),
        ("Nature",          "+landscape +mountains -dark"),
        ("Cyberpunk",       "+cyberpunk -car -game"),
        ("Anime Scenery",   "+anime +scenery -girl"),
        ("Dark Moody",      "+dark +atmosphere -anime"),
        ("Space",           "+space +nebula -text"),
    ]
    for i, (label, query) in enumerate(examples):
        stdscr.addstr(4 + i, 2, f"{label:<16} {query}")
    stdscr.addstr(11, 0, "Press any key to continue to the input field...")
    stdscr.refresh()
    stdscr.getch()
    stdscr.clear()

    cfg["search_query"] = prompt_text(stdscr, "Keyword search (optional)", 
    cfg["search_query"])

    stdscr.refresh()
    stdscr.getch()
    stdscr.clear()

    cfg["api_key"] = prompt_text(
        stdscr, "Wallhaven API key (not mandatory)", cfg["api_key"])

    save_config(cfg)
    return cfg


# Main app
def run_app(stdscr, cfg):
    curses.curs_set(0)
    stdscr.nodelay(True)     # non-blocking getch
    stdscr.timeout(250)

    log = []                 # recent download messages
    last_fetch = 0.0
    next_fetch = 0.0
    fetch_in_progress = threading.Event()
    lock = threading.Lock()

    def do_fetch():
        """Run a fetch in a background thread so the UI stays responsive."""
        def worker():
            filename, err = fetch_wallpaper(cfg)
            ts = time.strftime("%H:%M:%S")
            with lock:
                if err and "already exists" not in (err or ""):
                    log.insert(0, f"[{ts}] ERROR: {err}")
                else:
                    log.insert(0, f"[{ts}] {filename or 'nothing'} {err or 'OK'}")
                del log[30:]   # keep last 30 lines
            fetch_in_progress.clear()

        if not fetch_in_progress.is_set():
            fetch_in_progress.set()
            threading.Thread(target=worker, daemon=True).start()

    # Trigger an immediate first fetch
    next_fetch = time.time()   # fire now

    while True:
        now = time.time()

        # Time-based trigger
        if now >= next_fetch and not fetch_in_progress.is_set():
            do_fetch()
            next_fetch = now + cfg["interval_seconds"]

        # Draw
        stdscr.erase()
        h, w = stdscr.getmaxyx()

        safe_addstr(stdscr, 1, 0, "-" * (w - 1))
        safe_addstr(stdscr, 2, 0, f"Folder:    {cfg['wallpaper_dir']}")
        safe_addstr(stdscr, 3, 0, f"Category:  {cfg['category']}")
        safe_addstr(stdscr, 4, 0, f"Purity:    {cfg['purity']}")
        safe_addstr(stdscr, 5, 0, f"Min res:   {cfg['min_resolution']}")
        safe_addstr(stdscr, 6, 0, f"Interval:  {cfg['interval_seconds']}s")
        safe_addstr(stdscr, 8, 0, f"Search query: {cfg['search_query']}")

        if fetch_in_progress.is_set():
            status = "DOWNLOADING..."
        else:
            secs = max(0, int(next_fetch - now))
            status = f"Next fetch in {secs}s"
        safe_addstr(stdscr, 7, 0, f"Status:    {status}")

        safe_addstr(stdscr, 9, 0, "Recent activity:", curses.A_BOLD)
        with lock:
            for i, line in enumerate(log[: max(0, h - 13)]):
                stdscr.addstr(10 + i, 2, line[: w - 3])

        safe_addstr(stdscr, h - 1, 0,
                      "[s] Fetch now  [c] Change settings  [q] Quit"
                      , curses.A_REVERSE)
        stdscr.refresh()

        # Input
        try:
            key = stdscr.getch()
        except curses.error:
            key = -1

        if key in (ord("q"), ord("Q")):
            break

        if key in (ord("s"), ord("S")):
            if not fetch_in_progress.is_set():
                do_fetch()

        if key in (ord("c"), ord("C")):
            stdscr.nodelay(False)
            cfg = setup_wizard(stdscr, cfg)
            next_fetch = time.time()   # re-fetch immediately after change
            stdscr.nodelay(True)

    # Clear the "downloading" flag so daemon thread can finish cleanly
    fetch_in_progress.clear()


def main():
    cfg, ok = load_config()

    # First-run setup
    first_run = not CONFIG_FILE.exists()

    def _main(stdscr):
        nonlocal cfg
        curses.curs_set(0)
        if CONFIG_FILE.exists():
            # Preguntar qué hacer con el config existente
            # Formateamos el título en una sola línea
            menu_title = f"Config encontrado en: {CONFIG_FILE} | ¿Qué quieres hacer?"
            choice = prompt_choice(
                stdscr,
                menu_title,
                [
                    "Usar el config existente",
                    "Reescribirlo (abrir wizard)",
                    "Salir",
                ],
                default_idx=0,
            )

            if choice == "Reescribirlo (abrir wizard)":
                cfg, ok = load_config()  # parte de los valores actuales como defaults
                cfg = setup_wizard(stdscr, cfg)

            elif choice == "Usar el config existente":
                cfg, ok = load_config()
                if not ok:
                    stdscr.clear()
                    safe_addstr(stdscr, 0, 0, "El config está corrupto. Abriendo wizard...")
                    stdscr.refresh()
                    time.sleep(1.5)
                    cfg = setup_wizard(stdscr, cfg)
            else:  # Salir
                return
        else:
            # No existe → crear con el wizard (se guardará junto al script)
            cfg = dict(DEFAULT_CONFIG)
            cfg = setup_wizard(stdscr, cfg)
        run_app(stdscr, cfg)

    try:
        curses.wrapper(_main)
    except KeyboardInterrupt:
        pass
    print("\nGoodbye.")


if __name__ == "__main__":
    main()