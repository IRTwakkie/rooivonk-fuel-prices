#!/usr/bin/env python3
"""Adds each new month's South African fuel prices to prices.json.

The Minister's statement on gov.za gives the change per product in cents per litre and the date it
takes effect (the first Wednesday of the month). The change is the same at the coast and inland, so
the new prices are last month's plus the change. Standard library only.

Exit code 1 (so GitHub emails the owner) when a statement can't be read, or when it is the first
Wednesday or later in the month and that month's prices are still missing.
"""
import datetime as dt
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

SEARCH = "https://www.gov.za/search?search_query=announces+adjustment+of+fuel+prices+effective&sort_by=gov_search_result_date_desc"
BASE = "https://www.gov.za"
FILE = Path(__file__).with_name("prices.json")
SAST = dt.timezone(dt.timedelta(hours=2))
MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}
PRODUCTS = {
    "petrol93": r"Petrol 93[^:]*:",
    "petrol95": r"Petrol 95[^:]*:",
    "diesel50": r"Diesel \(0\.005\s*% sulphur\)[^:]*:",
}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "rooivonk-fuel-prices/1.0 (+github.com/IRTwakkie/rooivonk-fuel-prices)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def text_of(page: str) -> str:
    page = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))


def effective_date(text: str):
    m = re.search(r"(?:with effect from|effective from)(?: Wednesday,?)?(?: the)? (\d{1,2})(?:st|nd|rd|th)?(?: of)? ([A-Za-z]+),? (\d{4})", text)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))


def change_rand(text: str, label: str):
    """The change for one product in rand (negative for a decrease), or None if not found."""
    m = re.search(label + r"(.{0,200}?)(?=\.\s|$)", text)
    if not m:
        return None
    s = m.group(1).lower()
    if "no change" in s or "unchanged" in s:
        return 0.0
    n = re.search(r"\(\s*([\d.,]+)\s*c/l\s*\)\s*(increase|decrease)", s)
    if not n:
        return None
    cents = float(n.group(1).replace(",", ""))
    return (cents if n.group(2) == "increase" else -cents) / 100.0


def first_wednesday(year: int, month: int) -> dt.date:
    d = dt.date(year, month, 1)
    return d + dt.timedelta(days=(2 - d.weekday()) % 7)


def main() -> int:
    data = json.loads(FILE.read_text())
    periods = data["periods"]
    last = max(periods, key=lambda p: p["effective"])
    last_date = dt.date.fromisoformat(last["effective"])

    links = []
    for href in re.findall(r'href="(/news/media-statements/[^"]*fuel-prices[^"]*)"', get(SEARCH)):
        if href not in links:
            links.append(href)

    found = []
    for href in links[:8]:
        url = BASE + href
        text = text_of(get(url))
        eff = effective_date(text)
        if eff is None or eff <= last_date:
            continue
        changes = {k: change_rand(text, rx) for k, rx in PRODUCTS.items()}
        if any(v is None for v in changes.values()):
            print(f"Could not read every product from {url}: {changes}", file=sys.stderr)
            return 1
        if any(abs(v) > 6 for v in changes.values()):
            print(f"Implausible change in {url}: {changes}", file=sys.stderr)
            return 1
        found.append((eff, url, changes))

    for eff, url, ch in sorted(found):
        prev = max(periods, key=lambda p: p["effective"])
        new = {"effective": eff.isoformat(), "statement": url}
        for zone in ("coast", "inland"):
            new[zone] = {k: round(prev[zone][k] + ch[k], 2) for k in PRODUCTS}
        periods.append(new)
        print(f"Added {eff}: {ch} (R/L) from {url}")

    today = dt.datetime.now(SAST).date()
    if found:
        data["updated"] = today.isoformat()
        FILE.write_text(json.dumps(data, indent=2) + "\n")
    else:
        print(f"No new statement after {last_date}.")

    due = first_wednesday(today.year, today.month)
    newest = dt.date.fromisoformat(max(periods, key=lambda p: p["effective"])["effective"])
    if today >= due and (newest.year, newest.month) < (today.year, today.month):
        print(f"Prices for {today:%B %Y} (due {due}) are still missing.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
