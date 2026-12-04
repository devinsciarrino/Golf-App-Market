"""Two list figures:
  figures/top5_complaints.png   top 5 complaints in golf GPS apps (share of 1-2 star reviews, app-weighted)
  figures/table_stakes.png      what top-rated apps are praised for, framed as the bare minimum to compete

Stats are computed from data/processed/reviews.parquet. Quotes are short excerpts of public reviews,
chosen from the most-upvoted matches.
Run: uv run python src/plot_lists.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Circle

sys.path.insert(0, str(Path(__file__).parent))
from aspects import ASPECTS, PRAISE, tag, tag_praise  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
TEXT, TEXT_2, RULE = "#191919", "#666666", "#e6e6e6"


def load() -> pd.DataFrame:
    r = pd.read_parquet(OUT / "reviews.parquet")
    r = r[r.group != "new_entrant_2025plus"].copy()
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    return r


def complaint_shares(r: pd.DataFrame) -> pd.DataFrame:
    neg = r[r.rating <= 2]
    neg = pd.concat([neg, pd.DataFrame([tag(t) for t in neg.full], index=neg.index)], axis=1)
    n = neg.groupby(["group", "store", "app"]).size()
    per = neg.groupby(["group", "store", "app"])[list(ASPECTS)].mean()[n >= 30]
    out = per.groupby("group").mean().T
    out["all"] = per.mean()
    return out


def praise_shares(r: pd.DataFrame) -> pd.Series:
    listing = r.groupby(["store", "app"]).rating.agg(["mean", "size"])
    top = listing[(listing["mean"] >= 4.0) & (listing["size"] >= 100)].index
    p = r[(r.rating >= 4) & (r.full.str.split().str.len() >= 5) & (r.group == "phone_only")]
    p = p[[(s, a) in top for s, a in zip(p.store, p.app)]]
    p = pd.concat([p, pd.DataFrame([tag_praise(t) for t in p.full], index=p.index)], axis=1)
    n = p.groupby(["store", "app"]).size()
    return p.groupby(["store", "app"])[list(PRAISE)].mean()[n >= 40].mean()


def header(fig, title, subtitle):
    fig.text(0.04, 0.965, title, fontsize=17, fontweight="bold", color=TEXT, va="top")
    fig.text(0.04, 0.925, subtitle, fontsize=10.5, color=TEXT_2, va="top")


def fig_complaints(c: pd.DataFrame) -> None:
    items = [
        ("Price & subscriptions", c.loc["price_subscription", "all"],
         f"phone-only {c.loc['price_subscription', 'phone_only']:.0%} · hardware {c.loc['price_subscription', 'hardware']:.0%}",
         "Mostly how apps charge: trials that convert, hard-to-cancel plans, upgrade nagging.",
         "“If you want to cancel the subscription it is a nightmare!” (GolfLogix)"),
        ("Bugs & crashes", c.loc["bugs_crashes", "all"],
         f"phone-only {c.loc['bugs_crashes', 'phone_only']:.0%} · hardware {c.loc['bugs_crashes', 'hardware']:.0%}",
         "Freezes, crashes and GPS that stops working mid-round.",
         "“The app continually freezes when the phone goes into lock mode and you then unlock it.” (GHIN)"),
        ("Watch apps", c.loc["watch", "all"],
         f"phone-only {c.loc['watch', 'phone_only']:.0%} · hardware {c.loc['watch', 'hardware']:.0%}",
         "Watch apps that disconnect, drain battery, lose features, or need the phone nearby.",
         "“You can't run the watch app without syncing it with the phone app.” (Golf Pad)"),
        ("Pairing & syncing hardware", c.loc["hardware_sensors", "hardware"],
         "hardware companion apps only",
         "Sensors that won't pair, devices that drop connection, data that won't sync.",
         "“The pairing system alone is enough to make this product unusable.” (Arccos)"),
        ("Updates that break things", c.loc["update_regression", "all"],
         f"phone-only {c.loc['update_regression', 'phone_only']:.0%} · hardware {c.loc['update_regression', 'hardware']:.0%}",
         "Loyal users turn on an app after an update removes or breaks what they relied on.",
         "“Always worked good UNTIL this new update.” (Golfshot)"),
    ]
    fig = plt.figure(figsize=(10, 9.4), dpi=200)
    header(fig, "The top 5 complaints about golf GPS apps",
           "Share of 1–2 star reviews mentioning each problem, averaged across 28 established app listings, 2020–2026")
    top, step = 0.86, 0.163
    for i, (name, share, split, what, quote) in enumerate(items):
        y = top - i * step
        fig.patches.append(Circle((0.07, y - 0.022), 0.024, transform=fig.transFigure, facecolor=TEXT,
                                  edgecolor="none"))
        fig.text(0.07, y - 0.022, str(i + 1), ha="center", va="center", color="white", fontsize=14,
                 fontweight="bold")
        fig.text(0.125, y, name, fontsize=14, fontweight="bold", color=TEXT, va="top")
        fig.text(0.125, y - 0.033, what, fontsize=10, color=TEXT, va="top")
        fig.text(0.125, y - 0.06, quote, fontsize=9.5, color=TEXT_2, va="top", style="italic", wrap=True)
        fig.text(0.96, y + 0.004, f"{share:.0%}", fontsize=24, fontweight="bold", color=TEXT, ha="right", va="top")
        fig.text(0.96, y - 0.04, split, fontsize=8.5, color=TEXT_2, ha="right", va="top")
        if i < len(items) - 1:
            fig.lines.append(plt.Line2D([0.04, 0.96], [y - 0.122, y - 0.122], transform=fig.transFigure,
                                        color=RULE, linewidth=1))
    fig.text(0.04, 0.025, "Topics are keyword-tagged; a review can mention several. Pairing share is for the 12 hardware "
             "companion listings\n(phone-only apps' matches there are mostly about phones and data connections).",
             fontsize=8, color=TEXT_2)
    fig.savefig(ROOT / "figures/top5_complaints.png", facecolor="white")
    plt.close(fig)


def fig_table_stakes(p: pd.Series, c: pd.DataFrame) -> None:
    """What the top-rated phone apps are praised for, and how often its absence shows up in complaints."""
    ph = c["phone_only"]
    items = [  # (praise key, name, what it means, what happens without it)
        ("ease_of_use", "Easy to use", "Quick to start a round, few taps per hole, nothing in the way of playing.",
         f"confusing UI in {ph['ease_ui']:.0%} of 1–2 star reviews"),
        ("accuracy", "Accurate yardages", "Distances people trust enough to pull a club; reviewers check them "
         "against their rangefinders.", f"GPS accuracy in {ph['gps_accuracy']:.0%} of 1–2 star reviews"),
        ("scorekeeping", "Fast, easy scorekeeping", "Enter scores quickly for yourself and your group.",
         f"scorecard problems in {ph['scorecard']:.0%} of 1–2 star reviews"),
        ("free_value", "A free core that's actually useful", "Yardages and scorecard free, without constant "
         "upgrade prompts.", f"price is the #1 complaint, in {ph['price_subscription']:.0%} of 1–2 star reviews"),
        ("stats_insight", "Stats that teach you something", "Club distances, trends and where strokes are lost.",
         f"stats & handicap issues in {ph['stats_handicap']:.0%} of 1–2 star reviews"),
        ("watch", "Watch support", "Distances on the wrist so the phone stays in the pocket.",
         f"watch problems in {ph['watch']:.0%} of 1–2 star reviews; the #1 request from happy users"),
        ("handicap", "Handicap tracking", "A handicap that updates from your rounds, ideally linked to GHIN.",
         "GHIN itself is one of the most-reviewed apps in the category"),
        ("reliability", "Works every round", "Every hole, every round, after every update.",
         f"bugs & crashes in {ph['bugs_crashes']:.0%} of 1–2 star reviews"),
    ]
    items.sort(key=lambda t: -p[t[0]])
    fig = plt.figure(figsize=(10, 11), dpi=200)
    header(fig, "The bare minimum to compete",
           "What reviewers praise most in the top-rated phone apps, and what gets punished when it's missing")
    top, step = 0.865, 0.1
    for i, (key, name, what, missing) in enumerate(items):
        y = top - i * step
        fig.text(0.04, y, name, fontsize=13.5, fontweight="bold", color=TEXT, va="top")
        fig.text(0.04, y - 0.028, what, fontsize=9.8, color=TEXT, va="top")
        fig.text(0.04, y - 0.053, "Without it: " + missing, fontsize=8.8, color=TEXT_2, va="top")
        fig.text(0.96, y + 0.004, f"{p[key]:.0%}", fontsize=22, fontweight="bold", color=TEXT, ha="right", va="top")
        fig.text(0.96, y - 0.04, "of praise", fontsize=8.5, color=TEXT_2, ha="right", va="top")
        if i < len(items) - 1:
            fig.lines.append(plt.Line2D([0.04, 0.96], [y - 0.08, y - 0.08], transform=fig.transFigure,
                                        color=RULE, linewidth=1))
    fig.text(0.04, 0.025, "Share of 4–5 star reviews (5+ words) of top-rated phone apps (18Birdies, Golf Pad, SwingU, "
             "TheGrint, mScorecard, GameBook) mentioning each\ntheme, keyword-tagged, averaged across apps; a review "
             "can mention several. Complaint shares: phone-only apps' 1–2 star reviews.",
             fontsize=8, color=TEXT_2)
    fig.savefig(ROOT / "figures/table_stakes.png", facecolor="white")
    plt.close(fig)


def main() -> None:
    r = load()
    c = complaint_shares(r)
    p = praise_shares(r)
    fig_complaints(c)
    fig_table_stakes(p, c)
    print("saved figures/top5_complaints.png, figures/table_stakes.png")


if __name__ == "__main__":
    main()
