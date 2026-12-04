"""Figure: unique independent (non-club) golf GPS apps released per month in the current year, by which
stores they are on, against the previous year's monthly average. An app on both stores counts once, in the
month of its first launch (unique_apps.py).
Run: uv run python src/plot_2026_monthly.py  ->  figures/golf_gps_2026_monthly.png
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).parent))
import flow_theme as ft  # noqa: E402
from unique_apps import load_unique  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
YEAR = 2026
# one hue in three steps: all are independent phone apps, split by where they are published
SEGMENTS = [("both", "Both stores", ft.NEON), ("ios", "App Store only", "#8cc43a"),
            ("android", "Google Play only", "#5a8226")]
# Milestones: (date, label, label height as a share of the tallest bar, color).
# A month's bar spans x = month ± 0.5. Author's own milestones in full white, outside events dimmer.
MILESTONES = [
    (pd.Timestamp(2026, 3, 1), "STARTED BUILDING MY APP<br>MARCH", 1.16, ft.TEXT),
    (pd.Timestamp(2026, 4, 16), "CLAUDE OPUS 4.7 (APR 16) +<br>CLAUDE DESIGN (APR 17)", 0.86, ft.TEXT_DIM),
    (pd.Timestamp(2026, 11, 26), "RELEASED MY APP<br>THANKSGIVING, NOV 26", 1.16, ft.TEXT),
]

df = load_unique()
ind = df[~df.is_club_app]
last = ind.released.max()
cur = ind[(ind.released.dt.year == YEAR) & (ind.released < last.to_period("M").start_time)]  # drop partial month
m = (cur.groupby([cur.released.dt.month, "stores"]).size().unstack(fill_value=0)
     .reindex(columns=[k for k, _, _ in SEGMENTS], fill_value=0))
prev_avg = (ind.released.dt.year == YEAR - 1).sum() / 12
club_avg = (df.is_club_app & (df.released.dt.year == YEAR)).sum() / len(m)
total = m.sum(axis=1)

x = list(m.index)
growth = total[max(x)] / total[min(x)]
fig = go.Figure()
gap = dict(width=2, color=ft.NAVY_950)
months = [pd.Timestamp(YEAR, mo, 1).strftime("%b") for mo in x]
for key, name, color in SEGMENTS:
    fig.add_bar(x=x, y=m[key], name=name, marker=dict(color=color, line=gap), customdata=months,
                hovertemplate="%{customdata}: %{y} apps, " + name.lower() + "<extra></extra>")
# legend entry for the dashed average line
fig.add_scatter(x=[None], y=[None], mode="lines", name=f"{YEAR - 1} monthly average ({prev_avg:.0f})",
                line=dict(color=ft.TEXT_DIM, width=1.5, dash="dot"))
fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=prev_avg, y1=prev_avg,
              line=dict(color=ft.TEXT_DIM, width=1.5, dash="dot"))
fig.update_layout(barmode="stack", bargap=0.28)
fig.update_xaxes(tickvals=x, ticktext=[pd.Timestamp(YEAR, mo, 1).strftime("%b").upper() for mo in x],
                 range=[min(x) - 0.6, max(x) + 0.6], showgrid=False, showline=True)
fig.update_yaxes(range=[0, total.max() * 1.3])

# selective direct labels: first month, peak month, last full month
for mo in sorted({min(x), total.idxmax(), max(x)}):
    ft.end_label(fig, mo, total[mo], f"{total[mo]}", color=ft.TEXT, yanchor="bottom", yshift=4)


def date_x(d: pd.Timestamp) -> float:
    return d.month - 0.5 + (d.day - 1) / d.days_in_month


for d, label, h, color in MILESTONES:
    xd = date_x(d)
    right_side = xd < (min(x) + max(x)) / 2
    fig.add_shape(type="line", x0=xd, x1=xd, y0=0, y1=total.max() * (h + 0.1), line=dict(color=color, width=1.5))
    fig.add_annotation(x=xd, y=total.max() * h, text=label, showarrow=False, align="left" if right_side else "right",
                       xanchor="left" if right_side else "right", yanchor="bottom", xshift=8 if right_side else -8,
                       bgcolor=ft.NAVY_950, font=dict(family=ft.MONO, size=12, color=color))

ft.frame(fig, f"Independent golf GPS app releases grew ~{growth:.0f}× during {YEAR}",
         f"New independent golf GPS apps per month, US App Store + Google Play; apps on both stores count once "
         f"(Jan–{pd.Timestamp(YEAR, max(x), 1):%b} {YEAR})",
         note=f"Excludes single-course/club apps (~{club_avg:.0f}/month, flat). Apps still listed on "
              f"{last:%b %-d, %Y}; {YEAR} apps have had little time to be removed, so earlier months are slightly "
              "undercounted.", plot_height=440)
ft.save(fig, ROOT / "figures/golf_gps_2026_monthly.png")
print(m.assign(total=total).to_string())
