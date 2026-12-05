#!/usr/bin/env python3
"""Collect Data Engineer postings from Built In (same access path as the
agentic/AI field-guide scrapers: direct HTTPS requests, 3 s delay between
requests, no proxy, stop on 401/403/429).

The listing walk and detail fetch are implemented by field-guide-core
(field_guide_core.snapshot, pinned in job-market/requirements.txt). This file only
holds the Data guide's cities, queries, user agent and title policy.

Stage 1  listing: walk every reachable listing page per (city, query) until a
         page yields no new cards. Cards go to data/<date>/listing_cards.jsonl,
         per-(city, query) coverage to data/<date>/coverage_listing.json.
Stage 2  detail: fetch the posting page of every card whose title is
         core/adjacent under titles.py (excluded hits are never fetched) and
         read its JSON-LD. Results are appended to data/<date>/detail.jsonl so
         the run is resumable.
Stage 3  build: scripts/build.py merges everything into the published tables.

Usage: collect.py listing|detail --date YYYY-MM-DD [--cities london berlin ...]
"""
from __future__ import annotations

import sys
from pathlib import Path

from field_guide_core import snapshot

sys.path.insert(0, str(Path(__file__).parent))
from titles import classify

ROOT = Path(__file__).resolve().parent.parent
CITIES = {
    "london": ("London, UK", "city=London&state=England&country=GBR"),
    "berlin": ("Berlin, Germany", "city=Berlin&state=Berlin&country=DEU"),
    "newyork": ("New York, USA", "city=New+York&state=New+York&country=USA"),
    "amsterdam": ("Amsterdam, Netherlands", "city=Amsterdam&state=North+Holland&country=NLD"),
    "paris": ("Paris, France", "city=Paris&state=Ile-de-France&country=FRA"),
    "dublin": ("Dublin, Ireland", "city=Dublin&state=Dublin&country=IRL"),
    "toronto": ("Toronto, Canada", "city=Toronto&state=Ontario&country=CAN"),
    "munich": ("Munich, Germany", "city=Munich&state=Bavaria&country=DEU"),
    "chicago": ("Chicago, USA", "city=Chicago&state=Illinois&country=USA"),
    "sf_bay_area": ("San Francisco Bay Area, USA", "city=San+Francisco&state=California&country=USA"),
}
QUERIES = ("Data Engineer", "Data Engineering", "ETL", "Analytics Engineer", "Data Platform")

CONFIG = snapshot.SnapshotConfig(
    name="Data Engineering",
    root=ROOT,
    user_agent="DataEngineeringFieldGuide/1.0",
    cities=CITIES,
    queries=QUERIES,
    default_cities=("london", "berlin", "newyork", "amsterdam"),
    classify=classify,
    delay=3.0,
)

if __name__ == "__main__":
    snapshot.main(CONFIG)
