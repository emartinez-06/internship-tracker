#!/usr/bin/env python3
"""
Daily checker for BlackRock & Goldman Sachs 2027 Technology Intern positions (US).
Sends a GitHub Actions summary + optional email/Slack notifications.
"""

import json
import os
import re
import sys
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

# ── Constants ──────────────────────────────────────────────────────────────────

BLACKROCK_URL = (
    "https://careers.blackrock.com/category/students-and-graduates-jobs/45831/9022304/1"
)

# Goldman Sachs uses a GraphQL / REST endpoint under the hood.
# The public campus search page queries this URL.
GS_API_URL = "https://higher.gs.com/api/campus/search"
GS_PARAMS = {
    "search": "2027",
    "sort": "RELEVANCE",
    "page": 1,
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

TARGET_YEAR = "2027"
TECH_KEYWORDS = [
    "technology",
    "engineering",
    "software",
    "tech",
    "analyst",      # GS uses "Engineering Summer Analyst"
    "developer",
    "data",
    "quantitative",
    "quant",
    "systems",
    "infrastructure",
    "cybersecurity",
    "it ",
]
US_KEYWORDS = [
    "new york",
    "san francisco",
    "atlanta",
    "chicago",
    "boston",
    "seattle",
    "dallas",
    "houston",
    "miami",
    "united states",
    "us",
    "usa",
    "amers",          # BlackRock region label
    "americas",
]

# ── Helpers ────────────────────────────────────────────────────────────────────

def is_tech(title: str, description: str = "") -> bool:
    text = (title + " " + description).lower()
    return any(k in text for k in TECH_KEYWORDS)


def is_us(title: str, location: str, description: str = "") -> bool:
    text = (title + " " + location + " " + description).lower()
    return any(k in text for k in US_KEYWORDS)


def has_year(title: str) -> bool:
    return TARGET_YEAR in title


# ── BlackRock scraper ──────────────────────────────────────────────────────────

def fetch_blackrock() -> list[dict]:
    """Scrape the BlackRock students & graduates listing page."""
    results = []
    try:
        resp = requests.get(BLACKROCK_URL, headers=HEADERS, timeout=20)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"[BlackRock] Request failed: {exc}", file=sys.stderr)
        return results

    soup = BeautifulSoup(resp.text, "html.parser")

    # Each job card is an <li> or <a> element inside the results list.
    # The page renders job titles as <h2> inside anchor tags.
    job_anchors = soup.select("a[href*='/job/']")

    seen = set()
    for a in job_anchors:
        title_el = a.find(["h2", "h3", "span"])
        title = (title_el.get_text(strip=True) if title_el else a.get_text(strip=True))
        href = a.get("href", "")
        if not title or href in seen:
            continue
        seen.add(href)

        # Location is usually in a nearby element; grab surrounding card text
        card = a.find_parent("li") or a.find_parent("div")
        card_text = card.get_text(" ", strip=True) if card else title

        # Extract location hints from card text
        location = ""
        loc_match = re.search(r"Location[:\s]+([^\n]+)", card_text, re.IGNORECASE)
        if loc_match:
            location = loc_match.group(1).strip()

        full_url = href if href.startswith("http") else f"https://careers.blackrock.com{href}"

        if has_year(title) and is_tech(title, card_text) and is_us(title, location, card_text):
            results.append(
                {
                    "company": "BlackRock",
                    "title": title,
                    "location": location or "See listing",
                    "url": full_url,
                }
            )

    return results


# ── Goldman Sachs fetcher ──────────────────────────────────────────────────────

def fetch_goldman() -> list[dict]:
    """
    Fetch Goldman Sachs campus roles via their public search API.
    Falls back to HTML scraping if the JSON API is unavailable.
    """
    results = []

    # --- Try JSON API first ---
    try:
        resp = requests.get(GS_API_URL, params=GS_PARAMS, headers=HEADERS, timeout=20)
        if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("application/json"):
            data = resp.json()
            jobs = data.get("jobs") or data.get("results") or data.get("data") or []
            for job in jobs:
                title = job.get("title") or job.get("name") or ""
                location = job.get("location") or job.get("city") or job.get("country") or ""
                url = job.get("url") or job.get("link") or job.get("applyUrl") or "https://higher.gs.com/campus"
                if has_year(title) and is_tech(title) and is_us(title, location):
                    results.append(
                        {
                            "company": "Goldman Sachs",
                            "title": title,
                            "location": location,
                            "url": url,
                        }
                    )
            if results or jobs:   # API worked, return even if empty
                return results
    except Exception as exc:
        print(f"[GS] JSON API attempt failed: {exc}", file=sys.stderr)

    # --- HTML fallback ---
    try:
        page_url = f"https://higher.gs.com/campus?search=2027&sort=RELEVANCE&page=1"
        resp = requests.get(page_url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # GS renders job cards — try common selectors
        for card in soup.select("[class*='job'], [class*='role'], [class*='position'], article, li"):
            title_el = card.find(["h2", "h3", "h4", "a"])
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            card_text = card.get_text(" ", strip=True)
            href = title_el.get("href") or card.find("a", href=True)
            if callable(getattr(href, "get", None)):
                href = href.get("href", "")
            url = href if isinstance(href, str) and href.startswith("http") else "https://higher.gs.com/campus"

            if has_year(title) and is_tech(title, card_text) and is_us(title, "", card_text):
                results.append(
                    {
                        "company": "Goldman Sachs",
                        "title": title,
                        "location": "United States",
                        "url": url,
                    }
                )
    except requests.RequestException as exc:
        print(f"[GS] HTML fallback failed: {exc}", file=sys.stderr)

    return results


# ── Output helpers ─────────────────────────────────────────────────────────────

def write_github_summary(jobs: list[dict]) -> None:
    """Write results to $GITHUB_STEP_SUMMARY for a rich Actions summary."""
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with open(summary_path, "w") as f:
        f.write(f"# 🎯 2027 Tech Intern Job Check — {now}\n\n")
        if not jobs:
            f.write("## ❌ No matching positions found today.\n")
            f.write("Checked BlackRock (Students & Graduates) and Goldman Sachs (Campus).\n")
        else:
            f.write(f"## ✅ {len(jobs)} matching position(s) found!\n\n")
            f.write("| Company | Title | Location | Link |\n")
            f.write("|---------|-------|----------|------|\n")
            for j in jobs:
                f.write(
                    f"| {j['company']} | {j['title']} | {j['location']} | [Apply]({j['url']}) |\n"
                )

    print(f"[Summary] Written to {summary_path}")


def write_json_artifact(jobs: list[dict]) -> None:
    """Persist results as a JSON file (uploaded as workflow artifact)."""
    out = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "jobs": jobs,
    }
    with open("jobs_found.json", "w") as f:
        json.dump(out, f, indent=2)
    print("[Output] jobs_found.json written.")


def print_console(jobs: list[dict]) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    print(f"\n{'='*60}")
    print(f"  2027 Tech Intern Checker — {now}")
    print(f"{'='*60}")
    if not jobs:
        print("  No matching positions found.")
    else:
        print(f"  🎉  {len(jobs)} position(s) found:\n")
        for j in jobs:
            print(f"  [{j['company']}] {j['title']}")
            print(f"    📍 {j['location']}")
            print(f"    🔗 {j['url']}\n")
    print("="*60)


def set_github_output(jobs: list[dict]) -> None:
    """Set GITHUB_OUTPUT so downstream steps can branch on found/not-found."""
    output_file = os.environ.get("GITHUB_OUTPUT")
    if not output_file:
        return
    found = "true" if jobs else "false"
    with open(output_file, "a") as f:
        f.write(f"jobs_found={found}\n")
        f.write(f"job_count={len(jobs)}\n")


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    print("[BlackRock] Fetching...")
    br_jobs = fetch_blackrock()
    print(f"[BlackRock] {len(br_jobs)} matching role(s) found.")

    print("[Goldman Sachs] Fetching...")
    gs_jobs = fetch_goldman()
    print(f"[Goldman Sachs] {len(gs_jobs)} matching role(s) found.")

    all_jobs = br_jobs + gs_jobs

    print_console(all_jobs)
    write_github_summary(all_jobs)
    write_json_artifact(all_jobs)
    set_github_output(all_jobs)

    # Exit code 0 always — we don't want the workflow to fail when nothing is found
    sys.exit(0)


if __name__ == "__main__":
    main()
