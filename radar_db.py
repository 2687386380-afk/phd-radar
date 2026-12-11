"""SQLite persistence for Grad & PhD Radar (stdlib only).

Everything the user creates -- target advisors, review notes, paper notes,
reading list, bookmarked programs -- lives in one local file.  Upstream
OpenAlex / arXiv payloads are cached here too, so a repeat lookup does not hit
the network.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import radar_data as data

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS scholar_cache (
    cache_key   TEXT PRIMARY KEY,
    payload     TEXT NOT NULL,
    fetched_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS targets (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    author_id          TEXT NOT NULL UNIQUE,
    display_name       TEXT NOT NULL,
    institution        TEXT NOT NULL DEFAULT '',
    profile_url        TEXT NOT NULL DEFAULT '',
    works_count        INTEGER NOT NULL DEFAULT 0,
    cited_by_count     INTEGER NOT NULL DEFAULT 0,
    h_index            INTEGER NOT NULL DEFAULT 0,
    metrics_fetched_at TEXT NOT NULL DEFAULT '',
    priority           TEXT NOT NULL DEFAULT 'B',
    status             TEXT NOT NULL DEFAULT 'not_contacted',
    review_note        TEXT NOT NULL DEFAULT '',
    review_source_url  TEXT NOT NULL DEFAULT '',
    created_at         TEXT NOT NULL,
    updated_at         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS target_paper_notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    target_id   INTEGER NOT NULL REFERENCES targets(id) ON DELETE CASCADE,
    paper_key   TEXT NOT NULL,
    paper_title TEXT NOT NULL DEFAULT '',
    paper_url   TEXT NOT NULL DEFAULT '',
    note        TEXT NOT NULL DEFAULT '',
    updated_at  TEXT NOT NULL,
    UNIQUE(target_id, paper_key)
);

CREATE TABLE IF NOT EXISTS reading_list (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_key  TEXT NOT NULL UNIQUE,
    title      TEXT NOT NULL,
    authors    TEXT NOT NULL DEFAULT '',
    year       TEXT NOT NULL DEFAULT '',
    venue      TEXT NOT NULL DEFAULT '',
    url        TEXT NOT NULL DEFAULT '',
    source     TEXT NOT NULL DEFAULT 'arxiv',
    note       TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS program_bookmarks (
    program_id TEXT PRIMARY KEY,
    note       TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
"""

TARGET_FIELDS = (
    "priority",
    "status",
    "review_note",
    "review_source_url",
)

BACKUP_FORMAT = "phd-radar-backup"
BACKUP_VERSION = 1

TARGET_BACKUP_KEYS = (
    "author_id",
    "display_name",
    "institution",
    "profile_url",
    "works_count",
    "cited_by_count",
    "h_index",
    "metrics_fetched_at",
    "priority",
    "status",
    "review_note",
    "review_source_url",
    "created_at",
    "updated_at",
)
PAPER_NOTE_BACKUP_KEYS = ("paper_key", "paper_title", "paper_url", "note", "updated_at")
READING_BACKUP_KEYS = (
    "paper_key",
    "title",
    "authors",
    "year",
    "venue",
    "url",
    "source",
    "note",
    "created_at",
)
BOOKMARK_BACKUP_KEYS = ("program_id", "note", "created_at")

STATUS_LABEL_ZH = {s["id"]: s["name_zh"] for s in data.STATUSES}
STATUS_LABEL_EN = {s["id"]: s["name_en"] for s in data.STATUSES}


class ValidationError(ValueError):
    """Raised for invalid user input (mapped to HTTP 400)."""


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _row_to_dict(row: sqlite3.Row) -> dict:
    return {key: row[key] for key in row.keys()}


# --------------------------------------------------------------------------
# backup validation
# --------------------------------------------------------------------------

_TARGET_ALLOWED_KEYS = TARGET_BACKUP_KEYS + ("paper_notes",)


def _backup_object(value, where: str, allowed: tuple) -> dict:
    if not isinstance(value, dict):
        raise ValidationError(f"{where} must be an object")
    unknown = sorted(set(value) - set(allowed))
    if unknown:
        raise ValidationError(f"{where} has unknown fields: {', '.join(unknown)}")
    return value


def _backup_text(value, where: str, limit: int, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValidationError(f"{where} must be a string")
    text = value.strip()
    if required and not text:
        raise ValidationError(f"{where} is required")
    return text[:limit]


def _backup_url(value, where: str) -> str:
    text = _backup_text(value, where, 500)
    if text and not text.lower().startswith(("http://", "https://")):
        raise ValidationError(f"{where} must be an http(s) link")
    return text


def _backup_count(value, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{where} must be an integer")
    if value < 0:
        raise ValidationError(f"{where} must not be negative")
    return value


def _validate_backup(payload) -> dict:
    """Validate a backup payload and return it normalised for writing."""
    if not isinstance(payload, dict):
        raise ValidationError("backup must be a JSON object")
    unknown = sorted(set(payload) - {"format", "version", "app", "exported_at",
                                     "targets", "reading", "program_bookmarks"})
    if unknown:
        raise ValidationError(f"backup has unknown fields: {', '.join(unknown)}")
    if payload.get("format") != BACKUP_FORMAT:
        raise ValidationError(f"backup format must be {BACKUP_FORMAT!r}")
    version = payload.get("version")
    if isinstance(version, bool) or not isinstance(version, int):
        raise ValidationError("backup version must be an integer")
    if version != BACKUP_VERSION:
        raise ValidationError(f"unsupported backup version {version}")

    lists = {}
    for key in ("targets", "reading", "program_bookmarks"):
        value = payload.get(key)
        if not isinstance(value, list):
            raise ValidationError(f"backup {key} must be a list")
        lists[key] = value

    known_programs = {
        program["id"] for school in data.SCHOOLS for program in school["programs"]
    }

    targets = []
    seen_authors: set[str] = set()
    for index, raw in enumerate(lists["targets"]):
        where = f"targets[{index}]"
        item = _backup_object(raw, where, _TARGET_ALLOWED_KEYS)
        author_id = _backup_text(item.get("author_id"), f"{where}.author_id", 300, required=True)
        if author_id in seen_authors:
            raise ValidationError(f"{where}.author_id appears twice in the backup")
        seen_authors.add(author_id)

        priority = _backup_text(item.get("priority"), f"{where}.priority", 8) or "B"
        if priority not in data.PRIORITIES:
            raise ValidationError(f"{where}.priority must be one of {data.PRIORITIES}")
        status = _backup_text(item.get("status"), f"{where}.status", 40) or "not_contacted"
        if status not in data.STATUS_IDS:
            raise ValidationError(f"{where}.status must be one of {data.STATUS_IDS}")

        raw_notes = item.get("paper_notes", [])
        if not isinstance(raw_notes, list):
            raise ValidationError(f"{where}.paper_notes must be a list")
        notes = []
        seen_keys: set[str] = set()
        for note_index, raw_note in enumerate(raw_notes):
            note_where = f"{where}.paper_notes[{note_index}]"
            note_item = _backup_object(raw_note, note_where, PAPER_NOTE_BACKUP_KEYS)
            paper_key = _backup_text(
                note_item.get("paper_key"), f"{note_where}.paper_key", 300, required=True
            )
            if paper_key in seen_keys:
                raise ValidationError(f"{note_where}.paper_key appears twice in the backup")
            seen_keys.add(paper_key)
            notes.append({
                "paper_key": paper_key,
                "paper_title": _backup_text(note_item.get("paper_title"), f"{note_where}.paper_title", 500),
                "paper_url": _backup_url(note_item.get("paper_url"), f"{note_where}.paper_url"),
                "note": _backup_text(note_item.get("note"), f"{note_where}.note", 4000),
                "updated_at": _backup_text(note_item.get("updated_at"), f"{note_where}.updated_at", 40),
            })

        targets.append({
            "author_id": author_id,
            "display_name": _backup_text(item.get("display_name"), f"{where}.display_name", 300, required=True),
            "institution": _backup_text(item.get("institution"), f"{where}.institution", 300),
            "profile_url": _backup_url(item.get("profile_url"), f"{where}.profile_url"),
            "works_count": _backup_count(item.get("works_count", 0), f"{where}.works_count"),
            "cited_by_count": _backup_count(item.get("cited_by_count", 0), f"{where}.cited_by_count"),
            "h_index": _backup_count(item.get("h_index", 0), f"{where}.h_index"),
            "metrics_fetched_at": _backup_text(item.get("metrics_fetched_at"), f"{where}.metrics_fetched_at", 40),
            "priority": priority,
            "status": status,
            "review_note": _backup_text(item.get("review_note"), f"{where}.review_note", 4000),
            "review_source_url": _backup_url(item.get("review_source_url"), f"{where}.review_source_url"),
            "created_at": _backup_text(item.get("created_at"), f"{where}.created_at", 40),
            "updated_at": _backup_text(item.get("updated_at"), f"{where}.updated_at", 40),
            "paper_notes": notes,
        })

    reading = []
    seen_papers: set[str] = set()
    for index, raw in enumerate(lists["reading"]):
        where = f"reading[{index}]"
        item = _backup_object(raw, where, READING_BACKUP_KEYS)
        paper_key = _backup_text(item.get("paper_key"), f"{where}.paper_key", 300, required=True)
        if paper_key in seen_papers:
            raise ValidationError(f"{where}.paper_key appears twice in the backup")
        seen_papers.add(paper_key)
        reading.append({
            "paper_key": paper_key,
            "title": _backup_text(item.get("title"), f"{where}.title", 500, required=True),
            "authors": _backup_text(item.get("authors"), f"{where}.authors", 1000),
            "year": _backup_text(item.get("year"), f"{where}.year", 20),
            "venue": _backup_text(item.get("venue"), f"{where}.venue", 300),
            "url": _backup_url(item.get("url"), f"{where}.url"),
            "source": _backup_text(item.get("source"), f"{where}.source", 40) or "arxiv",
            "note": _backup_text(item.get("note"), f"{where}.note", 2000),
            "created_at": _backup_text(item.get("created_at"), f"{where}.created_at", 40),
        })

    bookmarks = []
    seen_programs: set[str] = set()
    for index, raw in enumerate(lists["program_bookmarks"]):
        where = f"program_bookmarks[{index}]"
        item = _backup_object(raw, where, BOOKMARK_BACKUP_KEYS)
        program_id = _backup_text(item.get("program_id"), f"{where}.program_id", 120, required=True)
        if program_id not in known_programs:
            raise ValidationError(f"unknown program {program_id!r}")
        if program_id in seen_programs:
            raise ValidationError(f"{where}.program_id appears twice in the backup")
        seen_programs.add(program_id)
        bookmarks.append({
            "program_id": program_id,
            "note": _backup_text(item.get("note"), f"{where}.note", 2000),
            "created_at": _backup_text(item.get("created_at"), f"{where}.created_at", 40),
        })

    return {"targets": targets, "reading": reading, "program_bookmarks": bookmarks}


class RadarDB:
    def __init__(self, path: str | Path):
        self.path = str(path)
        self._init_schema()

    @contextlib.contextmanager
    def connect(self) -> sqlite3.Connection:
        """Yield a connection, committing on success and always closing it.

        Closing matters on Windows: an open handle keeps the database file
        locked, which breaks temporary-directory cleanup and backups.
        """
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        parent = Path(self.path).parent
        if str(parent) and not parent.exists():
            parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    # ------------------------------------------------------------------
    # cache
    # ------------------------------------------------------------------

    def get_cache(self, cache_key: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT payload, fetched_at FROM scholar_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
        if not row:
            return None
        try:
            payload = json.loads(row["payload"])
        except json.JSONDecodeError:
            return None
        if not isinstance(payload, dict):
            return None
        payload["cached"] = True
        payload["cached_at"] = row["fetched_at"]
        return payload

    def set_cache(self, cache_key: str, payload: dict) -> None:
        stored = {k: v for k, v in payload.items() if k not in ("cached", "cached_at")}
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO scholar_cache (cache_key, payload, fetched_at) VALUES (?, ?, ?) "
                "ON CONFLICT(cache_key) DO UPDATE SET payload = excluded.payload, "
                "fetched_at = excluded.fetched_at",
                (cache_key, json.dumps(stored, ensure_ascii=False), _now()),
            )

    def clear_cache(self) -> int:
        with self.connect() as conn:
            cursor = conn.execute("DELETE FROM scholar_cache")
            return cursor.rowcount

    # ------------------------------------------------------------------
    # targets
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_target_fields(fields: dict) -> dict:
        clean = {}
        for key, value in fields.items():
            if key not in TARGET_FIELDS:
                raise ValidationError(f"unknown field {key!r}")
            if key == "priority":
                if value not in data.PRIORITIES:
                    raise ValidationError(f"priority must be one of {data.PRIORITIES}")
                clean[key] = value
            elif key == "status":
                if value not in data.STATUS_IDS:
                    raise ValidationError(f"status must be one of {data.STATUS_IDS}")
                clean[key] = value
            elif key == "review_source_url":
                text = (value or "").strip()
                if text and not text.lower().startswith(("http://", "https://")):
                    raise ValidationError("review_source_url must be an http(s) link")
                clean[key] = text[:500]
            else:
                clean[key] = (value or "").strip()[:4000]
        return clean

    def list_targets(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM targets ORDER BY CASE priority WHEN 'S' THEN 0 "
                "WHEN 'A' THEN 1 ELSE 2 END, display_name COLLATE NOCASE"
            ).fetchall()
            notes = conn.execute(
                "SELECT * FROM target_paper_notes ORDER BY id"
            ).fetchall()
        by_target: dict[int, list[dict]] = {}
        for note in notes:
            by_target.setdefault(note["target_id"], []).append(_row_to_dict(note))
        targets = []
        for row in rows:
            item = _row_to_dict(row)
            item["paper_notes"] = by_target.get(item["id"], [])
            targets.append(item)
        return targets

    def get_target(self, target_id: int) -> dict | None:
        for target in self.list_targets():
            if target["id"] == target_id:
                return target
        return None

    def add_target(self, author: dict, *, priority: str = "B", status: str = "not_contacted") -> dict:
        author_id = (author.get("id") or "").strip()
        display_name = (author.get("display_name") or "").strip()
        if not author_id or not display_name:
            raise ValidationError("author id and display name are required")
        fields = self._validate_target_fields(
            {"priority": priority, "status": status}
        )
        now = _now()
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO targets (author_id, display_name, institution, profile_url, "
                "works_count, cited_by_count, h_index, metrics_fetched_at, priority, status, "
                "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(author_id) DO UPDATE SET display_name = excluded.display_name, "
                "institution = excluded.institution, profile_url = excluded.profile_url, "
                "works_count = excluded.works_count, cited_by_count = excluded.cited_by_count, "
                "h_index = excluded.h_index, metrics_fetched_at = excluded.metrics_fetched_at, "
                "updated_at = excluded.updated_at",
                (
                    author_id,
                    display_name[:300],
                    (author.get("institution") or "")[:300],
                    (author.get("openalex_url") or "")[:500],
                    int(author.get("works_count") or 0),
                    int(author.get("cited_by_count") or 0),
                    int(author.get("h_index") or 0),
                    (author.get("fetched_at") or now)[:40],
                    fields["priority"],
                    fields["status"],
                    now,
                    now,
                ),
            )
            row = conn.execute(
                "SELECT id FROM targets WHERE author_id = ?", (author_id,)
            ).fetchone()
        return self.get_target(row["id"])

    def update_target(self, target_id: int, fields: dict) -> dict:
        clean = self._validate_target_fields(fields)
        if not clean:
            raise ValidationError("no updatable fields supplied")
        assignments = ", ".join(f"{key} = ?" for key in clean)
        params = list(clean.values()) + [_now(), target_id]
        with self.connect() as conn:
            cursor = conn.execute(
                f"UPDATE targets SET {assignments}, updated_at = ? WHERE id = ?", params
            )
            if cursor.rowcount == 0:
                raise ValidationError(f"target {target_id} does not exist")
        return self.get_target(target_id)

    def delete_target(self, target_id: int) -> bool:
        with self.connect() as conn:
            cursor = conn.execute("DELETE FROM targets WHERE id = ?", (target_id,))
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # paper notes
    # ------------------------------------------------------------------

    def upsert_paper_note(
        self,
        target_id: int,
        paper_key: str,
        *,
        paper_title: str = "",
        paper_url: str = "",
        note: str = "",
    ) -> dict:
        paper_key = (paper_key or "").strip()
        if not paper_key:
            raise ValidationError("paper_key is required")
        url = (paper_url or "").strip()
        if url and not url.lower().startswith(("http://", "https://")):
            raise ValidationError("paper_url must be an http(s) link")
        with self.connect() as conn:
            exists = conn.execute(
                "SELECT id FROM targets WHERE id = ?", (target_id,)
            ).fetchone()
            if not exists:
                raise ValidationError(f"target {target_id} does not exist")
            conn.execute(
                "INSERT INTO target_paper_notes (target_id, paper_key, paper_title, paper_url, "
                "note, updated_at) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(target_id, paper_key) DO UPDATE SET paper_title = excluded.paper_title, "
                "paper_url = excluded.paper_url, note = excluded.note, "
                "updated_at = excluded.updated_at",
                (
                    target_id,
                    paper_key[:300],
                    (paper_title or "")[:500],
                    url[:500],
                    (note or "").strip()[:4000],
                    _now(),
                ),
            )
            row = conn.execute(
                "SELECT * FROM target_paper_notes WHERE target_id = ? AND paper_key = ?",
                (target_id, paper_key),
            ).fetchone()
        return _row_to_dict(row)

    def delete_paper_note(self, note_id: int) -> bool:
        with self.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM target_paper_notes WHERE id = ?", (note_id,)
            )
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # reading list
    # ------------------------------------------------------------------

    def list_reading(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM reading_list ORDER BY id DESC"
            ).fetchall()
        return [_row_to_dict(row) for row in rows]

    def add_reading(self, paper: dict, note: str = "") -> dict:
        paper_key = (paper.get("key") or "").strip()
        title = (paper.get("title") or "").strip()
        if not paper_key or not title:
            raise ValidationError("paper key and title are required")
        url = (paper.get("url") or "").strip()
        if url and not url.lower().startswith(("http://", "https://")):
            raise ValidationError("paper url must be an http(s) link")
        authors = paper.get("authors") or []
        if isinstance(authors, list):
            authors = ", ".join(str(a) for a in authors)
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO reading_list (paper_key, title, authors, year, venue, url, source, "
                "note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(paper_key) DO UPDATE SET title = excluded.title, "
                "authors = excluded.authors, year = excluded.year, venue = excluded.venue, "
                "url = excluded.url, note = excluded.note",
                (
                    paper_key[:300],
                    title[:500],
                    str(authors)[:1000],
                    str(paper.get("year") or paper.get("published") or "")[:20],
                    str(paper.get("venue") or "")[:300],
                    url[:500],
                    (paper.get("source") or "arxiv")[:40],
                    (note or "").strip()[:2000],
                    _now(),
                ),
            )
            row = conn.execute(
                "SELECT * FROM reading_list WHERE paper_key = ?", (paper_key,)
            ).fetchone()
        return _row_to_dict(row)

    def update_reading_note(self, item_id: int, note: str) -> dict:
        with self.connect() as conn:
            cursor = conn.execute(
                "UPDATE reading_list SET note = ? WHERE id = ?",
                ((note or "").strip()[:2000], item_id),
            )
            if cursor.rowcount == 0:
                raise ValidationError(f"reading item {item_id} does not exist")
            row = conn.execute(
                "SELECT * FROM reading_list WHERE id = ?", (item_id,)
            ).fetchone()
        return _row_to_dict(row)

    def delete_reading(self, item_id: int) -> bool:
        with self.connect() as conn:
            cursor = conn.execute("DELETE FROM reading_list WHERE id = ?", (item_id,))
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # program bookmarks
    # ------------------------------------------------------------------

    def list_program_bookmarks(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM program_bookmarks ORDER BY created_at DESC"
            ).fetchall()
        return [_row_to_dict(row) for row in rows]

    def add_program_bookmark(self, program_id: str, note: str = "") -> dict:
        program_id = (program_id or "").strip()
        known = {
            program["id"]
            for school in data.SCHOOLS
            for program in school["programs"]
        }
        if program_id not in known:
            raise ValidationError(f"unknown program {program_id!r}")
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO program_bookmarks (program_id, note, created_at) VALUES (?, ?, ?) "
                "ON CONFLICT(program_id) DO UPDATE SET note = excluded.note",
                (program_id, (note or "").strip()[:2000], _now()),
            )
            row = conn.execute(
                "SELECT * FROM program_bookmarks WHERE program_id = ?", (program_id,)
            ).fetchone()
        return _row_to_dict(row)

    def delete_program_bookmark(self, program_id: str) -> bool:
        with self.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM program_bookmarks WHERE program_id = ?", (program_id,)
            )
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # export
    # ------------------------------------------------------------------

    def export_markdown(self) -> str:
        targets = self.list_targets()
        reading = self.list_reading()
        bookmarks = self.list_program_bookmarks()
        program_index = {
            program["id"]: (school, program)
            for school in data.SCHOOLS
            for program in school["programs"]
        }

        lines: list[str] = []
        lines.append("# Grad & PhD Radar · 我的申请清单")
        lines.append("")
        lines.append(f"- 导出时间（UTC）：{_now()}")
        lines.append(
            "- 学术指标（论文数 / 引用数 / h-index）来自 OpenAlex 实时抓取，"
            "非官方数据，仅供参考；导师风评为本机个人笔记。"
        )
        lines.append("")

        lines.append(f"## 一、目标导师（{len(targets)}）")
        lines.append("")
        if not targets:
            lines.append("_暂无目标导师。_")
            lines.append("")
        for index, target in enumerate(targets, start=1):
            status = STATUS_LABEL_ZH.get(target["status"], target["status"])
            institution = target["institution"] or "（机构未知）"
            lines.append(
                f"### {index}. {target['display_name']} — {institution} "
                f"[{target['priority']} · {status}]"
            )
            lines.append("")
            if target["profile_url"]:
                lines.append(f"- OpenAlex 主页：<{target['profile_url']}>")
            metrics = (
                f"论文 {target['works_count']} · 引用 {target['cited_by_count']} · "
                f"h-index {target['h_index']}"
            )
            if target["metrics_fetched_at"]:
                metrics += f"（抓取于 {target['metrics_fetched_at']}）"
            lines.append(f"- 学术指标（OpenAlex）：{metrics}")
            lines.append(
                f"- 风评笔记：{target['review_note'] or '（未填写）'}"
            )
            if target["review_source_url"]:
                lines.append(f"- 风评来源：<{target['review_source_url']}>")
            notes = target["paper_notes"]
            if notes:
                lines.append("- 代表论文笔记：")
                for note in notes:
                    title = note["paper_title"] or note["paper_key"]
                    link = f"[{title}]({note['paper_url']})" if note["paper_url"] else title
                    body = note["note"] or "（无笔记）"
                    lines.append(f"  - {link} — {body}")
            lines.append("")

        lines.append(f"## 二、阅读清单（{len(reading)}）")
        lines.append("")
        if not reading:
            lines.append("_暂无收藏论文。_")
            lines.append("")
        for item in reading:
            title = item["title"]
            link = f"[{title}]({item['url']})" if item["url"] else title
            meta = " · ".join(part for part in (item["authors"], item["year"], item["venue"]) if part)
            line = f"- {link}"
            if meta:
                line += f" — {meta}"
            if item["note"]:
                line += f" — 备注：{item['note']}"
            lines.append(line)
        if reading:
            lines.append("")

        lines.append(f"## 三、收藏项目（{len(bookmarks)}）")
        lines.append("")
        if not bookmarks:
            lines.append("_暂无收藏项目。_")
            lines.append("")
        for bookmark in bookmarks:
            school, program = program_index.get(bookmark["program_id"], (None, None))
            if not program:
                continue
            line = (
                f"- {school['name']} — {program['title']}（{program['duration_label']}）"
                f" <{program['url']}>"
            )
            if bookmark["note"]:
                line += f" — 备注：{bookmark['note']}"
            lines.append(line)
        lines.append("")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # backup / restore
    # ------------------------------------------------------------------

    def export_backup(self) -> dict:
        """Return the whole personal library as a versioned, restorable JSON blob."""
        return {
            "format": BACKUP_FORMAT,
            "version": BACKUP_VERSION,
            "app": {"name": data.APP_NAME, "version": data.APP_VERSION},
            "exported_at": _now(),
            "targets": [
                {key: target[key] for key in TARGET_BACKUP_KEYS}
                | {
                    "paper_notes": [
                        {key: note[key] for key in PAPER_NOTE_BACKUP_KEYS}
                        for note in target["paper_notes"]
                    ]
                }
                for target in self.list_targets()
            ],
            "reading": [
                {key: item[key] for key in READING_BACKUP_KEYS}
                for item in self.list_reading()
            ],
            "program_bookmarks": [
                {key: bookmark[key] for key in BOOKMARK_BACKUP_KEYS}
                for bookmark in self.list_program_bookmarks()
            ],
        }

    def restore_backup(self, payload) -> dict:
        """Idempotently merge a backup into this database and return the counts.

        Everything is validated before the first write and the writes happen in a
        single transaction, so a rejected backup can never half-apply.
        """
        plan = _validate_backup(payload)
        now = _now()
        counts = {"targets": 0, "paper_notes": 0, "reading": 0, "program_bookmarks": 0}

        with self.connect() as conn:
            for target in plan["targets"]:
                conn.execute(
                    "INSERT INTO targets (author_id, display_name, institution, profile_url, "
                    "works_count, cited_by_count, h_index, metrics_fetched_at, priority, status, "
                    "review_note, review_source_url, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(author_id) DO UPDATE SET display_name = excluded.display_name, "
                    "institution = excluded.institution, profile_url = excluded.profile_url, "
                    "works_count = excluded.works_count, cited_by_count = excluded.cited_by_count, "
                    "h_index = excluded.h_index, metrics_fetched_at = excluded.metrics_fetched_at, "
                    "priority = excluded.priority, status = excluded.status, "
                    "review_note = excluded.review_note, "
                    "review_source_url = excluded.review_source_url, "
                    "updated_at = excluded.updated_at",
                    (
                        target["author_id"],
                        target["display_name"],
                        target["institution"],
                        target["profile_url"],
                        target["works_count"],
                        target["cited_by_count"],
                        target["h_index"],
                        target["metrics_fetched_at"],
                        target["priority"],
                        target["status"],
                        target["review_note"],
                        target["review_source_url"],
                        target["created_at"] or now,
                        target["updated_at"] or now,
                    ),
                )
                target_id = conn.execute(
                    "SELECT id FROM targets WHERE author_id = ?", (target["author_id"],)
                ).fetchone()["id"]
                counts["targets"] += 1

                for note in target["paper_notes"]:
                    conn.execute(
                        "INSERT INTO target_paper_notes (target_id, paper_key, paper_title, "
                        "paper_url, note, updated_at) VALUES (?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT(target_id, paper_key) DO UPDATE SET "
                        "paper_title = excluded.paper_title, paper_url = excluded.paper_url, "
                        "note = excluded.note, updated_at = excluded.updated_at",
                        (
                            target_id,
                            note["paper_key"],
                            note["paper_title"],
                            note["paper_url"],
                            note["note"],
                            note["updated_at"] or now,
                        ),
                    )
                    counts["paper_notes"] += 1

            for item in plan["reading"]:
                conn.execute(
                    "INSERT INTO reading_list (paper_key, title, authors, year, venue, url, "
                    "source, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(paper_key) DO UPDATE SET title = excluded.title, "
                    "authors = excluded.authors, year = excluded.year, venue = excluded.venue, "
                    "url = excluded.url, source = excluded.source, note = excluded.note",
                    (
                        item["paper_key"],
                        item["title"],
                        item["authors"],
                        item["year"],
                        item["venue"],
                        item["url"],
                        item["source"],
                        item["note"],
                        item["created_at"] or now,
                    ),
                )
                counts["reading"] += 1

            for bookmark in plan["program_bookmarks"]:
                conn.execute(
                    "INSERT INTO program_bookmarks (program_id, note, created_at) "
                    "VALUES (?, ?, ?) ON CONFLICT(program_id) DO UPDATE SET note = excluded.note",
                    (bookmark["program_id"], bookmark["note"], bookmark["created_at"] or now),
                )
                counts["program_bookmarks"] += 1

        return counts

    # ------------------------------------------------------------------

    def stats(self) -> dict:
        with self.connect() as conn:
            return {
                "targets": conn.execute("SELECT COUNT(*) FROM targets").fetchone()[0],
                "reading": conn.execute("SELECT COUNT(*) FROM reading_list").fetchone()[0],
                "programs": conn.execute(
                    "SELECT COUNT(*) FROM program_bookmarks"
                ).fetchone()[0],
                "cached_scholars": conn.execute(
                    "SELECT COUNT(*) FROM scholar_cache"
                ).fetchone()[0],
            }
