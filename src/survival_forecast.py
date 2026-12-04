"""How many of the 2025-26 golf GPS apps will survive? A forecast from what happened to young apps in 2021.

1. Training: golf-titled, non-game, non-club apps that were 0-23 months old in the 2021 Kaggle snapshots.
   Early signals at snapshot time: has any ratings; updated 30+ days after launch.
   Outcome: still listed in the US store in Dec 2026 (alive_*.json from survivorship.py), about 5 years later.
2. Today's cohort: unique independent golf GPS apps first released Jan 2025 - Nov 2026 (an app on both
   stores counts once; unique_apps.py), same signals measured at the Dec 2 2026 crawl. Apps with an iOS
   listing use its update dates; ratings are summed across both stores.
3. Forecast: apply each signal group's 2021 -> 2026 survival rate to today's cohort.

The signals predict survival; they don't cause it. Updates and delisting both reflect whether the developer is
still invested (Apple delists apps when the $99/yr membership lapses; both stores purge or hide long-unupdated
apps), so a missing update marks an app whose developer has likely moved on.

Caveats: the 2021 definition is title-based ("golf" in the title), today's is golf GPS; and AI-built apps
may be abandoned faster than 2021 apps, so the forecast is likely an upper bound.

Outputs: figures/eda/survival_forecast.png, data/processed/survival_forecast.csv,
         data/processed/new_entrant_health.csv
Run: uv run python src/survival_forecast.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import flow_theme as ft  # noqa: E402
from eda_reviews import FIG, OUT, PHONE  # noqa: E402
from survivorship import KAGGLE, club_title_mask, golf_title_mask  # noqa: E402
from unique_apps import load_unique  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TODAY = pd.Timestamp("2026-12-02")
MAX_AGE_DAYS = 700
MIN_AGE_DAYS = 90  # younger apps cannot show "updated after launch" yet
GROUPS = ["Ratings + updated", "Updated, no ratings", "Ratings, never updated", "No ratings, never updated"]


def group(has_ratings: pd.Series, updated: pd.Series) -> pd.Series:
    return pd.Series(
        [GROUPS[0] if r and u else GROUPS[1] if u else GROUPS[2] if r else GROUPS[3]
         for r, u in zip(has_ratings, updated)], index=has_ratings.index)


def training() -> pd.DataFrame:
    a = pd.read_csv(KAGGLE / "appstore_2021" / "appleAppData.csv",
                    usecols=["App_Name", "AppStore_Url", "Primary_Genre", "Released", "Updated", "Reviews"])
    a = a[golf_title_mask(a.App_Name) & (a.Primary_Genre != "Games")]
    ios = pd.DataFrame({"store": "ios", "app_id": a.AppStore_Url.str.extract(r"/id(\d+)")[0], "title": a.App_Name,
                        "released": pd.to_datetime(a.Released, utc=True).dt.tz_localize(None),
                        "updated": pd.to_datetime(a.Updated, utc=True).dt.tz_localize(None),
                        "ratings": a.Reviews.fillna(0)})
    ios["snap"] = ios.released.max()
    p = pd.read_csv(KAGGLE / "playstore_2021" / "Google-Playstore.csv",
                    usecols=["App Name", "App Id", "Category", "Released", "Last Updated", "Rating Count"])
    p = p[golf_title_mask(p["App Name"])]
    andr = pd.DataFrame({"store": "android", "app_id": p["App Id"], "title": p["App Name"],
                         "released": pd.to_datetime(p.Released, format="%b %d, %Y", errors="coerce"),
                         "updated": pd.to_datetime(p["Last Updated"], format="%b %d, %Y", errors="coerce"),
                         "ratings": p["Rating Count"].fillna(0)})
    andr["snap"] = pd.Timestamp("2021-06-15")
    df = pd.concat([ios, andr], ignore_index=True).dropna(subset=["app_id", "released", "updated"])
    snap = pd.read_csv(KAGGLE / "snapshot_golf.csv", dtype={"app_id": str})  # survivorship.py's game filter
    df = df[df.app_id.astype(str).isin(set(snap.app_id))]
    df = df[~club_title_mask(df.title)]
    df["age"] = (df.snap - df.released).dt.days
    df = df[(df.age >= 0) & (df.age <= MAX_AGE_DAYS)]
    alive = {s: json.loads((KAGGLE / f"alive_{s}.json").read_text()) for s in ("ios", "android")}
    df["alive"] = [alive[s].get(str(i)) is not None for s, i in zip(df.store, df.app_id)]
    df = df[[str(i) in alive[s] for s, i in zip(df.store, df.app_id)]]  # checked only
    df["group"] = group(df.ratings > 0, (df.updated - df.released).dt.days >= 30)
    return df


def today() -> pd.DataFrame:
    """One row per unique app. store = the listing the forecast uses: iOS when the app has one (it carries the
    update signal), otherwise Android (ratings only)."""
    a = load_unique()
    a = a[~a.is_club_app.astype(bool)].copy()
    a = a[(a.released >= "2025-01-01") & (a.released < "2026-12-01")]
    a["app_id"] = a.app_key
    a["store"] = a.ios_released.notna().map({True: "ios", False: "android"})
    a["age"] = (TODAY - a.released).dt.days
    a["days_since_update"] = (TODAY - a.ios_last_updated).dt.days
    a["group"] = group(a.ratings > 0, (a.ios_last_updated - a.ios_released).dt.days >= 30)
    return a


def fig(rates: pd.DataFrame, now: pd.DataFrame, expected: float, n_all: int, n_young: int) -> None:
    fig, h, left = ft.hbars(GROUPS, [("", rates.survival, PHONE)], xmax=1.0, row_px=58,
                            label_texts=[[f"{rates.survival[g]:.0%} survived  n={rates.n[g]}   ·   "
                                          f"today: {now.get(g, 0)} new apps" for g in GROUPS]])
    fig.update_xaxes(range=[0, 1.0], tickvals=[0, 0.25, 0.5, 0.75, 1])
    ft.frame(fig, f"About {expected / n_all:.0%} of the new wave should last 5 years: {expected:.0f} of {n_all} apps",
             "Share of 3–23-month-old golf apps in 2021 still listed in 2026, by early signals; "
             "right: today's 3+ month-old 2025–26 apps on iOS",
             note=f"Counts unique apps (one per app across both stores). Total also counts Android-only apps (ratings only) "
                  f"and {n_young} apps under 3 months old. "
                  "Signals predict survival; they don't cause it.", plot_height=h, left=left)
    ft.save(fig, FIG / "survival_forecast.png")


def main() -> None:
    t = training()
    young_rate = t[t.age < MIN_AGE_DAYS].alive.mean()
    n_young_train = int((t.age < MIN_AGE_DAYS).sum())
    t = t[t.age >= MIN_AGE_DAYS]
    rates = t.groupby("group").alive.agg(survival="mean", n="size").reindex(GROUPS)
    by_ratings = t.groupby(t.ratings > 0).alive.mean()  # for Android today (no update dates in the crawl)
    print(f"Training: {len(t)} golf apps aged {MIN_AGE_DAYS}-{MAX_AGE_DAYS} days in the 2021 snapshots; "
          f"{t.alive.mean():.0%} still listed in Dec 2026")
    print(rates.round(3).to_string())
    print(f"ratings-only: with ratings {by_ratings[True]:.0%}, without {by_ratings[False]:.0%}")

    all_new = today()
    young = all_new[all_new.age < MIN_AGE_DAYS]
    old = all_new[all_new.age >= MIN_AGE_DAYS]
    ios, andr = old[old.store == "ios"], old[old.store == "android"]
    now = ios.group.value_counts().reindex(GROUPS).fillna(0).astype(int)
    exp_ios = float((now * rates.survival).sum())
    exp_andr = float((andr.ratings > 0).map(by_ratings).sum())
    exp_young = len(young) * young_rate
    expected = exp_ios + exp_andr + exp_young
    print(f"\nToday: {len(all_new)} unique independent golf GPS apps released 2025-01..2026-11")
    print(f"  iOS, {MIN_AGE_DAYS}+ days: {len(ios)} -> {exp_ios:.0f} expected survivors")
    print(now.to_string())
    print(f"  Android, {MIN_AGE_DAYS}+ days: {len(andr)} -> {exp_andr:.0f} (ratings-only rates)")
    print(f"  Under {MIN_AGE_DAYS} days: {len(young)} -> {exp_young:.0f} (2021 rate for apps that young: "
          f"{young_rate:.0%}, n={n_young_train})")
    print(f"Forecast 5-year survivors: {expected:.0f} of {len(all_new)} ({expected / len(all_new):.0%})")
    print(f"\nState today: zero ratings {(all_new.ratings == 0).mean():.0%} (median {all_new.ratings.median():.0f}); "
          f"iOS {MIN_AGE_DAYS}+ days: never updated after launch {(ios.group.str.contains('never')).mean():.0%}, "
          f"no update in 90+ days {(ios.days_since_update >= 90).mean():.0%}")
    ios_all = all_new[all_new.store == "ios"]
    by_q = all_new.groupby(all_new.released.dt.to_period("Q")).agg(
        n=("app_id", "size"), zero_ratings=("ratings", lambda s: (s == 0).mean()))
    by_q["ios_stale_90d"] = ios_all.groupby(ios_all.released.dt.to_period("Q")).days_since_update.apply(
        lambda s: (s >= 90).mean())
    print("\nBy release quarter:\n" + by_q.round(2).to_string())
    fig(rates, now, expected, len(all_new), len(young))
    out = rates.assign(today_ios_n=now, expected_survivors=now * rates.survival)
    out.to_csv(OUT / "survival_forecast.csv")
    print(f"\nfigure -> {FIG / 'survival_forecast.png'}")


if __name__ == "__main__":
    main()
