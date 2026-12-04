"""What reviewers say about shot logging / shot tracking, manual phone apps vs. automatic hardware.

Finds reviews mentioning shot tracking, logging/marking/tagging shots, auto shot detection or club distances,
then tags the matching sentences by theme (keyword rules, overlapping). Compares themes between apps where
logging is manual on the phone and hardware apps that track automatically (Garmin, Arccos, Shot Scope).

Outputs:
  figures/eda/shot_logging_themes.png
  data/processed/shot_logging_summary.csv
Run: uv run python src/shot_logging_reviews.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from eda_reviews import FIG, HW, OUT, PHONE, TEXT, TEXT_2, style, titles  # noqa: E402

SHOT = re.compile(
    r"shot ?track|track(ing|s)? (my |every |each |all |your )?(shots?|clubs?)|club ?track|"
    r"log(ging|s)? (my |every |each |a )?shots?|"
    r"(mark|marking|record|recording|enter|entering|tag|tagging|input|add|adding) (my |every |each |the |your |missed )?"
    r"shots?|auto[\s-]?(shot|track|detect)|smart ?track|shot detection|club distances?", re.I)
AUTO_APPS = re.compile(r"^(Garmin|Arccos|Shot Scope)")
MANUAL_APPS = re.compile(r"^(18Birdies|Golf Pad|SwingU|Hole19|Golfshot|GolfLogix|TheGrint|mScorecard|GHIN)")

THEMES = {
    "Too much effort / slows play": r"too (many|much) (taps?|button|clicks?|work|input)|tedious|time[\s-]consuming|"
        r"slows? (down )?(play|the game|my game|the round)|cumbersome|hassle|a pain|fiddly|"
        r"(have|having|need|needing) to (pull|take|get) (out )?(my |the )?phone|unlock(ing)? (my |the )?phone|"
        r"(have|having|need) to [^.!?]{0,25}every (single )?shot|distract",
    "Forget to log a shot": r"\bforg[eo]t|remember(ing)? to (mark|tag|log|track|record|enter|hit|press)",
    "Missed or wrong shots": r"miss(ed|es|ing) (a lot of |many |some |several )?shots|"
        r"didn'?t (pick up|record|register|detect|track|catch)|doesn'?t (pick up|record|register|detect)|"
        r"(not|never) (picking|recording|detecting|registering)|ghost|phantom|wrong club|"
        r"(drops|dropped|loses|lost) (out|shots|the|track|start)|inaccurate|not accurate|false (shot|detect)",
    "Fixing shots by hand": r"manual(ly)? (add|enter|edit|fix|correct|input|place|track)|"
        r"(edit|fix|correct|clean up|go back)[^.!?]{0,40}(after|post)[\s-]?(the )?round|"
        r"(add|adding|added|enter|entering|fix|fixing|edit|editing|correct|correcting) (the |my |all )?"
        r"(missed |missing |wrong )?shots",
    "Phone in the pocket": r"phone in (my|your|the) pocket|phone (in|on) (my|the) (bag|cart|hip)|"
        r"(don'?t|do not|hate|dislike) [^.!?]{0,30}phone",
    "Learns my club distances": r"(know|learn|see|track)s? (my |how far|exactly)[^.!?]{0,30}(distance|club|hit)|"
        r"club distances?|how far (i|you) (hit|really)",
}
THEME_RES = {k: re.compile(v, re.I) for k, v in THEMES.items()}


def load() -> pd.DataFrame:
    r = pd.read_parquet(OUT / "reviews.parquet")
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    r = r[r.full.str.contains(SHOT)].copy()
    r["mode"] = None
    r.loc[r.app.str.contains(MANUAL_APPS), "mode"] = "manual"
    r.loc[r.app.str.contains(AUTO_APPS), "mode"] = "auto"
    # theme tagging on the review's shot-related sentences plus their neighbours (context often spills over)
    def window(t: str) -> str:
        s = re.split(r"(?<=[.!?])\s+", t)
        keep = {j for i, x in enumerate(s) if SHOT.search(x) for j in (i - 1, i, i + 1)}
        return " ".join(s[j] for j in sorted(keep) if 0 <= j < len(s))
    w = r.full.apply(window)
    for k, rx in THEME_RES.items():
        r[k] = w.str.contains(rx)
    return r


def summary(r: pd.DataFrame) -> pd.DataFrame:
    d = r.dropna(subset=["mode"])
    rows = {}
    for mode, g in d.groupby("mode"):
        n = g.groupby(["store", "app"]).size()
        per = g.groupby(["store", "app"])[list(THEMES)].mean()[n >= 15]
        rows[mode] = per.mean()
        rows[f"{mode}_n_reviews"] = pd.Series(len(g), index=list(THEMES))
        rows[f"{mode}_rating_when_mentioned"] = pd.Series({k: g.loc[g[k], "rating"].mean() for k in THEMES})
    s = pd.DataFrame(rows)
    s.to_csv(OUT / "shot_logging_summary.csv")
    return s


def fig_themes(s: pd.DataFrame) -> None:
    d = s[["manual", "auto"]].sort_values("manual")
    fig, ax = plt.subplots(figsize=(9, 0.5 * len(d) + 1.9), dpi=200)
    h = 0.38
    y = range(len(d))
    ax.barh([i + h / 2 for i in y], d.manual, height=h, color=PHONE, edgecolor="white", linewidth=1,
            label="Phone apps, manual logging")
    ax.barh([i - h / 2 for i in y], d.auto, height=h, color=HW, edgecolor="white", linewidth=1,
            label="Hardware, automatic (Garmin, Arccos, Shot Scope)")
    for i, (a, b) in enumerate(zip(d.manual, d.auto)):
        ax.text(a + 0.004, i + h / 2, f"{a:.0%}", va="center", fontsize=8.5, color=TEXT_2)
        ax.text(b + 0.004, i - h / 2, f"{b:.0%}", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_yticks(list(y))
    ax.set_yticklabels(d.index, color=TEXT)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    style(ax)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="lower right", frameon=False, fontsize=9)
    titles(fig, ax, "Automatic tracking doesn't remove the work: users fix missed shots by hand",
           "Share of reviews mentioning shot tracking that raise each theme; average across apps "
           "(keyword-tagged, can overlap)")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "shot_logging_themes.png", facecolor="white")
    plt.close(fig)


def main() -> None:
    r = load()
    print(f"{len(r):,} reviews mention shot logging; mean rating {r.rating.mean():.2f}")
    print(r.groupby("mode", dropna=False).agg(n=("rating", "size"), rating=("rating", "mean")).round(2))
    s = summary(r)
    print((s * 1).round(3).to_string())
    fig_themes(s)
    for k in THEMES:
        g = r[r[k] & r["mode"].notna()].sort_values("thumbs_up", ascending=False).head(4)
        print(f"\n## {k}")
        for x in g.itertuples():
            sent = next((t for t in re.split(r"(?<=[.!?])\s+", x.full) if THEME_RES[k].search(t)), x.full)
            print(f"  {x.rating}★ [{x.app[:14]}] {sent[:170]}")
    print(f"\nfigure -> {FIG / 'shot_logging_themes.png'}")


if __name__ == "__main__":
    main()
