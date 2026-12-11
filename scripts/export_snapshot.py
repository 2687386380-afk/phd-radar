"""Export the public, read-only snapshot used by the GitHub Pages build.

Only :mod:`radar_data` (curated public entry points, structural program labels,
names of real public scholars) and :mod:`radar_fit` (a pure function of those
labels) are read.  This script never imports ``sqlite3`` / ``radar_db`` and
never opens ``radar.sqlite3``: advisor review notes, paper notes, the reading
list and program bookmarks cannot reach the exported file by construction.

Run:  python scripts/export_snapshot.py [--output static/data/snapshot.json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import radar_data as data  # noqa: E402
import radar_fit as fit  # noqa: E402

SNAPSHOT_SCHEMA = "phd-radar-public-snapshot"
SNAPSHOT_VERSION = 1
DEFAULT_OUTPUT = ROOT / "static" / "data" / "snapshot.json"

# Keys that only ever exist in the private SQLite database.  The export is
# refused if any of them shows up anywhere in the payload, so a future edit to
# radar_data.py can never silently publish personal notes.
PRIVATE_KEYS = frozenset(
    {
        "review_note",
        "review_source_url",
        "paper_notes",
        "paper_key",
        "paper_title",
        "paper_url",
        "targets",
        "reading",
        "reading_list",
        "program_bookmarks",
        "bookmarks",
        "scholar_cache",
        "cached_scholars",
        "stats",
        "backup",
        "author_id",
        "h_index",
        "i10_index",
        "cited_by_count",
        "works_count",
    }
)

# Free-text markers of personal notes.  The curated data never contains them.
PRIVATE_MARKERS = ("review_note", "paper_notes", "reading_list", "program_bookmarks")


def build_snapshot() -> dict:
    """Return the public payload, shaped exactly like ``GET /api/bootstrap``."""
    return {
        "snapshot": {
            "schema": SNAPSHOT_SCHEMA,
            "version": SNAPSHOT_VERSION,
            "source": "radar_data.py + radar_fit.py",
            "private_data": "excluded",
        },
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
    }


def assert_public(node, path: str = "$") -> None:
    """Raise when a private key or marker appears anywhere in the payload."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key in PRIVATE_KEYS:
                raise SystemExit(f"refusing to export private key {key!r} at {path}.{key}")
            assert_public(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            assert_public(value, f"{path}[{index}]")
    elif isinstance(node, str):
        for marker in PRIVATE_MARKERS:
            if marker in node:
                raise SystemExit(f"refusing to export private marker {marker!r} at {path}")


def export(output: Path = DEFAULT_OUTPUT) -> Path:
    payload = build_snapshot()
    assert_public(payload)
    body = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(body, encoding="utf-8")
    return output


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Export the public read-only snapshot")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="target JSON file")
    args = parser.parse_args(argv)

    output = export(Path(args.output))
    payload = json.loads(output.read_text(encoding="utf-8"))
    programs = sum(len(school["programs"]) for school in payload["schools"])
    print(f"wrote {output}")
    print(f"schools: {len(payload['schools'])} · programs: {programs} · "
          f"example scholars: {len(payload['example_scholars'])}")
    print("private SQLite data (review notes, paper notes, reading list, bookmarks): excluded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
