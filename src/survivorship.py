"""Survivorship-bias correction using 2021 full-store snapshots (Kaggle, gauthamp10):
  Google Play: gauthamp10/google-playstore-apps  (scraped 2021-06-15/16, 2.3M apps)
  App Store:   gauthamp10/apple-appstore-apps    (scraped ~Oct 2021, 1.2M apps)
Download: uvx --with six kaggle datasets download gauthamp10/<name> -p data/raw/kaggle/<dir> --unzip

Stages
  1. extract  golf-titled, non-game apps from each snapshot (snapshots have no descriptions,
              so the definition is title-based and applied identically to today's data)
  2. alive    check which snapshot apps are still listed today (iTunes Lookup / Play page);
              results cached in data/raw/kaggle/alive_{store}.json
  3. analyze  survival rates by release year; recall of our search-based discovery;
              same-age cohort comparison; survival-adjusted counts -> data/processed/survivorship_*.csv
              (adjustments are per store listing; the totals are then scaled by each year's ratio of
              unique apps to listings, so an app on both stores counts once — see unique_apps.py)

Run: uv run python src/survivorship.py [extract|alive|analyze|all]
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from google_play_scraper import app as gp_app
from google_play_scraper.exceptions import NotFoundError

sys.path.insert(0, str(Path(__file__).parent))
from collect_apps import (CLUB_FALSE_RE, CLUB_TITLE_RE, GOLF_RE, NOT_GOLF_RE,  # noqa: E402
                          android_rows, ios_rows, flag_club_apps, load, save)
from unique_apps import unique_apps  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
KAGGLE = ROOT / "data" / "raw" / "kaggle"
OUT = ROOT / "data" / "processed"
SNAP_DATE = {"android": pd.Timestamp("2021-06-15"), "ios": None}  # ios filled from data (max release)
PLAY_GAME_CATS = {"Action", "Adventure", "Arcade", "Board", "Card", "Casino", "Casual", "Educational",
                  "Music", "Puzzle", "Racing", "Role Playing", "Simulation", "Strategy", "Trivia", "Word"}
# Play's snapshot labels sports games and sports apps both "Sports"; catch obvious golf games by title.
GAME_TITLE_RE = re.compile(r"\bgame\b|clash|battle|rival|king|star|hero|mania|flick|shot ?3d|3d golf|"
                           r"golf (champion|tour|stars?|master|blitz|rush|clash|battle|world)|solitaire", re.I)


def golf_title_mask(title: pd.Series) -> pd.Series:
    t = title.fillna("")
    return t.str.contains(GOLF_RE) & ~t.str.contains(NOT_GOLF_RE) & ~t.str.contains(GAME_TITLE_RE)


def club_title_mask(title: pd.Series) -> pd.Series:
    t = title.fillna("")
    return t.str.contains(CLUB_TITLE_RE) & ~t.str.contains(CLUB_FALSE_RE)


# --- 1. extract -----------------------------------------------------------
def extract() -> pd.DataFrame:
    a = pd.read_csv(KAGGLE / "appstore_2021" / "appleAppData.csv",
                    usecols=["App_Name", "AppStore_Url", "Primary_Genre", "Released", "Developer", "Reviews"])
    a = a[golf_title_mask(a.App_Name) & (a.Primary_Genre != "Games")]
    ios = pd.DataFrame({
        "store": "ios", "app_id": a.AppStore_Url.str.extract(r"/id(\d+)")[0], "title": a.App_Name,
        "developer": a.Developer, "released": pd.to_datetime(a.Released, utc=True).dt.tz_localize(None),
        "snap_ratings": a.Reviews})
    p = pd.read_csv(KAGGLE / "playstore_2021" / "Google-Playstore.csv",
                    usecols=["App Name", "App Id", "Category", "Released", "Developer Id", "Rating Count"])
    p = p[golf_title_mask(p["App Name"]) & ~p.Category.isin(PLAY_GAME_CATS)]
    android = pd.DataFrame({
        "store": "android", "app_id": p["App Id"], "title": p["App Name"], "developer": p["Developer Id"],
        "released": pd.to_datetime(p.Released, format="%b %d, %Y", errors="coerce"),
        "snap_ratings": p["Rating Count"]})
    df = pd.concat([ios, android], ignore_index=True).dropna(subset=["app_id"])
    df["club_title"] = club_title_mask(df.title)
    df.to_csv(KAGGLE / "snapshot_golf.csv", index=False)
    print(df.groupby("store").size().to_string())
    return df


# --- 2. alive -------------------------------------------------------------
def check_alive(df: pd.DataFrame) -> None:
    # iOS: Lookup API accepts comma-separated ids
    path = KAGGLE / "alive_ios.json"
    alive = load(path)
    todo = [i for i in df[df.store == "ios"].app_id.astype(str) if i not in alive]
    for k in range(0, len(todo), 100):
        batch = todo[k:k + 100]
        r = requests.get("https://itunes.apple.com/lookup",
                         params={"id": ",".join(batch), "country": "us", "entity": "software"}, timeout=60)
        r.raise_for_status()
        found = {str(x["trackId"]): x for x in r.json().get("results", []) if "trackId" in x}
        for i in batch:
            alive[i] = found.get(i)  # None = no longer listed in the US store
        save(path, alive)
        print(f"[ios] {min(k + 100, len(todo))}/{len(todo)}")
        time.sleep(3)

    # Android: reuse today's crawl cache; fetch the rest
    path = KAGGLE / "alive_android.json"
    alive = load(path)
    today = load(ROOT / "data" / "raw" / "playstore" / "apps.json")
    todo = [i for i in df[df.store == "android"].app_id if i not in alive]
    for n, i in enumerate(todo):
        if i in today:
            alive[i] = today[i]
            continue
        try:
            a = gp_app(i, lang="en", country="us")
            for k in ("descriptionHTML", "screenshots", "comments"):
                a.pop(k, None)
            alive[i] = a
        except NotFoundError:
            alive[i] = None
        except Exception as e:  # noqa: BLE001 -- transient; leave unchecked for a rerun
            print(f"[android] error {i}: {e}")
        if n % 50 == 0:
            save(path, alive)
            print(f"[android] {n}/{len(todo)}")
        time.sleep(0.4)
    save(path, alive)


# --- 3. analyze -----------------------------------------------------------
TODAY = pd.Timestamp("2026-12-02")  # date of the current-store crawl


def analyze(snap: pd.DataFrame) -> None:
    snap = snap.copy()
    snap["app_id"] = snap.app_id.astype(str)
    alive = {s: load(KAGGLE / f"alive_{s}.json") for s in ("ios", "android")}
    snap["checked"] = [i in alive[s] for s, i in zip(snap.store, snap.app_id)]
    snap = snap[snap.checked & snap.released.notna()].copy()
    snap["released"] = pd.to_datetime(snap.released)
    snap["alive"] = [alive[s][i] is not None for s, i in zip(snap.store, snap.app_id)]
    snap_date = {"android": SNAP_DATE["android"], "ios": snap[snap.store == "ios"].released.max().normalize()}
    snap["year"] = snap.released.dt.year
    snap["age_at_snap"] = [(snap_date[s] - r).days / 365.25 for s, r in zip(snap.store, snap.released)]
    print("snapshot dates:", {k: str(v.date()) for k, v in snap_date.items()})

    # Full classification of the survivors (they have descriptions today)
    rows = ios_rows({i: alive["ios"][i] for i in snap[(snap.store == "ios") & snap.alive].app_id}) + \
        android_rows({i: alive["android"][i] for i in snap[(snap.store == "android") & snap.alive].app_id})
    surv = flag_club_apps(pd.DataFrame(rows))[["store", "app_id", "is_golf_gps"]]
    snap = snap.merge(surv, on=["store", "app_id"], how="left")

    # 1) survival 2021 -> today by store x release year x club
    s1 = (snap[snap.year >= 2012].groupby(["store", "club_title", "year"])
          .agg(n_2021=("alive", "size"), alive_today=("alive", "sum")).reset_index())
    s1["survival"] = s1.alive_today / s1.n_2021
    s1.to_csv(OUT / "survivorship_survival_by_year.csv", index=False)
    print("\n1) Share of 2021-listed golf apps still listed today")
    print(s1.pivot_table(index="year", columns=["store", "club_title"], values="survival").round(2).to_string())

    # annual hazard from apps <= 1 year old at the snapshot (closest to today's young cohorts)
    young = snap[snap.age_at_snap.between(0, 1)]
    hz = young.groupby(["store", "club_title"]).agg(n=("alive", "size"), alive=("alive", "sum"),
                                                    age=("age_at_snap", "mean")).reset_index()
    # survival is observed from the snapshot to today (the apps had already lived to their age at the snapshot)
    hz["years_observed"] = [(TODAY - snap_date[s]).days / 365.25 for s in hz.store]
    hz["survival"] = hz.alive / hz.n
    hz["annual_hazard"] = 1 - hz.survival ** (1 / hz.years_observed)
    print("\nannual removal rate (young 2021 apps):"); print(hz.round(3).to_string(index=False))

    # 2) recall of our search-based discovery
    today_all = pd.read_csv(OUT / "apps_all.csv", dtype={"app_id": str}, parse_dates=["released"])
    found = set(zip(today_all.store, today_all.app_id))
    snap["found_by_search"] = [(s, i) in found for s, i in zip(snap.store, snap.app_id)]
    a = snap[snap.alive]
    rec = a.groupby(["store", "club_title"]).found_by_search.mean().rename("recall_golf_title")
    rec_gps = a[a.is_golf_gps == True].groupby(["store", "club_title"]).found_by_search.mean().rename("recall_golf_gps")  # noqa: E712
    rec = pd.concat([rec, rec_gps], axis=1).reset_index()
    print("\n2) Share of still-listed 2021 golf apps that our search found"); print(rec.round(2).to_string(index=False))

    # 3) same-age comparison: golf-titled non-game apps < 1 year old, 2021 snapshot vs. today
    t = today_all.copy()
    game = t.genre.fillna("").str.contains("Game") | t.genre.fillna("").isin(PLAY_GAME_CATS)
    t = t[golf_title_mask(t.title) & ~game]
    t["club_title"] = club_title_mask(t.title)
    t["age"] = (TODAY - t.released).dt.days / 365.25
    out = []
    for (s, c), r in rec.set_index(["store", "club_title"]).iterrows():
        then = ((snap.store == s) & (snap.club_title == c) & snap.age_at_snap.between(0, 1)).sum()
        now = ((t.store == s) & (t.club_title == c) & t.age.between(0, 1)).sum()
        out.append({"store": s, "club_title": c, "apps_lt_1yr_2021": then, "apps_lt_1yr_today_found": now,
                    "recall": r.recall_golf_title, "apps_lt_1yr_today_est": now / r.recall_golf_title})
    same_age = pd.DataFrame(out)
    same_age["ratio_today_vs_2021"] = same_age.apps_lt_1yr_today_est / same_age.apps_lt_1yr_2021
    same_age.to_csv(OUT / "survivorship_same_age.csv", index=False)
    print("\n3) Same-age comparison (apps under 1 year old at each snapshot)"); print(same_age.round(2).to_string(index=False))

    # 4) survival-adjusted release counts for the analysis population (apps.csv)
    g = pd.read_csv(OUT / "apps.csv", dtype={"app_id": str}, parse_dates=["released"])
    g = g[g.released.notna() & (g.released <= TODAY)]
    g["year"] = g.released.dt.year
    cnt = g.groupby(["store", "is_club_app", "year"]).size().rename("observed").reset_index()
    h = hz.set_index(["store", "club_title"]).annual_hazard
    r = rec.set_index(["store", "club_title"]).recall_golf_gps.fillna(rec.set_index(["store", "club_title"]).recall_golf_title)
    mid_age = (TODAY - pd.to_datetime(cnt.year.astype(str) + "-07-01")).dt.days / 365.25
    mid_age = mid_age.where(cnt.year < TODAY.year, (TODAY - pd.Timestamp(f"{TODAY.year}-01-01")).days / 365.25 / 2)
    key = list(zip(cnt.store, cnt.is_club_app))
    cnt["survival_est"] = [(1 - h[k]) ** a for k, a in zip(key, mid_age)]
    cnt["recall"] = [r[k] for k in key]
    cnt["adjusted"] = cnt.observed / cnt.survival_est / cnt.recall
    cnt.to_csv(OUT / "survivorship_adjusted_counts.csv", index=False)
    print("\n4) Golf GPS apps per year: observed vs. adjusted for removals and search recall (listings)")
    print(cnt[cnt.year >= 2015].pivot_table(index="year", columns="is_club_app", values=["observed", "adjusted"],
                                            aggfunc="sum").round(0).to_string())

    # same, as unique apps: scale each year's listing total by its unique-apps / listings ratio
    u = unique_apps(g)
    u["year"] = u.released.dt.year
    uniq = u.groupby(["is_club_app", "year"]).size().rename("unique_observed")
    tot = cnt.groupby(["is_club_app", "year"])[["observed", "adjusted"]].sum().join(uniq)
    tot["unique_adjusted"] = tot.adjusted * tot.unique_observed / tot.observed
    tot.reset_index().to_csv(OUT / "survivorship_adjusted_unique.csv", index=False)
    print("\n5) Same, unique apps (an app on both stores counts once)")
    print(tot.reset_index().query("year >= 2015").pivot_table(index="year", columns="is_club_app",
          values=["unique_observed", "unique_adjusted"]).round(0).to_string())


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("extract", "all"):
        snap = extract()
    else:
        snap = pd.read_csv(KAGGLE / "snapshot_golf.csv", dtype={"app_id": str})
    if stage in ("alive", "all"):
        check_alive(snap)
    if stage in ("analyze", "all"):
        analyze(snap)
