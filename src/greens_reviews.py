"""Do golfers care about 3D greens / green reading? What reviews say about it.

Finds reviews mentioning green maps, heat maps, green contours/slopes, putt lines or green reading, then
tags each mention sentence by what it says (keyword rules, overlapping). Compares how often the feature
comes up against other features.

Outputs:
  figures/eda/greens_mentions.png    how often each feature is mentioned (green reading highlighted)
  figures/eda/greens_stance.png      what green-reading mentions say
  data/processed/greens_summary.csv
Run: uv run python src/greens_reviews.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import flow_theme as ft  # noqa: E402
from eda_reviews import FIG, OUT, PHONE  # noqa: E402

GREENS = re.compile(
    r"\b3[\s-]?d\b[^.!?]{0,40}\b(green|putt)|\b(green|putt)s?[^.!?]{0,40}\b3[\s-]?d\b|"
    r"greens? ?(contour|slope|read|map|heat ?map|undulation|break|topograph|view)s?|"
    r"(slope|heat) ?maps?|putt(ing)? ?(line|break|read|map|view|data)s?|break(s)? on the green|"
    r"green ?reader|read(ing)? (the )?greens|green reading", re.I)
NOT_GREENS = re.compile(r"fairway/green|name of my company", re.I)

STANCE = {  # label -> pattern applied to the mention sentences (plus rating where noted)
    "Mentions paying for it": r"\b(paid|pay|paying|bought|buy|purchas|upgrad|premium|subscri|pro version|membership|"
                              r"\$\d+|bucks|enhanced)",
    "Not on my course": r"(not|n't|isn'?t|no)\b[^.!?]{0,40}\b(available|support|have|on here|included)|"
                        r"(none|not a single) of the courses|my (home )?course|courses? (i play|in my area)|"
                        r"only a few courses|most courses",
    "Broken / locked out": r"crash|stuck|won'?t|doesn'?t (work|open)|does not work|stops? (working|loading)|"
                           r"locked|lock you out|not working|never knows|rarely work|disabled|can'?t (use|pull)",
    "Wants it / missing": r"\bwish|would (like|love|be great)|need(s)? (better|green)|should (include|have)|"
                          r"\bno green|lacking|missing|awaiting|doesn'?t have green|too bad|catch(es)? up",
    "Don't need it / slows play": r"don'?t (need|want|use)|does nothing|not necessary|didn'?t feel|confusing|"
                                  r"slows|so slow|far more accurately|not practical|stopped using|didn'?t find",
    "Needs an off switch (rules)": r"turn (it )?off|off switch|tournament|compliant|league|local rules|disallow",
}
STANCE_RES = {k: re.compile(v, re.I) for k, v in STANCE.items()}
FEATURES = {  # for the "how often does it come up" comparison; any review, any rating
    "Watch": r"\bwatch\b|wear ?os|galaxy watch",
    "Shot tracking": r"shot ?track|track(ing)? (my |every |each )?shots|club distances?|club tracking",
    "Handicap": r"handicap",
    "Plays-like / wind": r"plays[\s-]?like|\bwind\b|elevation|slope[\s-]adjust",
    "Stats / strokes gained": r"strokes? gained|\bstats\b|statistics",
    "Green reading / 3D greens": None,  # filled from GREENS
    "Flyovers / 3D holes": r"fly ?over|3d (view|hole|graphic|mode|map)|aerial",
    "AI caddie": r"\bai\b[^.!?]{0,20}caddie|caddie|club recommend",
}


def load() -> pd.DataFrame:
    r = pd.read_parquet(OUT / "reviews.parquet")
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    r["greens"] = r.full.str.contains(GREENS) & ~r.full.str.contains(NOT_GREENS)
    return r


def mention_rates(r: pd.DataFrame) -> pd.Series:
    """App-weighted share of reviews mentioning each feature (listings with 100+ reviews)."""
    d = r[r.group != "new_entrant_2025plus"].copy()
    for k, pat in FEATURES.items():
        d[k] = d.greens if pat is None else d.full.str.contains(pat, case=False, regex=True)
    n = d.groupby(["store", "app"]).size()
    return d.groupby(["store", "app"])[list(FEATURES)].mean()[n >= 100].mean().sort_values()


def stances(r: pd.DataFrame) -> pd.DataFrame:
    m = r[r.greens].copy()
    sents = m.full.apply(lambda t: " ".join(s for s in re.split(r"(?<=[.!?])\s+", t) if GREENS.search(s)) or t)
    for k, rx in STANCE_RES.items():
        m[k] = sents.str.contains(rx)
    # positive use: 4-5 stars and none of the negative tags
    neg = ["Not on my course", "Broken / locked out", "Wants it / missing", "Don't need it / slows play"]
    m["Likes / uses it"] = (m.rating >= 4) & ~m[neg].any(axis=1)
    return m


def fig_mentions(rates: pd.Series) -> None:
    r = rates.sort_values(ascending=False)
    fig, h, left = ft.hbars(list(r.index), [("", r.values, ft.MUTED)], fmt=lambda v: f"{v:.1%}")
    fig.data[0].marker.color = [PHONE if k == "Green reading / 3D greens" else ft.MUTED for k in r.index]
    ft.frame(fig, "Apart from watches, features rarely come up in reviews; green reading is mid-pack",
             "Share of all reviews mentioning each feature; average across app listings with 100+ reviews "
             "(reviews since 2020)",
             plot_height=h, left=left)
    ft.save(fig, FIG / "greens_mentions.png")


def fig_stance(m: pd.DataFrame) -> pd.Series:
    cols = ["Likes / uses it", "Mentions paying for it", "Not on my course", "Broken / locked out",
            "Wants it / missing", "Don't need it / slows play", "Needs an off switch (rules)"]
    s = m[cols].mean().sort_values()
    d = s.iloc[::-1]
    fig, h, left = ft.hbars(list(d.index), [("", d.values, PHONE)],
                            label_texts=[[f"{v:.0%}  ({int(m[k].sum())})" for k, v in d.items()]])
    ft.frame(fig, "When green reading comes up, a quarter of reviews mention paying",
             f"What the {len(m)} reviews mentioning green maps / green reading say (keyword-tagged, can overlap)",
             plot_height=h, left=left)
    ft.save(fig, FIG / "greens_stance.png")
    return s


def main() -> None:
    r = load()
    rates = mention_rates(r)
    m = stances(r)
    print(f"{r.greens.sum()} of {len(r):,} reviews mention green reading ({r.greens.mean():.2%}); "
          f"mean rating {m.rating.mean():.2f} vs {r.rating.mean():.2f} overall")
    print("\nFeature mention rates (app-weighted):\n" + (rates * 100).round(2).to_string())
    print("\nBy app:\n" + m.groupby("app").size().sort_values(ascending=False).head(8).to_string())
    a = r[r.store == "android"]
    print("\nAndroid share by year:\n" + (a.groupby(a.date.dt.year).greens.mean() * 100).round(2).to_string())
    fig_mentions(rates)
    s = fig_stance(m)
    print("\nStances:\n" + (s * 100).round(1).to_string())
    paid = m["Mentions paying for it"]
    print(f"\nOf the 'paid for it' mentions: {m[paid].rating.mean():.2f} mean rating; "
          f"{(m[paid][['Not on my course', 'Broken / locked out']].any(axis=1)).mean():.0%} say it's missing "
          "for their course or broken")
    out = pd.concat([rates.rename("mention_rate"), s.rename("share_of_green_mentions")], axis=1)
    out.to_csv(OUT / "greens_summary.csv")
    print(f"\nfigures -> {FIG}/greens_*.png")


if __name__ == "__main__":
    main()
