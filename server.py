"""Grad & PhD Radar -- stdlib-only HTTP server (default port 8096).

Run:  python server.py            ->  http://127.0.0.1:8096

No third-party packages, no CDN.  Live academic data comes from OpenAlex and
arXiv through :mod:`radar_sources`; everything the user saves goes to a local
SQLite file.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import radar_data as data
import radar_fit as fit
import radar_sources as sources
from radar_db import RadarDB, ValidationError

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DEFAULT_DB = BASE_DIR / "radar.sqlite3"
DEFAULT_PORT = 8096
DEFAULT_HOST = "127.0.0.1"

MAX_BODY_BYTES = 1 * 1024 * 1024
MAX_BACKUP_BYTES = 8 * 1024 * 1024
BACKUP_RESTORE_PATH = "/api/backup/restore"

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".png": "image/png",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}

# The front end ships zero third-party assets; this CSP enforces it at runtime.
CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self'; "
    "script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'"
)

SECURITY_HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}


class Response:
    def __init__(self, status: int, body: bytes = b"", content_type: str = "", headers: dict | None = None):
        self.status = status
        self.body = body
        self.content_type = content_type or "application/octet-stream"
        self.headers = headers or {}


def json_response(payload, status: int = 200) -> Response:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return Response(status, body, "application/json; charset=utf-8")


def error_response(status: int, message: str) -> Response:
    return json_response({"error": message}, status=status)


class RadarApp:
    """Transport-agnostic application object (easy to test without sockets)."""

    def __init__(self, db_path=None, static_dir=None, fetch_text=None):
        self.db = RadarDB(db_path or DEFAULT_DB)
        self.static_dir = Path(static_dir or STATIC_DIR).resolve()
        self.fetch_text = fetch_text or sources.http_get_text

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _query_value(query: dict, key: str, default: str = "") -> str:
        values = query.get(key)
        if not values:
            return default
        return values[0]

    @staticmethod
    def _wants_refresh(query: dict) -> bool:
        return RadarApp._query_value(query, "refresh", "0").lower() in ("1", "true", "yes")

    @staticmethod
    def _parse_json(body: bytes):
        if not body:
            return {}
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError(f"invalid JSON body: {exc}") from exc
        if not isinstance(payload, dict):
            raise ValidationError("JSON body must be an object")
        return payload

    def _serve_static(self, relative: str) -> Response:
        relative = relative.lstrip("/")
        if not relative:
            relative = "index.html"
        candidate = (self.static_dir / relative).resolve()
        if not candidate.is_relative_to(self.static_dir) or not candidate.is_file():
            return error_response(404, "not found")
        suffix = candidate.suffix.lower()
        content_type = CONTENT_TYPES.get(suffix) or mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        return Response(200, candidate.read_bytes(), content_type)

    # ------------------------------------------------------------------
    # API handlers
    # ------------------------------------------------------------------

    def _bootstrap(self) -> Response:
        return json_response(
            {
                "app": {
                    "name": data.APP_NAME,
                    "name_zh": data.APP_NAME_ZH,
                    "version": data.APP_VERSION,
                },
                "tracks": data.TRACKS,
                "regions": data.REGIONS,
                "degrees": data.DEGREES,
                "priorities": data.PRIORITIES,
                "statuses": data.STATUSES,
                "schools": data.SCHOOLS,
                "example_scholars": data.EXAMPLE_SCHOLARS,
                "arxiv_feeds": data.ARXIV_FEEDS,
                "verify_link_templates": data.VERIFY_LINK_TEMPLATES,
                "csrankings_home": data.CSRANKINGS_HOME,
                "data_sources": data.DATA_SOURCES,
                "feedback": data.FEEDBACK_CONTACTS,
                "quick_presets": data.QUICK_PRESETS,
                "prep_checklist": data.PREP_CHECKLIST,
                "fit": {
                    "axes": fit.FIT_AXES,
                    "axes_by_school": fit.axes_by_school(),
                },
                "stats": self.db.stats(),
            }
        )

    def _faculty(self, query: dict) -> Response:
        name = self._query_value(query, "name").strip()
        author_id = self._query_value(query, "author_id").strip()
        institution = self._query_value(query, "institution").strip()
        if not name and not author_id:
            raise ValidationError("name or author_id is required")

        cache_key = f"author:{sources.short_id(author_id)}" if author_id else f"name:{name.lower()}"
        refresh = self._wants_refresh(query)

        if not refresh:
            cached = self.db.get_cache(cache_key)
            if cached:
                return json_response(cached)

        profile = sources.build_scholar_profile(
            name,
            author_id=author_id,
            institution_hint=institution,
            fetch_text=self.fetch_text,
        )
        self.db.set_cache(cache_key, profile)
        author_key = f"author:{profile['author']['id']}"
        if author_key != cache_key:
            self.db.set_cache(author_key, profile)
        profile["cached"] = False
        return json_response(profile)

    def _arxiv(self, query: dict) -> Response:
        feed_id = self._query_value(query, "feed", data.ARXIV_FEED_IDS[0]).strip()
        if feed_id not in data.ARXIV_FEED_IDS:
            raise ValidationError(f"unknown feed {feed_id!r}")
        cache_key = f"arxiv:{feed_id}"
        refresh = self._wants_refresh(query)
        if not refresh:
            cached = self.db.get_cache(cache_key)
            if cached:
                return json_response(cached)
        payload = sources.fetch_arxiv_feed(feed_id, fetch_text=self.fetch_text)
        self.db.set_cache(cache_key, payload)
        payload["cached"] = False
        return json_response(payload)

    def _targets(self, method: str, target_id: int | None, body: bytes) -> Response:
        if method == "GET":
            return json_response({"targets": self.db.list_targets()})
        if method == "POST":
            payload = self._parse_json(body)
            author = payload.get("author")
            if not isinstance(author, dict):
                raise ValidationError("author object is required")
            author = dict(author)
            author.setdefault("fetched_at", "")
            target = self.db.add_target(
                author,
                priority=payload.get("priority", "B"),
                status=payload.get("status", "not_contacted"),
            )
            return json_response({"target": target}, status=201)
        if method == "PATCH" and target_id is not None:
            payload = self._parse_json(body)
            target = self.db.update_target(target_id, payload)
            return json_response({"target": target})
        if method == "DELETE" and target_id is not None:
            if not self.db.delete_target(target_id):
                return error_response(404, "target not found")
            return json_response({"deleted": target_id})
        return error_response(405, "method not allowed")

    def _target_papers(self, method: str, target_id: int, body: bytes) -> Response:
        if method == "POST":
            payload = self._parse_json(body)
            note = self.db.upsert_paper_note(
                target_id,
                payload.get("paper_key", ""),
                paper_title=payload.get("paper_title", ""),
                paper_url=payload.get("paper_url", ""),
                note=payload.get("note", ""),
            )
            return json_response({"paper_note": note}, status=201)
        return error_response(405, "method not allowed")

    def _paper_notes(self, method: str, note_id: int) -> Response:
        if method == "DELETE":
            if not self.db.delete_paper_note(note_id):
                return error_response(404, "note not found")
            return json_response({"deleted": note_id})
        return error_response(405, "method not allowed")

    def _reading(self, method: str, item_id: int | None, body: bytes) -> Response:
        if method == "GET":
            return json_response({"reading": self.db.list_reading()})
        if method == "POST":
            payload = self._parse_json(body)
            paper = payload.get("paper")
            if not isinstance(paper, dict):
                raise ValidationError("paper object is required")
            item = self.db.add_reading(paper, note=payload.get("note", ""))
            return json_response({"item": item}, status=201)
        if method == "PATCH" and item_id is not None:
            payload = self._parse_json(body)
            item = self.db.update_reading_note(item_id, payload.get("note", ""))
            return json_response({"item": item})
        if method == "DELETE" and item_id is not None:
            if not self.db.delete_reading(item_id):
                return error_response(404, "reading item not found")
            return json_response({"deleted": item_id})
        return error_response(405, "method not allowed")

    def _program_bookmarks(self, method: str, program_id: str, body: bytes) -> Response:
        if method == "GET":
            return json_response({"bookmarks": self.db.list_program_bookmarks()})
        if method == "POST":
            payload = self._parse_json(body)
            bookmark = self.db.add_program_bookmark(
                payload.get("program_id", ""), note=payload.get("note", "")
            )
            return json_response({"bookmark": bookmark}, status=201)
        if method == "DELETE" and program_id:
            if not self.db.delete_program_bookmark(program_id):
                return error_response(404, "bookmark not found")
            return json_response({"deleted": program_id})
        return error_response(405, "method not allowed")

    # ------------------------------------------------------------------
    # dispatch
    # ------------------------------------------------------------------

    def dispatch(self, method: str, raw_path: str, body: bytes = b"") -> Response:
        parsed = urllib.parse.urlsplit(raw_path)
        path = urllib.parse.unquote(parsed.path)
        query = urllib.parse.parse_qs(parsed.query)

        try:
            return self._route(method, path, query, body)
        except ValidationError as exc:
            return error_response(400, str(exc))
        except sources.SourceError as exc:
            return error_response(502, str(exc))
        except Exception as exc:  # noqa: BLE001 - never leak a stack trace
            print(f"[radar] internal error on {method} {path}: {exc!r}", file=sys.stderr)
            return error_response(500, "internal server error")

    def _route(self, method: str, path: str, query: dict, body: bytes) -> Response:
        if not path.startswith("/api/"):
            if method not in ("GET", "HEAD"):
                return error_response(405, "method not allowed")
            if path == "/":
                return self._serve_static("index.html")
            if path.startswith("/static/"):
                return self._serve_static(path[len("/static/"):])
            return self._serve_static(path)

        segments = [segment for segment in path.split("/") if segment][1:]
        for pattern, methods in API_ROUTES:
            params = _match_route(pattern, segments)
            if params is None:
                continue
            if method not in methods:
                return error_response(405, "method not allowed")
            return self._handle_api(segments, params, method, query, body)
        return error_response(404, "not found")

    def _handle_api(self, segments, params, method, query, body) -> Response:
        head = segments[0]
        if head == "health":
            return json_response({"status": "ok", "version": data.APP_VERSION})
        if head == "bootstrap":
            return self._bootstrap()
        if head == "faculty":
            return self._faculty(query)
        if head == "arxiv":
            return self._arxiv(query)
        if head == "targets":
            if len(segments) == 1:
                return self._targets(method, None, body)
            if len(segments) == 2:
                return self._targets(method, params[0], body)
            return self._target_papers(method, params[0], body)
        if head == "paper-notes":
            return self._paper_notes(method, params[0])
        if head == "reading":
            if len(segments) == 1:
                return self._reading(method, None, body)
            return self._reading(method, params[0], body)
        if head == "programs":
            return self._program_bookmarks(method, params[0] if params else "", body)
        if head == "export.md":
            return Response(
                200,
                self.db.export_markdown().encode("utf-8"),
                "text/markdown; charset=utf-8",
                headers={"Content-Disposition": 'attachment; filename="phd-radar.md"'},
            )
        if head == "backup.json":
            return Response(
                200,
                json.dumps(self.db.export_backup(), ensure_ascii=False, indent=2).encode("utf-8"),
                "application/json; charset=utf-8",
                headers={"Content-Disposition": 'attachment; filename="phd-radar-backup.json"'},
            )
        if head == "backup" and len(segments) == 2 and segments[1] == "restore":
            counts = self.db.restore_backup(self._parse_json(body))
            return json_response({"restored": counts})
        return error_response(404, "not found")


API_ROUTES = (
    (("health",), ("GET",)),
    (("bootstrap",), ("GET",)),
    (("faculty",), ("GET",)),
    (("arxiv",), ("GET",)),
    (("targets",), ("GET", "POST")),
    (("targets", ":int"), ("PATCH", "DELETE")),
    (("targets", ":int", "papers"), ("POST",)),
    (("paper-notes", ":int"), ("DELETE",)),
    (("reading",), ("GET", "POST")),
    (("reading", ":int"), ("PATCH", "DELETE")),
    (("programs", "bookmarks"), ("GET", "POST")),
    (("programs", "bookmarks", ":str"), ("DELETE",)),
    (("export.md",), ("GET",)),
    (("backup.json",), ("GET",)),
    (("backup", "restore"), ("POST",)),
)


def _match_route(pattern: tuple, segments: list):
    """Return the extracted parameters, or None when the pattern does not match."""
    if len(pattern) != len(segments):
        return None
    params = []
    for expected, actual in zip(pattern, segments):
        if expected == ":int":
            try:
                params.append(int(actual))
            except ValueError:
                return None
        elif expected == ":str":
            params.append(actual)
        elif expected != actual:
            return None
    return params


class RadarRequestHandler(BaseHTTPRequestHandler):
    server_version = "GradPhDRadar"
    protocol_version = "HTTP/1.1"

    app: RadarApp = None  # type: ignore[assignment]
    quiet: bool = False

    def _handle(self, method: str) -> None:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        # A full personal library can be much larger than a single note, so the
        # restore endpoint gets its own ceiling; everything else stays at 1 MiB.
        limit = MAX_BACKUP_BYTES if self.path.split("?", 1)[0] == BACKUP_RESTORE_PATH else MAX_BODY_BYTES
        if length < 0 or length > limit:
            self.close_connection = True
            self._drain(min(max(length, 0), limit + 4096))
            self._send(error_response(413, "request body too large or invalid"))
            return
        body = self.rfile.read(length) if length else b""
        response = self.app.dispatch(method, self.path, body)
        self._send(response, head_only=(method == "HEAD"))

    def _drain(self, remaining: int) -> None:
        """Discard a bounded amount of the request body.

        Without this the client keeps writing while we close the socket and
        sees a connection reset instead of the 413 response.
        """
        while remaining > 0:
            chunk = self.rfile.read(min(65536, remaining))
            if not chunk:
                break
            remaining -= len(chunk)

    def _send(self, response: Response, head_only: bool = False) -> None:
        self.send_response(response.status)
        self.send_header("Content-Type", response.content_type)
        self.send_header("Content-Length", str(len(response.body)))
        for key, value in SECURITY_HEADERS.items():
            self.send_header(key, value)
        for key, value in response.headers.items():
            self.send_header(key, value)
        self.end_headers()
        if not head_only and response.body:
            self.wfile.write(response.body)

    def do_GET(self):  # noqa: N802
        self._handle("GET")

    def do_HEAD(self):  # noqa: N802
        self._handle("HEAD")

    def do_POST(self):  # noqa: N802
        self._handle("POST")

    def do_PATCH(self):  # noqa: N802
        self._handle("PATCH")

    def do_DELETE(self):  # noqa: N802
        self._handle("DELETE")

    def log_message(self, fmt, *args):  # noqa: A003
        if not self.quiet:
            sys.stderr.write("[radar] " + (fmt % args) + "\n")


def build_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, db_path=None,
                 static_dir=None, fetch_text=None, quiet: bool = False) -> ThreadingHTTPServer:
    app = RadarApp(db_path=db_path, static_dir=static_dir, fetch_text=fetch_text)

    class BoundHandler(RadarRequestHandler):
        pass

    BoundHandler.app = app
    BoundHandler.quiet = quiet
    server = ThreadingHTTPServer((host, port), BoundHandler)
    server.daemon_threads = True
    return server


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Grad & PhD Radar server")
    parser.add_argument("--host", default=os.environ.get("RADAR_HOST", DEFAULT_HOST))
    parser.add_argument("--port", type=int, default=int(os.environ.get("RADAR_PORT", DEFAULT_PORT)))
    parser.add_argument("--db", default=os.environ.get("RADAR_DB", str(DEFAULT_DB)))
    parser.add_argument("--quiet", action="store_true", help="suppress access logs")
    args = parser.parse_args(argv)

    server = build_server(args.host, args.port, db_path=args.db, quiet=args.quiet)
    actual_host, actual_port = server.server_address[:2]
    print(f"Grad & PhD Radar -> http://{actual_host}:{actual_port}")
    print(f"database: {Path(args.db).resolve()}")
    print("live sources: OpenAlex + arXiv (no API key required)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
