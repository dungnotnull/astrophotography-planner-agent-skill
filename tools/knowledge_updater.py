#!/usr/bin/env python3
"""
knowledge_updater.py — Astrophotography Planner (Skill #235)
=============================================================
Crawl pipeline that fetches new astrophotography content from authoritative
sources and appends scored, deduplicated entries to SECOND-KNOWLEDGE-BRAIN.md.

Sources:
  - ArXiv astro-ph.IM (instrumentation & methods papers)
  - Sky & Telescope news articles
  - AstroBin latest imaging highlights
  - Cloudy Nights forum articles

Schedule: Weekly (recommended: Sunday 02:00 UTC via cron or Task Scheduler)
    cron: 0 2 * * 0 python3 /path/to/235/tools/knowledge_updater.py

Usage:
    python3 knowledge_updater.py [--dry-run] [--source SOURCE] [--limit N]

Options:
    --dry-run       Print fetched entries without writing to SECOND-KNOWLEDGE-BRAIN.md
    --source        Fetch from a single source only: arxiv | skytele | astrobin | cloudynights
    --limit N       Limit to N new entries per source (default: 20)
    --verbose       Print detailed fetch and scoring logs
    --help          Show this help message

Dependencies:
    crawl4ai>=0.3.0
    feedparser>=6.0.0
    requests>=2.31.0
    hashlib (stdlib)
    re (stdlib)
    argparse (stdlib)

Install:
    pip install crawl4ai feedparser requests
"""

import argparse
import hashlib
import re
import sys
import os
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# ── Dependency guard ──────────────────────────────────────────────────────────
try:
    import feedparser
except ImportError:
    print("[ERROR] feedparser not installed. Run: pip install feedparser", file=sys.stderr)
    sys.exit(1)

try:
    import requests
except ImportError:
    print("[ERROR] requests not installed. Run: pip install requests", file=sys.stderr)
    sys.exit(1)

try:
    from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
    CRAWL4AI_AVAILABLE = True
except ImportError:
    print("[WARNING] crawl4ai not installed. Web-page sources will be skipped. "
          "Run: pip install crawl4ai", file=sys.stderr)
    CRAWL4AI_AVAILABLE = False

# ── Configuration ─────────────────────────────────────────────────────────────

# Absolute path to SECOND-KNOWLEDGE-BRAIN.md (adjust if script moves)
SCRIPT_DIR = Path(__file__).parent.resolve()
KNOWLEDGE_BRAIN_PATH = SCRIPT_DIR.parent / "SECOND-KNOWLEDGE-BRAIN.md"

# Relevance keywords for astrophotography domain
RELEVANCE_KEYWORDS = [
    "astrophotography", "deep sky", "telescope", "seeing", "atmospheric turbulence",
    "light pollution", "CCD", "CMOS", "sensor", "exposure", "stacking", "deconvolution",
    "denoising", "guide", "autoguider", "mount", "polar alignment", "narrowband",
    "broadband", "nebula", "galaxy", "cluster", "Milky Way", "NPF", "Bortle",
    "transparency", "sky background", "flat field", "dark frame", "bias frame",
    "plate solving", "astrometry", "focal length", "aperture", "pixel scale",
    "SNR", "signal-to-noise", "integration time", "image processing", "PixInsight",
    "Siril", "ASTAP", "PHD2", "N.I.N.A", "Sequence Generator Pro", "INDI", "ASCOM",
    "Raspberry Pi observatory", "remote observatory", "FITS", "astro imaging",
    "imaging session", "scintillation", "jet stream", "atmospheric dispersion",
    "ADC corrector", "filter wheel", "Ha", "OIII", "SII", "H-alpha", "emission",
    "absorption", "reflection nebula", "planetary imaging", "lucky imaging",
    "drizzle", "mosaic", "meridian flip", "dark sky", "light pollution map"
]

# Source configurations
SOURCES = {
    "arxiv": {
        "name": "ArXiv astro-ph.IM",
        "type": "rss",
        "url": "https://arxiv.org/rss/astro-ph.IM",
        "venue": "arXiv astro-ph.IM",
        "entry_type": "paper"
    },
    "skytele": {
        "name": "Sky & Telescope",
        "type": "rss",
        "url": "https://skyandtelescope.org/feed",
        "venue": "Sky & Telescope",
        "entry_type": "article"
    },
    "astrobin": {
        "name": "AstroBin",
        "type": "web",
        "url": "https://www.astrobin.com/explore/",
        "venue": "AstroBin",
        "entry_type": "community"
    },
    "cloudynights": {
        "name": "Cloudy Nights",
        "type": "web",
        "url": "https://www.cloudynights.com/articles/",
        "venue": "Cloudy Nights Forum",
        "entry_type": "article"
    }
}

# ── Hashing for deduplication ─────────────────────────────────────────────────

def compute_entry_hash(url: str) -> str:
    """Compute a SHA-256 hash of a normalized URL for deduplication."""
    normalized = url.strip().lower().split("?")[0]  # drop query params
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def load_existing_hashes(brain_path: Path) -> set:
    """Load all URL hashes already present in SECOND-KNOWLEDGE-BRAIN.md."""
    if not brain_path.exists():
        return set()
    text = brain_path.read_text(encoding="utf-8")
    # Look for hash comments we write: <!-- hash:XXXXXXXX -->
    return set(re.findall(r"<!-- hash:([a-f0-9]{16}) -->", text))

# ── Relevance Scoring ─────────────────────────────────────────────────────────

def score_relevance(title: str, summary: str, pub_date: Optional[str] = None) -> float:
    """
    Score an entry's relevance to astrophotography (0.0–1.0).
    Keyword intersection / total keywords, with recency boost.
    """
    text = (title + " " + summary).lower()
    matched = sum(1 for kw in RELEVANCE_KEYWORDS if kw.lower() in text)
    base_score = matched / len(RELEVANCE_KEYWORDS)

    # Recency boost: +0.1 per year within last 2 years
    recency_boost = 0.0
    if pub_date:
        try:
            year = int(str(pub_date)[:4])
            current_year = datetime.now().year
            years_ago = current_year - year
            if years_ago <= 2:
                recency_boost = 0.1 * (2 - years_ago)
        except (ValueError, TypeError):
            pass

    return min(1.0, base_score + recency_boost)

# ── RSS Fetching ──────────────────────────────────────────────────────────────

def fetch_rss_entries(source_key: str, config: dict, limit: int, verbose: bool) -> list:
    """Fetch entries from an RSS feed and return structured entry dicts."""
    url = config["url"]
    if verbose:
        print(f"[{source_key}] Fetching RSS: {url}")

    try:
        feed = feedparser.parse(url)
    except Exception as e:
        print(f"[{source_key}] RSS fetch failed: {e}", file=sys.stderr)
        return []

    entries = []
    for item in feed.entries[:limit]:
        title = getattr(item, "title", "Untitled")
        summary = getattr(item, "summary", "")
        link = getattr(item, "link", "")

        # Extract authors
        authors = ""
        if hasattr(item, "authors"):
            authors = ", ".join(a.get("name", "") for a in item.authors[:3])
        elif hasattr(item, "author"):
            authors = item.author

        # Extract publication date
        pub_date = None
        if hasattr(item, "published_parsed") and item.published_parsed:
            pub_date = datetime(*item.published_parsed[:3]).strftime("%Y-%m-%d")

        # For ArXiv, extract DOI from ID
        doi_or_url = link
        arxiv_id = ""
        if source_key == "arxiv" and "arxiv.org/abs/" in link:
            arxiv_id = link.split("/abs/")[-1]
            doi_or_url = f"https://arxiv.org/abs/{arxiv_id}"

        relevance = score_relevance(title, summary, pub_date)
        entry_hash = compute_entry_hash(doi_or_url)

        entries.append({
            "title": title,
            "authors": authors or "N/A",
            "year": pub_date[:4] if pub_date else "N/A",
            "venue": config["venue"],
            "url": doi_or_url,
            "summary": re.sub(r"<[^>]+>", "", summary)[:300],  # strip HTML, truncate
            "relevance": relevance,
            "entry_type": config["entry_type"],
            "hash": entry_hash,
            "source_key": source_key
        })

        if verbose:
            print(f"  [{entry_hash}] {title[:60]}... (relevance={relevance:.2f})")

    return entries


# ── Web Page Fetching (crawl4ai) ──────────────────────────────────────────────

async def fetch_web_entries_async(source_key: str, config: dict, limit: int, verbose: bool) -> list:
    """Fetch entries from a web page using crawl4ai."""
    if not CRAWL4AI_AVAILABLE:
        print(f"[{source_key}] Skipping web source — crawl4ai not installed.", file=sys.stderr)
        return []

    url = config["url"]
    if verbose:
        print(f"[{source_key}] Crawling web page: {url}")

    entries = []
    try:
        async with AsyncWebCrawler() as crawler:
            run_config = CrawlerRunConfig(word_count_threshold=50)
            result = await crawler.arun(url=url, config=run_config)

            if not result.success:
                print(f"[{source_key}] Crawl failed: {result.error_message}", file=sys.stderr)
                return []

            # Extract links + titles from markdown content
            content = result.markdown or ""

            # Find markdown links: [title](url)
            link_pattern = re.compile(r"\[([^\]]{10,120})\]\((https?://[^\)]+)\)")
            found_links = link_pattern.findall(content)

            for title, link in found_links[:limit * 3]:  # oversample, then filter
                relevance = score_relevance(title, "", None)
                if relevance < 0.05:
                    continue

                entry_hash = compute_entry_hash(link)
                entries.append({
                    "title": title.strip(),
                    "authors": "Community",
                    "year": datetime.now().strftime("%Y"),
                    "venue": config["venue"],
                    "url": link,
                    "summary": f"[Fetched from {config['venue']}] {title[:200]}",
                    "relevance": relevance,
                    "entry_type": config["entry_type"],
                    "hash": entry_hash,
                    "source_key": source_key
                })

                if verbose:
                    print(f"  [{entry_hash}] {title[:60]}... (relevance={relevance:.2f})")

                if len(entries) >= limit:
                    break

    except Exception as e:
        print(f"[{source_key}] Web fetch error: {e}", file=sys.stderr)

    return entries


def fetch_web_entries(source_key: str, config: dict, limit: int, verbose: bool) -> list:
    """Sync wrapper for async web fetch."""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(fetch_web_entries_async(source_key, config, limit, verbose))


# ── Deduplication ─────────────────────────────────────────────────────────────

def deduplicate_entries(entries: list, existing_hashes: set, verbose: bool) -> list:
    """Remove entries already present in SECOND-KNOWLEDGE-BRAIN.md."""
    unique = []
    seen_hashes = set(existing_hashes)
    for entry in entries:
        if entry["hash"] in seen_hashes:
            if verbose:
                print(f"  [SKIP] Duplicate: {entry['title'][:60]}...")
            continue
        seen_hashes.add(entry["hash"])
        unique.append(entry)
    return unique

# ── SECOND-KNOWLEDGE-BRAIN.md Appender ───────────────────────────────────────

def format_entry_as_table_row(entry: dict) -> str:
    """Format a single entry as a Markdown table row."""
    title = entry["title"].replace("|", "-")[:80]
    authors = entry["authors"].replace("|", ",")[:40]
    year = entry["year"]
    venue = entry["venue"].replace("|", "-")
    url = entry["url"]

    # Build relevance note
    relevance_note = f"Relevance: {entry['relevance']:.2f} | {entry['source_key']} | {entry['entry_type']}"
    summary = entry["summary"].replace("|", "-").replace("\n", " ")[:120]

    return (
        f"| {title} | {authors} | {year} | {venue} | "
        f"[Link]({url}) <!-- hash:{entry['hash']} --> | "
        f"{relevance_note}. {summary} |"
    )


def append_to_knowledge_brain(new_entries: list, brain_path: Path, dry_run: bool, verbose: bool) -> int:
    """Append new entries to the Knowledge Update Log section of SECOND-KNOWLEDGE-BRAIN.md."""
    if not new_entries:
        print("[INFO] No new entries to append.")
        return 0

    if dry_run:
        print(f"\n[DRY RUN] Would append {len(new_entries)} entries:")
        for entry in new_entries:
            print(f"  - [{entry['relevance']:.2f}] {entry['title'][:80]}")
        return len(new_entries)

    # Read current content
    if brain_path.exists():
        content = brain_path.read_text(encoding="utf-8")
    else:
        print(f"[ERROR] SECOND-KNOWLEDGE-BRAIN.md not found at {brain_path}", file=sys.stderr)
        return 0

    # Build append block
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sources_used = list({e["source_key"] for e in new_entries})

    append_block = f"\n\n### Update Log Entry — {today}\n\n"
    append_block += f"| Title | Authors | Year | Venue | DOI/Link | Relevance |\n"
    append_block += f"|-------|---------|------|-------|----------|-----------|\n"
    for entry in sorted(new_entries, key=lambda x: x["relevance"], reverse=True):
        append_block += format_entry_as_table_row(entry) + "\n"

    # Add to Knowledge Update Log section
    log_marker = "## 7. Knowledge Update Log"
    if log_marker in content:
        # Insert new entries after the existing log table
        insert_pos = content.rfind("\n| ") + 1  # after last table row
        if insert_pos > 0:
            updated_content = content[:insert_pos] + "\n" + append_block.strip() + "\n" + content[insert_pos:]
        else:
            # No existing table rows — just append after the section header
            insert_pos = content.find(log_marker) + len(log_marker)
            updated_content = content[:insert_pos] + "\n" + append_block + content[insert_pos:]
    else:
        # Append at end
        updated_content = content + "\n" + append_block

    # Also update the summary table row in Section 7
    summary_entry = (
        f"| {today} | {', '.join(sources_used)} | {len(new_entries)} | "
        f"Auto-crawl update: {', '.join(sources_used)} |\n"
    )

    # Insert before first existing log entry row (after header table)
    table_header = "| Date | Source | Entries Added | Topics Covered |"
    if table_header in updated_content:
        table_end = updated_content.find("\n", updated_content.find(table_header) + len(table_header))
        separator_end = updated_content.find("\n", table_end + 1)
        insert_pos = separator_end + 1
        updated_content = updated_content[:insert_pos] + summary_entry + updated_content[insert_pos:]

    brain_path.write_text(updated_content, encoding="utf-8")
    print(f"[INFO] Appended {len(new_entries)} new entries to {brain_path}")
    return len(new_entries)


# ── Main Orchestrator ─────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Update SECOND-KNOWLEDGE-BRAIN.md with new astrophotography content.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument("--dry-run", action="store_true",
                        help="Print entries without writing to SECOND-KNOWLEDGE-BRAIN.md")
    parser.add_argument("--source", choices=list(SOURCES.keys()),
                        help="Fetch from a single source only")
    parser.add_argument("--limit", type=int, default=20,
                        help="Max entries per source (default: 20)")
    parser.add_argument("--min-relevance", type=float, default=0.08,
                        help="Minimum relevance score to include an entry (default: 0.08)")
    parser.add_argument("--verbose", action="store_true",
                        help="Print detailed fetch and scoring logs")
    args = parser.parse_args()

    print(f"=== Astrophotography Planner Knowledge Updater ===")
    print(f"Run time: {datetime.now(timezone.utc).isoformat()}")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE WRITE'}")
    print(f"Brain path: {KNOWLEDGE_BRAIN_PATH}")
    print()

    # Load existing hashes to detect duplicates
    existing_hashes = load_existing_hashes(KNOWLEDGE_BRAIN_PATH)
    if args.verbose:
        print(f"[INFO] Loaded {len(existing_hashes)} existing entry hashes for deduplication.")

    # Determine which sources to process
    sources_to_process = {args.source: SOURCES[args.source]} if args.source else SOURCES

    all_new_entries = []

    for source_key, source_config in sources_to_process.items():
        print(f"--- Processing source: {source_config['name']} ---")

        # Fetch entries
        if source_config["type"] == "rss":
            raw_entries = fetch_rss_entries(source_key, source_config, args.limit, args.verbose)
        elif source_config["type"] == "web":
            raw_entries = fetch_web_entries(source_key, source_config, args.limit, args.verbose)
        else:
            print(f"[{source_key}] Unknown source type: {source_config['type']}", file=sys.stderr)
            continue

        print(f"  Fetched: {len(raw_entries)} entries")

        # Filter by minimum relevance
        relevant = [e for e in raw_entries if e["relevance"] >= args.min_relevance]
        print(f"  Relevant (score >= {args.min_relevance}): {len(relevant)}")

        # Deduplicate
        unique = deduplicate_entries(relevant, existing_hashes, args.verbose)
        print(f"  New (not in brain): {len(unique)}")

        all_new_entries.extend(unique)

        # Update known hashes to avoid cross-source duplicates
        for e in unique:
            existing_hashes.add(e["hash"])

    # Sort all new entries by relevance descending
    all_new_entries.sort(key=lambda x: x["relevance"], reverse=True)

    print(f"\n=== Total new entries to add: {len(all_new_entries)} ===")

    # Append to knowledge brain
    added = append_to_knowledge_brain(all_new_entries, KNOWLEDGE_BRAIN_PATH, args.dry_run, args.verbose)

    print(f"\n=== Done. Entries added: {added} ===")
    if args.dry_run:
        print("[DRY RUN] No changes written to disk.")


if __name__ == "__main__":
    main()
