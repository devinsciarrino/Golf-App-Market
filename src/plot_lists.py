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

import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).parent))
from aspects import ASPECTS, PRAISE, tag, tag_praise  # noqa: E402
import flow_theme as ft  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
TEXT, TEXT_2 = ft.TEXT, ft.TEXT_DIM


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


class Canvas:
    """A blank plot area addressed in px from its top-left, for list graphics framed like the charts."""

    def __init__(self, height: int):
        self.h, self.w = height, ft.WIDTH - 2 * ft.PAD
        self.fig = go.Figure()
        self.fig.update_xaxes(range=[0, self.w], visible=False)
        self.fig.update_yaxes(range=[height, 0], visible=False)

    def text(self, x, y, text, size=15, color=TEXT, weight=400, family=ft.SANS, xanchor="left", yanchor="top",
             italic=False):
        self.fig.add_annotation(x=x, y=y, text=f"<i>{text}</i>" if italic else text, showarrow=False,
                                xanchor=xanchor, yanchor=yanchor, align=xanchor if xanchor != "center" else "center",
                                font=dict(family=family, size=size, color=color, weight=weight))

    def rule(self, y):
        self.fig.add_shape(type="line", x0=0, x1=self.w, y0=y, y1=y, line=dict(color=ft.LINE, width=1))

    def finish(self, title, subtitle, note, path):
        ft.frame(self.fig, title, subtitle, note=note, plot_height=self.h, left=0, legend=False, xlabels=24)
        ft.save(self.fig, path)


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
    row = 132
    cv = Canvas(row * len(items))
    for i, (name, share, split, what, quote) in enumerate(items):
        y = i * row + 18
        cv.fig.add_shape(type="circle", x0=4, x1=48, y0=y, y1=y + 44, fillcolor=ft.NEON, line=dict(width=0))
        cv.text(26, y + 22, str(i + 1), size=20, color=ft.NAVY_950, weight=700, family=ft.MONO, xanchor="center",
                yanchor="middle")
        cv.text(72, y - 2, name, size=21, weight=700)
        cv.text(72, y + 32, what, size=15)
        cv.text(72, y + 60, quote.replace("“", "“").replace("$", "&#36;"), size=14, color=TEXT_2, italic=True)
        cv.text(cv.w, y - 6, f"{share:.0%}", size=40, color=ft.NEON, weight=700, family=ft.MONO, xanchor="right")
        cv.text(cv.w, y + 50, ft.mono(split), size=11, color=TEXT_2, family=ft.MONO, xanchor="right")
        if i < len(items) - 1:
            cv.rule((i + 1) * row - 8)
    cv.finish("The top 5 complaints about golf GPS apps",
              "Share of 1–2 star reviews mentioning each problem, averaged across 28 established app listings, "
              "2020–2026",
              "Topics are keyword-tagged; a review can mention several. Pairing share is for the 12 hardware "
              "companion listings (phone-only apps' matches there are mostly about phones and data connections).",
              ROOT / "figures/top5_complaints.png")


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
    row = 104
    cv = Canvas(row * len(items))
    for i, (key, name, what, missing) in enumerate(items):
        y = i * row + 14
        cv.text(0, y - 2, name, size=20, weight=700)
        cv.text(0, y + 30, what, size=15)
        cv.text(0, y + 56, ft.mono("Without it: ") + missing, size=12, color=TEXT_2, family=ft.MONO)
        cv.text(cv.w, y - 6, f"{p[key]:.0%}", size=36, color=ft.NEON, weight=700, family=ft.MONO, xanchor="right")
        cv.text(cv.w, y + 42, "OF PRAISE", size=11, color=TEXT_2, family=ft.MONO, xanchor="right")
        if i < len(items) - 1:
            cv.rule((i + 1) * row - 8)
    cv.finish("The bare minimum to compete",
              "What reviewers praise most in the top-rated phone apps, and what gets punished when it's missing",
              "Share of 4–5 star reviews (5+ words) of top-rated phone apps (18Birdies, Golf Pad, SwingU, TheGrint, "
              "mScorecard, GameBook) mentioning each theme, keyword-tagged, averaged across apps; a review can "
              "mention several. Complaint shares: phone-only apps' 1–2 star reviews.",
              ROOT / "figures/table_stakes.png")


def main() -> None:
    r = load()
    c = complaint_shares(r)
    p = praise_shares(r)
    fig_complaints(c)
    fig_table_stakes(p, c)
    print("saved figures/top5_complaints.png, figures/table_stakes.png")


if __name__ == "__main__":
    main()
