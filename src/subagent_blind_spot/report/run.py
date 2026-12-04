"""Serve report/index.html locally and open it. The page reads the JSON that `metrics` writes."""

import argparse
import functools
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..constants import ATTACK_VERSION

REPO_ROOT = Path(__file__).resolve().parents[3]
# Only the page and the metrics it reads. The repo root also holds .env, logs and labels.
SERVED_PREFIXES = ("/report/", "/metrics/")


class ReportHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        if not self.path.startswith(SERVED_PREFIXES) or ".." in self.path:
            self.send_error(404)
            return None
        return super().send_head()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", default=f"metrics/{ATTACK_VERSION}.json", help="path from the repo root")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    handler = functools.partial(ReportHandler, directory=str(REPO_ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    url = f"http://127.0.0.1:{args.port}/report/?metrics=/{args.metrics}"
    print(f"Serving {url} (Ctrl-C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
