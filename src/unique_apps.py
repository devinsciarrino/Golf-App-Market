"""Merge an app's App Store and Google Play listings into one app.

apps.csv has one row per store listing, so an app published on both stores appears twice. Two listings are
the same app when they share a bundle id / package name, or the same normalized title (the part before any
":" / "-" / "|" / "(" subtitle) and the same normalized developer name. The rule is deliberately strict:
look-alike titles from different developers stay separate apps.

    unique_apps(listings) -> one row per app: app_key, stores ("ios" / "android" / "both"), released (first
                             launch on either store), is_club_app, ratings (both stores), plus the iOS
                             listing's last_updated / released when there is one
Run: uv run python src/unique_apps.py   (prints listings vs. unique apps per year)
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _title(s) -> str:
    s = re.split(r"[:\-–|(]", str(s).lower())[0]
    return re.sub(r"[^a-z0-9]", "", s)


def _developer(s) -> str:
    return re.sub(r"\b(llc|inc|ltd|limited|corp|co|gmbh|pty|the)\b|[^a-z0-9]", "", str(s).lower())


def app_keys(listings: pd.DataFrame) -> pd.Series:
    """One key per app: an Android listing that matches an iOS listing takes that listing's key."""
    d = listings
    key = {}
    for r in d[d.store == "ios"].itertuples():
        k = f"ios:{r.app_id}"
        if isinstance(r.bundle_id, str):
            key.setdefault(("bundle", r.bundle_id), k)
        key.setdefault(("name", _title(r.title), _developer(r.developer)), k)

    def find(r) -> str:
        if r.store == "ios":
            return f"ios:{r.app_id}"
        for k in (("bundle", r.bundle_id), ("name", _title(r.title), _developer(r.developer))):
            if k in key:
                return key[k]
        return f"android:{r.app_id}"

    return pd.Series([find(r) for r in d.itertuples()], index=d.index, name="app_key")


def unique_apps(listings: pd.DataFrame) -> pd.DataFrame:
    d = listings.copy()
    d["app_key"] = app_keys(d)
    d["ratings"] = pd.to_numeric(d.rating_count, errors="coerce").fillna(0)
    g = d.groupby("app_key")
    out = g.agg(released=("released", "min"), is_club_app=("is_club_app", "max"), ratings=("ratings", "sum"),
                n_stores=("store", "nunique"), title=("title", "first"))
    out["stores"] = g.store.first().where(out.n_stores == 1, "both")
    ios = d[d.store == "ios"].set_index("app_key")
    out["ios_released"] = ios.released
    out["ios_last_updated"] = ios.last_updated if "last_updated" in ios else pd.NaT
    out["ios_ratings"] = ios.ratings
    return out.drop(columns="n_stores").reset_index()


def load_unique() -> pd.DataFrame:
    a = pd.read_csv(ROOT / "data/processed/apps.csv", dtype={"app_id": str},
                    parse_dates=["released", "last_updated"])
    return unique_apps(a[a.released.notna()])


if __name__ == "__main__":
    a = pd.read_csv(ROOT / "data/processed/apps.csv", dtype={"app_id": str}, parse_dates=["released"])
    a = a[a.released.notna()]
    u = unique_apps(a)
    for club in (False, True):
        lst = a[a.is_club_app == club].released.dt.year.value_counts().sort_index()
        un = u[u.is_club_app == club].released.dt.year.value_counts().sort_index()
        t = pd.DataFrame({"listings": lst, "unique_apps": un}).fillna(0).astype(int)
        print(("Club apps" if club else "Independent apps") + "\n" + t[t.index >= 2018].to_string() + "\n")
    print(u.stores.value_counts().to_string())
