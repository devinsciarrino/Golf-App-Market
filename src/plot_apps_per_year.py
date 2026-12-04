"""Figure: golf GPS apps released per year (US App Store + Google Play), independent vs. club apps.

Counts unique apps still listed today by first release year (an app on both stores counts once, dated by its
first launch; see unique_apps.py). Survivorship: removed apps are missing.
Run: uv run python src/plot_apps_per_year.py  ->  figures/apps_per_year.png
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).parent))
import flow_theme as ft  # noqa: E402
from unique_apps import load_unique  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
START = 2015

df = load_unique()
df["year"] = df.released.dt.year
t = (df[df.year >= START].groupby(["year", "is_club_app"]).size().unstack(fill_value=0)
     .rename(columns={False: "independent", True: "club"}))
last_date = df.released.max()
x = [str(y) if y != 2026 else "2026*" for y in t.index]

fig = go.Figure()
fig.add_bar(x=x, y=t.independent, name="Independent apps", marker=dict(color=ft.NEON, line=dict(width=2, color=ft.NAVY_950)),
            text=[f"{v}" if y in (2024, 2025, 2026) else "" for y, v in t.independent.items()],
            textposition="inside", insidetextanchor="middle",
            textfont=dict(family=ft.MONO, size=15, color=ft.NAVY_950, weight=700),
            hovertemplate="%{x}: %{y} independent apps<extra></extra>")
fig.add_bar(x=x, y=t.club, name="Single-course / club apps", marker=dict(color=ft.MUTED, line=dict(width=2, color=ft.NAVY_950)),
            hovertemplate="%{x}: %{y} club apps<extra></extra>")
fig.update_layout(barmode="stack", bargap=0.28)
fig.update_xaxes(type="category", showgrid=False, showline=True)
fig.update_yaxes(rangemode="tozero")

# breakpoint: "vibe coding" coined Feb 2025 (between the 2024 and 2025 bars)
fig.add_shape(type="line", x0=9.5 + 1 / 12, x1=9.5 + 1 / 12, y0=0, y1=1, yref="paper",
              line=dict(color=ft.TEXT_FAINT, width=1.5, dash="dot"))
fig.add_annotation(x=9.5 + 1 / 12, y=1, yref="paper", xanchor="right", yanchor="top", xshift=-8, showarrow=False,
                   align="right", text="“VIBE CODING” COINED<br>FEB 2025",
                   font=dict(family=ft.MONO, size=12, color=ft.TEXT_DIM))

ft.frame(fig, "Independent golf GPS apps surged in 2025–26; club apps stayed flat",
         f"Golf GPS apps by first release year, US App Store + Google Play; apps on both stores count once "
         f"(2026 through {last_date:%b %-d})",
         note="*Partial year. Counts only apps still listed in Dec 2026; apps removed from the stores are not "
              "included, so earlier years are undercounted.", plot_height=430)
ft.save(fig, ROOT / "figures/apps_per_year.png")
print(t.to_string())
