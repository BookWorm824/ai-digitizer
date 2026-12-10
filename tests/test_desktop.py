"""The desktop program (roadmap Step 1): its own window around the same screens."""

from __future__ import annotations

import inspect
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app import desktop
from app.api.server import app


def test_file_names_come_from_the_download_header():
    assert desktop._filename('attachment; filename="my logo.pes"') == "my logo.pes"
    assert desktop._filename("attachment; filename*=utf-8''my%20logo.pes") == "my logo.pes"
    assert desktop._filename('attachment; filename="../../evil.dst"') == "evil.dst"
    assert desktop._filename("") == ""


def test_the_window_helper_shows_the_page_only_its_own_actions():
    # pywebview hands the page every public attribute of this object and walks into each
    # one. A public attribute holding the window made it walk Windows' own objects and
    # freeze the whole program, so everything that isn't an action must stay private.
    b = desktop.Bridge("http://127.0.0.1:1/")
    b._window = object()
    public = [n for n in vars(b) if not n.startswith("_")]
    assert public == []
    actions = {n for n, v in inspect.getmembers(b, inspect.ismethod) if not n.startswith("_")}
    assert {"save_as", "open_file", "show_folder", "toggle_full_screen", "quit"} <= actions


def test_without_a_program_window_it_opens_in_the_browser(monkeypatch):
    opened = []
    monkeypatch.setattr(desktop, "_webview2_ok", lambda: False)
    monkeypatch.setattr(desktop, "_already_open", lambda: False)
    monkeypatch.setattr(desktop.webbrowser, "open", opened.append)
    desktop.run(8799, in_use=True)          # server "already running": nothing to wait for
    assert opened == ["http://127.0.0.1:8799/"]


def test_screen_files_are_always_checked_for_a_newer_copy():
    c = TestClient(app)
    for name in ("/", "/app.js", "/style.css"):
        r = c.get(name)
        assert r.status_code == 200
        assert r.headers["cache-control"] == "no-cache"


def test_a_run_that_never_closed_is_noticed(data_dir):
    # The program notes when it opens and clears the note when it closes properly. A note
    # left behind (a crash, a power cut) makes the first screen say the design was saved.
    assert desktop._mark_open() is False
    assert desktop._mark_open() is True          # opened again without closing
    desktop._mark_closed()
    assert desktop._mark_open() is False
    desktop._mark_closed()
    desktop._mark_closed()                       # closing twice is harmless


def test_every_part_the_screens_use_is_on_the_page():
    # app.js finds parts of the page by id; a missing one stops the whole screen working.
    root = Path(__file__).resolve().parents[1] / "web"
    js = (root / "app.js").read_text(encoding="utf-8")
    page = (root / "index.html").read_text(encoding="utf-8")
    used = set(re.findall(r"\$\('#([A-Za-z][\w-]*)'\)", js))
    ids = set(re.findall(r'\bid="([^"]+)"', page))
    assert used, "no ids found"
    assert sorted(used - ids) == []


def test_undo_steps_are_kept_with_a_saved_project(data_dir, tmp_path):
    from app import projects
    src = tmp_path / "cleanup"
    src.mkdir()
    (src / "source.png").write_bytes(b"png")
    settings = {"colors": 3, "edits": [{"type": "delete", "at": [0.5, 0.5]}],
                "past": [{"label": "Bigger", "sizeIn": None, "edits": []}],
                "future": [{"label": "Delete", "sizeIn": 4, "edits": []}]}
    projects.save("abcdef123456", "logo", src, {"versions": []}, (100, 100), "tshirt",
                  settings, {"stitches": 10}, None)
    back = projects.load("abcdef123456")["settings"]
    assert back["past"][0]["label"] == "Bigger"
    assert back["future"][0]["sizeIn"] == 4
