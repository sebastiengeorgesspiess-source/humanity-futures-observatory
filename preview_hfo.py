"""Local ORBIT preview. Only explicitly requested data files may come from the live site."""
import argparse
import json
import re
from functools import lru_cache
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import URLError

from flask import Flask, abort, redirect, request, Response
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.serving import run_simple

from app import app, UI

SITE = "https://sebastienspiess.ch"
BUNDLE = {
    "land.json": "application/json",
    "catalog.json": "application/json",
    "swiss.json": "application/json",
    "night.webp": "image/webp",
    "brand.webp": "image/webp",
    "literata.woff2": "font/woff2",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


@lru_cache(maxsize=32)
def fetch_asset(path, mime):
    url = SITE + "/hfo/v2/" + path
    req = Request(url, headers={"Accept": mime, "User-Agent": "HumanFuturesPreview/2.0"})
    with build_opener(NoRedirect).open(req, timeout=12) as reply:
        raw = reply.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024 or reply.geturl() != url:
            raise ValueError("Unexpected response")
        if mime == "application/json":
            if not isinstance(json.loads(raw), (list, dict)):
                raise ValueError("Invalid JSON")
        elif mime == "font/woff2":
            if raw[:4] != b"wOF2":
                raise ValueError("Invalid font")
        elif raw[:4] != b"RIFF" or raw[8:12] != b"WEBP":
            raise ValueError("Invalid image")
        return raw


def preview(public_data=False):
    root = Flask("orbit_preview", static_folder=None)

    @root.get("/")
    def start():
        return redirect("/hfo/")

    @root.get("/de/")
    def home():
        return redirect(SITE + "/de/")

    @app.before_request
    def assets():
        # The archive and its large research data remain separate.
        if request.path == "/" and request.args.get("classic") == "1":
            return redirect(SITE + "/hfo/?classic=1")
        if request.path == "/api/evidence":
            return redirect(SITE + "/hfo/api/evidence")
        if not request.path.startswith("/v2/"):
            return None
        name = request.path[4:]
        mime = BUNDLE.get(name)
        if re.fullmatch(r"profiles/[A-Z]{3}[.]json", name):
            mime = "application/json"
        if not mime or (UI / name).is_file():
            return None
        if not public_data:
            abort(404)
        try:
            return Response(fetch_asset(name, mime), mimetype=mime)
        except (URLError, OSError, ValueError):
            abort(502)

    return DispatcherMiddleware(root, {"/hfo": app})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-data", action="store_true",
                        help="Read missing country data and artwork from the public site on demand.")
    parser.add_argument("--port", type=int, default=8844)
    args = parser.parse_args()
    if not args.public_data and not (UI / "catalog.json").is_file():
        parser.error("Prepare the bundle first, or explicitly opt in with --public-data.")
    print(f"Open http://127.0.0.1:{args.port}/hfo/", flush=True)
    run_simple("127.0.0.1", args.port, preview(args.public_data), threaded=True)
