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

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from aspects import ASPECTS, tag  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures" / "eda"
OUT = ROOT / "data" / "processed"
PHONE, HW, NEW = "#257de0", "#f47230", "#00b894"  # categorical slots 1-3
GROUP_COLOR = {"phone_only": PHONE, "hardware": HW, "new_entrant_2025plus": NEW}
GROUP_LABEL = {"phone_only": "Phone-only", "hardware": "Hardware companion", "new_entrant_2025plus": "New (2025+)"}
TEXT, TEXT_2, GRID = "#191919", "#666666", "#e6e6e6"
ASPECT_LABEL = {
    "hardware_sensors": "Sensors / pairing / sync", "bugs_crashes": "Bugs & crashes",
    "price_subscription": "Price & subscription", "watch": "Watch", "update_regression": "Broken by update",
    "support": "Customer support", "scorecard": "Scorecard", "stats_handicap": "Stats & handicap",
    "ease_ui": "Ease of use / UI", "login_account": "Login & account", "gps_accuracy": "GPS accuracy",
    "battery": "Battery drain", "shot_tracking": "Shot tracking", "speed_lag": "Slow / lag",
    "course_coverage": "Course coverage", "ai_caddie": "AI caddie", "social_friends": "Social / games",
    "ads": "Ads",
}

plt.rcParams.update({"font.family": "sans-serif", "font.size": 10.5})


def style(ax, grid_axis="x"):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    ax.tick_params(colors=TEXT_2, length=0)
    (ax.xaxis if grid_axis == "x" else ax.yaxis).grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def titles(fig, ax, title, subtitle):
    """Title + subtitle anchored to the figure's left edge, at fixed offsets above the plot area."""
    xy = dict(xy=(0.015, 1), xycoords=("figure fraction", "axes fraction"), textcoords="offset points", ha="left")
    ax.annotate(title, xytext=(0, 30), fontsize=13.5, fontweight="bold", color=TEXT, **xy)
    ax.annotate(subtitle, xytext=(0, 12), fontsize=9.5, color=TEXT_2, **xy)


def load() -> pd.DataFrame:
    r = pd.read_parquet(OUT / "reviews.parquet")
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    r["words"] = r.full.str.split().str.len()
    r["negative"] = r.rating <= 2
    return pd.concat([r, pd.DataFrame([tag(t) for t in r.full], index=r.index)], axis=1)


def fig_app_ratings(r: pd.DataFrame) -> None:
    """Dot plot: mean written-review rating per app (both stores pooled), colored by group."""
    a = (r.groupby(["group", "store", "app"]).agg(n=("rating", "size"), mean=("rating", "mean")).reset_index())
    a = a[a.n >= 30].sort_values("mean")
    a["label"] = a.app.str.split(r"[:\-–]").str[0].str.strip() + a.store.map({"ios": " (iOS)", "android": " (Android)"})
    fig, ax = plt.subplots(figsize=(9, 0.32 * len(a) + 1.6), dpi=200)
    for i, row in enumerate(a.itertuples()):
        ax.plot([1, row.mean], [i, i], color=GRID, linewidth=1.5, zorder=1)
        ax.scatter(row.mean, i, s=70, color=GROUP_COLOR[row.group], edgecolor="white", linewidth=2, zorder=2)
        ax.text(row.mean + 0.06, i, f"{row.mean:.1f}  (n={row.n:,})", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_yticks(range(len(a)))
    ax.set_yticklabels(a.label, color=TEXT)
    ax.set_xlim(1, 5.6)
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xlabel("Mean star rating of written reviews", color=TEXT_2)
    style(ax)
    for g in ("phone_only", "hardware", "new_entrant_2025plus"):
        if g in set(a.group):
            ax.scatter([], [], s=70, color=GROUP_COLOR[g], label=GROUP_LABEL[g])
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    titles(fig, ax, "Hardware companion apps sit in the bottom half",
           "Mean rating of written reviews per store listing (Android: since 2020; iOS: newest ≤500)")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "app_ratings.png", facecolor="white")
    plt.close(fig)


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
    p = p[p.max(axis=1) >= 0.03].sort_values("hardware")
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(p) + 1.8), dpi=200)
    y = range(len(p))
    h = 0.38
    ax.barh([i + h / 2 for i in y], p.hardware, height=h, color=HW, label="Hardware companion",
            edgecolor="white", linewidth=1)
    ax.barh([i - h / 2 for i in y], p.phone_only, height=h, color=PHONE, label="Phone-only",
            edgecolor="white", linewidth=1)
    for i, (hw, ph) in enumerate(zip(p.hardware, p.phone_only)):
        ax.text(hw + 0.004, i + h / 2, f"{hw:.0%}", va="center", fontsize=8.5, color=TEXT_2)
        ax.text(ph + 0.004, i - h / 2, f"{ph:.0%}", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_yticks(list(y))
    ax.set_yticklabels([ASPECT_LABEL[a] for a in p.index], color=TEXT)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    style(ax)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="lower right", frameon=False, fontsize=9)
    titles(fig, ax, "Hardware apps' complaints are about the hardware",
           "Share of 1–2 star reviews mentioning each topic; average across apps (keyword-tagged, can overlap)")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "complaint_drivers.png", facecolor="white")
    plt.close(fig)


def fig_trend(r: pd.DataFrame) -> None:
    """Android-only: mean rating per year by group."""
    a = r[(r.store == "android") & (r.group != "new_entrant_2025plus")]
    per_app = a.groupby(["group", "app", a.date.dt.year]).rating.agg(["mean", "size"]).reset_index()
    per_app = per_app[per_app["size"] >= 20]
    t = per_app.groupby(["date", "group"])["mean"].mean().unstack()
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=200)
    for g in ("phone_only", "hardware"):
        ax.plot(t.index, t[g], color=GROUP_COLOR[g], linewidth=2, marker="o", markersize=7,
                markeredgecolor="white", markeredgewidth=2)
        ax.text(t.index[-1] + 0.12, t[g].iloc[-1], f"{GROUP_LABEL[g]}  {t[g].iloc[-1]:.2f}", va="center",
                color=TEXT, fontsize=9.5)
        ax.text(t.index[0] - 0.12, t[g].iloc[0], f"{t[g].iloc[0]:.2f}", va="center", ha="right",
                color=TEXT_2, fontsize=9)
    ax.set_ylim(1, 5)
    ax.set_xlim(t.index[0] - 0.6, t.index[-1] + 1.9)
    ax.set_xticks(t.index)
    ax.set_ylabel("Mean star rating", color=TEXT_2)
    style(ax, "y")
    titles(fig, ax, "Hardware companion apps have trailed phone-only apps every year",
           "Written Google Play reviews, mean rating averaged across apps (20+ reviews/yr; 2026 to Dec 1)")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "rating_trend_android.png", facecolor="white")
    plt.close(fig)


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
