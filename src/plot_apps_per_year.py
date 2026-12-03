"""Figure: golf GPS apps released per year (US App Store + Google Play), independent vs. club apps.

Counts apps still listed today by original release year (survivorship: removed apps are missing).
Run: uv run python src/plot_apps_per_year.py  ->  figures/apps_per_year.png
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
START = 2015
INDEPENDENT, CLUB = "#257de0", "#c8c8c8"  # categorical slot 1; neutral gray for context series
TEXT, TEXT_2 = "#191919", "#666666"

df = pd.read_csv(ROOT / "data/processed/apps.csv", parse_dates=["released"])
df = df[df.released.notna()]
df["year"] = df.released.dt.year
t = (df[df.year >= START].groupby(["year", "is_club_app"]).size().unstack(fill_value=0)
     .rename(columns={False: "independent", True: "club"}))
last_date = df.released.max()

plt.rcParams.update({"font.family": "sans-serif", "font.size": 11})
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
x = t.index.astype(int)
ax.bar(x, t.independent, width=0.68, color=INDEPENDENT, edgecolor="white", linewidth=1.5, label="Independent apps")
ax.bar(x, t.club, bottom=t.independent, width=0.68, color=CLUB, edgecolor="white", linewidth=1.5,
       label="Single-course / club apps")

# selective direct labels: independent-app counts for the years that carry the story
for yr in (2024, 2025, 2026):
    v = t.loc[yr, "independent"]
    ax.text(yr, v / 2, f"{v}", ha="center", va="center", color="white", fontsize=11, fontweight="bold")

# breakpoint: "vibe coding" coined Feb 2025
ax.axvline(2024.5 + 1 / 12, color=TEXT_2, linewidth=1, linestyle=(0, (3, 3)))
ax.text(2024.5 + 1 / 12 - 0.12, ax.get_ylim()[1] * 0.97, "“Vibe coding” coined\n(Feb 2025)", ha="right", va="top",
        color=TEXT_2, fontsize=9.5)

ax.set_title("Independent golf GPS apps surged in 2025–26; club apps stayed flat",
             loc="left", fontsize=14, fontweight="bold", color=TEXT, pad=26)
ax.text(0, 1.02, f"Golf GPS apps by original release year, US App Store + Google Play (2026 through "
        f"{last_date:%b %-d})", transform=ax.transAxes, color=TEXT_2, fontsize=10)
ax.set_xticks(x)
ax.set_xticklabels([str(y) if y != 2026 else "2026*" for y in x], color=TEXT_2)
ax.tick_params(axis="y", colors=TEXT_2, length=0)
ax.tick_params(axis="x", length=0)
ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.8)
ax.set_axisbelow(True)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#bdbdbd")
ax.set_ylabel("Apps released", color=TEXT_2)
ax.legend(loc="upper left", frameon=False, fontsize=10, labelcolor=TEXT)
fig.text(0.01, 0.01, "*Partial year. Counts only apps still listed in Dec 2026; apps removed from the stores are "
         "not included, so earlier years are undercounted.", color=TEXT_2, fontsize=8.5)
fig.tight_layout(rect=(0, 0.03, 1, 1))
out = ROOT / "figures/apps_per_year.png"
fig.savefig(out, facecolor="white")
print(f"saved {out}")
print(t.to_string())
