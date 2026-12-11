"""Live data clients for Grad & PhD Radar.

Only two public, key-less APIs are used:

* OpenAlex  -- https://api.openalex.org  (author metrics, works, co-authors)
* arXiv     -- https://export.arxiv.org/api/query  (newest papers per query)

Nothing here invents data.  Every field returned by this module is parsed from
an upstream response; if upstream fails we raise :class:`SourceError` instead of
falling back to made-up numbers.

The HTTP layer is a single injectable callable (``fetch_text``) so the whole
module can be unit-tested offline.
"""

from __future__ import annotations

import functools
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import radar_data as data

OPENALEX_BASE = "https://api.openalex.org"
ARXIV_QUERY_URL = "https://export.arxiv.org/api/query"

USER_AGENT = "GradPhDRadar/1.0 (local self-hosted study tool; stdlib urllib)"
DEFAULT_TIMEOUT = 30.0
MAX_PAYLOAD_BYTES = 8 * 1024 * 1024

# One first attempt plus two short backoff retries, for transient upstream
# hiccups only (timeouts, dropped connections, 5xx / 429).
RETRY_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = (0.4, 0.9)
TRANSIENT_HTTP_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})

ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"

_URL_RE = re.compile(r"^https?://", re.IGNORECASE)


class SourceError(RuntimeError):
    """Raised when an upstream source cannot be reached or parsed."""


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------


def contact_email() -> str:
    """Optional polite-pool contact, configured through RADAR_CONTACT_EMAIL."""
    return os.environ.get("RADAR_CONTACT_EMAIL", "").strip()


def openalex_api_key() -> str:
    """Optional OpenAlex API key (RADAR_OPENALEX_API_KEY).

    The API works without a key on a small shared daily budget; a free key
    raises the quota.  The app never requires one.
    """
    return os.environ.get("RADAR_OPENALEX_API_KEY", "").strip()


def _openalex_url(path: str, params: dict, mailto: str = "") -> str:
    query = dict(params)
    if mailto:
        query["mailto"] = mailto
    key = openalex_api_key()
    if key:
        query["api_key"] = key
    return f"{OPENALEX_BASE}/{path}?{urllib.parse.urlencode(query)}"


@functools.lru_cache(maxsize=1)
def build_ssl_context() -> ssl.SSLContext:
    """Strict TLS context that tolerates a peer closing without ``close_notify``.

    Certificate and hostname verification stay on: we only add
    ``OP_IGNORE_UNEXPECTED_EOF`` when the running OpenSSL exposes it, so an
    unclean EOF is retried instead of aborting the fetch.
    """
    context = ssl.create_default_context()
    context.options |= getattr(ssl, "OP_IGNORE_UNEXPECTED_EOF", 0)
    return context


def _default_open(request, timeout: float):
    return urllib.request.urlopen(request, timeout=timeout, context=build_ssl_context())


def _is_transient(exc: BaseException) -> bool:
    """True when retrying the very same request is worth a short backoff."""
    if isinstance(exc, ssl.SSLCertVerificationError):
        return False  # a bad certificate will stay bad
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in TRANSIENT_HTTP_STATUS
    if isinstance(exc, urllib.error.URLError):
        reason = exc.reason
        if isinstance(reason, (OSError, ssl.SSLError)):
            return True
        return isinstance(reason, str) and "timed out" in reason.lower()
    return isinstance(exc, (TimeoutError, ssl.SSLError, ConnectionError))


def http_get_text(url: str, timeout: float = DEFAULT_TIMEOUT, *, opener=None, sleep=time.sleep) -> str:
    """GET ``url`` and return the decoded body (size-capped, no redirects to
    non-http schemes).

    Transient failures are retried twice with a short backoff; every other
    failure raises :class:`SourceError` immediately.
    """
    if not _URL_RE.match(url):
        raise SourceError("refusing to fetch a non-http(s) url")
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, application/atom+xml, text/xml, */*",
        },
    )
    open_url = opener or _default_open
    raw = None
    for attempt in range(RETRY_ATTEMPTS):
        try:
            with open_url(request, timeout=timeout) as response:
                raw = response.read(MAX_PAYLOAD_BYTES + 1)
        except (urllib.error.URLError, OSError) as exc:
            if attempt < RETRY_ATTEMPTS - 1 and _is_transient(exc):
                sleep(RETRY_BACKOFF_SECONDS[attempt])
                continue
            if isinstance(exc, urllib.error.HTTPError):
                raise SourceError(f"upstream HTTP {exc.code} for {url}") from exc
            raise SourceError(f"network error for {url}: {getattr(exc, 'reason', exc)}") from exc
        break
    if raw is None:
        raise SourceError(f"network error for {url}: no response")
    if len(raw) > MAX_PAYLOAD_BYTES:
        raise SourceError(f"upstream response too large for {url}")
    return raw.decode("utf-8", errors="replace")


def _json_fetch(fetch_text):
    def fetch_json(url: str):
        text = fetch_text(url)
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise SourceError(f"upstream returned invalid JSON for {url}") from exc

    return fetch_json


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def clean_url(url) -> str:
    """Return ``url`` only if it is a plain http(s) link, else an empty string.

    Upstream payloads are untrusted: this keeps ``javascript:`` / ``data:``
    values out of the DOM and out of the Markdown export.
    """
    if not isinstance(url, str):
        return ""
    candidate = url.strip()
    if not _URL_RE.match(candidate):
        return ""
    return candidate


def short_id(openalex_id: str) -> str:
    """'https://openalex.org/A123' -> 'A123'."""
    if not isinstance(openalex_id, str):
        return ""
    return openalex_id.rstrip("/").rsplit("/", 1)[-1]


def _int(value, default=0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# --------------------------------------------------------------------------
# OpenAlex: authors
# --------------------------------------------------------------------------


def _institutions_from_author(author: dict) -> list[dict]:
    """Best-effort institution list, tolerant of OpenAlex schema changes."""
    out: list[dict] = []
    seen: set[str] = set()

    def push(inst: dict):
        name = (inst or {}).get("display_name")
        if not name or name in seen:
            return
        seen.add(name)
        out.append(
            {
                "name": name,
                "country_code": (inst or {}).get("country_code") or "",
                "type": (inst or {}).get("type") or "",
            }
        )

    for inst in author.get("last_known_institutions") or []:
        push(inst)
    if not out:
        for affiliation in author.get("affiliations") or []:
            push(affiliation.get("institution") or {})
    return out


def _topics_from_author(author: dict) -> list[dict]:
    topics = []
    for topic in author.get("topics") or []:
        name = (topic or {}).get("display_name")
        if name:
            topics.append({"name": name, "count": _int(topic.get("count"))})
    if not topics:
        for concept in author.get("concepts") or []:
            name = (concept or {}).get("display_name")
            if name:
                topics.append({"name": name, "count": _int(concept.get("score"))})
    topics.sort(key=lambda t: (-t["count"], t["name"]))
    return topics[:10]


def _counts_by_year(author: dict) -> list[dict]:
    rows = []
    for row in author.get("counts_by_year") or []:
        year = _int(row.get("year"))
        if year:
            rows.append(
                {
                    "year": year,
                    "works_count": _int(row.get("works_count")),
                    "cited_by_count": _int(row.get("cited_by_count")),
                }
            )
    rows.sort(key=lambda r: r["year"])
    return rows[-15:]


def summarize_author(author: dict) -> dict:
    """Normalise one OpenAlex author object into the shape the UI renders."""
    institutions = _institutions_from_author(author)
    author_id = short_id(author.get("id") or "")
    # OpenAlex moved h-index / i10-index under summary_stats; older payloads
    # still carry them at the top level.
    stats = author.get("summary_stats") or {}
    return {
        "id": author_id,
        "openalex_url": clean_url(author.get("id")) or (
            f"https://openalex.org/{author_id}" if author_id else ""
        ),
        "display_name": author.get("display_name") or "",
        "orcid": clean_url(author.get("orcid")),
        "institution": institutions[0]["name"] if institutions else "",
        "institutions": institutions,
        "works_count": _int(author.get("works_count")),
        "cited_by_count": _int(author.get("cited_by_count")),
        "h_index": _int(stats.get("h_index", author.get("h_index"))),
        "i10_index": _int(stats.get("i10_index", author.get("i10_index"))),
        "topics": _topics_from_author(author),
        "counts_by_year": _counts_by_year(author),
    }


def _normalize_name(name: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (name or "").lower()))


def match_institution(institutions: list[dict], hint: str) -> str:
    """Return the institution whose name matches ``hint``, else an empty string."""
    wanted = _normalize_name(hint)
    if not wanted:
        return ""
    wanted_tokens = set(wanted.split())
    best = ""
    best_overlap = 0
    for institution in institutions:
        tokens = set(_normalize_name(institution.get("name", "")).split())
        overlap = len(wanted_tokens & tokens)
        if overlap > best_overlap:
            best_overlap = overlap
            best = institution.get("name", "")
    return best if best_overlap >= 1 else ""


def pick_best_author(
    candidates: list[dict], name: str = "", institution_hint: str = ""
) -> dict | None:
    """Choose the most plausible candidate for a free-text name query.

    Ranking: exact name match, then institution hint, then OpenAlex's own
    relevance order.  This is only a heuristic over real OpenAlex results --
    the UI always exposes the full candidate list so the user can re-pick.
    """
    if not candidates:
        return None
    wanted = _normalize_name(name)

    def score(item: tuple) -> tuple:
        index, author = item
        exact = _normalize_name(author.get("display_name", "")) == wanted
        hinted = bool(match_institution(author.get("institutions", []), institution_hint))
        return (1 if exact else 0, 1 if hinted else 0, -index)

    return max(enumerate(candidates), key=score)[1]


def openalex_author_candidates(
    name: str, *, fetch_text=None, mailto: str = "", per_page: int = 8
) -> list[dict]:
    fetch_json = _json_fetch(fetch_text or http_get_text)
    url = _openalex_url("authors", {"search": name, "per-page": str(per_page)}, mailto)
    payload = fetch_json(url)
    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        raise SourceError("unexpected OpenAlex authors payload")
    return [summarize_author(a) for a in results if isinstance(a, dict)]


# --------------------------------------------------------------------------
# OpenAlex: works
# --------------------------------------------------------------------------


def _work_venue(work: dict) -> str:
    location = work.get("primary_location") or {}
    source = location.get("source") or {}
    name = source.get("display_name")
    if name:
        return name
    host = work.get("host_venue") or {}
    return host.get("display_name") or ""


def _work_url(work: dict) -> str:
    location = work.get("primary_location") or {}
    for candidate in (
        location.get("landing_page_url"),
        work.get("doi"),
        work.get("id"),
    ):
        cleaned = clean_url(candidate)
        if cleaned:
            return cleaned
    return ""


def _work_pdf(work: dict) -> str:
    location = work.get("primary_location") or {}
    cleaned = clean_url(location.get("pdf_url"))
    if cleaned:
        return cleaned
    oa = work.get("open_access") or {}
    return clean_url(oa.get("oa_url"))


def summarize_work(work: dict) -> dict:
    contributors = []
    for authorship in work.get("authorships") or []:
        author = (authorship or {}).get("author") or {}
        name = author.get("display_name")
        if not name:
            continue
        institutions = (authorship or {}).get("institutions") or []
        contributors.append(
            {
                "id": short_id(author.get("id") or ""),
                "name": name,
                "institution": (institutions[0] or {}).get("display_name", "") if institutions else "",
            }
        )
    doi = clean_url(work.get("doi"))
    work_id = short_id(work.get("id") or "")
    return {
        "key": doi or (f"https://openalex.org/{work_id}" if work_id else ""),
        "openalex_id": work_id,
        "title": work.get("display_name") or work.get("title") or "",
        "year": _int(work.get("publication_year")) or "",
        "publication_date": work.get("publication_date") or "",
        "venue": _work_venue(work),
        "doi": doi,
        "url": _work_url(work),
        "pdf_url": _work_pdf(work),
        "cited_by_count": _int(work.get("cited_by_count")),
        "type": work.get("type") or "",
        "authors": [c["name"] for c in contributors],
        "contributors": contributors,
    }


def openalex_works(
    author_id: str,
    *,
    sort: str = "cited_by_count:desc",
    fetch_text=None,
    mailto: str = "",
    per_page: int = 8,
) -> list[dict]:
    fetch_json = _json_fetch(fetch_text or http_get_text)
    params = {
        "filter": f"author.id:{author_id}",
        "sort": sort,
        "per-page": str(per_page),
    }
    url = _openalex_url("works", params, mailto)
    payload = fetch_json(url)
    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        raise SourceError("unexpected OpenAlex works payload")
    return [summarize_work(w) for w in results if isinstance(w, dict)]


def _coauthors_from_works(works: list[dict], author_id: str, limit: int = 12) -> list[dict]:
    """Frequency-rank co-authors over the works we already fetched.

    We deliberately reuse the works payload instead of issuing another query so
    the co-author list is always consistent with the papers shown next to it.
    """
    tally: dict[str, dict] = {}
    for work in works:
        for contributor in work.get("contributors") or []:
            name = contributor.get("name")
            co_id = contributor.get("id") or ""
            if not name or co_id == author_id:
                continue
            entry = tally.setdefault(
                co_id or name,
                {
                    "id": co_id,
                    "display_name": name,
                    "institution": "",
                    "shared_works": 0,
                },
            )
            entry["shared_works"] += 1
            if not entry["institution"]:
                entry["institution"] = contributor.get("institution") or ""
    ranked = sorted(
        tally.values(), key=lambda c: (-c["shared_works"], c["display_name"])
    )
    return ranked[:limit]


def verify_links(name: str, institution: str = "") -> list[dict]:
    """Direct links the user can open to verify a scholar themselves.

    We never scrape behind login walls and never write review text ourselves.
    """
    links = []
    for template in data.VERIFY_LINK_TEMPLATES:
        url = template["url"]
        if "{name}" in url:
            query = name
            if "{institution}" in url and institution:
                query = f"{name} {institution}"
            url = url.replace("{name}", urllib.parse.quote_plus(query))
            url = url.replace("{institution}", "")
        cleaned = clean_url(url)
        if not cleaned:
            continue
        links.append(
            {
                "id": template["id"],
                "label_en": template["label_en"],
                "label_zh": template["label_zh"],
                "url": cleaned,
            }
        )
    return links


def build_scholar_profile(
    name: str,
    *,
    author_id: str = "",
    institution_hint: str = "",
    fetch_text=None,
    mailto: str | None = None,
    per_page: int = 8,
) -> dict:
    """Fetch a live scholar profile (metrics + works + co-authors) from OpenAlex.

    Raises :class:`SourceError` when the scholar cannot be resolved; the caller
    must surface that error rather than inventing a profile.
    """
    fetch_text = fetch_text or http_get_text
    mailto = contact_email() if mailto is None else mailto
    name = (name or "").strip()
    author_id = short_id(author_id)

    candidates: list[dict] = []
    if author_id:
        fetch_json = _json_fetch(fetch_text)
        url = _openalex_url("authors", {"filter": f"ids.openalex:{author_id}"}, mailto)
        payload = fetch_json(url)
        results = payload.get("results") if isinstance(payload, dict) else []
        candidates = [summarize_author(a) for a in results if isinstance(a, dict)]
        if not candidates:
            raise SourceError(f"OpenAlex has no author with id {author_id}")
        chosen = dict(candidates[0])
    else:
        if not name:
            raise SourceError("a scholar name is required")
        candidates = openalex_author_candidates(
            name, fetch_text=fetch_text, mailto=mailto
        )
        picked = pick_best_author(candidates, name, institution_hint)
        if not picked:
            raise SourceError(f"OpenAlex found no author matching {name!r}")
        chosen = dict(picked)

    # OpenAlex may list several (sometimes merged) institutions; when the user
    # gave a hint we surface the matching one as the primary affiliation.
    hinted = match_institution(chosen.get("institutions", []), institution_hint)
    if hinted:
        chosen["institution"] = hinted

    works_id = chosen["id"]
    top_cited = openalex_works(
        works_id, sort="cited_by_count:desc", fetch_text=fetch_text, mailto=mailto,
        per_page=per_page,
    )
    latest = openalex_works(
        works_id, sort="publication_date:desc", fetch_text=fetch_text, mailto=mailto,
        per_page=per_page,
    )

    return {
        "query": name,
        "source": "openalex",
        "fetched_at": _now_iso(),
        "author": chosen,
        "candidates": [
            {
                "id": c["id"],
                "display_name": c["display_name"],
                "institution": c["institution"],
                "institutions": [i["name"] for i in c.get("institutions", [])],
                "works_count": c["works_count"],
                "cited_by_count": c["cited_by_count"],
                "h_index": c["h_index"],
            }
            for c in candidates
        ],
        "top_cited": top_cited,
        "latest": latest,
        "coauthors": _coauthors_from_works(top_cited + latest, works_id),
        "verify_links": verify_links(chosen["display_name"], chosen["institution"]),
    }


# --------------------------------------------------------------------------
# arXiv
# --------------------------------------------------------------------------


def parse_arxiv_feed(xml_text: str) -> list[dict]:
    """Parse an arXiv Atom response into plain dicts."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise SourceError(f"could not parse arXiv response: {exc}") from exc

    entries = root.findall(f"{ATOM_NS}entry")
    papers = []
    for entry in entries:
        abs_url = clean_url(entry.findtext(f"{ATOM_NS}id"))
        if not abs_url:
            continue
        title = " ".join((entry.findtext(f"{ATOM_NS}title") or "").split())
        summary = " ".join((entry.findtext(f"{ATOM_NS}summary") or "").split())
        authors = [
            (node.text or "").strip()
            for node in entry.findall(f"{ATOM_NS}author/{ATOM_NS}name")
            if (node.text or "").strip()
        ]
        categories = [
            node.get("term")
            for node in entry.findall(f"{ATOM_NS}category")
            if node.get("term")
        ]
        pdf_url = ""
        for link in entry.findall(f"{ATOM_NS}link"):
            if link.get("title") == "pdf":
                pdf_url = clean_url(link.get("href"))
                break
        base_id = abs_url.rsplit("/", 1)[-1].split("v")[0]
        papers.append(
            {
                "key": f"arXiv:{base_id}",
                "arxiv_id": base_id,
                "title": title,
                "authors": authors,
                "summary": summary,
                "published": (entry.findtext(f"{ATOM_NS}published") or "")[:10],
                "updated": (entry.findtext(f"{ATOM_NS}updated") or "")[:10],
                "categories": categories,
                "comment": (entry.findtext(f"{ARXIV_NS}comment") or "").strip(),
                "journal_ref": (entry.findtext(f"{ARXIV_NS}journal_ref") or "").strip(),
                "url": abs_url,
                "pdf_url": pdf_url,
                "source": "arxiv",
            }
        )
    return papers


def arxiv_query_url(query: str, max_results: int = 20) -> str:
    params = {
        "search_query": query,
        "start": "0",
        "max_results": str(max_results),
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    return f"{ARXIV_QUERY_URL}?{urllib.parse.urlencode(params)}"


def fetch_arxiv_feed(feed_id: str, *, fetch_text=None, max_results: int = 20) -> dict:
    feed = next((f for f in data.ARXIV_FEEDS if f["id"] == feed_id), None)
    if not feed:
        raise SourceError(f"unknown arXiv feed {feed_id!r}")
    fetch_text = fetch_text or http_get_text
    url = arxiv_query_url(feed["query"], max_results=max_results)
    papers = parse_arxiv_feed(fetch_text(url))
    return {
        "feed": feed,
        "query": feed["query"],
        "api_url": url,
        "fetched_at": _now_iso(),
        "source": "arxiv",
        "papers": papers,
    }
