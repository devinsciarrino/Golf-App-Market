"""Figure: independent (non-club) golf GPS apps released per month in the current year, by store,
against the previous year's monthly average.
Run: uv run python src/plot_2026_monthly.py  ->  figures/golf_gps_2026_monthly.png
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
YEAR = 2026
IOS, ANDROID = "#257de0", "#f47230"  # categorical slots 1, 2
TEXT, TEXT_2 = "#191919", "#666666"
# Milestones: (date, label, label height as a share of the tallest bar, color).
# A month's bar spans x = month ± 0.5. Author's own milestones in black, outside events in gray.
MILESTONES = [
    (pd.Timestamp(2026, 3, 1), "Started building my app\n(March)", 1.17, TEXT),
    (pd.Timestamp(2026, 4, 16), "Claude Opus 4.7 (Apr 16) +\nClaude Design (Apr 17)", 0.80, TEXT_2),
    (pd.Timestamp(2026, 11, 26), "Released my app\n(Thanksgiving, Nov 26)", 1.17, TEXT),
]

df = pd.read_csv(ROOT / "data/processed/apps.csv", parse_dates=["released"])
ind = df[~df.is_club_app & df.released.notna()]
last = ind.released.max()
cur = ind[(ind.released.dt.year == YEAR) & (ind.released < last.to_period("M").start_time)]  # drop partial month
m = cur.groupby([cur.released.dt.month, "store"]).size().unstack(fill_value=0).reindex(columns=["ios", "android"])
prev_avg = (ind.released.dt.year == YEAR - 1).sum() / 12
club_avg = (df.is_club_app & (df.released.dt.year == YEAR)).sum() / len(m)
total = m.sum(axis=1)

plt.rcParams.update({"font.family": "sans-serif", "font.size": 11})
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
x = m.index
ax.bar(x, m.ios, width=0.68, color=IOS, edgecolor="white", linewidth=1.5, label="App Store")
ax.bar(x, m.android, bottom=m.ios, width=0.68, color=ANDROID, edgecolor="white", linewidth=1.5, label="Google Play")

# selective direct labels: first month, peak month, last full month
for mo in sorted({x.min(), total.idxmax(), x.max()}):
    ax.text(mo, total[mo] + 1, f"{total[mo]}", ha="center", va="bottom", color=TEXT, fontsize=11, fontweight="bold")

ax.axhline(prev_avg, color=TEXT_2, linewidth=1, linestyle=(0, (3, 3)),
           label=f"{YEAR - 1} monthly average ({prev_avg:.0f})")

growth = total[x.max()] / total[x.min()]
ax.set_title(f"Independent golf GPS app releases grew ~{growth:.0f}× during {YEAR}", loc="left", fontsize=14,
             fontweight="bold", color=TEXT, pad=26)
ax.text(0, 1.02, f"New independent golf GPS apps per month, US App Store + Google Play "
        f"(Jan–{pd.Timestamp(YEAR, x.max(), 1):%b} {YEAR})", transform=ax.transAxes, color=TEXT_2, fontsize=10)
ax.set_xticks(x)
ax.set_xticklabels([pd.Timestamp(YEAR, mo, 1).strftime("%b") for mo in x], color=TEXT_2)
ax.tick_params(axis="y", colors=TEXT_2, length=0)
ax.tick_params(axis="x", length=0)
ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.8)
ax.set_axisbelow(True)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#bdbdbd")
ax.set_ylabel("Apps released", color=TEXT_2)
ax.set_ylim(0, total.max() * 1.38)
ax.legend(loc="upper left", frameon=False, fontsize=10, labelcolor=TEXT, ncol=3)


def date_x(d: pd.Timestamp) -> float:
    return d.month - 0.5 + (d.day - 1) / d.days_in_month


for d, label, h, color in MILESTONES:
    xd = date_x(d)
    right_side = xd < (x.min() + x.max()) / 2
    ax.axvline(xd, color=color, linewidth=1.5, ymax=0.86)
    ax.text(xd + (0.12 if right_side else -0.12), total.max() * h, label, color=color, fontsize=9.5,
            ha="left" if right_side else "right", va="bottom",
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
fig.text(0.01, 0.012, f"Excludes single-course/club apps (~{club_avg:.0f}/month, flat). Apps still listed on "
         f"{last:%b %-d, %Y}.\n{YEAR} apps have had little time to be removed, so earlier months are slightly "
         f"undercounted.", color=TEXT_2, fontsize=8.5)
fig.tight_layout(rect=(0, 0.06, 1, 1))
out = ROOT / "figures/golf_gps_2026_monthly.png"
fig.savefig(out, facecolor="white")
print(f"saved {out}")
print(m.assign(total=total).to_string())
