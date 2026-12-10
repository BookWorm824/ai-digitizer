"""The digitizer as a desktop program: its own window, icon and taskbar button, no browser.

    pythonw -m app            (start.bat and the desktop shortcut do this for you)

The local server runs inside the program on this computer only, and the screens are shown
in a program window (Microsoft Edge WebView2, part of Windows 11). If that window can't be
made, the app opens in the normal web browser instead, so it always starts.

Training notes behind this: research_notes/Desktop program/notes.md (pywebview 6).
"""

from __future__ import annotations

import ctypes
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from . import __version__, config

TITLE = "AI Embroidery Digitizer"
APP_ID = "MorgansCorner.AIEmbroideryDigitizer"
ICON = Path(__file__).resolve().parents[1] / "web" / "digitizer.ico"
MUTEX_NAME = "Local\\AIEmbroideryDigitizerWindow"
ERROR_ALREADY_EXISTS = 183


def _quiet_console() -> None:
    """pythonw has no console: send anything printed to a log file instead of failing."""
    if sys.stdout is None or sys.stderr is None:
        log = open(config.data_dir() / "app.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log


def _message(text: str) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(None, text, TITLE, 0x40)
    except Exception:   # noqa: BLE001 - not on Windows
        print(text)


def _already_open() -> bool:
    """True if another copy of the program window is open (a Windows named mutex)."""
    try:
        k32 = ctypes.windll.kernel32
        handle = k32.CreateMutexW(None, False, MUTEX_NAME)
        _already_open.handle = handle            # kept alive for as long as we run
        return k32.GetLastError() == ERROR_ALREADY_EXISTS
    except Exception:   # noqa: BLE001
        return False


def _webview2_ok() -> bool:
    """WebView2 is built into Windows 11; check anyway so a missing one falls back."""
    try:
        import winreg
    except ImportError:
        return False
    key = r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for root, path in ((winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\WOW6432Node" + key[8:]),
                       (winreg.HKEY_LOCAL_MACHINE, key), (winreg.HKEY_CURRENT_USER, key)):
        try:
            with winreg.OpenKey(root, path) as k:
                v, _ = winreg.QueryValueEx(k, "pv")
                if v and v != "0.0.0.0":
                    return True
        except OSError:
            continue
    return False


def _window_place() -> dict:
    try:
        p = json.loads((config.data_dir() / "window.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    # a saved place that is no longer on any screen (a monitor was unplugged) is dropped
    try:
        u = ctypes.windll.user32
        vx, vy = u.GetSystemMetrics(76), u.GetSystemMetrics(77)
        vw, vh = u.GetSystemMetrics(78), u.GetSystemMetrics(79)
        if not (vx - 50 <= p.get("x", 0) < vx + vw - 100 and vy - 50 <= p.get("y", 0) < vy + vh - 100):
            p.pop("x", None)
            p.pop("y", None)
    except Exception:   # noqa: BLE001
        pass
    return p


def _mark_open() -> bool:
    """Note that the program is open. True if the last run never closed properly (a crash,
    a power cut, or the program being ended from Task Manager), so the screens can say the
    design was saved."""
    marker = config.data_dir() / "open.flag"
    crashed = marker.exists()
    try:
        marker.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass
    return crashed


def _mark_closed() -> None:
    try:
        (config.data_dir() / "open.flag").unlink()
    except OSError:
        pass


def _filename(disposition: str) -> str:
    """The file name from a Content-Disposition header (either spelling)."""
    for part in disposition.split(";"):
        k, _, v = part.strip().partition("=")
        if k.lower() == "filename*" and "''" in v:
            return os.path.basename(urllib.parse.unquote(v.split("''", 1)[1]))
    for part in disposition.split(";"):
        k, _, v = part.strip().partition("=")
        if k.lower() == "filename":
            return os.path.basename(v.strip('"'))
    return ""


class Bridge:
    """What the screens can ask the program for (window.pywebview.api.* in app.js)."""

    def __init__(self, base_url: str):
        self._base = base_url
        self._window = None
        self._folder = ""                     # the last folder a file was saved to
        self._crashed = False                 # the last run didn't close properly

    def is_desktop(self) -> bool:
        return True

    def version(self) -> str:
        return __version__

    def closed_badly(self) -> bool:
        return self._crashed

    def save_as(self, url: str) -> dict:
        """Get a file from the app, then ask where to save it (the Windows Save box)."""
        import webview
        full = urllib.parse.urljoin(self._base, url)
        try:
            with urllib.request.urlopen(full, timeout=300) as r:
                data = r.read()
                name = _filename(r.headers.get("Content-Disposition", "")) or "design"
        except Exception as e:  # noqa: BLE001
            msg = "That file isn't ready yet. Please try again."
            try:
                msg = json.loads(e.read()).get("detail", msg)       # type: ignore[attr-defined]
            except Exception:   # noqa: BLE001
                pass
            return {"saved": False, "error": msg if isinstance(msg, str) else None}
        ext = os.path.splitext(name)[1].lstrip(".").lower()
        kinds = (f"{ext.upper()} file (*.{ext})", "All files (*.*)") if ext.isalnum() else ("All files (*.*)",)
        where = self._window.create_file_dialog(
            webview.FileDialog.SAVE, directory=self._folder or str(Path.home() / "Downloads"),
            save_filename=name, file_types=kinds)
        if not where:
            return {"saved": False}
        target = Path(where if isinstance(where, str) else where[0])
        try:
            target.write_bytes(data)
        except OSError:
            return {"saved": False, "error": "Couldn't save there. Try another folder."}
        self._folder = str(target.parent)
        return {"saved": True, "path": str(target), "name": target.name}

    def open_file(self, path: str) -> None:
        """Open a saved file with its usual program (the worksheet PDF, for printing)."""
        try:
            os.startfile(path)      # noqa: S606 - a file the user just chose to save
        except OSError:
            pass

    def show_folder(self, path: str) -> None:
        try:
            os.startfile(os.path.dirname(path))     # noqa: S606
        except OSError:
            pass

    def toggle_full_screen(self) -> None:
        self._window.toggle_fullscreen()

    def quit(self) -> None:
        self._window.destroy()


def _start_server(port: int):
    import uvicorn
    server = uvicorn.Server(uvicorn.Config("app.api.server:app", host="127.0.0.1", port=port,
                                           log_level="warning", log_config=None))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    for _ in range(400):                         # up to 20 s
        if server.started:
            return server
        if not t.is_alive():
            break
        time.sleep(0.05)
    return server if server.started else None


def run(port: int, in_use: bool) -> None:
    """Open the program window. `in_use`: the server is already running on `port`."""
    _quiet_console()
    url = f"http://127.0.0.1:{port}/"
    if _already_open():
        _message("The digitizer is already open. Look for it on the taskbar.")
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)   # our own icon
    except Exception:   # noqa: BLE001
        pass
    server = None
    if not in_use:
        server = _start_server(port)
        if server is None:
            _message("The digitizer couldn't start. Please restart the computer and try again.")
            return
    try:
        if not _webview2_ok():
            raise RuntimeError("no WebView2")
        import webview
    except Exception:   # noqa: BLE001 - no program window here: use the web browser
        webbrowser.open(url)
        if server is not None:
            while not server.should_exit:
                time.sleep(1)
        return

    webview.settings["ALLOW_DOWNLOADS"] = True         # downloads still work without the bridge
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    place = _window_place()
    bridge = Bridge(url)
    window = webview.create_window(
        TITLE, url, js_api=bridge, width=int(place.get("width", 1400)),
        height=int(place.get("height", 900)), x=place.get("x"), y=place.get("y"),
        maximized=bool(place.get("maximized", False)), min_size=(1000, 680),
        background_color="#f5efe4", text_select=True)
    bridge._window = window
    bridge._crashed = _mark_open()

    def remember_place():
        try:
            st = {"width": window.width, "height": window.height, "x": window.x, "y": window.y,
                  "maximized": getattr(window, "maximized", False)}
            (config.data_dir() / "window.json").write_text(json.dumps(st), encoding="utf-8")
        except Exception:   # noqa: BLE001
            pass

    window.events.closing += remember_place
    if server is not None:
        window.events.closed += lambda: setattr(server, "should_exit", True)
    try:
        webview.start(icon=str(ICON), private_mode=False,
                      storage_path=str(config.data_dir() / "window"))
    finally:
        _mark_closed()
