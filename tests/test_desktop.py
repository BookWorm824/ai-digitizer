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
    js = "".join((root / f).read_text(encoding="utf-8") for f in ("app.js", "edit-tools.js", "arrange-tools.js"))
    page = (root / "index.html").read_text(encoding="utf-8")
    used = set(re.findall(r"\$\('#([A-Za-z][\w-]*)'\)", js))
    assert '<script src="edit-tools.js">' in page
    assert '<script src="arrange-tools.js">' in page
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


def test_the_page_opens_and_closes_every_box_it_opens():
    # One stray </div> once moved the whole settings panel out of place (12-10).
    from html.parser import HTMLParser
    page = (Path(__file__).resolve().parents[1] / "web" / "index.html").read_text(encoding="utf-8")
    empty = {"meta", "link", "img", "input", "br", "hr", "source", "path", "circle", "line",
             "rect", "polygon", "polyline", "ellipse", "use", "stop", "col", "wbr"}
    problems, stack = [], []

    class Check(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag not in empty:
                stack.append((tag, self.getpos()[0]))

        def handle_startendtag(self, tag, attrs):
            pass

        def handle_endtag(self, tag):
            if tag in empty:
                return
            if not stack or stack[-1][0] != tag:
                problems.append(f"line {self.getpos()[0]}: </{tag}> but open is "
                                f"{stack[-1] if stack else 'nothing'}")
                if any(t == tag for t, _ in stack):
                    while stack and stack[-1][0] != tag:
                        stack.pop()
                    stack.pop()
                return
            stack.pop()

    Check().feed(page)
    assert problems == [] and stack == []
