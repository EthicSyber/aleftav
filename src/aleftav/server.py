"""Serve the Aleftav website on this computer: the app from aleftav/web, the data from the data packages."""
from __future__ import annotations

import http.server
import mimetypes
import threading
import webbrowser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import _data

WEB = Path(__file__).resolve().parent / "web"
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/woff2", ".woff2")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(WEB), **kw)

    def translate_path(self, path: str) -> str:
        p = unquote(urlsplit(path).path)
        if p.startswith("/data/"):
            found = _data.find(p[len("/data/"):])
            return str(found) if found else str(WEB / "__missing__")
        return super().translate_path(path)

    def end_headers(self):
        if self.path.startswith("/data/"):
            self.send_header("Cache-Control", "public, max-age=3600")
        super().end_headers()

    def log_request(self, code="-", size="-"):     # quiet: only errors
        if str(code)[:1] in "45":
            super().log_request(code, size)

def serve(port: int = 8000, host: str = "127.0.0.1", open_browser: bool = True) -> None:
    missing = [p for p in ("bible", "parsha", "extra") if not _data.has(p)]
    if "bible" in missing:
        raise _data.DataNotInstalled("bible")
    httpd = http.server.ThreadingHTTPServer((host, port), Handler)
    url = f"http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{httpd.server_address[1]}/"
    print(f"Aleftav is running at {url}  (press Ctrl+C to stop)")
    for p in missing:
        print(f"  note: the {p} section is hidden; install it with  pip install {_data.PIP_NAMES[p]}")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
