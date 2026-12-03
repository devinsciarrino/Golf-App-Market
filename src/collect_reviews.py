"""Dataset B: customer reviews for the most popular golf GPS / companion apps (US).

App selection: config/review_apps.csv if present (curated: phone_only / hardware /
new_entrant_2025plus groups). Otherwise from data/processed/apps.csv, per store:
  top TOP_N golf apps that are GPS-related or hardware companions, by rating count
  + top TOP_HW hardware-brand apps, so hardware vs. phone-only is comparable.
  Override with --ids to pass explicit app ids.

Sources
  Android google-play-scraper reviews(), newest first, paged until SINCE.
  iOS     public RSS customer-review feed (XML): max 10 pages x 50 = 500 most
          recent reviews per app per country. The feed is flaky (intermittently
          returns empty pages), so every page is retried with backoff.

Raw reviews are cached per app in data/raw/{store}/reviews/<id>.jsonl.
Output: data/processed/reviews.parquet

Run: uv run python src/collect_reviews.py [--since 2020-01-01] [--top 15] [--top-hw 8]
"""

from __future__ import annotations

import argparse
import json
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from google_play_scraper import Sort
from google_play_scraper import reviews as gp_reviews

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
COUNTRY, LANG = "us", "en"
NS = {"a": "http://www.w3.org/2005/Atom", "im": "http://itunes.apple.com/rss"}


APP_LIST = ROOT / "config" / "review_apps.csv"


def select_apps(top: int, top_hw: int) -> pd.DataFrame:
    if APP_LIST.exists():  # curated list (edit by hand); columns: group, store, app_id, title, ...
        return pd.read_csv(APP_LIST, dtype={"app_id": str})
    df = pd.read_csv(OUT / "apps.csv", dtype={"app_id": str})
    df = df[df.is_golf & (df.is_gps | df.hardware_brand.notna())]
    picks = []
    for _, g in df.groupby("store"):
        g = g.sort_values("rating_count", ascending=False)
        picks += [g.head(top), g[g.hardware_brand.notna()].head(top_hw)]
    return pd.concat(picks).drop_duplicates(["store", "app_id"])


# --- Android --------------------------------------------------------------
def android_reviews(app_id: str, since: datetime) -> list[dict]:
    out, token = [], None
    while True:
        for attempt in range(4):
            try:
                batch, token = gp_reviews(app_id, lang=LANG, country=COUNTRY, sort=Sort.NEWEST,
                                          count=200, continuation_token=token)
                break
            except Exception as e:  # noqa: BLE001 -- transient scrape errors
                print(f"  retry {attempt + 1}: {e}")
                time.sleep(5 * (attempt + 1))
        else:
            print("  giving up; keeping what we have")
            break
        for r in batch:
            out.append({
                "review_id": r["reviewId"], "date": r["at"].isoformat(), "rating": r["score"],
                "title": None, "text": r["content"], "version": r.get("reviewCreatedVersion"),
                "thumbs_up": r.get("thumbsUpCount"), "reply": r.get("replyContent"),
            })
        if not batch or not token or batch[-1]["at"] < since.replace(tzinfo=None):
            break
        time.sleep(0.5)
    return [r for r in out if r["date"] >= since.replace(tzinfo=None).isoformat()]


# --- iOS ------------------------------------------------------------------
def ios_page(app_id: str, page: int, tries: int = 6) -> list[dict] | None:
    """Return the reviews on one page, [] if the feed has ended, or None if Apple never answered."""
    url = f"https://itunes.apple.com/{COUNTRY}/rss/customerreviews/page={page}/id={app_id}/sortby=mostrecent/xml"
    for attempt in range(tries):
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            root = ET.fromstring(r.content)
        except (requests.RequestException, ET.ParseError):
            root = None
        if root is not None:
            entries = [e for e in root.findall("a:entry", NS) if e.find("im:rating", NS) is not None]
            if entries:
                return [{
                    "review_id": e.findtext("a:id", namespaces=NS),
                    "date": e.findtext("a:updated", namespaces=NS),
                    "rating": int(e.findtext("im:rating", namespaces=NS)),
                    "title": e.findtext("a:title", namespaces=NS),
                    "text": next((c.text for c in e.findall("a:content", NS) if c.get("type") == "text"), None),
                    "version": e.findtext("im:version", namespaces=NS),
                    "thumbs_up": int(e.findtext("im:voteSum", default="0", namespaces=NS) or 0),
                    "reply": None,
                } for e in entries]
        time.sleep(3 * (attempt + 1))
    # Apple answers but with no entries: past page 1 that is the real end of the feed
    # (verified: reruns end on the same page every time). Page 1 empty = maybe flaky.
    return [] if root is not None and page > 1 else None


def ios_reviews(app_id: str, since: datetime) -> tuple[list[dict], bool]:
    out, complete = [], True
    for page in range(1, 11):
        rows = ios_page(app_id, page)
        if rows is None:
            print(f"  page {page}: no response after retries")
            complete = False
            break
        if not rows:
            break
        out += rows
        if pd.to_datetime(rows[-1]["date"], utc=True) < since:
            break
        time.sleep(1.5)
    return [r for r in out if pd.to_datetime(r["date"], utc=True) >= since], complete


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2020-01-01")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--top-hw", type=int, default=8)
    ap.add_argument("--refresh", action="store_true", help="re-download apps already cached")
    args = ap.parse_args()
    since = datetime.fromisoformat(args.since).replace(tzinfo=timezone.utc)

    apps = select_apps(args.top, args.top_hw)
    print(f"Collecting reviews for {len(apps)} apps since {args.since}")
    frames = []
    for app in apps.itertuples():
        cache = RAW / ("appstore" if app.store == "ios" else "playstore") / "reviews" / f"{app.app_id}.jsonl"
        if args.refresh or not cache.exists():
            print(f"[{app.store}] {app.title} ({app.rating_count:,.0f} ratings)")
            if app.store == "android":
                rows, complete = android_reviews(app.app_id, since), True
            else:
                rows, complete = ios_reviews(str(app.app_id), since)
            if complete:  # incomplete iOS pulls aren't cached, so the next run retries them
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text("".join(json.dumps(r) + "\n" for r in rows))
            print(f"  -> {len(rows)} reviews{'' if complete else ' (INCOMPLETE, not cached)'}")
        else:
            rows = [json.loads(l) for l in cache.read_text().splitlines()]
        d = pd.DataFrame(rows)
        if d.empty:
            continue
        d.insert(0, "store", app.store)
        d.insert(1, "app_id", str(app.app_id))
        d.insert(2, "app", app.title)
        d["hardware_brand"] = app.hardware_brand
        d["group"] = getattr(app, "group", None)
        frames.append(d)

    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"], utc=True, format="ISO8601")
    df["country"] = COUNTRY
    df.to_parquet(OUT / "reviews.parquet", index=False)
    print(f"\nSaved {len(df):,} reviews -> data/processed/reviews.parquet")
    print(df.groupby(["store", "app"]).size().sort_values(ascending=False).to_string())


if __name__ == "__main__":
    main()
