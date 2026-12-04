"""Do post-round reports / round reviews come up in reviews, and what do people say about them?

Finds reviews mentioning the time after a round (post-round, after the round, round summary/recap/analysis),
then tags the matching sentences (plus neighbours) by theme. Keyword rules, overlapping.

Outputs:
  figures/eda/round_report_themes.png
  data/processed/round_report_summary.csv
Run: uv run python src/round_report_reviews.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from eda_reviews import FIG, HW, OUT, PHONE, TEXT, TEXT_2, style, titles  # noqa: E402

AFTER = re.compile(
    r"post[\s-]?round|after (the|each|every|a|my|your) (round|game)|(round|game) (summary|summaries|report|recap|"
    r"review|analysis|breakdown|insights?)|\brecap|(stats|insights?|analysis|feedback) (after|afterwards)|"
    r"afterwards|end of (the|my|each|every) round|debrief|review (my|the|your) (round|game|shots|stats)", re.I)
THEMES = {
    "Enjoys reviewing the round": r"(love|enjoy|like|great|nice|cool|fun|helpful|useful|incredible|valuable|"
        r"detailed|informative|educational)[^.!?]{0,60}(stats|review|recap|summary|analy|feedback|see|look|shots|"
        r"round|insight)|(review|recap|analy[sz]|go(ing)? through|look(ing)? (back )?at|see)[^.!?]{0,40}"
        r"(stats|shots|round|game|performance)",
    "Shows what to work on": r"work on|improv|strengths?|weakness|losing strokes|lose strokes|where (i|you) (am |are )?"
        r"(los|gain)|opportunit|course management|shaved strokes|what (i|you) did well",
    "Has to fix shots or score after": r"\b(edit|editing|fix|fixing|correct|correcting|adjust|adjusting|change|changing|"
        r"rebuild|re-?enter|input|enter|entering)\b[^.!?]{0,40}(shot|score|putt|club|round|hole|stats|tracking)|"
        r"manually",
    "Sync / save fails after the round": r"sync|upload|transfer|not show|doesn'?t show|lost (everything|the|my)|"
        r"still playing|round is not finished|won'?t save|can'?t (see|save)|errored|crash|freez|hangs?\b",
    "Emailed summary": r"e-?mail",
    "Wants a better summary": r"(wish|would like|would love|doesn'?t give|no |not a|lack)[^.!?]{0,40}"
        r"(summary|recap|report|stats|email|chart|feedback)",
}
THEME_RES = {k: re.compile(v, re.I) for k, v in THEMES.items()}
AI = re.compile(r"\bai\b[^.!?]{0,40}(report|summary|recap|insight|analy|coach|feedback)|"
                r"(report|summary|recap|insight|analy|coach|feedback)[^.!?]{0,40}\bai\b", re.I)


def load() -> pd.DataFrame:
    r = pd.read_parquet(OUT / "reviews.parquet")
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    r["mentions"] = r.full.str.contains(AFTER)
    r["ai_report"] = r.full.str.contains(AI)
    m = r[r.mentions].copy()

    def window(t: str) -> str:
        s = re.split(r"(?<=[.!?])\s+", t)
        keep = {j for i, x in enumerate(s) if AFTER.search(x) for j in (i - 1, i, i + 1)}
        return " ".join(s[j] for j in sorted(keep) if 0 <= j < len(s))

    w = m.full.apply(window)
    for k, rx in THEME_RES.items():
        m[k] = w.str.contains(rx)
    return r, m


def fig_themes(m: pd.DataFrame) -> pd.DataFrame:
    d = m[m.group != "new_entrant_2025plus"]
    s = d.groupby("group")[list(THEMES)].mean().T[["phone_only", "hardware"]].sort_values("phone_only")
    n = d.group.value_counts()
    fig, ax = plt.subplots(figsize=(9, 0.5 * len(s) + 1.9), dpi=200)
    h = 0.38
    y = range(len(s))
    ax.barh([i + h / 2 for i in y], s.phone_only, height=h, color=PHONE, edgecolor="white", linewidth=1,
            label=f"Phone-only apps ({n['phone_only']} reviews)")
    ax.barh([i - h / 2 for i in y], s.hardware, height=h, color=HW, edgecolor="white", linewidth=1,
            label=f"Hardware companion apps ({n['hardware']} reviews)")
    for i, (a, b) in enumerate(zip(s.phone_only, s.hardware)):
        ax.text(a + 0.005, i + h / 2, f"{a:.0%}", va="center", fontsize=8.5, color=TEXT_2)
        ax.text(b + 0.005, i - h / 2, f"{b:.0%}", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_yticks(list(y))
    ax.set_yticklabels(s.index, color=TEXT)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    style(ax)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="lower right", frameon=False, fontsize=9)
    titles(fig, ax, "People like reviewing a round, but hardware users spend it fixing data",
           "Share of reviews mentioning the post-round experience that raise each theme "
           "(keyword-tagged, can overlap)")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "round_report_themes.png", facecolor="white")
    plt.close(fig)
    return s


def main() -> None:
    r, m = load()
    print(f"{len(m)} of {len(r):,} reviews mention the post-round experience ({len(m) / len(r):.1%}); "
          f"mean rating {m.rating.mean():.2f} vs {r.rating.mean():.2f}")
    print(m.groupby("group").agg(n=("rating", "size"), rating=("rating", "mean")).round(2))
    print(m.app.value_counts().head(8).to_string())
    s = fig_themes(m)
    print((s * 100).round(1).to_string())
    for k in THEMES:
        g = m[m[k]]
        print(f"\n## {k}: n={len(g)}, mean rating {g.rating.mean():.2f}")
        for x in g.sort_values("thumbs_up", ascending=False).head(3).itertuples():
            sent = next((t for t in re.split(r"(?<=[.!?])\s+", x.full) if THEME_RES[k].search(t)), "")
            print(f"  {x.rating}★ [{x.app[:14]}] {sent[:160]}")
    ai = r[r.ai_report]
    print(f"\nAI report/insight/coach mentions: {len(ai)}")
    for x in ai.itertuples():
        sent = next((t for t in re.split(r"(?<=[.!?])\s+", x.full) if AI.search(t)), "")
        print(f"  {x.rating}★ [{x.app[:14]}] {x.date.year} {sent[:170]}")
    s.to_csv(OUT / "round_report_summary.csv")


if __name__ == "__main__":
    main()
