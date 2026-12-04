"""Dataset A: inventory of golf apps on the US App Store and Google Play.

Discovery strategy
  iOS     iTunes Search API over many search terms (200 results/query)
          + every app from each seller that has a golf app (Lookup API)
  Android google-play-scraper search over the same terms (~13 results/query)
          + Play search for each iOS golf app's name (cross-store matching)
          + snowball through "similar apps" links on Play detail pages (2 hops)

Raw responses are cached in data/raw/ so reruns are cheap and resumable.
Output: data/processed/apps.csv = golf GPS apps only (apps_all.csv keeps every listing found);
one row per store listing, all release years;
filter to 2020+ at analysis time so older incumbents stay in the "popular" set).

Run: uv run python src/collect_apps.py [--hops 0]   (cached; reruns only fetch what is missing)
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pandas as pd
import requests
from google_play_scraper import app as gp_app
from google_play_scraper import search as gp_search
from google_play_scraper.exceptions import NotFoundError

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
COUNTRY, LANG = "us", "en"
SLEEP = 0.4
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US"}

SEARCH_TERMS = [
    "golf gps", "golf gps free", "golf gps app", "golf rangefinder", "golf range finder",
    "golf yardage", "golf yardage book", "golf distance", "golf distance finder",
    "golf course gps", "golf course map", "golf caddie", "golf caddy", "ai golf caddie",
    "golf scorecard", "golf score tracker", "golf stats", "golf shot tracker",
    "golf shot tracking", "golf handicap", "golf handicap tracker", "golf round tracker",
    "golf app", "golf watch", "golf apple watch", "golf gps watch", "golf club distances",
    "golf strokes gained", "golf flyover", "golf green reading", "golf slope",
    "golf tracker", "golf sensor", "golf launch monitor", "golf swing analyzer",
    "golf game tracker", "golf companion", "golf assistant", "golf course finder",
    "golf yardages", "golf laser", "golf hole map", "golf gps rangefinder",
]

# --- classification -------------------------------------------------------
GOLF_RE = re.compile(r"\bgolf", re.I)
NOT_GOLF_RE = re.compile(r"disc golf|frisbee|mini ?golf|minigolf|putt[- ]putt|crazy golf|golf cart rental|volkswagen|vw golf", re.I)
GPS_RE = re.compile(
    r"\bgps\b|yardage|range ?finder|distance|course map|flyover|hole map|caddie|caddy|"
    r"front,? (middle|center),? (and )?back|\bf/m/b\b|shot track", re.I)
# Strong GPS evidence for the is_golf_gps definition ("distance"/"caddie" alone is too loose:
# it matches swing analyzers and chat-bot caddies).
GPS_STRONG_RE = re.compile(
    r"\bgps\b|yardages?\b|range ?finder|course maps?|flyover|hole maps?|"
    r"front,? (middle|center),? (and )?back|distances? to (the )?(green|pin|hole|flag|hazard|front|back|middle)|"
    r"yards to", re.I)
# Titles that signal a non-GPS product (training, swing, tracer, betting...) unless the title also says GPS.
NON_GPS_TITLE_RE = re.compile(
    r"swing|putt|tracer|drill|lesson|train|coach|tempo|launch|simulat|fitness|workout|bet|wager|fantasy|tips?\b",
    re.I)
GPS_TITLE_RE = re.compile(r"gps|range ?finder|yardage|caddie|caddy|course map|distance", re.I)
# Tee-time booking, tournament/media and association apps: golf apps, but not GPS products.
BOOKING_EVENT_RE = re.compile(
    r"tee ?times?|tournament|championship|\bmasters\b|\bpga\b|\blpga\b|ryder cup|\bopen\b|"
    r"\busga\b|golf channel|golf digest|news|tv\b", re.I)
# Known hardware brands/products -> hardware type. Matched against title + developer only
# (descriptions mention competitors too often). Watch apps for phone-native GPS are NOT hardware.
#   on_course  = GPS/rangefinder/shot-tracking devices used during a round (the user's competitors)
#   range_sim  = launch monitors, simulators, range tech
#   swing      = swing/wrist sensors
HW_BRANDS = {
    "arccos": (r"arccos", "on_course"), "garmin": (r"garmin", "on_course"),
    "shot scope": (r"shot ?scope", "on_course"), "bushnell": (r"bushnell", "on_course"),
    "tag heuer": (r"tag ?heuer", "on_course"), "voice caddie": (r"voice ?caddie", "on_course"),
    "golfbuddy": (r"golf ?buddy", "on_course"), "skycaddie": (r"sky ?caddie|skygolf", "on_course"),
    "precision pro": (r"precision ?pro", "on_course"), "blue tees": (r"blue ?tees", "on_course"),
    "callaway": (r"callaway", "on_course"), "upro": (r"\bupro\b", "on_course"),
    "tectectec": (r"tectectec", "on_course"), "izzo": (r"\bizzo\b", "on_course"),
    "nikon": (r"nikon", "on_course"), "mobitee": (r"mobitee", "on_course"),
    "motocaddy": (r"motocaddy", "on_course"),
    "trackman": (r"trackman", "range_sim"), "toptracer": (r"toptracer", "range_sim"),
    "rapsodo": (r"rapsodo", "range_sim"), "flightscope": (r"flightscope|\bmevo\b", "range_sim"),
    "skytrak": (r"skytrak", "range_sim"), "full swing": (r"full ?swing", "range_sim"),
    "foresight": (r"foresight", "range_sim"), "golfzon": (r"golfzon", "range_sim"),
    "uneekor": (r"uneekor", "range_sim"), "square golf": (r"square ?golf", "range_sim"),
    "swing caddie": (r"swing ?caddie", "range_sim"),
    "zepp": (r"\bzepp\b", "swing"), "hackmotion": (r"hackmotion", "swing"), "blast": (r"blast golf|win reality", "swing"),
}
HW_BRAND_RES = {k: (re.compile(p, re.I), t) for k, (p, t) in HW_BRANDS.items()}
# Description cues that an app needs a device; used as a hint for manual review.
HW_HINT_RE = re.compile(
    r"(requires?|compatible with|pair(ed|ing)? (with|your)|connect(ed|s)? (to|with) (your|the))"
    r".{0,60}(sensor|tag|device|rangefinder|launch monitor|tracker|hardware|bluetooth)", re.I)


def classify(title: str, developer: str, description: str, is_game: bool) -> dict:
    text = f"{title}\n{description}"
    head = f"{title} {developer}"
    brand, hw_type = next(((k, t) for k, (r, t) in HW_BRAND_RES.items() if r.search(head)), (None, None))
    is_golf = bool(GOLF_RE.search(text)) and not NOT_GOLF_RE.search(title) and not is_game
    # golf_focused: golf is the app's purpose, not just mentioned (drops Hilton, OBD tools, generic GPS)
    golf_focused = is_golf and bool(GOLF_RE.search(head) or brand)
    booking_event = bool(BOOKING_EVENT_RE.search(head))
    return {
        "is_golf": is_golf,
        "golf_focused": golf_focused,
        "is_gps": bool(GPS_RE.search(text)),
        # the core population for the market count: golf-focused GPS/caddie apps
        "is_golf_gps": (golf_focused and bool(GPS_STRONG_RE.search(text)) and not booking_event
                        and hw_type in (None, "on_course")
                        and not (NON_GPS_TITLE_RE.search(title) and not GPS_TITLE_RE.search(title))),
        "booking_or_event": booking_event,
        "hardware_brand": brand,
        "hardware_type": hw_type,
        "hardware_hint": bool(HW_HINT_RE.search(description or "")),
    }


def ios_is_game(r: dict) -> bool:
    """A game by its primary category only. Many golf course and GPS apps list Games as a second category;
    the 2021 snapshot (survivorship.py) also only has the primary genre."""
    return r.get("primaryGenreName") == "Games"


# --- cache helpers --------------------------------------------------------
def load(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def save(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj))
    tmp.replace(path)


def get_json(url: str, params: dict, tries: int = 4) -> dict:
    for i in range(tries):
        r = requests.get(url, params=params, headers=HEADERS, timeout=30)
        if r.status_code == 200:
            return r.json()
        time.sleep(2 ** (i + 1))  # 403/429 from Apple = rate limited
    r.raise_for_status()
    return {}


# --- iOS ------------------------------------------------------------------
def collect_ios() -> dict:
    path = RAW / "appstore" / "apps.json"
    apps = load(path)
    done_terms = set(apps.pop("_done_terms", []))
    done_sellers = set(apps.pop("_done_sellers", []))

    def checkpoint():
        save(path, {**apps, "_done_terms": sorted(done_terms), "_done_sellers": sorted(done_sellers)})

    for term in SEARCH_TERMS:
        if term in done_terms:
            continue
        d = get_json("https://itunes.apple.com/search",
                     {"term": term, "entity": "software", "country": COUNTRY, "limit": 200})
        for r in d.get("results", []):
            apps.setdefault(str(r["trackId"]), r)
        done_terms.add(term)
        print(f"[ios] {term!r}: {d.get('resultCount', 0)} results, {len(apps)} total")
        checkpoint()
        time.sleep(SLEEP * 5)  # Apple allows ~20 req/min

    def ios_is_golf(r):
        return classify(r.get("trackName", ""), r.get("sellerName", ""), r.get("description", ""),
                        ios_is_game(r))["is_golf"]

    sellers = {str(r["artistId"]) for r in apps.values() if ios_is_golf(r)}
    for sid in sorted(sellers - done_sellers):
        d = get_json("https://itunes.apple.com/lookup",
                     {"id": sid, "entity": "software", "country": COUNTRY, "limit": 200})
        for r in d.get("results", []):
            if r.get("wrapperType") == "software":
                apps.setdefault(str(r["trackId"]), r)
        done_sellers.add(sid)
        if len(done_sellers) % 25 == 0:
            print(f"[ios] sellers {len(done_sellers)}/{len(sellers)}, {len(apps)} apps")
            checkpoint()
        time.sleep(SLEEP * 5)
    checkpoint()
    return apps


def ios_rows(apps: dict) -> list[dict]:
    rows = []
    for tid, r in apps.items():
        if tid.startswith("_"):
            continue
        c = classify(r.get("trackName", ""), r.get("sellerName", ""), r.get("description", ""),
                     ios_is_game(r))
        rows.append({
            "store": "ios", "app_id": tid, "bundle_id": r.get("bundleId"),
            "title": r.get("trackName"), "developer": r.get("sellerName"),
            "developer_id": str(r.get("artistId")),
            "released": pd.to_datetime(r.get("releaseDate"), utc=True).date() if r.get("releaseDate") else None,
            "last_updated": pd.to_datetime(r.get("currentVersionReleaseDate"), utc=True).date()
            if r.get("currentVersionReleaseDate") else None,
            "rating": r.get("averageUserRating"), "rating_count": r.get("userRatingCount"),
            "installs": None, "price": r.get("price"), "genre": r.get("primaryGenreName"),
            "url": r.get("trackViewUrl"), **c,
        })
    return rows


# --- Android --------------------------------------------------------------
def play_similar_ids(app_id: str) -> set[str]:
    url = f"https://play.google.com/store/apps/details?id={app_id}&hl={LANG}&gl={COUNTRY}"
    try:
        t = requests.get(url, headers=HEADERS, timeout=30).text
    except requests.RequestException:
        return set()
    return set(re.findall(r"/store/apps/details\?id=([\w.]+)", t)) - {app_id}


def collect_android(ios_apps: dict, hops: int = 2) -> dict:
    path = RAW / "playstore" / "apps.json"
    apps = load(path)
    state = apps.pop("_state", {"done_queries": [], "expanded": [], "missing": []})
    done_q, expanded, missing = set(state["done_queries"]), set(state["expanded"]), set(state["missing"])

    def checkpoint():
        save(path, {**apps, "_state": {"done_queries": sorted(done_q), "expanded": sorted(expanded),
                                        "missing": sorted(missing)}})

    def fetch(app_id: str):
        if app_id in apps or app_id in missing:
            return
        try:
            a = gp_app(app_id, lang=LANG, country=COUNTRY)
            a.pop("descriptionHTML", None); a.pop("screenshots", None); a.pop("comments", None)
            apps[app_id] = a
        except NotFoundError:
            missing.add(app_id)
        except Exception as e:  # noqa: BLE001 -- transient scrape errors; retry next run
            print(f"[android] error {app_id}: {e}")
        time.sleep(SLEEP)

    def android_is_golf(a):
        return classify(a.get("title", ""), a.get("developer", ""), a.get("description", ""),
                        str(a.get("genreId", "")).startswith("GAME"))["is_golf"]

    # 1) search terms + 2) iOS golf app names
    ios_names = sorted({re.split(r"[:\-–|]", r["trackName"])[0].strip()
                        for k, r in ios_apps.items() if not k.startswith("_")
                        and classify(r.get("trackName", ""), r.get("sellerName", ""),
                                     r.get("description", ""), ios_is_game(r))["is_golf"]})
    queries = SEARCH_TERMS + [n for n in ios_names if n]
    for i, q in enumerate(queries):
        if q in done_q:
            continue
        try:
            hits = gp_search(q, lang=LANG, country=COUNTRY, n_hits=30)
        except TypeError:  # library bug on zero results
            done_q.add(q)
            continue
        except Exception as e:  # noqa: BLE001
            print(f"[android] search error {q!r}: {e}")
            continue
        for h in hits:
            if h.get("appId"):
                fetch(h["appId"])
        done_q.add(q)
        if i % 20 == 0:
            print(f"[android] query {i}/{len(queries)} {q!r}: {len(apps)} apps")
            checkpoint()
        time.sleep(SLEEP)
    checkpoint()

    # 3) snowball via similar-app links, 2 hops from golf apps
    for hop in range(1, hops + 1):
        frontier = [k for k, a in apps.items() if k not in expanded and android_is_golf(a)]
        print(f"[android] snowball hop {hop}: expanding {len(frontier)} golf apps")
        for j, k in enumerate(frontier):
            for sid in play_similar_ids(k):
                fetch(sid)
            expanded.add(k)
            if j % 25 == 0:
                checkpoint()
            time.sleep(SLEEP)
        checkpoint()
    return apps


def android_rows(apps: dict) -> list[dict]:
    rows = []
    for k, a in apps.items():
        if k.startswith("_"):
            continue
        c = classify(a.get("title", ""), a.get("developer", ""), a.get("description", ""),
                     str(a.get("genreId", "")).startswith("GAME"))
        rel = pd.to_datetime(a.get("released"), format="%b %d, %Y", errors="coerce")
        upd = pd.to_datetime(a.get("updated"), unit="s", errors="coerce") if a.get("updated") else pd.NaT
        rows.append({
            "store": "android", "app_id": k, "bundle_id": k,
            "title": a.get("title"), "developer": a.get("developer"),
            "developer_id": a.get("developerId"),
            "released": rel.date() if pd.notna(rel) else None,
            "last_updated": upd.date() if pd.notna(upd) else None,
            "rating": a.get("score"), "rating_count": a.get("ratings"),
            "installs": a.get("realInstalls"), "price": a.get("price"), "genre": a.get("genre"),
            "url": a.get("url"), **c,
        })
    return rows


# Single-course / club apps (often white-label, e.g. Gallus Golf publishes hundreds).
CLUB_TITLE_RE = re.compile(
    r"golf (club|course|links|resort|center|centre|park|cc)\b|country club|\bg ?& ?cc\b|\bcc\b|"
    r"golf (and|&) country|\b(city|county|municipal|parks?|recreation) golf|golf (parks?|courses)\b|"
    r"\bresort\b|\blinks\b|\bclub$|\bcourse$|^city of|\bgolfclub\b|\bgolfpark\b|golfklubb?\b|golfbana", re.I)
# Club-equipment phrases that contain "golf club" but are products, not venues.
CLUB_FALSE_RE = re.compile(r"golf club (gapper|distance|fitting|finder|tracker|selector|yardage)", re.I)
# Generic product wording: a vendor's own consumer app, not a white-label club app.
PRODUCT_TITLE_RE = re.compile(r"\bgps\b|caddie|caddy|range ?finder|scorecard|tracker|play,? earn|stats", re.I)
VENDOR_MIN_APPS = 5


def flag_club_apps(df: pd.DataFrame) -> pd.DataFrame:
    """Adds is_club_app and white_label_vendor (developer with >= VENDOR_MIN_APPS golf GPS apps in a store)."""
    gps = df[df.is_golf_gps]
    n = gps.groupby(["store", "developer"]).size()
    vendors = {k for k, v in n.items() if v >= VENDOR_MIN_APPS}
    df["white_label_vendor"] = [(s, d) in vendors for s, d in zip(df.store, df.developer)]
    title = df.title.fillna("")
    club_title = title.str.contains(CLUB_TITLE_RE) & ~title.str.contains(CLUB_FALSE_RE)
    vendor_club = df.white_label_vendor & ~title.str.contains(PRODUCT_TITLE_RE)
    df["is_club_app"] = df.is_golf_gps & (club_title | vendor_club)
    return df


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--hops", type=int, default=2, help="similar-app snowball hops on Play (0 = skip)")
    args = ap.parse_args()
    ios = collect_ios()
    android = collect_android(ios, hops=args.hops)
    df = flag_club_apps(pd.DataFrame(ios_rows(ios) + android_rows(android)))
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "apps_all.csv", index=False)  # everything discovered, incl. non-golf
    golf = df[df.is_golf].sort_values(["store", "rating_count"], ascending=[True, False])
    golf[golf.is_golf_gps].to_csv(OUT / "apps.csv", index=False)  # analysis population
    print(f"\nDiscovered {len(df)} listings; {len(golf)} golf "
          f"({(golf.store == 'ios').sum()} iOS, {(golf.store == 'android').sum()} Android); "
          f"{golf.is_golf_gps.sum()} golf GPS apps ({golf.is_club_app.sum()} club apps); {golf.hardware_brand.notna().sum()} hardware-brand.")


if __name__ == "__main__":
    main()
