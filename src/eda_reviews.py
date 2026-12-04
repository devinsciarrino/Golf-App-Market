"""EDA of golf GPS app reviews: phone-only vs. hardware-companion vs. new entrants.

Outputs figures/eda/*.png and data/processed/review_aspect_summary.csv.
Run: uv run python src/eda_reviews.py

Data caveats baked into the figures:
  - iOS comes from Apple's RSS feed: only the newest <=500 reviews per app, so each app covers a
    different time window. Over-time trends use Android only (full history since 2020).
  - iOS developer replies are not in the feed, so reply rates are Android-only.
  - Written reviews skew negative vs. the store star average (which includes star-only ratings).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).parent))
from aspects import ASPECTS, tag  # noqa: E402
import flow_theme as ft  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures" / "eda"
OUT = ROOT / "data" / "processed"
PHONE, HW, NEW = ft.NEON, ft.AMBER, ft.BLUE  # fixed meanings, see flow_theme
GROUP_COLOR = {"phone_only": PHONE, "hardware": HW, "new_entrant_2025plus": NEW}
GROUP_LABEL = {"phone_only": "Phone-only", "hardware": "Hardware companion", "new_entrant_2025plus": "New (2025+)"}
TEXT, TEXT_2 = ft.TEXT, ft.TEXT_DIM
ASPECT_LABEL = {
    "hardware_sensors": "Sensors / pairing / sync", "bugs_crashes": "Bugs & crashes",
    "price_subscription": "Price & subscription", "watch": "Watch", "update_regression": "Broken by update",
    "support": "Customer support", "scorecard": "Scorecard", "stats_handicap": "Stats & handicap",
    "ease_ui": "Ease of use / UI", "login_account": "Login & account", "gps_accuracy": "GPS accuracy",
    "battery": "Battery drain", "shot_tracking": "Shot tracking", "speed_lag": "Slow / lag",
    "course_coverage": "Course coverage", "ai_caddie": "AI caddie", "social_friends": "Social / games",
    "ads": "Ads",
}

def load() -> pd.DataFrame:
    r = pd.read_parquet(OUT / "reviews.parquet")
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    r["words"] = r.full.str.split().str.len()
    r["negative"] = r.rating <= 2
    return pd.concat([r, pd.DataFrame([tag(t) for t in r.full], index=r.index)], axis=1)


def fig_app_ratings(r: pd.DataFrame) -> None:
    """Dot plot: mean written-review rating per app (both stores pooled), colored by group."""
    a = (r.groupby(["group", "store", "app"]).agg(n=("rating", "size"), mean=("rating", "mean")).reset_index())
    a = a[a.n >= 30].sort_values("mean", ascending=False)
    a["label"] = a.app.str.split(r"[:\-–]").str[0].str.strip() + a.store.map({"ios": " (iOS)", "android": " (Android)"})
    fig = go.Figure()
    for g in ("phone_only", "hardware", "new_entrant_2025plus"):
        d = a[a.group == g]
        if d.empty:
            continue
        fig.add_bar(y=d.label, x=d["mean"] - 1, base=1, orientation="h", width=0.12, showlegend=False,
                    marker=dict(color=GROUP_COLOR[g], opacity=0.35, line=dict(width=0)), hoverinfo="skip")
        fig.add_scatter(y=d.label, x=d["mean"], mode="markers+text", name=GROUP_LABEL[g],
                        marker=dict(size=13, color=GROUP_COLOR[g], line=dict(width=2, color=ft.NAVY_950)),
                        text=[f"{m:.1f}  n={n:,}" for m, n in zip(d["mean"], d.n)], textposition="middle right",
                        textfont=dict(family=ft.MONO, size=12, color=TEXT_2), cliponaxis=False,
                        hovertemplate="%{y}: %{x:.2f}<extra></extra>")
    fig.update_yaxes(categoryorder="array", categoryarray=list(reversed(list(a.label))), showgrid=False,
                     range=[-0.7, len(a) - 0.3],
                     tickfont=dict(family=ft.SANS, size=15, color=TEXT), ticksuffix="  ")
    fig.update_xaxes(range=[1, 5.4], tickvals=[1, 2, 3, 4, 5], showline=True,
                     title=dict(text=ft.mono("Mean star rating of written reviews"), standoff=14))
    ft.frame(fig, "Hardware companion apps sit in the bottom half",
             "Mean rating of written reviews per store listing (Android: since 2020; iOS: newest ≤500)",
             plot_height=len(a) * 30, left=ft.label_width(a.label), xlabels=70)
    ft.save(fig, FIG / "app_ratings.png")


def aspect_summary(r: pd.DataFrame) -> pd.DataFrame:
    """Per aspect and group. Shares are app-weighted: the mean of each store listing's share
    (listings with 30+ negative reviews), so one high-volume app can't dominate a group."""
    rows = []
    d0 = r[r.group != "new_entrant_2025plus"]
    for k in ASPECTS:
        per_app = (d0.groupby(["group", "store", "app"])
                   .apply(lambda d: pd.Series({"n_neg": d.negative.sum(), "share": d[k].mean(),
                                               "share_neg": d.loc[d.negative, k].mean()}), include_groups=False)
                   .reset_index())
        per_app = per_app[per_app.n_neg >= 30]
        for g, pa in per_app.groupby("group"):
            d = d0[d0.group == g]
            rows.append({"group": g, "aspect": k, "n_apps": len(pa), "share_of_reviews": pa.share.mean(),
                         "share_of_negative_reviews": pa.share_neg.mean(),
                         "rating_when_mentioned": d.loc[d[k], "rating"].mean(),
                         "rating_otherwise": d.loc[~d[k], "rating"].mean()})
    s = pd.DataFrame(rows)
    s["rating_gap"] = s.rating_when_mentioned - s.rating_otherwise
    s.to_csv(OUT / "review_aspect_summary.csv", index=False)
    return s


def fig_complaints(s: pd.DataFrame) -> None:
    """Paired bars: share of 1-2 star reviews mentioning each aspect, hardware vs phone-only."""
    p = s.pivot(index="aspect", columns="group", values="share_of_negative_reviews")
    p = p[p.max(axis=1) >= 0.03].sort_values("hardware", ascending=False)
    fig, h, left = ft.hbars(list(p.index), [("Hardware companion", p.hardware, HW), ("Phone-only", p.phone_only, PHONE)],
                            display=ASPECT_LABEL)
    ft.frame(fig, "Hardware apps' complaints are about the hardware",
             "Share of 1–2 star reviews mentioning each topic; average across apps (keyword-tagged, can overlap)",
             plot_height=h, left=left)
    ft.save(fig, FIG / "complaint_drivers.png")


def fig_trend(r: pd.DataFrame) -> None:
    """Android-only: mean rating per year by group."""
    a = r[(r.store == "android") & (r.group != "new_entrant_2025plus")]
    per_app = a.groupby(["group", "app", a.date.dt.year]).rating.agg(["mean", "size"]).reset_index()
    per_app = per_app[per_app["size"] >= 20]
    t = per_app.groupby(["date", "group"])["mean"].mean().unstack()
    fig = ft.year_lines(t, [(g, GROUP_LABEL[g], GROUP_COLOR[g]) for g in ("phone_only", "hardware")])
    fig.update_yaxes(range=[1, 5], tickvals=[1, 2, 3, 4, 5], title=dict(text=ft.mono("Mean stars"), standoff=10))
    ft.frame(fig, "Hardware companion apps have trailed phone-only apps every year",
             "Written Google Play reviews, mean rating averaged across apps (20+ reviews/yr; 2026 to Dec 1)",
             plot_height=360, left=60)
    ft.save(fig, FIG / "rating_trend_android.png")


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    r = load()
    print(f"{len(r):,} reviews, {r.app.nunique()} apps")
    print(r.groupby(["group", "store"]).agg(n=("rating", "size"), mean=("rating", "mean"),
                                           negative=("negative", "mean"), words=("words", "median")).round(2))
    s = aspect_summary(r)
    fig_app_ratings(r)
    fig_complaints(s)
    fig_trend(r)
    print(f"figures -> {FIG}")


if __name__ == "__main__":
    main()
