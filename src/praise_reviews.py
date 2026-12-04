"""What do customers praise in the top-rated golf GPS apps? And what do happy users still ask for?

Top-rated = phone-only store listings with mean written-review rating >= 4.0 and 100+ reviews.
Compared against hardware-companion apps' praise. Shares are app-weighted (mean of per-listing shares).

Outputs:
  figures/eda/praise_themes.png
  data/processed/praise_summary.csv        theme shares by group
  data/processed/praise_quotes.csv         most-helpful quotes per theme (top-rated apps)
  data/processed/praise_wishes.csv         "only complaint / I wish" snippets from 4-5 star reviews
Run: uv run python src/praise_reviews.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from aspects import PRAISE, tag_praise  # noqa: E402
import flow_theme as ft  # noqa: E402
from eda_reviews import FIG, HW, OUT, PHONE  # noqa: E402

TOP_MIN_RATING, TOP_MIN_REVIEWS, MIN_WORDS = 4.0, 100, 5
PRAISE_LABEL = {
    "ease_of_use": "Easy to use", "accuracy": "Accurate distances", "watch": "Watch support",
    "scorekeeping": "Scorekeeping", "free_value": "Free / good value", "stats_insight": "Stats & insight",
    "handicap": "Handicap", "social_games": "Friends & games", "reliability": "Reliable / just works",
    "maps_visuals": "Maps & flyovers", "club_advice": "Club advice / plays-like", "support": "Support",
    "course_coverage": "Course coverage", "replaces_hardware": "Replaced a rangefinder/device",
    "no_ads": "No ads",
}
WISH_RE = re.compile(
    r"((?:only|one|my|biggest|minor) (?:complaint|gripe|issue|problem|negative|thing)|i wish|"
    r"wish (?:it|there|they|you)|would be (?:nice|great|awesome|better|helpful)|would love|if only|"
    r"it would be|please add|would like (?:to see|it)|needs? to (?:add|have))[^.!?]*[.!?]?", re.I)


def load_positive() -> pd.DataFrame:
    r = pd.read_parquet(OUT / "reviews.parquet")
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    listing = r.groupby(["store", "app"]).rating.agg(["mean", "size"])
    top = listing[(listing["mean"] >= TOP_MIN_RATING) & (listing["size"] >= TOP_MIN_REVIEWS)].index
    r["top_rated"] = [(s, a) in top and g == "phone_only" for s, a, g in zip(r.store, r.app, r.group)]
    p = r[(r.rating >= 4) & (r.full.str.split().str.len() >= MIN_WORDS)].copy()
    p = pd.concat([p, pd.DataFrame([tag_praise(t) for t in p.full], index=p.index)], axis=1)
    p["cohort"] = p.group.where(~p.top_rated, "top_rated")
    shown = r[r.top_rated][["store", "app"]].drop_duplicates()
    print("Top-rated listings:", ", ".join(f"{a} ({s})" for s, a in shown.itertuples(index=False)))
    return p


def summarize(p: pd.DataFrame) -> pd.DataFrame:
    per = p.groupby(["cohort", "store", "app"])[list(PRAISE)].mean()
    n = p.groupby(["cohort", "store", "app"]).size()
    s = per[n >= 40].groupby("cohort").mean().T
    s.to_csv(OUT / "praise_summary.csv")
    return s


def fig_praise(s: pd.DataFrame) -> None:
    d = s[["top_rated", "hardware"]].sort_values("top_rated", ascending=False)
    d = d[d.max(axis=1) >= 0.015]
    fig, h, left = ft.hbars(list(d.index), [("Top-rated phone-only apps", d.top_rated, PHONE),
                                            ("Hardware companion apps", d.hardware, HW)], display=PRAISE_LABEL)
    ft.frame(fig, "Top apps are praised for being easy, accurate and free",
             "Share of 4–5 star reviews (5+ words) mentioning each theme; average across apps (keyword-tagged)",
             plot_height=h, left=left)
    ft.save(fig, FIG / "praise_themes.png")


def quotes(p: pd.DataFrame, per_theme: int = 5) -> pd.DataFrame:
    t = p[p.top_rated]
    rows = []
    for k in PRAISE:
        d = t[t[k]].sort_values("thumbs_up", ascending=False).head(per_theme)
        rows += [{"theme": k, "app": x.app, "store": x.store, "rating": x.rating, "thumbs_up": x.thumbs_up,
                  "date": x.date.date(), "text": x.full} for x in d.itertuples()]
    q = pd.DataFrame(rows)
    q.to_csv(OUT / "praise_quotes.csv", index=False)
    return q


def wishes(p: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for x in p[p.group != "new_entrant_2025plus"].itertuples():
        for m in WISH_RE.finditer(x.full):
            rows.append({"group": x.group, "app": x.app, "thumbs_up": x.thumbs_up,
                         "wish": x.full[m.start():m.start() + 220]})
    w = pd.DataFrame(rows).sort_values("thumbs_up", ascending=False)
    w.to_csv(OUT / "praise_wishes.csv", index=False)
    return w


def main() -> None:
    p = load_positive()
    s = summarize(p)
    print((s * 100).round(1).sort_values("top_rated", ascending=False).to_string())
    fig_praise(s)
    q = quotes(p)
    w = wishes(p)
    print(f"\n{len(q)} quotes, {len(w)} wish snippets -> data/processed/; figure -> {FIG / 'praise_themes.png'}")


if __name__ == "__main__":
    main()
