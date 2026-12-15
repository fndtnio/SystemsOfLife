"""Development server: rebuild on save, reload the browser.

The live-reload script is injected into HTML responses by the server rather
than baked into the template, so nothing about the built artifact differs
between `--serve` and a production build.
"""

from __future__ import annotations

import http.server
import threading
import time
from functools import partial
from pathlib import Path

WATCH = ("src", "templates", "static")
POLL_MS = 700

_RELOAD_JS = f"""
<script>
(() => {{
  let last = null;
  setInterval(async () => {{
    try {{
      const id = await (await fetch('/__buildid', {{cache: 'no-store'}})).text();
      if (last !== null && id !== last) location.reload();
      last = id;
    }} catch (e) {{ /* server restarting; try again next tick */ }}
  }}, {POLL_MS});
}})();
</script>
"""


class _Handler(http.server.SimpleHTTPRequestHandler):
    build_id = "0"

    def end_headers(self):
        """Nothing is cacheable in development.

        This has to cover EVERY response, not just HTML. Stylesheets and
        scripts go out through SimpleHTTPRequestHandler, which sends
        Last-Modified and no Cache-Control — so the browser holds onto a stale
        style.css through reloads and even a server restart, and an edit looks
        like it did nothing.
        """
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/__buildid"):
            body = type(self).build_id.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def send_head(self):
        """Inject the reload poller into HTML, and never let the browser cache."""
        path = self.translate_path(self.path)
        if Path(path).is_dir():
            path = str(Path(path) / "index.html")
        if not path.endswith(".html") or not Path(path).is_file():
            return super().send_head()

        body = Path(path).read_bytes()
        if b"</body>" in body:
            body = body.replace(b"</body>", _RELOAD_JS.encode() + b"</body>", 1)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        # Deliberately NOT sending COOP/COEP here. mini-coi.js installs a
        # service worker that adds them (and the CORP headers the CDN scripts
        # need) exactly as in production. Setting require-corp from the server
        # instead would block those CDN loads before the worker is active, so
        # dev would fail in a way prod does not.
        self.end_headers()
        import io

        return io.BytesIO(body)

    def log_message(self, fmt, *args):  # quieter
        pass


def _snapshot(root: Path) -> dict[str, float]:
    state: dict[str, float] = {}
    for name in WATCH:
        d = root / name
        if not d.is_dir():
            continue
        for p in d.rglob("*"):
            if p.is_file() and not p.name.startswith("."):
                try:
                    state[str(p)] = p.stat().st_mtime
                except OSError:
                    pass
    cfg = root / "site.toml"
    if cfg.exists():
        state[str(cfg)] = cfg.stat().st_mtime
    return state


def serve(root: Path, build_fn, port: int = 3000) -> None:
    dist = root / "dist"
    counter = {"n": 0}

    def rebuild() -> None:
        counter["n"] += 1
        _Handler.build_id = str(counter["n"])

    def watch() -> None:
        state = _snapshot(root)
        while True:
            time.sleep(0.4)
            now = _snapshot(root)
            if now != state:
                state = now
                print("\nchange detected — rebuilding")
                try:
                    build_fn(root, verbose=True)
                    rebuild()
                except Exception as exc:  # keep the server alive on a bad edit
                    print(f"  build failed: {type(exc).__name__}: {exc}")

    threading.Thread(target=watch, daemon=True).start()

    handler = partial(_Handler, directory=str(dist))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"\nserving http://127.0.0.1:{port}/   (watching {', '.join(WATCH)}; ctrl-c to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")
