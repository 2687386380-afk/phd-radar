"""Offline test suite for Grad & PhD Radar.

No test touches the network: OpenAlex / arXiv responses are supplied through an
injected ``fetch_text`` callable.  HTTP tests bind an ephemeral port and drive
the real server.
"""

from __future__ import annotations

import base64
import io
import json
import re
import ssl
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import radar_data as data  # noqa: E402
import radar_fit as fit  # noqa: E402
import radar_sources as sources  # noqa: E402
from radar_db import RadarDB, ValidationError  # noqa: E402
from server import RadarApp, build_server  # noqa: E402

STATIC_DIR = ROOT / "static"

# The XML namespace identifier used by createElementNS.  It is never fetched.
SVG_NS = "http://www.w3.org/2000/svg"

# --------------------------------------------------------------------------
# fixtures
# --------------------------------------------------------------------------

AUTHORS_PAYLOAD = {
    "results": [
        {
            "id": "https://openalex.org/A1",
            "display_name": "Ada Lovelace",
            "orcid": "https://orcid.org/0000-0001-0000-0000",
            "works_count": 42,
            "cited_by_count": 1000,
            "summary_stats": {"h_index": 12, "i10_index": 20},
            "last_known_institutions": [
                {"display_name": "Analytical Engine Institute", "country_code": "GB", "type": "education"},
                {"display_name": "Stanford University", "country_code": "US", "type": "education"},
            ],
            "topics": [
                {"display_name": "Symbolic Computation", "count": 10},
                {"display_name": "Numerical Analysis", "count": 4},
            ],
            "counts_by_year": [
                {"year": 2023, "works_count": 2, "cited_by_count": 40},
                {"year": 2024, "works_count": 3, "cited_by_count": 100},
            ],
        },
        {
            "id": "https://openalex.org/A2",
            "display_name": "A. Lovelace",
            "works_count": 5,
            "cited_by_count": 10,
            "summary_stats": {"h_index": 2, "i10_index": 2},
            "last_known_institutions": [{"display_name": "Other University"}],
            "topics": [],
            "counts_by_year": [],
        },
    ]
}

WORKS_PAYLOAD = {
    "results": [
        {
            "id": "https://openalex.org/W1",
            "doi": "https://doi.org/10.1000/xyz",
            "display_name": "Notes on the Analytical Engine",
            "publication_year": 1843,
            "publication_date": "1843-09-01",
            "cited_by_count": 500,
            "type": "article",
            "primary_location": {
                "landing_page_url": "https://example.org/paper",
                "pdf_url": "https://example.org/paper.pdf",
                "source": {"display_name": "Journal of Engines"},
            },
            "authorships": [
                {
                    "author": {"id": "https://openalex.org/A1", "display_name": "Ada Lovelace"},
                    "institutions": [{"display_name": "Stanford University"}],
                },
                {
                    "author": {"id": "https://openalex.org/A9", "display_name": "Charles Babbage"},
                    "institutions": [{"display_name": "Cambridge University"}],
                },
            ],
        }
    ]
}

WORKS_HOSTILE_PAYLOAD = {
    "results": [
        {
            "id": "https://openalex.org/W2",
            "doi": "javascript:alert(1)",
            "display_name": "Hostile payload",
            "publication_year": 2020,
            "cited_by_count": 1,
            "primary_location": {
                "landing_page_url": "javascript:alert(2)",
                "pdf_url": "data:text/html,<script>alert(3)</script>",
                "source": {"display_name": "Nowhere"},
            },
            "authorships": [
                {"author": {"id": "https://openalex.org/A1", "display_name": "Ada Lovelace"}},
            ],
        }
    ]
}

ARXIV_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2401.00001v2</id>
    <title>A  Test
    Paper</title>
    <summary>Some abstract text.</summary>
    <published>2024-01-01T00:00:00Z</published>
    <updated>2024-02-01T00:00:00Z</updated>
    <author><name>Alice</name></author>
    <author><name>Bob</name></author>
    <category term="cs.MA"/>
    <category term="cs.AI"/>
    <link href="http://arxiv.org/abs/2401.00001v2" rel="alternate" type="text/html"/>
    <link title="pdf" href="http://arxiv.org/pdf/2401.00001v2" rel="related" type="application/pdf"/>
    <arxiv:comment>10 pages</arxiv:comment>
  </entry>
  <entry>
    <id>javascript:alert(1)</id>
    <title>Should be dropped</title>
    <summary>Malicious id.</summary>
  </entry>
</feed>
"""


def make_fetcher(authors=None, works=None, arxiv=ARXIV_XML, calls=None):
    """Fake ``fetch_text`` serving canned OpenAlex / arXiv payloads."""
    authors = AUTHORS_PAYLOAD if authors is None else authors
    works = WORKS_PAYLOAD if works is None else works
    calls = [] if calls is None else calls

    def fetch(url: str) -> str:
        calls.append(url)
        if "openalex.org/authors" in url:
            return json.dumps(authors)
        if "openalex.org/works" in url:
            return json.dumps(works)
        if "export.arxiv.org" in url:
            return arxiv
        raise AssertionError(f"unexpected upstream url: {url}")

    return fetch


# --------------------------------------------------------------------------
# curated data
# --------------------------------------------------------------------------


class TestCuratedData(unittest.TestCase):
    REQUIRED_SCHOOLS = {
        "stanford", "cmu", "mit", "berkeley", "harvard", "princeton", "cornell",
        "ucla", "upenn", "columbia", "uchicago", "northwestern", "duke", "jhu",
        "uw", "uiuc", "ethz",
    }

    def test_seventeen_target_schools_present(self):
        self.assertEqual({s["id"] for s in data.SCHOOLS}, self.REQUIRED_SCHOOLS)
        self.assertEqual(len(data.SCHOOLS), 17)

    def test_every_school_has_official_links_and_programs(self):
        for school in data.SCHOOLS:
            with self.subTest(school=school["id"]):
                self.assertTrue(school["programs"])
                for key in ("department", "admissions"):
                    self.assertIn(key, school["links"])
                for url in school["links"].values():
                    self.assertTrue(url.startswith("https://"), url)
                for program in school["programs"]:
                    self.assertTrue(program["url"].startswith("https://"))
                    self.assertIn(program["degree"], {"MS", "PhD", "MEng"})
                    self.assertTrue(set(program["tracks"]) <= set(data.TRACK_IDS))

    def test_cornell_separates_two_year_ms_from_one_year_meng(self):
        cornell = data.school_by_id("cornell")
        programs = {p["id"]: p for p in cornell["programs"]}
        self.assertEqual(programs["cornell-ms-cs"]["duration_label"], "2-year MS")
        self.assertEqual(programs["cornell-meng-cs"]["duration_label"], "1-year MEng")
        self.assertTrue(any("Cornell Tech" in p["title"] for p in cornell["programs"]))

    def test_cmu_is_flagged_as_program_specific(self):
        cmu = data.school_by_id("cmu")
        self.assertTrue(any("CSD" in note for note in cmu["notes_en"]))

    def test_example_scholars_are_names_only(self):
        self.assertGreaterEqual(len(data.EXAMPLE_SCHOLARS), 20)
        for scholar in data.EXAMPLE_SCHOLARS:
            self.assertTrue(scholar["name"])
            self.assertNotIn("h_index", scholar)
            self.assertNotIn("cited_by_count", scholar)
            self.assertNotIn("review", scholar)

    def test_no_metrics_or_reviews_are_hardcoded(self):
        """The curated module must never carry academic metrics or review text."""
        blob = json.dumps(
            {
                "schools": data.SCHOOLS,
                "scholars": data.EXAMPLE_SCHOLARS,
                "feeds": data.ARXIV_FEEDS,
            },
            ensure_ascii=False,
        )
        for banned in ("h_index", "cited_by_count", "works_count", "citation", "风评", "review_text"):
            self.assertNotIn(banned, blob)

    def test_arxiv_feeds_use_real_query_syntax(self):
        self.assertEqual(
            data.ARXIV_FEED_IDS,
            ["multi-agent", "ml-systems", "ai4science", "llm-reasoning"],
        )
        for feed in data.ARXIV_FEEDS:
            self.assertTrue(feed["query"].startswith("cat:"))

    def test_verify_links_never_target_login_walled_scrapers(self):
        ids = {template["id"] for template in data.VERIFY_LINK_TEMPLATES}
        self.assertIn("scholar", ids)
        self.assertIn("dblp", ids)
        self.assertIn("csrankings", ids)
        for template in data.VERIFY_LINK_TEMPLATES:
            self.assertTrue(template["url"].startswith("https://"))


# --------------------------------------------------------------------------
# OpenAlex parsing
# --------------------------------------------------------------------------


class TestOpenAlexParsing(unittest.TestCase):
    def test_summarize_author_reads_summary_stats(self):
        author = sources.summarize_author(AUTHORS_PAYLOAD["results"][0])
        self.assertEqual(author["id"], "A1")
        self.assertEqual(author["h_index"], 12)
        self.assertEqual(author["i10_index"], 20)
        self.assertEqual(author["institution"], "Analytical Engine Institute")
        self.assertEqual(
            [i["name"] for i in author["institutions"]],
            ["Analytical Engine Institute", "Stanford University"],
        )
        self.assertEqual(author["topics"][0]["name"], "Symbolic Computation")
        self.assertEqual(author["counts_by_year"][-1]["year"], 2024)

    def test_summarize_author_falls_back_to_legacy_h_index(self):
        legacy = {"id": "https://openalex.org/A3", "display_name": "Legacy",
                  "h_index": 7, "i10_index": 8}
        author = sources.summarize_author(legacy)
        self.assertEqual(author["h_index"], 7)
        self.assertEqual(author["i10_index"], 8)

    def test_summarize_author_tolerates_missing_fields(self):
        author = sources.summarize_author({"id": "https://openalex.org/A4"})
        self.assertEqual(author["display_name"], "")
        self.assertEqual(author["h_index"], 0)
        self.assertEqual(author["institutions"], [])

    def test_summarize_work_keeps_contributors_venue_and_links(self):
        work = sources.summarize_work(WORKS_PAYLOAD["results"][0])
        self.assertEqual(work["title"], "Notes on the Analytical Engine")
        self.assertEqual(work["year"], 1843)
        self.assertEqual(work["venue"], "Journal of Engines")
        self.assertEqual(work["doi"], "https://doi.org/10.1000/xyz")
        self.assertEqual(work["pdf_url"], "https://example.org/paper.pdf")
        self.assertEqual(work["authors"], ["Ada Lovelace", "Charles Babbage"])
        self.assertEqual(work["contributors"][1]["id"], "A9")

    def test_hostile_urls_are_stripped(self):
        work = sources.summarize_work(WORKS_HOSTILE_PAYLOAD["results"][0])
        self.assertEqual(work["doi"], "")
        self.assertEqual(work["pdf_url"], "")
        self.assertNotIn("javascript:", work["url"])
        self.assertTrue(work["url"].startswith("https://openalex.org/"))

    def test_clean_url_rejects_non_http_schemes(self):
        self.assertEqual(sources.clean_url("javascript:alert(1)"), "")
        self.assertEqual(sources.clean_url("data:text/html,x"), "")
        self.assertEqual(sources.clean_url(None), "")
        self.assertEqual(sources.clean_url("https://ok.example"), "https://ok.example")

    def test_pick_best_author_prefers_exact_name_then_hint(self):
        candidates = [sources.summarize_author(a) for a in AUTHORS_PAYLOAD["results"]]
        picked = sources.pick_best_author(candidates, "Ada Lovelace", "")
        self.assertEqual(picked["id"], "A1")

    def test_pick_best_author_uses_institution_hint(self):
        candidates = [sources.summarize_author(a) for a in AUTHORS_PAYLOAD["results"]]
        picked = sources.pick_best_author(candidates, "unknown name", "Stanford University")
        self.assertEqual(picked["id"], "A1")

    def test_match_institution_needs_real_overlap(self):
        institutions = [{"name": "Stanford University"}]
        self.assertEqual(sources.match_institution(institutions, "stanford university"),
                         "Stanford University")
        self.assertEqual(sources.match_institution(institutions, "MIT"), "")

    def test_build_scholar_profile_end_to_end(self):
        calls = []
        profile = sources.build_scholar_profile(
            "Ada Lovelace", institution_hint="Stanford University",
            fetch_text=make_fetcher(calls=calls),
        )
        self.assertEqual(profile["source"], "openalex")
        self.assertEqual(profile["author"]["institution"], "Stanford University")
        self.assertEqual(profile["author"]["h_index"], 12)
        self.assertEqual(len(profile["top_cited"]), 1)
        self.assertEqual(len(profile["latest"]), 1)
        self.assertEqual(len(calls), 3)
        self.assertTrue(any("sort=cited_by_count" in url for url in calls))
        self.assertTrue(any("sort=publication_date" in url for url in calls))

    def test_coauthors_exclude_the_scholar_themselves(self):
        profile = sources.build_scholar_profile("Ada Lovelace", fetch_text=make_fetcher())
        names = [c["display_name"] for c in profile["coauthors"]]
        self.assertIn("Charles Babbage", names)
        self.assertNotIn("Ada Lovelace", names)
        self.assertEqual(profile["coauthors"][0]["shared_works"], 2)

    def test_verify_links_are_https_and_encoded(self):
        links = sources.verify_links("Ada Lovelace", "Stanford University")
        self.assertTrue(links)
        for link in links:
            self.assertTrue(link["url"].startswith("https://"))
            self.assertNotIn(" ", link["url"])
        self.assertTrue(any("Ada+Lovelace" in link["url"] for link in links))

    def test_missing_scholar_raises_instead_of_inventing(self):
        with self.assertRaises(sources.SourceError):
            sources.build_scholar_profile("Nobody", fetch_text=make_fetcher(authors={"results": []}))

    def test_blank_name_raises(self):
        with self.assertRaises(sources.SourceError):
            sources.build_scholar_profile("   ", fetch_text=make_fetcher())

    def test_invalid_json_raises_source_error(self):
        def bad(url):
            return "not json"

        with self.assertRaises(sources.SourceError):
            sources.build_scholar_profile("Ada Lovelace", fetch_text=bad)

    def test_author_id_lookup_uses_ids_filter(self):
        calls = []
        profile = sources.build_scholar_profile(
            "", author_id="https://openalex.org/A1", fetch_text=make_fetcher(calls=calls)
        )
        self.assertEqual(profile["author"]["id"], "A1")
        self.assertIn("ids.openalex", calls[0])


# --------------------------------------------------------------------------
# arXiv parsing
# --------------------------------------------------------------------------


class TestArxivParsing(unittest.TestCase):
    def test_parse_feed_normalises_entries(self):
        papers = sources.parse_arxiv_feed(ARXIV_XML)
        self.assertEqual(len(papers), 1, "entries with non-http ids must be dropped")
        paper = papers[0]
        self.assertEqual(paper["key"], "arXiv:2401.00001")
        self.assertEqual(paper["title"], "A Test Paper")
        self.assertEqual(paper["authors"], ["Alice", "Bob"])
        self.assertEqual(paper["published"], "2024-01-01")
        self.assertEqual(paper["categories"], ["cs.MA", "cs.AI"])
        self.assertEqual(paper["pdf_url"], "http://arxiv.org/pdf/2401.00001v2")
        self.assertEqual(paper["comment"], "10 pages")
        self.assertEqual(paper["source"], "arxiv")

    def test_parse_feed_rejects_malformed_xml(self):
        with self.assertRaises(sources.SourceError):
            sources.parse_arxiv_feed("<feed><entry>")

    def test_query_url_is_encoded(self):
        url = sources.arxiv_query_url('cat:cs.DC AND abs:"machine learning"', max_results=5)
        self.assertTrue(url.startswith("https://export.arxiv.org/api/query?"))
        self.assertIn("max_results=5", url)
        self.assertIn("sortBy=submittedDate", url)
        self.assertNotIn(" ", url)

    def test_fetch_feed_uses_curated_query(self):
        calls = []
        payload = sources.fetch_arxiv_feed("ml-systems", fetch_text=make_fetcher(calls=calls))
        self.assertEqual(payload["query"], 'cat:cs.DC AND abs:"machine learning"')
        self.assertEqual(len(payload["papers"]), 1)
        self.assertIn("export.arxiv.org", calls[0])

    def test_unknown_feed_raises(self):
        with self.assertRaises(sources.SourceError):
            sources.fetch_arxiv_feed("nope", fetch_text=make_fetcher())


# --------------------------------------------------------------------------
# SQLite persistence
# --------------------------------------------------------------------------


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = RadarDB(Path(self.tmp.name) / "radar.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    AUTHOR = {
        "id": "A1",
        "display_name": "Ada Lovelace",
        "institution": "Stanford University",
        "openalex_url": "https://openalex.org/A1",
        "works_count": 42,
        "cited_by_count": 1000,
        "h_index": 12,
        "fetched_at": "2026-01-01T00:00:00+00:00",
    }

    def test_add_and_list_target(self):
        target = self.db.add_target(self.AUTHOR, priority="S", status="emailed")
        self.assertEqual(target["priority"], "S")
        self.assertEqual(target["status"], "emailed")
        self.assertEqual(target["h_index"], 12)
        self.assertEqual(len(self.db.list_targets()), 1)

    def test_adding_same_author_twice_updates_metrics(self):
        self.db.add_target(self.AUTHOR)
        updated = dict(self.AUTHOR, h_index=13, cited_by_count=1100)
        self.db.add_target(updated)
        targets = self.db.list_targets()
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0]["h_index"], 13)
        self.assertEqual(targets[0]["cited_by_count"], 1100)

    def test_add_target_requires_id_and_name(self):
        with self.assertRaises(ValidationError):
            self.db.add_target({"id": "", "display_name": "x"})
        with self.assertRaises(ValidationError):
            self.db.add_target({"id": "A1", "display_name": ""})

    def test_update_target_fields(self):
        target = self.db.add_target(self.AUTHOR)
        updated = self.db.update_target(target["id"], {
            "priority": "A",
            "status": "interviewed",
            "review_note": "组里氛围不错",
            "review_source_url": "https://example.org/review",
        })
        self.assertEqual(updated["priority"], "A")
        self.assertEqual(updated["status"], "interviewed")
        self.assertEqual(updated["review_note"], "组里氛围不错")
        self.assertEqual(updated["review_source_url"], "https://example.org/review")

    def test_update_target_rejects_bad_values(self):
        target = self.db.add_target(self.AUTHOR)
        with self.assertRaises(ValidationError):
            self.db.update_target(target["id"], {"priority": "Z"})
        with self.assertRaises(ValidationError):
            self.db.update_target(target["id"], {"status": "ghosted"})
        with self.assertRaises(ValidationError):
            self.db.update_target(target["id"], {"review_source_url": "javascript:alert(1)"})
        with self.assertRaises(ValidationError):
            self.db.update_target(target["id"], {"unknown": "x"})
        with self.assertRaises(ValidationError):
            self.db.update_target(9999, {"priority": "A"})

    def test_delete_target_cascades_paper_notes(self):
        target = self.db.add_target(self.AUTHOR)
        self.db.upsert_paper_note(target["id"], "doi:1", paper_title="P1", note="n")
        self.assertEqual(len(self.db.list_targets()[0]["paper_notes"]), 1)
        self.assertTrue(self.db.delete_target(target["id"]))
        self.assertEqual(self.db.list_targets(), [])
        self.assertFalse(self.db.delete_target(target["id"]))

    def test_paper_notes_upsert_and_delete(self):
        target = self.db.add_target(self.AUTHOR)
        first = self.db.upsert_paper_note(
            target["id"], "doi:1", paper_title="Paper One",
            paper_url="https://example.org/1", note="first",
        )
        second = self.db.upsert_paper_note(
            target["id"], "doi:1", paper_title="Paper One", note="second",
        )
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(second["note"], "second")
        notes = self.db.list_targets()[0]["paper_notes"]
        self.assertEqual(len(notes), 1)
        self.assertTrue(self.db.delete_paper_note(notes[0]["id"]))
        self.assertEqual(self.db.list_targets()[0]["paper_notes"], [])

    def test_paper_note_validation(self):
        target = self.db.add_target(self.AUTHOR)
        with self.assertRaises(ValidationError):
            self.db.upsert_paper_note(target["id"], "")
        with self.assertRaises(ValidationError):
            self.db.upsert_paper_note(target["id"], "k", paper_url="javascript:alert(1)")
        with self.assertRaises(ValidationError):
            self.db.upsert_paper_note(4242, "k")

    def test_reading_list_crud(self):
        item = self.db.add_reading({
            "key": "arXiv:2401.00001",
            "title": "A Test Paper",
            "authors": ["Alice", "Bob"],
            "published": "2024-01-01",
            "url": "https://arxiv.org/abs/2401.00001",
            "source": "arxiv",
        })
        self.assertEqual(item["authors"], "Alice, Bob")
        self.assertEqual(item["year"], "2024-01-01")
        self.db.add_reading({"key": "arXiv:2401.00001", "title": "A Test Paper"})
        self.assertEqual(len(self.db.list_reading()), 1)

        updated = self.db.update_reading_note(item["id"], "worth reading")
        self.assertEqual(updated["note"], "worth reading")
        self.assertTrue(self.db.delete_reading(item["id"]))
        self.assertEqual(self.db.list_reading(), [])

    def test_reading_list_validation(self):
        with self.assertRaises(ValidationError):
            self.db.add_reading({"key": "", "title": "x"})
        with self.assertRaises(ValidationError):
            self.db.add_reading({"key": "k", "title": ""})
        with self.assertRaises(ValidationError):
            self.db.add_reading({"key": "k", "title": "t", "url": "javascript:alert(1)"})
        with self.assertRaises(ValidationError):
            self.db.update_reading_note(999, "x")

    def test_program_bookmarks_only_accept_known_programs(self):
        bookmark = self.db.add_program_bookmark("stanford-ms-cs", note="target")
        self.assertEqual(bookmark["program_id"], "stanford-ms-cs")
        self.assertEqual(len(self.db.list_program_bookmarks()), 1)
        with self.assertRaises(ValidationError):
            self.db.add_program_bookmark("not-a-program")
        self.assertTrue(self.db.delete_program_bookmark("stanford-ms-cs"))
        self.assertFalse(self.db.delete_program_bookmark("stanford-ms-cs"))

    def test_cache_roundtrip_and_invalidation(self):
        self.assertIsNone(self.db.get_cache("name:ada"))
        self.db.set_cache("name:ada", {"author": {"id": "A1"}, "cached": False})
        cached = self.db.get_cache("name:ada")
        self.assertTrue(cached["cached"])
        self.assertIn("cached_at", cached)
        self.assertEqual(cached["author"]["id"], "A1")
        self.db.set_cache("name:ada", {"author": {"id": "A2"}})
        self.assertEqual(self.db.get_cache("name:ada")["author"]["id"], "A2")
        self.assertEqual(self.db.clear_cache(), 1)
        self.assertIsNone(self.db.get_cache("name:ada"))

    def test_cache_ignores_corrupt_payload(self):
        with self.db.connect() as conn:
            conn.execute(
                "INSERT INTO scholar_cache (cache_key, payload, fetched_at) VALUES (?, ?, ?)",
                ("broken", "{not json", "2026-01-01"),
            )
        self.assertIsNone(self.db.get_cache("broken"))

    def test_stats(self):
        self.db.add_target(self.AUTHOR)
        self.db.add_reading({"key": "k", "title": "t"})
        self.db.add_program_bookmark("stanford-ms-cs")
        stats = self.db.stats()
        self.assertEqual(stats["targets"], 1)
        self.assertEqual(stats["reading"], 1)
        self.assertEqual(stats["programs"], 1)

    def test_export_markdown_contains_saved_content(self):
        target = self.db.add_target(self.AUTHOR, priority="S", status="emailed")
        self.db.update_target(target["id"], {
            "review_note": "套磁前先读代表作",
            "review_source_url": "https://example.org/review",
        })
        self.db.upsert_paper_note(
            target["id"], "doi:1", paper_title="Paper One",
            paper_url="https://example.org/1", note="核心方法",
        )
        self.db.add_reading({
            "key": "arXiv:1", "title": "A Test Paper", "authors": ["Alice"],
            "published": "2024-01-01", "url": "https://arxiv.org/abs/1",
        })
        self.db.add_program_bookmark("cornell-ms-cs")

        markdown = self.db.export_markdown()
        self.assertIn("# Grad & PhD Radar · 我的申请清单", markdown)
        self.assertIn("Ada Lovelace", markdown)
        self.assertIn("Stanford University", markdown)
        self.assertIn("[S · 已发邮件]", markdown)
        self.assertIn("套磁前先读代表作", markdown)
        self.assertIn("https://example.org/review", markdown)
        self.assertIn("[Paper One](https://example.org/1)", markdown)
        self.assertIn("核心方法", markdown)
        self.assertIn("[A Test Paper](https://arxiv.org/abs/1)", markdown)
        self.assertIn("Cornell University", markdown)
        self.assertIn("h-index 12", markdown)

    def test_export_markdown_is_valid_when_empty(self):
        markdown = self.db.export_markdown()
        self.assertIn("## 一、目标导师（0）", markdown)
        self.assertIn("_暂无目标导师。_", markdown)


# --------------------------------------------------------------------------
# HTTP API (ephemeral port, real server)
# --------------------------------------------------------------------------


class TestHttpApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "api.sqlite3"
        cls.calls = []
        cls.server = build_server(
            "127.0.0.1", 0, db_path=cls.db_path,
            fetch_text=make_fetcher(calls=cls.calls), quiet=True,
        )
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.tmp.cleanup()

    def request(self, method, path, payload=None):
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as exc:
            body = exc.read()
            exc.close()
            return exc.code, dict(exc.headers), body

    def json_request(self, method, path, payload=None):
        status, headers, body = self.request(method, path, payload)
        return status, headers, json.loads(body.decode("utf-8")) if body else {}

    # ---------------------------------------------------------- basics

    def test_health_and_security_headers(self):
        status, headers, payload = self.json_request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])

    def test_bootstrap_payload(self):
        status, _, payload = self.json_request("GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["schools"]), 17)
        self.assertEqual(len(payload["tracks"]), 5)
        self.assertEqual(payload["priorities"], ["S", "A", "B"])
        self.assertEqual(len(payload["statuses"]), 4)
        self.assertEqual(len(payload["arxiv_feeds"]), 4)
        self.assertTrue(payload["example_scholars"])

    def test_bootstrap_exposes_fit_axes(self):
        status, _, payload = self.json_request("GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        self.assertEqual([axis["id"] for axis in payload["fit"]["axes"]], fit.FIT_AXIS_IDS)
        self.assertEqual(
            set(payload["fit"]["axes_by_school"]),
            {school["id"] for school in data.SCHOOLS},
        )

    def test_static_files_are_served(self):
        for path, marker in (
            ("/", b"Grad &amp; PhD Radar"),
            ("/static/app.js", b"const I18N"),
            ("/static/styles.css", b"--cream"),
        ):
            with self.subTest(path=path):
                status, headers, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertIn(marker, body)

    def test_path_traversal_is_blocked(self):
        for path in ("/static/../server.py", "/static/..%2fserver.py", "/static/%2e%2e/radar_data.py"):
            with self.subTest(path=path):
                status, _, _ = self.request("GET", path)
                self.assertEqual(status, 404)

    def test_unknown_api_route_returns_404(self):
        status, _, payload = self.json_request("GET", "/api/nope")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_method_not_allowed(self):
        status, _, _ = self.json_request("POST", "/api/bootstrap")
        self.assertEqual(status, 405)

    # ---------------------------------------------------------- faculty

    def test_faculty_live_lookup_then_cache(self):
        before = len(self.calls)
        status, _, payload = self.json_request(
            "GET", "/api/faculty?name=Ada%20Lovelace&institution=Stanford%20University"
        )
        self.assertEqual(status, 200)
        self.assertFalse(payload["cached"])
        self.assertEqual(payload["author"]["display_name"], "Ada Lovelace")
        self.assertEqual(payload["author"]["institution"], "Stanford University")
        self.assertEqual(payload["author"]["h_index"], 12)
        self.assertEqual(len(self.calls) - before, 3)

        status, _, cached = self.json_request("GET", "/api/faculty?name=Ada%20Lovelace")
        self.assertEqual(status, 200)
        self.assertTrue(cached["cached"])
        self.assertEqual(len(self.calls) - before, 3, "cache hit must not hit upstream")

    def test_faculty_refresh_bypasses_cache(self):
        self.json_request("GET", "/api/faculty?name=Ada%20Lovelace")
        before = len(self.calls)
        status, _, payload = self.json_request(
            "GET", "/api/faculty?name=Ada%20Lovelace&refresh=1"
        )
        self.assertEqual(status, 200)
        self.assertFalse(payload["cached"])
        self.assertEqual(len(self.calls) - before, 3)

    def test_faculty_requires_a_name(self):
        status, _, payload = self.json_request("GET", "/api/faculty")
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    # ---------------------------------------------------------- arxiv

    def test_arxiv_feed_and_cache(self):
        status, _, payload = self.json_request("GET", "/api/arxiv?feed=multi-agent")
        self.assertEqual(status, 200)
        self.assertEqual(len(payload["papers"]), 1)
        self.assertEqual(payload["papers"][0]["key"], "arXiv:2401.00001")

        status, _, cached = self.json_request("GET", "/api/arxiv?feed=multi-agent")
        self.assertTrue(cached["cached"])

        status, _, refreshed = self.json_request("GET", "/api/arxiv?feed=multi-agent&refresh=1")
        self.assertFalse(refreshed["cached"])

    def test_arxiv_rejects_unknown_feed(self):
        status, _, payload = self.json_request("GET", "/api/arxiv?feed=nope")
        self.assertEqual(status, 400)
        self.assertIn("error", payload)

    # ---------------------------------------------------------- targets

    def test_target_lifecycle_over_http(self):
        author = {
            "id": "A1", "display_name": "Ada Lovelace", "institution": "Stanford University",
            "openalex_url": "https://openalex.org/A1", "works_count": 42,
            "cited_by_count": 1000, "h_index": 12, "fetched_at": "2026-01-01T00:00:00+00:00",
        }
        status, _, created = self.json_request("POST", "/api/targets", {"author": author, "priority": "S"})
        self.assertEqual(status, 201)
        target_id = created["target"]["id"]

        status, _, listing = self.json_request("GET", "/api/targets")
        self.assertEqual(status, 200)
        self.assertTrue(any(item["id"] == target_id for item in listing["targets"]))

        status, _, updated = self.json_request(
            "PATCH", f"/api/targets/{target_id}",
            {"status": "emailed", "review_note": "已发第一封邮件"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["target"]["status"], "emailed")

        status, _, note = self.json_request(
            "POST", f"/api/targets/{target_id}/papers",
            {"paper_key": "doi:1", "paper_title": "Paper One",
             "paper_url": "https://example.org/1", "note": "核心方法"},
        )
        self.assertEqual(status, 201)
        note_id = note["paper_note"]["id"]

        status, _, listing = self.json_request("GET", "/api/targets")
        target = next(item for item in listing["targets"] if item["id"] == target_id)
        self.assertEqual(len(target["paper_notes"]), 1)

        status, _, _ = self.json_request("DELETE", f"/api/paper-notes/{note_id}")
        self.assertEqual(status, 200)

        status, _, _ = self.json_request("DELETE", f"/api/targets/{target_id}")
        self.assertEqual(status, 200)
        status, _, _ = self.json_request("DELETE", f"/api/targets/{target_id}")
        self.assertEqual(status, 404)

    def test_target_validation_errors(self):
        status, _, _ = self.json_request("POST", "/api/targets", {"author": {}})
        self.assertEqual(status, 400)
        status, _, _ = self.json_request("POST", "/api/targets", {})
        self.assertEqual(status, 400)
        status, _, _ = self.json_request("PATCH", "/api/targets/999", {"priority": "S"})
        self.assertEqual(status, 400)
        status, _, _ = self.json_request("PATCH", "/api/targets/abc", {"priority": "S"})
        self.assertEqual(status, 404, "a non-numeric id matches no route")
        status, _, _ = self.json_request("GET", "/api/targets/1")
        self.assertEqual(status, 405)

    def test_invalid_json_body_is_rejected(self):
        req = urllib.request.Request(
            self.base + "/api/targets", data=b"{not json", method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                self.fail(f"expected an error, got {response.status}")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 400)
            exc.close()

    def test_oversized_body_is_rejected(self):
        payload = json.dumps({"note": "x" * (1024 * 1024 + 64)}).encode("utf-8")
        req = urllib.request.Request(
            self.base + "/api/targets", data=payload, method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                self.fail(f"expected an error, got {response.status}")
        except urllib.error.HTTPError as exc:
            self.assertEqual(exc.code, 413)
            exc.close()
        except OSError:
            pass  # the server closes the connection after answering 413

    # ---------------------------------------------------------- reading

    def test_reading_lifecycle_over_http(self):
        status, _, created = self.json_request("POST", "/api/reading", {
            "paper": {"key": "arXiv:1", "title": "A Test Paper", "authors": ["Alice"],
                      "url": "https://arxiv.org/abs/1"},
        })
        self.assertEqual(status, 201)
        item_id = created["item"]["id"]

        status, _, listing = self.json_request("GET", "/api/reading")
        self.assertTrue(any(item["id"] == item_id for item in listing["reading"]))

        status, _, updated = self.json_request("PATCH", f"/api/reading/{item_id}", {"note": "精读"})
        self.assertEqual(updated["item"]["note"], "精读")

        status, _, _ = self.json_request("DELETE", f"/api/reading/{item_id}")
        self.assertEqual(status, 200)

    def test_reading_rejects_bad_payloads(self):
        status, _, _ = self.json_request("POST", "/api/reading", {"paper": {"title": "x"}})
        self.assertEqual(status, 400)
        status, _, _ = self.json_request("POST", "/api/reading", {})
        self.assertEqual(status, 400)

    # ---------------------------------------------------------- programs

    def test_program_bookmarks_over_http(self):
        status, _, created = self.json_request(
            "POST", "/api/programs/bookmarks", {"program_id": "stanford-ms-cs"}
        )
        self.assertEqual(status, 201)
        status, _, listing = self.json_request("GET", "/api/programs/bookmarks")
        self.assertTrue(any(b["program_id"] == "stanford-ms-cs" for b in listing["bookmarks"]))
        status, _, _ = self.json_request("DELETE", "/api/programs/bookmarks/stanford-ms-cs")
        self.assertEqual(status, 200)
        status, _, _ = self.json_request("POST", "/api/programs/bookmarks", {"program_id": "nope"})
        self.assertEqual(status, 400)

    # ---------------------------------------------------------- export

    def test_export_markdown_endpoint(self):
        status, headers, body = self.request("GET", "/api/export.md")
        self.assertEqual(status, 200)
        self.assertIn("text/markdown", headers["Content-Type"])
        self.assertIn("attachment", headers.get("Content-Disposition", ""))
        self.assertIn("# Grad & PhD Radar", body.decode("utf-8"))


# --------------------------------------------------------------------------
# upstream transport: TLS hardening + transient retry
# --------------------------------------------------------------------------


class _FakeResponse:
    def __init__(self, body: bytes = b"ok"):
        self._body = body

    def read(self, size=-1):  # noqa: ARG002 - mirrors http.client.HTTPResponse
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def _http_error(url: str, code: int) -> urllib.error.HTTPError:
    """A raiseable HTTPError that leaves no unclosed file behind."""
    error = urllib.error.HTTPError(url, code, "upstream said no", {}, io.BytesIO(b""))
    error.close()
    return error


class TestTransportResilience(unittest.TestCase):
    URL = "https://api.openalex.org/authors?search=Ada+Lovelace"

    def test_ssl_context_enables_ignore_unexpected_eof(self):
        flag = getattr(ssl, "OP_IGNORE_UNEXPECTED_EOF", 0)
        context = sources.build_ssl_context()
        if flag:
            self.assertTrue(context.options & flag, "OP_IGNORE_UNEXPECTED_EOF must be on")
        else:  # pragma: no cover - very old OpenSSL
            self.assertIs(context, sources.build_ssl_context())

    def test_ssl_context_keeps_strict_certificate_verification(self):
        context = sources.build_ssl_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)

    def test_ssl_context_is_built_once(self):
        self.assertIs(sources.build_ssl_context(), sources.build_ssl_context())

    def test_two_retries_then_success_on_transient_5xx(self):
        attempts = []
        sleeps = []

        def opener(request, timeout):
            attempts.append(request.full_url)
            if len(attempts) < sources.RETRY_ATTEMPTS:
                raise _http_error(request.full_url, 503)
            return _FakeResponse(b'{"results": []}')

        body = sources.http_get_text(self.URL, opener=opener, sleep=sleeps.append)
        self.assertEqual(body, '{"results": []}')
        self.assertEqual(len(attempts), 3, "one attempt plus two retries")
        self.assertEqual(tuple(sleeps), sources.RETRY_BACKOFF_SECONDS)
        self.assertTrue(all(0 < delay <= 2 for delay in sleeps), "backoff must stay short")

    def test_timeouts_are_retried(self):
        attempts = []

        def opener(request, timeout):
            attempts.append(timeout)
            if len(attempts) == 1:
                raise TimeoutError("timed out")
            if len(attempts) == 2:
                raise urllib.error.URLError("timed out")
            return _FakeResponse(b"ok")

        self.assertEqual(
            sources.http_get_text(self.URL, opener=opener, sleep=lambda _: None), "ok"
        )
        self.assertEqual(len(attempts), 3)

    def test_unexpected_eof_is_retried(self):
        attempts = []

        def opener(request, timeout):
            attempts.append(1)
            if len(attempts) == 1:
                raise ssl.SSLEOFError("EOF occurred in violation of protocol")
            return _FakeResponse(b"ok")

        self.assertEqual(
            sources.http_get_text(self.URL, opener=opener, sleep=lambda _: None), "ok"
        )
        self.assertEqual(len(attempts), 2)

    def test_client_error_is_not_retried(self):
        attempts = []
        sleeps = []

        def opener(request, timeout):
            attempts.append(1)
            raise _http_error(request.full_url, 404)

        with self.assertRaises(sources.SourceError) as ctx:
            sources.http_get_text(self.URL, opener=opener, sleep=sleeps.append)
        self.assertEqual(len(attempts), 1)
        self.assertEqual(sleeps, [])
        self.assertIn("404", str(ctx.exception))

    def test_exhausted_retries_raise_source_error(self):
        attempts = []

        def opener(request, timeout):
            attempts.append(1)
            raise _http_error(request.full_url, 500)

        with self.assertRaises(sources.SourceError) as ctx:
            sources.http_get_text(self.URL, opener=opener, sleep=lambda _: None)
        self.assertEqual(len(attempts), sources.RETRY_ATTEMPTS)
        self.assertIn("500", str(ctx.exception))

    def test_certificate_errors_fail_fast(self):
        attempts = []
        sleeps = []

        def opener(request, timeout):
            attempts.append(1)
            raise ssl.SSLCertVerificationError("certificate verify failed")

        with self.assertRaises(sources.SourceError):
            sources.http_get_text(self.URL, opener=opener, sleep=sleeps.append)
        self.assertEqual(len(attempts), 1)
        self.assertEqual(sleeps, [])

    def test_non_http_url_is_never_opened(self):
        def opener(request, timeout):
            raise AssertionError("must not open a non-http(s) url")

        with self.assertRaises(sources.SourceError):
            sources.http_get_text("file:///etc/passwd", opener=opener, sleep=lambda _: None)

    def test_oversized_payload_is_rejected(self):
        def opener(request, timeout):
            return _FakeResponse(b"x" * (sources.MAX_PAYLOAD_BYTES + 1))

        with self.assertRaises(sources.SourceError):
            sources.http_get_text(self.URL, opener=opener, sleep=lambda _: None)


class TestUpstreamFailure(unittest.TestCase):
    """An unreachable upstream must surface as an error, never as fake data."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()

        def failing(url):
            raise sources.SourceError("upstream unreachable")

        cls.server = build_server(
            "127.0.0.1", 0, db_path=Path(cls.tmp.name) / "fail.sqlite3",
            fetch_text=failing, quiet=True,
        )
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.tmp.cleanup()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=30) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            payload = json.loads(exc.read().decode("utf-8"))
            exc.close()
            return exc.code, payload

    def test_faculty_returns_502_without_inventing_a_profile(self):
        status, payload = self.get("/api/faculty?name=Ada%20Lovelace")
        self.assertEqual(status, 502)
        self.assertIn("error", payload)
        self.assertNotIn("author", payload)

    def test_arxiv_returns_502(self):
        status, payload = self.get("/api/arxiv?feed=multi-agent")
        self.assertEqual(status, 502)
        self.assertIn("error", payload)

    def test_nothing_was_cached(self):
        self.get("/api/faculty?name=Ada%20Lovelace")
        status, payload = self.get("/api/bootstrap")
        self.assertEqual(status, 200)
        self.assertEqual(payload["stats"]["cached_scholars"], 0)


# --------------------------------------------------------------------------
# front-end contract
# --------------------------------------------------------------------------


def read_static(name: str) -> str:
    return (STATIC_DIR / name).read_text(encoding="utf-8")


def i18n_keys(js: str) -> dict:
    start = js.index("const I18N = {")
    end = js.index("\n};", start)
    body = js[start:end]
    blocks = {}
    for lang in ("zh", "en"):
        match = re.search(rf"\n  {lang}: \{{(.*?)\n  \}},", body, re.S)
        if not match:
            raise AssertionError(f"could not locate the {lang} dictionary")
        blocks[lang] = set(re.findall(r"^\s{4}([A-Za-z0-9_]+):", match.group(1), re.M))
    return blocks


class TestFrontendContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_static("index.html")
        cls.js = read_static("app.js")
        cls.css = read_static("styles.css")

    def test_static_bundle_exists_and_is_self_contained(self):
        for name in ("index.html", "app.js", "styles.css"):
            self.assertTrue((STATIC_DIR / name).is_file(), name)

    def test_no_cdn_or_external_resources(self):
        self.assertNotIn("http://", self.html)
        self.assertNotIn("https://", self.html)
        self.assertNotIn("cdn", self.html.lower())
        self.assertNotIn("@import", self.css)
        self.assertNotIn("url(", self.css)
        # The SVG XML namespace is an identifier, never a fetched resource; every
        # other absolute URL in app.js would be an external dependency.
        js = self.js.replace(SVG_NS, "")
        self.assertNotIn("http://", js)
        # The only absolute URL left is the placeholder of the source-link
        # input; every real link comes from the API and goes through safeUrl().
        self.assertEqual(set(re.findall(r"https?://[^\s'\"<>)]*", js)), {"https://"})
        self.assertNotIn("XMLHttpRequest", self.js)
        self.assertNotIn("import(", self.js)
        self.assertNotIn("WebSocket", self.js)

    def test_no_inline_scripts_styles_or_handlers(self):
        scripts = re.findall(r"<script\b[^>]*>", self.html, re.I)
        self.assertEqual(len(scripts), 1)
        self.assertIn('src="/static/app.js"', scripts[0])
        self.assertIsNone(re.search(r"<style\b", self.html, re.I))
        self.assertIsNone(re.search(r"\sstyle\s*=", self.html, re.I))
        self.assertIsNone(re.search(r"\son(click|change|input|submit)\s*=", self.html, re.I))

    def test_no_innerhtml_usage(self):
        for pattern in (
            r"\.innerHTML",
            r"\.outerHTML",
            r"insertAdjacentHTML\s*\(",
            r"document\.write\s*\(",
            r"\beval\s*\(",
            r"\bnew Function\s*\(",
        ):
            self.assertIsNone(re.search(pattern, self.js), pattern)

    def test_dom_ids_used_by_js_exist_in_html(self):
        html_ids = set(re.findall(r'\bid="([^"]+)"', self.html))
        js_ids = set(re.findall(r"byId\('([^']+)'\)", self.js))
        self.assertTrue(js_ids)
        missing = sorted(js_ids - html_ids)
        self.assertEqual(missing, [], f"ids referenced by app.js but missing in index.html: {missing}")

    def test_every_html_id_is_unique(self):
        ids = re.findall(r'\bid="([^"]+)"', self.html)
        self.assertEqual(len(ids), len(set(ids)))

    def test_i18n_keys_cover_markup_and_code(self):
        blocks = i18n_keys(self.js)
        self.assertEqual(blocks["zh"], blocks["en"], "zh and en dictionaries must define the same keys")
        markup_keys = set(re.findall(r'data-i18n="([^"]+)"', self.html))
        code_keys = set(re.findall(r"\bt\('([A-Za-z0-9_]+)'", self.js))
        missing = sorted((markup_keys | code_keys) - blocks["zh"])
        self.assertEqual(missing, [], f"missing translations: {missing}")

    def test_theme_toggle_and_responsive_css_present(self):
        self.assertIn('id="theme-toggle"', self.html)
        self.assertIn('data-theme="light"', self.html)
        self.assertIn("data-theme", self.js)
        self.assertIn("@media", self.css)

    def test_export_is_wired(self):
        self.assertIn('href="/api/export.md"', self.html)
        self.assertIn("/api/export.md", self.js)

    def test_no_hardcoded_user_paths(self):
        files = [
            ROOT / "server.py", ROOT / "radar_data.py", ROOT / "radar_sources.py",
            ROOT / "radar_db.py", ROOT / "radar_fit.py", STATIC_DIR / "index.html",
            STATIC_DIR / "app.js", STATIC_DIR / "styles.css",
        ]
        for path in files:
            text = path.read_text(encoding="utf-8")
            for banned in ("C:\\Users", "C:/Users", "/Users/", "C:\\msys64"):
                self.assertNotIn(banned, text, f"{path.name} contains {banned}")

    def test_no_third_party_imports_in_python(self):
        banned = re.compile(r"^\s*(?:import|from)\s+(requests|flask|fastapi|aiohttp|bs4|httpx|numpy|pandas)\b", re.M)
        for name in ("server.py", "radar_sources.py", "radar_db.py", "radar_data.py", "radar_fit.py"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIsNone(banned.search(text), f"{name} imports a third-party package")


# --------------------------------------------------------------------------
# school-fit axes (structural labels only)
# --------------------------------------------------------------------------


class TestSchoolFitAxes(unittest.TestCase):
    def test_five_axes_are_declared_with_bilingual_labels(self):
        self.assertEqual(
            fit.FIT_AXIS_IDS,
            ["two_year", "phd_research", "ai_ml", "systems", "region"],
        )
        for axis in fit.FIT_AXES:
            for key in ("label_en", "label_zh", "short_en", "short_zh", "hint_en", "hint_zh"):
                self.assertTrue(axis[key], f"{axis['id']} is missing {key}")

    def test_every_school_has_every_axis_in_unit_range(self):
        axes = fit.axes_by_school()
        self.assertEqual(set(axes), {school["id"] for school in data.SCHOOLS})
        for school_id, values in axes.items():
            with self.subTest(school=school_id):
                self.assertEqual(set(values), set(fit.FIT_AXIS_IDS))
                for axis_id, value in values.items():
                    self.assertGreaterEqual(value, 0.0, axis_id)
                    self.assertLessEqual(value, 1.0, axis_id)

    def test_axes_are_deterministic(self):
        self.assertEqual(fit.axes_by_school(), fit.axes_by_school())

    def test_two_year_axis_reads_documented_lengths(self):
        axes = fit.axes_by_school()
        # Stanford documents a 2-year, internship-friendly MS.
        self.assertEqual(axes["stanford"]["two_year"], 1.0)
        # MIT's SM has no documented length and is not internship-friendly.
        self.assertEqual(axes["mit"]["two_year"], 0.25)
        # Princeton has no non-PhD program in the curated data at all.
        self.assertEqual(axes["princeton"]["two_year"], 0.0)
        self.assertGreater(axes["cornell"]["two_year"], axes["mit"]["two_year"])

    def test_phd_axis_rewards_a_research_doctorate(self):
        axes = fit.axes_by_school()
        self.assertEqual(axes["princeton"]["phd_research"], 1.0)
        # Harvard mixes one research PhD with two coursework master's.
        self.assertLess(axes["harvard"]["phd_research"], 1.0)

    def test_track_axes_follow_program_track_tags(self):
        axes = fit.axes_by_school()
        self.assertEqual(axes["stanford"]["ai_ml"], 1.0)
        self.assertEqual(axes["ethz"]["systems"], 1.0)
        # Harvard's CSE master's is tagged quant-cse / ai4science only.
        self.assertAlmostEqual(axes["harvard"]["ai_ml"], 2 / 3, places=3)

    def test_region_axis_only_marks_europe(self):
        axes = fit.axes_by_school()
        self.assertEqual(axes["ethz"]["region"], 1.0)
        for school in data.SCHOOLS:
            if school["region"] != "europe":
                self.assertEqual(axes[school["id"]]["region"], 0.0, school["id"])

    def test_axes_only_depend_on_structural_labels(self):
        school = json.loads(json.dumps(data.school_by_id("stanford")))
        baseline = fit.school_axes(school)
        school["programs"][0]["length_years"] = 1
        self.assertLess(fit.school_axes(school)["two_year"], baseline["two_year"])
        school["programs"][0]["tracks"] = ["quant-cse"]
        self.assertLess(fit.school_axes(school)["ai_ml"], baseline["ai_ml"])

    def test_axes_carry_no_metrics_rankings_or_reviews(self):
        blob = json.dumps(fit.axes_by_school(), ensure_ascii=False) + json.dumps(
            fit.FIT_AXES, ensure_ascii=False
        )
        for banned in ("h_index", "cited_by_count", "works_count", "citation", "风评", "review_text"):
            self.assertNotIn(banned, blob)


# --------------------------------------------------------------------------
# front-end contracts for the two differentiators
# --------------------------------------------------------------------------


class TestFrontendFitAndConstellation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_static("index.html")
        cls.js = read_static("app.js")
        cls.css = read_static("styles.css")

    def test_five_weight_sliders_are_in_the_markup(self):
        sliders = re.findall(r'<input[^>]*type="range"[^>]*>', self.html)
        self.assertEqual(len(sliders), 5)
        ids = {re.search(r'id="([^"]+)"', slider).group(1) for slider in sliders}
        self.assertEqual(ids, {f"fit-{axis['id']}" for axis in fit.FIT_AXES})
        for slider in sliders:
            self.assertIn('min="0"', slider)
            self.assertIn('max="100"', slider)

    def test_matcher_is_collapsible(self):
        self.assertIn('id="fit-toggle"', self.html)
        self.assertIn('id="fit-body"', self.html)
        self.assertIn('aria-controls="fit-body"', self.html)
        self.assertIn("aria-expanded", self.js)

    def test_svg_is_built_with_create_element_ns_only(self):
        self.assertIn("createElementNS", self.js)
        self.assertEqual(self.js.count(SVG_NS), 1, "the namespace must be declared once")
        self.assertNotIn("<svg", self.js)
        self.assertNotIn("<circle", self.js)
        self.assertNotIn("<polygon", self.js)

    def test_constellation_click_opens_the_coauthor_profile(self):
        self.assertIn("function renderConstellation", self.js)
        self.assertIn("function openCoauthor", self.js)
        self.assertIn("'/api/faculty?author_id='", self.js)
        self.assertIn("role: 'button'", self.js)
        self.assertIn("data-author-id", self.js)

    def test_constellation_scales_by_shared_works(self):
        self.assertIn("shared_works", self.js)
        self.assertIn("constellation__link", self.js)
        self.assertIn("stroke-width", self.js)
        self.assertIn(".constellation__link", self.css)

    def test_fit_ranking_is_driven_by_curated_axis_values(self):
        self.assertIn("function fitScore", self.js)
        self.assertIn("function rankedSchools", self.js)
        self.assertIn("axes_by_school", self.js)
        self.assertIn("b.score - a.score", self.js)

    def test_compare_radar_requires_two_schools(self):
        self.assertIn("function renderRadarSvg", self.js)
        self.assertIn("state.compare.length >= 2", self.js)
        self.assertIn("radar__poly", self.js)
        self.assertIn(".radar__poly", self.css)

    def test_svg_styles_do_not_fetch_anything(self):
        self.assertNotIn("url(", self.css)
        self.assertNotIn("@import", self.css)


class TestFrontendTrailAndOutreach(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_static("index.html")
        cls.js = read_static("app.js")
        cls.css = read_static("styles.css")

    def function_body(self, name: str) -> str:
        start = self.js.index("function " + name + "(")
        end = self.js.index("\n}\n", start)
        return self.js[start:end]

    @staticmethod
    def string_literals(body: str) -> list[str]:
        return re.findall(r"'((?:[^'\\\n]|\\.)*)'", body)

    # ------------------------------------------------------------ trail

    def test_exploration_trail_records_a_clickable_path(self):
        self.assertIn("trail: []", self.js)
        self.assertIn("function applyTrail", self.js)
        self.assertIn("function renderTrail", self.js)
        self.assertIn("function jumpToTrail", self.js)
        self.assertIn("renderTrail(),", self.js)
        self.assertIn("state.trail.slice(0, index + 1)", self.js)
        self.assertIn("aria-current", self.js)
        self.assertIn(".trail", self.css)

    def test_coauthor_navigation_appends_to_the_trail(self):
        self.assertIn("'push'", self.function_body("openCoauthor"))
        self.assertIn("'keep'", self.function_body("forceRefreshProfile"))

    def test_hover_highlights_the_link_and_shows_a_shared_works_tip(self):
        self.assertIn("onmouseenter", self.js)
        self.assertIn("onmouseleave", self.js)
        self.assertIn("onfocus", self.js)
        self.assertIn("constellation__tip", self.js)
        self.assertIn("has-active", self.js)
        self.assertIn(".constellation__link.is-active", self.css)
        self.assertIn(".constellation__tip", self.css)

    def test_freshness_shows_cache_age_and_one_click_force_refresh(self):
        self.assertIn("function formatAge", self.js)
        self.assertIn("function renderFreshness", self.js)
        self.assertIn("t('cache_age'", self.js)
        self.assertIn("t('force_refresh'", self.js)
        self.assertIn("function forceRefreshProfile", self.js)
        self.assertIn("&refresh=1", self.js)

    # ------------------------------------------------- outreach skeleton

    def test_draft_reads_only_real_target_fields(self):
        body = self.function_body("buildOutreachDraft")
        self.assertIn("target.display_name", body)
        self.assertIn("target.institution", body)
        self.assertIn("targetPaperTitles(target)", body)
        self.assertIn("paper_title", self.function_body("targetPaperTitles"))
        for banned in ("h_index", "cited_by_count", "works_count", "review_note"):
            self.assertNotIn(banned, body)

    def test_every_personal_claim_stays_a_placeholder(self):
        body = self.function_body("buildOutreachDraft")
        for placeholder in (
            "[YOUR_NAME_HERE]",
            "[YOUR_UNIVERSITY_HERE]",
            "[YOUR_BACKGROUND_HERE]",
            "[YOUR_RESEARCH_EXPERIENCE_HERE]",
            "[YOUR_PUBLICATIONS_HERE]",
        ):
            self.assertIn(placeholder, body)
        literals = self.string_literals(body)
        self.assertTrue(literals)
        for literal in literals:
            self.assertIsNone(
                re.search(r"\d", literal),
                f"a template without numbers cannot smuggle in a metric: {literal!r}",
            )
            self.assertNotIn("http", literal)
        for banned in ("GPA", "h-index", "award", "I have published", "ranked"):
            self.assertNotIn(banned, body)

    def test_reading_outline_is_placeholder_driven(self):
        body = self.function_body("buildReadingOutline")
        self.assertIn("targetPaperTitles(target)", body)
        for placeholder in (
            "[WHAT_PROBLEM_HERE]",
            "[HOW_IT_WORKS_HERE]",
            "[WHAT_THEY_MEASURED_HERE]",
            "[LIMITS_HERE]",
        ):
            self.assertIn(placeholder, body)

    def test_draft_modal_is_wired_with_copy_and_escape(self):
        for node_id in (
            "draft-modal", "draft-modal-title", "draft-close", "draft-warning",
            "draft-email", "draft-outline", "draft-copy-email", "draft-copy-outline",
        ):
            self.assertIn(f'id="{node_id}"', self.html)
        self.assertIn("function openDraftModal", self.js)
        self.assertIn("function closeDraftModal", self.js)
        self.assertIn("navigator.clipboard", self.js)
        self.assertIn("event.key === 'Escape'", self.js)

    def test_placeholder_warning_is_translated(self):
        self.assertIn('data-i18n="draft_warning"', self.html)
        blocks = i18n_keys(self.js)
        self.assertIn("draft_warning", blocks["zh"])
        self.assertIn("draft_warning", blocks["en"])

    def test_new_front_end_code_stays_innerhtml_free(self):
        for name in (
            "renderTrail", "renderFreshness", "openDraftModal", "closeDraftModal",
            "buildOutreachDraft", "buildReadingOutline", "onGlobalKeydown",
        ):
            body = self.function_body(name)
            for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
                self.assertNotIn(banned, body, f"{name} uses {banned}")

    # ------------------------------------------------------- shortcuts

    def test_slash_focuses_search_and_escape_clears_filters(self):
        self.assertIn("event.key === '/'", self.js)
        self.assertIn("function focusSearch", self.js)
        self.assertIn("function hasActiveFilters", self.js)
        self.assertIn("function clearSchoolFilters", self.js)

    def test_mobile_touch_targets_are_declared(self):
        self.assertIn("@media (max-width: 480px)", self.css)
        self.assertIn("min-height: 44px", self.css)


# --------------------------------------------------------------------------
# personal library backup / restore
# --------------------------------------------------------------------------


def seed_library(db: RadarDB) -> None:
    target = db.add_target(
        {
            "id": "A1", "display_name": "Ada Lovelace", "institution": "Stanford University",
            "openalex_url": "https://openalex.org/A1", "works_count": 42,
            "cited_by_count": 1000, "h_index": 12, "fetched_at": "2026-01-01T00:00:00+00:00",
        },
        priority="S",
        status="emailed",
    )
    db.update_target(target["id"], {
        "review_note": "套磁前先读代表作",
        "review_source_url": "https://example.org/review",
    })
    db.upsert_paper_note(
        target["id"], "doi:1", paper_title="Paper One",
        paper_url="https://example.org/1", note="核心方法",
    )
    db.add_reading({
        "key": "arXiv:1", "title": "A Test Paper", "authors": ["Alice"],
        "published": "2024-01-01", "url": "https://arxiv.org/abs/1",
    })
    db.add_program_bookmark("cornell-ms-cs", note="目标项目")


class TestBackupRestore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.source = RadarDB(Path(self.tmp.name) / "source.sqlite3")
        self.target = RadarDB(Path(self.tmp.name) / "target.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    def test_export_is_a_versioned_envelope(self):
        seed_library(self.source)
        backup = self.source.export_backup()
        self.assertEqual(backup["format"], "phd-radar-backup")
        self.assertEqual(backup["version"], 1)
        self.assertEqual(backup["app"]["name"], data.APP_NAME)
        self.assertTrue(backup["exported_at"])
        self.assertEqual(set(backup), {
            "format", "version", "app", "exported_at",
            "targets", "reading", "program_bookmarks",
        })

    def test_full_round_trip_restores_every_collection(self):
        seed_library(self.source)
        counts = self.target.restore_backup(self.source.export_backup())
        self.assertEqual(counts, {
            "targets": 1, "paper_notes": 1, "reading": 1, "program_bookmarks": 1,
        })

        restored = self.target.list_targets()[0]
        original = self.source.list_targets()[0]
        for key in (
            "author_id", "display_name", "institution", "profile_url", "works_count",
            "cited_by_count", "h_index", "metrics_fetched_at", "priority", "status",
            "review_note", "review_source_url",
        ):
            self.assertEqual(restored[key], original[key], key)
        self.assertEqual(restored["paper_notes"][0]["paper_key"], "doi:1")
        self.assertEqual(restored["paper_notes"][0]["note"], "核心方法")
        self.assertEqual(restored["paper_notes"][0]["paper_url"], "https://example.org/1")
        self.assertEqual(self.target.list_reading()[0]["title"], "A Test Paper")
        self.assertEqual(self.target.list_reading()[0]["authors"], "Alice")
        self.assertEqual(self.target.list_program_bookmarks()[0]["program_id"], "cornell-ms-cs")

    def test_restore_is_idempotent(self):
        seed_library(self.source)
        backup = self.source.export_backup()
        self.target.restore_backup(backup)
        self.target.restore_backup(backup)
        self.assertEqual(self.target.stats()["targets"], 1)
        self.assertEqual(self.target.stats()["reading"], 1)
        self.assertEqual(self.target.stats()["programs"], 1)
        self.assertEqual(len(self.target.list_targets()[0]["paper_notes"]), 1)

    def test_restore_merges_and_never_deletes_local_rows(self):
        seed_library(self.source)
        self.target.add_reading({"key": "arXiv:local", "title": "Local only"})
        self.target.add_program_bookmark("stanford-ms-cs")
        self.target.restore_backup(self.source.export_backup())
        self.assertEqual(self.target.stats()["reading"], 2)
        self.assertEqual(self.target.stats()["programs"], 2)

    def test_restore_overwrites_a_matching_row_from_the_backup(self):
        seed_library(self.source)
        backup = self.source.export_backup()
        self.target.add_target({"id": "A1", "display_name": "Stale Name"}, priority="B")
        self.target.restore_backup(backup)
        restored = self.target.list_targets()[0]
        self.assertEqual(restored["display_name"], "Ada Lovelace")
        self.assertEqual(restored["priority"], "S")
        self.assertEqual(self.target.stats()["targets"], 1)

    def test_empty_library_round_trip(self):
        backup = self.source.export_backup()
        self.assertEqual(backup["targets"], [])
        self.assertEqual(backup["reading"], [])
        self.assertEqual(backup["program_bookmarks"], [])
        counts = self.target.restore_backup(backup)
        self.assertEqual(counts, {
            "targets": 0, "paper_notes": 0, "reading": 0, "program_bookmarks": 0,
        })
        self.assertEqual(self.target.stats()["targets"], 0)

    def _hostile(self, **overrides) -> dict:
        payload = {
            "format": "phd-radar-backup",
            "version": 1,
            "targets": [{
                "author_id": "A9", "display_name": "Mallory",
                "profile_url": "https://openalex.org/A9",
                "review_source_url": "https://example.org/ok",
            }],
            "reading": [],
            "program_bookmarks": [],
        }
        payload.update(overrides)
        return payload

    def test_rejects_a_foreign_or_unsupported_envelope(self):
        for payload in (
            {"format": "something-else", "version": 1, "targets": [], "reading": [],
             "program_bookmarks": []},
            {"format": "phd-radar-backup", "version": 2, "targets": [], "reading": [],
             "program_bookmarks": []},
            {"format": "phd-radar-backup", "version": "1", "targets": [], "reading": [],
             "program_bookmarks": []},
            {"format": "phd-radar-backup", "version": 1, "targets": [], "reading": []},
            self._hostile(unexpected="x"),
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(ValidationError):
                    self.target.restore_backup(payload)
        for payload in ([], "backup", None):
            with self.subTest(payload=payload):
                with self.assertRaises(ValidationError):
                    self.target.restore_backup(payload)

    def test_rejects_hostile_urls_and_unknown_fields(self):
        cases = [
            self._hostile(targets=[{
                "author_id": "A9", "display_name": "Mallory",
                "profile_url": "javascript:alert(1)",
            }]),
            self._hostile(targets=[{
                "author_id": "A9", "display_name": "Mallory",
                "review_source_url": "data:text/html,<script>alert(1)</script>",
            }]),
            self._hostile(targets=[{
                "author_id": "A9", "display_name": "Mallory",
                "paper_notes": [{"paper_key": "k", "paper_url": "javascript:alert(2)"}],
            }]),
            self._hostile(reading=[{"paper_key": "k", "title": "t", "url": "javascript:alert(3)"}]),
            self._hostile(targets=[{"author_id": "A9", "display_name": "M", "h_index": "12"}]),
            self._hostile(targets=[{"author_id": "A9", "display_name": "M", "h_index": -1}]),
            self._hostile(targets=[{"author_id": "A9", "display_name": "M", "priority": "Z"}]),
            self._hostile(targets=[{"author_id": "A9", "display_name": "M", "status": "ghosted"}]),
            self._hostile(targets=[{"author_id": "", "display_name": "M"}]),
            self._hostile(targets=[{"display_name": "M"}]),
            self._hostile(targets=[{"author_id": "A9", "display_name": "M", "surprise": 1}]),
            self._hostile(targets=["not-an-object"]),
            self._hostile(reading=[{"paper_key": "k"}]),
            self._hostile(program_bookmarks=[{"program_id": "not-a-program"}]),
            self._hostile(program_bookmarks=[{"program_id": "stanford-ms-cs", "note": 7}]),
            self._hostile(targets=[
                {"author_id": "A9", "display_name": "M"},
                {"author_id": "A9", "display_name": "M again"},
            ]),
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                with self.assertRaises(ValidationError):
                    self.target.restore_backup(payload)

    def test_a_rejected_backup_writes_nothing(self):
        seed_library(self.source)
        before = self.source.stats()
        payload = self.source.export_backup()
        payload["program_bookmarks"].append({"program_id": "not-a-program"})
        with self.assertRaises(ValidationError):
            self.source.restore_backup(payload)
        self.assertEqual(self.source.stats(), before)


class TestBackupEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = RadarDB(Path(self.tmp.name) / "api.sqlite3")
        self.app = RadarApp(db_path=self.db.path, fetch_text=make_fetcher())

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, method, path, body=b""):
        response = self.app.dispatch(method, path, body)
        return response.status, response.content_type, response.headers, response.body

    def test_export_endpoint_serves_a_downloadable_backup(self):
        seed_library(self.db)
        status, content_type, headers, body = self.call("GET", "/api/backup.json")
        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        self.assertIn("attachment", headers["Content-Disposition"])
        payload = json.loads(body.decode("utf-8"))
        self.assertEqual(payload["format"], "phd-radar-backup")
        self.assertEqual(len(payload["targets"]), 1)

    def test_restore_endpoint_round_trips(self):
        seed_library(self.db)
        backup = self.db.export_backup()
        fresh = RadarApp(
            db_path=Path(self.tmp.name) / "fresh.sqlite3", fetch_text=make_fetcher()
        )
        response = fresh.dispatch("POST", "/api/backup/restore", json.dumps(backup).encode("utf-8"))
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.body)["restored"]["targets"], 1)
        self.assertEqual(fresh.db.stats()["programs"], 1)

    def test_restore_endpoint_rejects_invalid_json(self):
        status, _, _, body = self.call("POST", "/api/backup/restore", b"{not json")
        self.assertEqual(status, 400)
        self.assertIn("invalid JSON", json.loads(body)["error"])
        self.assertEqual(self.db.stats()["targets"], 0)

    def test_restore_endpoint_rejects_a_non_object_body(self):
        status, _, _, body = self.call("POST", "/api/backup/restore", b"[1, 2, 3]")
        self.assertEqual(status, 400)
        self.assertIn("object", json.loads(body)["error"])

    def test_restore_endpoint_rejects_hostile_urls(self):
        payload = {
            "format": "phd-radar-backup", "version": 1,
            "targets": [{"author_id": "A9", "display_name": "M",
                         "profile_url": "javascript:alert(1)"}],
            "reading": [], "program_bookmarks": [],
        }
        status, _, _, body = self.call(
            "POST", "/api/backup/restore", json.dumps(payload).encode("utf-8")
        )
        self.assertEqual(status, 400)
        self.assertIn("http(s)", json.loads(body)["error"])
        self.assertEqual(self.db.stats()["targets"], 0)

    def test_restore_endpoint_rejects_a_wrong_method(self):
        status, _, _, _ = self.call("GET", "/api/backup/restore")
        self.assertEqual(status, 405)


class TestBackupBodyLimit(unittest.TestCase):
    """A whole library is bigger than a single note, so restore gets its own cap."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = build_server(
            "127.0.0.1", 0, db_path=Path(cls.tmp.name) / "big.sqlite3",
            fetch_text=make_fetcher(), quiet=True,
        )
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.tmp.cleanup()

    def post(self, path, payload):
        req = urllib.request.Request(
            self.base + path, data=payload, method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read()
            exc.close()
            return exc.code, json.loads(body.decode("utf-8"))

    def test_restore_accepts_a_body_larger_than_the_normal_limit(self):
        payload = {
            "format": "phd-radar-backup", "version": 1,
            "targets": [{
                "author_id": "A1", "display_name": "Ada Lovelace",
                "review_note": "x" * (1024 * 1024 + 4096),
            }],
            "reading": [], "program_bookmarks": [],
        }
        status, body = self.post("/api/backup/restore", json.dumps(payload).encode("utf-8"))
        self.assertEqual(status, 200)
        self.assertEqual(body["restored"]["targets"], 1)

    def test_other_endpoints_still_reject_an_oversized_body(self):
        payload = json.dumps({"note": "x" * (1024 * 1024 + 4096)}).encode("utf-8")
        try:
            status, _ = self.post("/api/targets", payload)
        except OSError:
            return  # the server closes the connection after answering 413
        self.assertEqual(status, 413)


# --------------------------------------------------------------------------
# favicon + dark mode contracts
# --------------------------------------------------------------------------


class TestFrontendFaviconAndDarkMode(unittest.TestCase):
    CONTROL_TOKENS = (
        "--control-bg", "--control-ink", "--control-border", "--control-placeholder",
        "--control-disabled-bg", "--control-disabled-ink", "--ink-on-accent",
        "--scrollbar-thumb", "--scrollbar-track",
    )

    @classmethod
    def setUpClass(cls):
        cls.html = read_static("index.html")
        cls.css = read_static("styles.css")

    def rule(self, selector: str) -> str:
        match = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", self.css)
        self.assertIsNotNone(match, f"no rule found for {selector}")
        return match.group(1)

    def block(self, selector: str) -> str:
        start = self.css.index(selector)
        return self.css[start:self.css.index("\n}", start)]

    # -------------------------------------------------------------- favicon

    def test_inline_svg_favicon_is_declared(self):
        match = re.search(
            r'<link rel="icon" type="image/svg\+xml" '
            r'href="data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)"',
            self.html,
        )
        self.assertIsNotNone(match, "index.html must declare an inline SVG favicon")
        svg = base64.b64decode(match.group(1)).decode("utf-8")
        self.assertIn(SVG_NS, svg)
        self.assertIn("<rect", svg)
        self.assertIn("#4338CA", svg, "the base must be the royal indigo page accent")
        self.assertNotIn('stroke="#000"', svg, "the pop black frame must be gone")
        self.assertIn('stroke-width="1.2"', svg, "constellation lines stay hairline")
        self.assertIn("<path", svg, "the constellation needs connecting lines")
        self.assertIn("<circle", svg, "the constellation needs nodes")
        self.assertIn("#F0DFA8", svg, "nodes carry the pale bookmark gold")
        self.assertIn("#FFFFFF", svg)

    def test_the_favicon_is_the_only_icon_reference(self):
        self.assertEqual(len(re.findall(r"<link\b[^>]*rel=\"icon\"", self.html)), 1)
        self.assertNotIn(".ico", self.html)

    # ------------------------------------------------------------ dark mode

    def test_color_scheme_is_declared_for_both_themes(self):
        self.assertIn("color-scheme: light", self.block(":root {"))
        self.assertIn("color-scheme: dark", self.block('html[data-theme="dark"] {'))

    def test_both_themes_declare_every_control_token(self):
        root = self.block(":root {")
        dark = self.block('html[data-theme="dark"] {')
        for token in self.CONTROL_TOKENS:
            with self.subTest(token=token):
                self.assertIn(token, root)
                self.assertIn(token, dark)

    def test_native_widgets_read_the_control_tokens(self):
        controls = self.rule("input, select, textarea")
        self.assertIn("var(--control-ink)", controls)
        self.assertIn("var(--control-bg)", controls)
        self.assertIn("var(--control-border)", controls)
        self.assertIn("var(--control-ink)", self.rule("select option"))
        self.assertIn("var(--control-placeholder)", self.rule("input::placeholder, textarea::placeholder"))
        self.assertIn("var(--control-disabled-ink)", self.rule("input:disabled, select:disabled, textarea:disabled"))
        self.assertIn("var(--control-disabled-ink)", self.rule(".btn[disabled], .tab[disabled]"))

    def test_scrollbars_are_tokenised_for_both_engines(self):
        self.assertIn("scrollbar-color: var(--scrollbar-thumb) var(--scrollbar-track)", self.css)
        self.assertIn("::-webkit-scrollbar-thumb", self.css)
        self.assertIn("::-webkit-scrollbar-track", self.css)

    def test_accent_surfaces_use_the_accent_ink(self):
        for selector in (
            ".masthead", ".btn--lemon", ".btn--mint", ".chip--lemon", ".chip--mint",
            ".chip--coral", ".metric", ".modal__warn", ".fit-table thead th",
            ".constellation__count",
        ):
            with self.subTest(selector=selector):
                self.assertIn("var(--ink-on-accent)", self.rule(selector))

    def test_dark_mode_lifts_low_contrast_svg_and_modal_surfaces(self):
        for selector in (
            'html[data-theme="dark"] .radar__ring',
            'html[data-theme="dark"] .radar__axis',
            'html[data-theme="dark"] .constellation__link',
            'html[data-theme="dark"] .modal',
        ):
            with self.subTest(selector=selector):
                self.assertTrue(self.rule(selector).strip())

    def test_dark_mode_still_forbids_external_resources(self):
        self.assertNotIn("url(", self.css)
        self.assertNotIn("@import", self.css)


# --------------------------------------------------------------------------
# help & feedback entry points
# --------------------------------------------------------------------------


def i18n_value(js: str, key: str) -> str:
    match = re.search(rf"\n    {re.escape(key)}: '((?:[^'\\\n]|\\.)*)'", js)
    if not match:
        raise AssertionError(f"no translation found for {key}")
    return match.group(1)


class TestHelpAndFeedback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_static("index.html")
        cls.js = read_static("app.js")
        cls.css = read_static("styles.css")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def function_body(self, name: str) -> str:
        start = self.js.index("function " + name + "(")
        end = self.js.index("\n}\n", start)
        return self.js[start:end]

    # ------------------------------------------------------------- markup

    def test_masthead_carries_a_lightweight_help_button(self):
        self.assertIn('id="help-open"', self.html)
        self.assertIn('data-i18n="help_open"', self.html)
        self.assertEqual(i18n_value(self.js, "help_open"), "? 说明 & 反馈")

    def test_help_modal_shell_is_declared(self):
        for node_id in ("help-modal", "help-modal-title", "help-close", "help-body"):
            self.assertIn(f'id="{node_id}"', self.html)
        self.assertIn('aria-modal="true"', self.html)
        self.assertIn('data-i18n="help_title"', self.html)

    def test_modal_body_is_built_by_dom_not_markup(self):
        body = self.function_body("renderHelpBody")
        self.assertIn("clear(byId('help-body'))", body)
        self.assertIn("el('ol',", body)
        for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
            self.assertNotIn(banned, body, f"renderHelpBody uses {banned}")

    # ------------------------------------------------------------ wiring

    def test_modal_closes_on_escape_and_on_a_mask_click(self):
        self.assertIn("function openHelpModal", self.js)
        self.assertIn("function closeHelpModal", self.js)
        self.assertIn("closeHelpModal() || closeDraftModal()", self.function_body("onGlobalKeydown"))
        self.assertIn("event.target === byId('help-modal')", self.js)
        self.assertIn("byId('help-open').addEventListener('click'", self.js)

    def test_help_code_stays_innerhtml_free(self):
        for name in ("mailLink", "renderHelpContact", "renderHelpBody", "openHelpModal", "closeHelpModal"):
            body = self.function_body(name)
            for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
                self.assertNotIn(banned, body, f"{name} uses {banned}")

    # ------------------------------------------------------------ content

    def test_thirty_second_start_covers_the_four_steps(self):
        self.assertEqual(i18n_value(self.js, "help_quickstart_title"), "30 秒上手")
        steps = " ".join(
            i18n_value(self.js, key)
            for key in ("help_step_fit", "help_step_live", "help_step_constellation", "help_step_notes")
        )
        for marker in ("五维", "OpenAlex", "arXiv", "星群", "套磁", "JSON"):
            self.assertIn(marker, steps)

    def test_positioning_section_states_ownership_and_red_lines(self):
        self.assertEqual(i18n_value(self.js, "help_oss_title"), "开源与定位")
        body = i18n_value(self.js, "help_oss_body")
        for marker in ("Zhuoyi Xie", "多 Agent", "编造", "SQLite"):
            self.assertIn(marker, body)

    def test_help_translations_exist_in_both_languages(self):
        blocks = i18n_keys(self.js)
        for key in (
            "help_open", "help_title", "help_close", "help_quickstart_title",
            "help_step_fit", "help_step_live", "help_step_constellation",
            "help_step_notes", "help_oss_title", "help_oss_body",
            "help_feedback_title", "help_copy_email",
        ):
            with self.subTest(key=key):
                self.assertIn(key, blocks["zh"])
                self.assertIn(key, blocks["en"])

    # ---------------------------------------------------------- feedback

    def test_feedback_contacts_are_served_by_the_backend(self):
        self.assertEqual(
            [item["url"] for item in data.FEEDBACK_CONTACTS],
            [
                "https://github.com/2687386380-afk/phd-radar/issues",
                "mailto:2687386380@qq.com",
                "https://zhuoyixie.com",
            ],
        )
        email = next(item for item in data.FEEDBACK_CONTACTS if item["id"] == "email")
        self.assertEqual(email["value"], "2687386380@qq.com")

    def test_bootstrap_payload_exposes_the_feedback_contacts(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app = RadarApp(db_path=Path(tmp.name) / "help.sqlite3", fetch_text=make_fetcher())
        response = app.dispatch("GET", "/api/bootstrap")
        self.assertEqual(response.status, 200)
        payload = json.loads(response.body.decode("utf-8"))
        self.assertEqual(payload["feedback"], data.FEEDBACK_CONTACTS)

    def test_links_are_filtered_and_the_email_gets_a_copy_button(self):
        body = self.function_body("renderHelpContact")
        self.assertIn("safeUrl(url)", body)
        self.assertIn("EMAIL_PATTERN", self.js)
        self.assertIn("'mailto:' + address", self.function_body("mailLink"))
        self.assertIn("copyText(address)", body)
        self.assertIn("t('help_copy_email')", body)

    def test_static_files_still_carry_no_absolute_url(self):
        self.assertNotIn("https://", self.html)
        self.assertNotIn("http://", self.html)
        js = self.js.replace(SVG_NS, "")
        self.assertEqual(set(re.findall(r"https?://[^\s'\"<>)]*", js)), {"https://"})

    # ------------------------------------------------------------- styles

    def test_help_surfaces_use_theme_tokens(self):
        for selector in (".help__steps", ".help__contacts", ".help__contact", ".help__text"):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.css)
        contact = re.search(r"\.help__contact \{([^}]*)\}", self.css).group(1)
        self.assertIn("var(--cream)", contact)
        self.assertIn("var(--ink)", contact)

    # ------------------------------------------------------------- readme

    def test_readme_documents_two_step_start_and_feedback_channels(self):
        head = self.readme.split("## 启动", 1)[0]
        self.assertIn("本地 2 步启动与反馈渠道", head)
        self.assertIn("server.py", head)
        self.assertIn("http://127.0.0.1:8096", head)
        self.assertIn("https://github.com/2687386380-afk/phd-radar/issues", head)
        self.assertIn("2687386380@qq.com", head)


# --------------------------------------------------------------------------
# public snapshot for the GitHub Pages read-only build
# --------------------------------------------------------------------------

SNAPSHOT_SCRIPT = ROOT / "scripts" / "export_snapshot.py"
SNAPSHOT_FILE = STATIC_DIR / "data" / "snapshot.json"
WORKFLOW_FILE = ROOT / ".github" / "workflows" / "deploy-pages.yml"
AUDIT_FILE = ROOT / "docs" / "COMPETITIVE_AUDIT.md"


def load_snapshot_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("export_snapshot", SNAPSHOT_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def js_function_body(js: str, name: str) -> str:
    start = js.index("function " + name + "(")
    return js[start:js.index("\n}\n", start)]


class TestSnapshotPrivacy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_snapshot_module()
        cls.snapshot = cls.module.build_snapshot()

    def test_export_script_never_reaches_sqlite(self):
        source = SNAPSHOT_SCRIPT.read_text(encoding="utf-8")
        banned = re.compile(r"^\s*(?:import|from)\s+(sqlite3|radar_db)\b", re.M)
        self.assertIsNone(banned.search(source), "the exporter must not import the database layer")
        self.assertNotIn("sqlite3", vars(self.module))
        self.assertNotIn("RadarDB", vars(self.module))

    def test_snapshot_carries_the_public_catalogue(self):
        snap = self.snapshot
        self.assertEqual(len(snap["schools"]), 17)
        self.assertEqual(sum(len(s["programs"]) for s in snap["schools"]), 38)
        self.assertEqual([axis["id"] for axis in snap["fit"]["axes"]], fit.FIT_AXIS_IDS)
        self.assertEqual(set(snap["fit"]["axes_by_school"]), {s["id"] for s in data.SCHOOLS})
        self.assertTrue(snap["example_scholars"])
        self.assertTrue(snap["verify_link_templates"])
        self.assertTrue(snap["feedback"])
        self.assertTrue(snap["quick_presets"])
        self.assertTrue(snap["prep_checklist"])
        # counts of private rows must never be published
        self.assertNotIn("stats", snap)

    def test_snapshot_has_no_private_key_or_marker_anywhere(self):
        private_keys = self.module.PRIVATE_KEYS
        markers = self.module.PRIVATE_MARKERS

        def walk(node, path="$"):
            if isinstance(node, dict):
                for key, value in node.items():
                    self.assertNotIn(key, private_keys, f"private key at {path}.{key}")
                    walk(value, f"{path}.{key}")
            elif isinstance(node, list):
                for index, value in enumerate(node):
                    walk(value, f"{path}[{index}]")
            elif isinstance(node, str):
                for marker in markers:
                    self.assertNotIn(marker, node, f"private marker at {path}")

        walk(self.snapshot)

    def test_export_refuses_a_payload_that_carries_private_data(self):
        with self.assertRaises(SystemExit):
            self.module.assert_public({"targets": [{"display_name": "x"}]})
        with self.assertRaises(SystemExit):
            self.module.assert_public({"schools": [{"programs": [{"review_note": "secret"}]}]})
        with self.assertRaises(SystemExit):
            self.module.assert_public({"hint": "see paper_notes for details"})

    def test_private_rows_never_reach_the_exported_file(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = RadarDB(Path(tmp.name) / "private.sqlite3")
        target = db.add_target(
            {
                "id": "https://openalex.org/A999",
                "display_name": "Secret Advisor",
                "institution": "Nowhere University",
                "openalex_url": "https://openalex.org/A999",
                "works_count": 1,
                "cited_by_count": 2,
                "h_index": 3,
            },
            priority="S",
            status="emailed",
        )
        db.update_target(
            target["id"],
            {
                "review_note": "PRIVATE-REVIEW-NOTE",
                "review_source_url": "https://example.com/private-review",
            },
        )
        db.upsert_paper_note(
            target["id"],
            "paper-1",
            paper_title="PRIVATE-PAPER-TITLE",
            paper_url="https://example.com/paper",
            note="PRIVATE-PAPER-NOTE",
        )
        db.add_reading(
            {
                "key": "reading-1",
                "title": "PRIVATE-READING-TITLE",
                "authors": ["Someone"],
                "year": "2026",
                "venue": "Venue",
                "url": "https://example.com/reading",
                "source": "arxiv",
            },
            note="PRIVATE-READING-NOTE",
        )
        db.add_program_bookmark("stanford-ms-cs", note="PRIVATE-BOOKMARK-NOTE")

        output = Path(tmp.name) / "snapshot.json"
        self.module.export(output)
        text = output.read_text(encoding="utf-8")
        for secret in (
            "PRIVATE-REVIEW-NOTE",
            "PRIVATE-PAPER-TITLE",
            "PRIVATE-PAPER-NOTE",
            "PRIVATE-READING-TITLE",
            "PRIVATE-READING-NOTE",
            "PRIVATE-BOOKMARK-NOTE",
            "Secret Advisor",
            "private-review",
        ):
            self.assertNotIn(secret, text)

    def test_export_is_deterministic(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        first = Path(tmp.name) / "a.json"
        second = Path(tmp.name) / "b.json"
        self.module.export(first)
        self.module.export(second)
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_committed_snapshot_matches_a_fresh_export(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        output = Path(tmp.name) / "snapshot.json"
        self.module.export(output)
        self.assertEqual(
            output.read_text(encoding="utf-8"),
            SNAPSHOT_FILE.read_text(encoding="utf-8"),
            "static/data/snapshot.json is stale: run python scripts/export_snapshot.py",
        )

    def test_new_files_carry_no_hardcoded_user_paths(self):
        for path in (SNAPSHOT_SCRIPT, WORKFLOW_FILE, AUDIT_FILE, SNAPSHOT_FILE):
            text = path.read_text(encoding="utf-8")
            for banned in ("C:\\Users", "C:/Users", "/Users/", "C:\\msys64"):
                self.assertNotIn(banned, text, f"{path.name} contains {banned}")


class TestStaticFrontendFallback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_static("index.html")
        cls.js = read_static("app.js")

    def test_bootstrap_is_probed_before_the_snapshot(self):
        body = js_function_body(self.js, "loadBootstrap")
        self.assertIn("api('/api/bootstrap')", body)
        self.assertIn("./data/snapshot.json", body)
        self.assertLess(body.index("/api/bootstrap"), body.index("snapshot.json"))

    def test_the_fallback_path_is_relative_so_it_survives_a_sub_path(self):
        body = js_function_body(self.js, "loadBootstrap")
        self.assertIn("'./data/snapshot.json'", body)
        self.assertNotIn("'/data/snapshot.json'", body)

    def test_static_mode_is_announced_by_a_banner(self):
        self.assertIn('id="mode-banner"', self.html)
        self.assertIn('data-i18n="mode_static_title"', self.html)
        self.assertIn("function applyMode", self.js)
        body = js_function_body(self.js, "applyMode")
        self.assertIn("banner.hidden = !isStatic()", body)

    def test_every_backend_call_is_guarded(self):
        for name in (
            "loadProfile",
            "loadArxiv",
            "loadTargets",
            "loadReading",
            "loadBookmarks",
            "toggleProgramBookmark",
            "restoreBackupFromFile",
        ):
            with self.subTest(function=name):
                self.assertIn("isStatic()", js_function_body(self.js, name))

    def test_the_offline_hint_names_the_local_command(self):
        hint = i18n_value(self.js, "static_live_hint")
        self.assertIn("python server.py", hint)
        self.assertIn("OpenAlex", hint)
        self.assertIn("只读", hint)

    def test_personal_lists_fall_back_to_local_storage(self):
        for key in ("radar-program-bookmarks", "radar-compare-programs", "radar-prep-checklist"):
            self.assertIn(key, self.js)
        self.assertIn("writeStore(PREP_STORE_KEY", self.js)
        self.assertIn("writeStore(COMPARE_STORE_KEY", self.js)
        self.assertIn("writeStore(BOOKMARK_STORE_KEY", self.js)

    def test_the_core_features_stay_mode_independent(self):
        for name in (
            "renderSchools",
            "fitScore",
            "renderRadarSvg",
            "buildOutreachDraft",
            "openDraftModal",
            "renderHelpBody",
        ):
            with self.subTest(function=name):
                self.assertNotIn("isStatic()", js_function_body(self.js, name))

    def test_static_mode_still_builds_the_verification_links(self):
        body = js_function_body(self.js, "staticVerifyLinks")
        self.assertIn("verify_link_templates", body)
        self.assertIn("safeUrl(", body)
        self.assertNotIn("innerHTML", body)

    def test_new_front_end_code_stays_innerhtml_free(self):
        for name in (
            "renderPresetBar",
            "renderCompareDrawer",
            "renderChecklist",
            "renderStaticVerify",
            "loadBootstrap",
        ):
            with self.subTest(function=name):
                body = js_function_body(self.js, name)
                for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
                    self.assertNotIn(banned, body)


class TestQuickPresetsAndChecklist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read_static("index.html")
        cls.js = read_static("app.js")
        cls.programs = [program for school in data.SCHOOLS for program in school["programs"]]

    @staticmethod
    def matches(program, preset_filter):
        if "degrees" in preset_filter and program["degree"] not in preset_filter["degrees"]:
            return False
        if preset_filter.get("internship_friendly") and not program["internship_friendly"]:
            return False
        if preset_filter.get("research_oriented") and not program["research_oriented"]:
            return False
        if "tracks_all" in preset_filter:
            if not all(track in program["tracks"] for track in preset_filter["tracks_all"]):
                return False
        return True

    def test_three_presets_are_declared(self):
        self.assertEqual(
            data.QUICK_PRESET_IDS,
            ["two_year_internship", "phd_research", "ai_systems"],
        )
        for preset in data.QUICK_PRESETS:
            for key in ("name_en", "name_zh", "hint_en", "hint_zh", "program_filter", "weights"):
                self.assertTrue(preset.get(key), f"{preset['id']} is missing {key}")

    def test_preset_weights_only_move_the_five_sliders(self):
        for preset in data.QUICK_PRESETS:
            with self.subTest(preset=preset["id"]):
                self.assertEqual(set(preset["weights"]), set(fit.FIT_AXIS_IDS))
                for value in preset["weights"].values():
                    self.assertGreaterEqual(value, 0)
                    self.assertLessEqual(value, 100)

    def test_preset_filters_only_read_labels_that_already_exist(self):
        allowed = {"degrees", "internship_friendly", "research_oriented", "tracks_all"}
        degree_ids = {degree["id"] for degree in data.DEGREES}
        for preset in data.QUICK_PRESETS:
            with self.subTest(preset=preset["id"]):
                self.assertTrue(set(preset["program_filter"]) <= allowed)
                for degree in preset["program_filter"].get("degrees", []):
                    self.assertIn(degree, degree_ids)
                for track in preset["program_filter"].get("tracks_all", []):
                    self.assertIn(track, data.TRACK_IDS)

    def test_every_preset_narrows_the_catalogue_without_emptying_it(self):
        for preset in data.QUICK_PRESETS:
            with self.subTest(preset=preset["id"]):
                kept = [p for p in self.programs if self.matches(p, preset["program_filter"])]
                self.assertGreater(len(kept), 0)
                self.assertLess(len(kept), len(self.programs))

    def test_preset_names_claim_no_ranking_and_no_funding(self):
        for preset in data.QUICK_PRESETS:
            for text in (preset["name_zh"], preset["name_en"]):
                for banned in ("强校", "全奖", "排名", "best", "top", "ranking", "funded"):
                    self.assertNotIn(banned, text.lower(), f"{preset['id']} claims {banned}")

    def test_checklist_is_structured_and_bilingual(self):
        self.assertEqual(len(data.PREP_CHECKLIST), 4)
        self.assertEqual(len(data.PREP_CHECKLIST_IDS), len(set(data.PREP_CHECKLIST_IDS)))
        self.assertGreaterEqual(len(data.PREP_CHECKLIST_IDS), 10)
        for phase in data.PREP_CHECKLIST:
            self.assertTrue(phase["name_en"] and phase["name_zh"])
            self.assertTrue(phase["items"])
            for item in phase["items"]:
                self.assertTrue(item["id"])
                self.assertTrue(item["text_en"] and item["text_zh"])

    def test_checklist_carries_no_school_specific_data(self):
        names = {school["name"] for school in data.SCHOOLS} | {school["short"] for school in data.SCHOOLS}
        for phase in data.PREP_CHECKLIST:
            for item in phase["items"]:
                for text in (item["text_en"], item["text_zh"]):
                    for name in names:
                        self.assertNotIn(name, text, f"{item['id']} names a school")

    def test_bootstrap_serves_presets_and_checklist(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app = RadarApp(db_path=Path(tmp.name) / "boot.sqlite3", fetch_text=make_fetcher())
        response = app.dispatch("GET", "/api/bootstrap")
        self.assertEqual(response.status, 200)
        payload = json.loads(response.body.decode("utf-8"))
        self.assertEqual(payload["quick_presets"], data.QUICK_PRESETS)
        self.assertEqual(payload["prep_checklist"], data.PREP_CHECKLIST)

    def test_front_end_reads_presets_and_checklist_from_the_payload(self):
        self.assertIn("quick_presets", self.js)
        self.assertIn("prep_checklist", self.js)
        for node_id in ("preset-items", "preset-hint", "prep-checklist", "prep-progress", "prep-reset"):
            self.assertIn(f'id="{node_id}"', self.html)

    def test_preset_selection_moves_the_sliders_and_can_be_undone(self):
        self.assertIn("function selectPreset", self.js)
        self.assertIn("function clearPreset", self.js)
        self.assertIn("function captureWeights", self.js)
        self.assertIn("function applyWeights", self.js)
        body = js_function_body(self.js, "selectPreset")
        self.assertIn("applyWeights(", body)
        self.assertIn("renderPresetBar()", body)

    def test_comparison_drawer_is_bounded_and_persisted(self):
        self.assertIn("const COMPARE_LIMIT = 4;", self.js)
        self.assertIn("state.comparePrograms.length >= COMPARE_LIMIT", self.js)
        for node_id in ("compare-drawer", "compare-body", "compare-count", "compare-toggle", "compare-clear"):
            self.assertIn(f'id="{node_id}"', self.html)
        body = js_function_body(self.js, "renderCompareDrawer")
        self.assertIn("el('table'", body)
        self.assertIn("scope: 'col'", body)


class TestWorkflowContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW_FILE.read_text(encoding="utf-8")

    def test_workflow_triggers_on_push_and_manual_dispatch(self):
        self.assertIn("push:", self.text)
        self.assertIn("branches: [main]", self.text)
        self.assertIn("workflow_dispatch:", self.text)

    def test_workflow_runs_the_tests_before_publishing(self):
        self.assertIn("python -m unittest discover -s tests", self.text)
        self.assertIn("python scripts/export_snapshot.py", self.text)

    def test_workflow_publishes_only_the_static_folder(self):
        self.assertIn("cp -R static/. _site/", self.text)
        self.assertIn("test ! -e _site/radar.sqlite3", self.text)
        self.assertIn("actions/upload-pages-artifact", self.text)
        self.assertIn("actions/deploy-pages", self.text)

    def test_workflow_declares_the_pages_permissions(self):
        self.assertIn("pages: write", self.text)
        self.assertIn("id-token: write", self.text)
        self.assertIn("contents: read", self.text)

    def test_workflow_makes_the_asset_paths_relative(self):
        self.assertIn('s|"/static/|"|g', self.text)
        self.assertIn('href="/api/export.md"', self.text)

    def test_audit_document_exists_and_states_the_red_lines(self):
        text = AUDIT_FILE.read_text(encoding="utf-8")
        for marker in ("CSRankings", "OpenAlex", "Notion", "Drafty", "未核实"):
            self.assertIn(marker, text)


class TestThemeContrast(unittest.TestCase):
    TEXT_PAIRS = (
        ("--ink", "--cream"),
        ("--ink", "--paper"),
        ("--ink-soft", "--cream"),
        ("--ink-soft", "--paper"),
        ("--ink-on-accent", "--lemon"),
        ("--ink-on-accent", "--mint"),
        ("--ink-on-accent", "--coral"),
        ("--ink-on-cobalt", "--cobalt"),
        ("--control-ink", "--control-bg"),
        ("--control-placeholder", "--control-bg"),
        ("--control-disabled-ink", "--control-disabled-bg"),
    )

    @classmethod
    def setUpClass(cls):
        cls.css = read_static("styles.css")

    def block(self, selector: str) -> str:
        start = self.css.index(selector)
        return self.css[start:self.css.index("\n}", start)]

    def rule(self, selector: str) -> str:
        match = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", self.css)
        self.assertIsNotNone(match, f"no rule found for {selector}")
        return match.group(1)

    @staticmethod
    def tokens(text: str) -> dict:
        return dict(re.findall(r"(--[a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", text))

    @staticmethod
    def luminance(hex_color: str) -> float:
        def channel(value: int) -> float:
            ratio = value / 255
            return ratio / 12.92 if ratio <= 0.03928 else ((ratio + 0.055) / 1.055) ** 2.4

        red, green, blue = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
        return 0.2126 * channel(red) + 0.7152 * channel(green) + 0.0722 * channel(blue)

    def contrast(self, foreground: str, background: str) -> float:
        first, second = self.luminance(foreground), self.luminance(background)
        lighter, darker = max(first, second), min(first, second)
        return (lighter + 0.05) / (darker + 0.05)

    def test_every_text_pair_passes_aa_in_both_themes(self):
        for selector, theme in ((":root {", "light"), ('html[data-theme="dark"] {', "dark")):
            table = self.tokens(self.block(selector))
            for foreground, background in self.TEXT_PAIRS:
                with self.subTest(theme=theme, pair=f"{foreground} on {background}"):
                    self.assertIn(foreground, table)
                    self.assertIn(background, table)
                    ratio = self.contrast(table[foreground], table[background])
                    self.assertGreaterEqual(
                        ratio, 4.5, f"{theme}: {foreground} on {background} is {ratio:.2f}:1"
                    )

    def test_new_accent_surfaces_read_the_accent_ink(self):
        for selector in (".mode-banner", ".compare-table thead th", ".checklist__item.is-done"):
            with self.subTest(selector=selector):
                self.assertIn("var(--ink-on-accent)", self.rule(selector))

    def test_cobalt_surfaces_read_a_theme_aware_ink(self):
        for selector in (
            ".btn--primary",
            ".chip--cobalt",
            '.tab[aria-selected="true"]',
            ".metric:nth-child(3)",
            ".brand__badge",
        ):
            with self.subTest(selector=selector):
                self.assertIn("var(--ink-on-cobalt)", self.rule(selector))
        for selector in (":root {", 'html[data-theme="dark"] {'):
            self.assertIn("--ink-on-cobalt", self.block(selector))


if __name__ == "__main__":
    unittest.main()
