"""Built In job-page HTML -> structured JobPosting dict.

Parses schema.org JSON-LD JobPosting from archived Built In HTML pages, matching
the field-guide schema without introducing 62-column hard wrapping.
"""
from __future__ import annotations

import html as htmlmod
import json
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup


def extract_from_json_ld(html_content: str) -> dict | None:
    soup = BeautifulSoup(html_content, "html.parser")
    script_tags = soup.find_all("script", type=lambda x: x and "ld" in x and "json" in x)
    for script in script_tags:
        if not script.string:
            continue
        json_str = htmlmod.unescape(script.string.strip())
        try:
            data = json.loads(json_str)
        except (json.JSONDecodeError, ValueError):
            continue
        if isinstance(data, dict) and "@graph" in data:
            items = data["@graph"]
        elif isinstance(data, dict):
            items = [data]
        elif isinstance(data, list):
            items = data
        else:
            continue
        for item in items:
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                return item
    return None


def html_to_clean_text(html_content: str) -> str:
    if not html_content:
        return ""
    soup = BeautifulSoup(html_content, "html.parser")
    for tag in soup.find_all(["script", "style"]):
        tag.decompose()
    for li in soup.find_all("li"):
        li.insert_before("\n- ")
    for tag in soup.find_all(["p", "div", "h1", "h2", "h3", "h4", "ul", "ol"]):
        tag.insert_before("\n\n")
        tag.insert_after("\n\n")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    text = soup.get_text()
    text = text.replace("\xa0", " ").replace("\u200b", "").replace("\u2028", " ").replace("\u2029", " ").replace("\u2003", " ")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def format_place(place: object) -> str:
    if not isinstance(place, dict):
        return ""
    addr = place.get("address", {})
    if not isinstance(addr, dict):
        return ""
    city = (addr.get("addressLocality") or "").strip()
    region = (addr.get("addressRegion") or "").strip()
    country = (addr.get("addressCountry") or "").strip()
    if isinstance(country, dict):
        country = (country.get("name") or "").strip()
    parts = [p for p in (city, region, country) if p]
    return ", ".join(parts)


def parse_job_locations(json_ld: dict) -> list[str]:
    job_loc = json_ld.get("jobLocation")
    places = job_loc if isinstance(job_loc, list) else [job_loc]
    locations: list[str] = []
    for place in places:
        formatted = format_place(place)
        if formatted and formatted not in locations:
            locations.append(formatted)
    return locations


def parse_job_html(html_content: str, fallback_url: str = "") -> dict | None:
    """Parse Built In job page HTML. Returns dict or None if no JobPosting JSON-LD."""
    json_ld = extract_from_json_ld(html_content)
    if not json_ld:
        return None
    title = (json_ld.get("title") or "").strip()
    desc = html_to_clean_text(json_ld.get("description") or "")
    org = json_ld.get("hiringOrganization") or {}
    company = (org.get("name") if isinstance(org, dict) else "") or ""
    locations = parse_job_locations(json_ld)
    url = (json_ld.get("url") or fallback_url or "").split("?")[0]
    job_id = ""
    if url:
        tail = urlparse(url).path.rstrip("/").split("/")[-1]
        if tail.isdigit():
            job_id = tail
    posted_raw = str(json_ld.get("datePosted") or "").strip()
    valid_raw = str(json_ld.get("validThrough") or "").strip()
    return {
        "job_id": job_id,
        "title": title,
        "company": company.strip(),
        "location": locations[0] if locations else "",
        "locations": locations,
        "remote": json_ld.get("jobLocationType") == "TELECOMMUTE",
        "employment_type": str(json_ld.get("employmentType") or ""),
        "posted_date": posted_raw[:10] if len(posted_raw) >= 10 else posted_raw,
        "valid_through": valid_raw[:10] if len(valid_raw) >= 10 else valid_raw,
        "url": url,
        "description": desc,
    }
