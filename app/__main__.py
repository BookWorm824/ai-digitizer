"""Start the app:  python -m app   (start.bat and the desktop shortcut do this for you).

Opens the digitizer as a desktop program (its own window). Options:
  --browser      open it in the web browser instead
  --no-browser   only run the local server (for testing)
"""

from __future__ import annotations

import argparse
import socket
import threading
import webbrowser

import uvicorn

HOST = "127.0.0.1"   # this computer only; nothing is reachable from the network
PORT = 8756


def _already_running(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, port)) == 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--no-browser", action="store_true", help="only run the local server")
    ap.add_argument("--browser", action="store_true", help="use the web browser, not a window")
    args = ap.parse_args()
    url = f"http://{HOST}:{args.port}/"
    running = _already_running(args.port)

    if not args.no_browser and not args.browser:
        from . import desktop
        desktop.run(args.port, running)
        return

    if running:
        if not args.no_browser:
            webbrowser.open(url)
        print(f"The digitizer is already running at {url}")
        return

    if not args.no_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    print(f"AI Embroidery Digitizer is running at {url}")
    print("Leave this window open while you use it. Close it to stop.")
    uvicorn.run("app.api.server:app", host=HOST, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
