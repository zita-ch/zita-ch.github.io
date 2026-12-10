#!/usr/bin/env python3
"""Fetch citation counts from Google Scholar and Semantic Scholar and merge them.

For every paper on the Google Scholar profile, the reference count is
max(Google Scholar, Semantic Scholar). The link points to whichever source
gives that maximum (Google Scholar on a tie). Totals, h-index and i10-index
are computed from the reference counts.

Writes _data/citations.json. If a source cannot be fetched, the previous
numbers for that source are kept instead of being overwritten with zeros.

Usage: python3 scripts/update_citations.py
Optional env:
  SERPAPI_KEY  used to fetch Google Scholar via SerpApi when the direct request
               is blocked (as it often is from GitHub Actions)
  S2_API_KEY   Semantic Scholar key, raises rate limits
"""

import datetime
import difflib
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

GS_USER = "lmMS2aoAAAAJ"
S2_AUTHOR_IDS = ["2254275727"]

# Manual fixes for papers that don't match automatically.
# Key: Google Scholar paper id (the part after "citation_for_view=<user>:").
# Value: Semantic Scholar paperId, or None to never match this paper.
OVERRIDES = {}

OUT = Path(__file__).resolve().parent.parent / "_data" / "citations.json"
GS_BASE = "https://scholar.google.com"
S2_API = "https://api.semanticscholar.org/graph/v1"
S2_FIELDS = "title,year,citationCount,url"
MATCH_RATIO = 0.9
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def norm(title):
    return re.sub(r"[^a-z0-9]", "", title.lower())


def similarity(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


# ---------------------------------------------------------------- Google Scholar

def fetch_gs():
    papers, stats = [], None
    cstart = 0
    while True:
        r = requests.get(
            f"{GS_BASE}/citations",
            params={"user": GS_USER, "hl": "en", "cstart": cstart, "pagesize": 100},
            headers=HEADERS, timeout=30)
        r.raise_for_status()
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "html.parser")
        rows = soup.select("tr.gsc_a_tr")
        if cstart == 0:
            if not rows:
                raise RuntimeError("Google Scholar returned no papers (blocked or CAPTCHA?)")
            cells = [td.text for td in soup.select("td.gsc_rsb_std")]
            if len(cells) >= 6:
                stats = {"citations": int(cells[0]), "h_index": int(cells[2]), "i10_index": int(cells[4])}
        for tr in rows:
            a = tr.select_one("a.gsc_a_at")
            if a is None or not a.text.strip():
                continue
            gs_id = a["href"].split(":")[-1]
            gray = tr.select("div.gs_gray")
            cited = tr.select_one("a.gsc_a_ac")
            year = tr.select_one("span.gsc_a_h")
            count = int(cited.text) if cited and cited.text.strip().isdigit() else 0
            papers.append({
                "gs_id": gs_id,
                "title": a.text.strip(),
                "authors": gray[0].text.strip() if gray else "",
                "venue": gray[1].text.strip() if len(gray) > 1 else "",
                "year": int(year.text) if year and year.text.strip().isdigit() else None,
                "gs_count": count,
                "gs_url": cited.get("href") if count and cited.get("href") else None,
            })
        if len(rows) < 100:
            break
        cstart += 100
        time.sleep(3)
    return papers, stats


def fetch_gs_serpapi():
    key = os.environ.get("SERPAPI_KEY")
    if not key:
        raise RuntimeError("SERPAPI_KEY not set")
    papers, stats = [], None
    start = 0
    while True:
        r = requests.get("https://serpapi.com/search.json", params={
            "engine": "google_scholar_author", "author_id": GS_USER, "hl": "en",
            "num": 100, "start": start, "api_key": key}, timeout=60)
        r.raise_for_status()
        data = r.json()
        if data.get("error"):
            raise RuntimeError(f"SerpApi: {data['error']}")
        if start == 0:
            table = {k: v for row in data.get("cited_by", {}).get("table", []) for k, v in row.items()}
            if table:
                stats = {"citations": table["citations"]["all"], "h_index": table["h_index"]["all"],
                         "i10_index": table["i10_index"]["all"]}
        articles = data.get("articles", [])
        for a in articles:
            cited = a.get("cited_by") or {}
            count = cited.get("value") or 0
            papers.append({
                "gs_id": a["citation_id"].split(":")[-1],
                "title": a["title"],
                "authors": a.get("authors", ""),
                "venue": a.get("publication", ""),
                "year": int(a["year"]) if str(a.get("year", "")).isdigit() else None,
                "gs_count": count,
                "gs_url": cited.get("link") if count else None,
            })
        if len(articles) < 100:
            break
        start += 100
    if not papers:
        raise RuntimeError("SerpApi returned no papers")
    return papers, stats


# ------------------------------------------------------------- Semantic Scholar

def s2_get(path, params=None, method="GET", body=None):
    headers = {}
    if os.environ.get("S2_API_KEY"):
        headers["x-api-key"] = os.environ["S2_API_KEY"]
    for attempt in range(6):
        r = requests.request(method, f"{S2_API}{path}", params=params, json=body,
                             headers=headers, timeout=30)
        if r.status_code == 429:
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"Semantic Scholar kept rate-limiting {path}")


def fetch_s2_author_papers():
    papers = {}
    for author in S2_AUTHOR_IDS:
        data = s2_get(f"/author/{author}/papers", {"fields": S2_FIELDS, "limit": 1000})
        for p in (data or {}).get("data", []):
            papers[p["paperId"]] = p
    return papers


def s2_by_ids(ids):
    if not ids:
        return {}
    data = s2_get("/paper/batch", {"fields": S2_FIELDS}, method="POST", body={"ids": ids})
    return {p["paperId"]: p for p in (data or []) if p}


def s2_search_title(title):
    data = s2_get("/paper/search/match", {"query": title, "fields": S2_FIELDS})
    hits = (data or {}).get("data") or []
    if hits and similarity(hits[0]["title"], title) >= MATCH_RATIO:
        return hits[0]
    return None


def best_title_match(title, candidates):
    key = norm(title)
    for p in candidates:
        if norm(p["title"]) == key:
            return p
    scored = [(similarity(title, p["title"]), p) for p in candidates]
    scored = [s for s in scored if s[0] >= MATCH_RATIO]
    return max(scored, key=lambda s: s[0])[1] if scored else None


def attach_s2(papers, prev_by_gs):
    """Set s2_* fields on each paper. Returns True if Semantic Scholar was reachable."""
    try:
        pool = fetch_s2_author_papers()
        # papers matched in earlier runs or by override but missing from the author list
        known = {OVERRIDES.get(p["gs_id"]) or prev_by_gs.get(p["gs_id"], {}).get("s2_id") for p in papers}
        known = [i for i in known if i and i not in pool]
        pool.update(s2_by_ids(known))
    except Exception as e:  # keep previous numbers
        print(f"Semantic Scholar unavailable: {e}", file=sys.stderr)
        for p in papers:
            old = prev_by_gs.get(p["gs_id"], {})
            for k in ("s2_id", "s2_count", "s2_url", "s2_title", "s2_match"):
                p[k] = old.get(k)
        return False

    for p in papers:
        gs_id = p["gs_id"]
        match, how = None, None
        if gs_id in OVERRIDES:
            match, how = (pool.get(OVERRIDES[gs_id]), "override") if OVERRIDES[gs_id] else (None, "override: none")
        else:
            prev_id = prev_by_gs.get(gs_id, {}).get("s2_id")
            if prev_id and prev_id in pool:
                match, how = pool[prev_id], "cached"
            else:
                match = best_title_match(p["title"], pool.values())
                how = "author list" if match else None
                if not match:
                    time.sleep(1)
                    try:
                        match = s2_search_title(p["title"])
                        how = "title search" if match else "not found"
                    except Exception as e:
                        print(f"title search failed for {p['title']!r}: {e}", file=sys.stderr)
                        how = "search failed"
        p["s2_id"] = match["paperId"] if match else None
        p["s2_count"] = (match.get("citationCount") or 0) if match else None
        p["s2_url"] = match.get("url") if match else None
        p["s2_title"] = match.get("title") if match else None
        p["s2_match"] = how
    return True


# ---------------------------------------------------------------------- merging

def h_index(counts):
    counts = sorted(counts, reverse=True)
    return sum(1 for i, c in enumerate(counts, 1) if c >= i)


def main():
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    prev_by_gs = {p["gs_id"]: p for p in prev.get("papers", [])}
    sources = {}

    try:
        try:
            papers, gs_stats = fetch_gs()
            sources["google_scholar"] = "ok"
        except Exception as e:
            print(f"Direct Google Scholar fetch failed: {e}; trying SerpApi", file=sys.stderr)
            papers, gs_stats = fetch_gs_serpapi()
            sources["google_scholar"] = "ok (via SerpApi)"
    except Exception as e:
        print(f"Google Scholar unavailable: {e}", file=sys.stderr)
        if not prev_by_gs:
            sys.exit("No previous data to fall back on; aborting.")
        papers = [{k: p[k] for k in ("gs_id", "title", "authors", "venue", "year", "gs_count", "gs_url")}
                  for p in prev["papers"]]
        gs_stats = prev.get("google_scholar_stats")
        sources["google_scholar"] = "failed, kept previous"

    sources["semantic_scholar"] = "ok" if attach_s2(papers, prev_by_gs) else "failed, kept previous"

    for p in papers:
        gs, s2 = p["gs_count"] or 0, p["s2_count"] or 0
        if gs >= s2:
            p["count"], p["source"], p["url"] = gs, "gs", p["gs_url"]
        else:
            p["count"], p["source"], p["url"] = s2, "s2", p["s2_url"]
    papers.sort(key=lambda p: (-p["count"], -(p["year"] or 0)))

    counts = [p["count"] for p in papers]
    data = {
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "sources": sources,
        "stats": {
            "citations": sum(counts),
            "h_index": h_index(counts),
            "i10_index": sum(1 for c in counts if c >= 10),
            "papers": len(papers),
        },
        "google_scholar_stats": gs_stats,
        "papers": papers,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {OUT} ({len(papers)} papers, {data['stats']}, sources: {sources})")


if __name__ == "__main__":
    main()
