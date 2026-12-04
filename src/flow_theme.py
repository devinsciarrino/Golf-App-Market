"""Shared Plotly chart style, in the look of the Flow Golf app (Looper/UI/Color+Extensions.swift, dark theme).

Navy surfaces, Flow's neon green as the lead color, amber and blue as the other accents, bold system
type for headlines and monospaced uppercase for labels and data, the way the app sets its DataBlocks.

Color meanings, the same on every chart:
  NEON   phone-only apps (or the main series when there is one)
  AMBER  hardware companion apps
  BLUE   new apps (2025+), or a second, unrelated series
  MUTED  context (club apps, other features)
Checked with the dataviz palette validator on the panel color #0a1628: neon/blue/amber pass colorblind
(worst ΔE 8.9, deutan) and normal-vision separation and 3:1 contrast. Neon and amber are brighter than
the validator's lightness band; they are kept because they are the app's own colors.

Usage:
    fig = go.Figure(...)
    frame(fig, "Title", "Subtitle", note="Footnote", plot_height=420)
    save(fig, FIG / "name.png")
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio

REPO = "github.com/devinsciarrino/Golf-App-Market"
SOURCE = "Source: US App Store & Google Play, Dec 2026"
KICKER = "GOLF GPS MARKET · 2026"

NAVY_950, NAVY_900, NAVY_800 = "#05101f", "#0a1628", "#0f1f36"
LINE = "rgba(146,180,224,0.14)"
LINE_STRONG = "rgba(146,180,224,0.28)"
NEON, NEON_DIM, NEON_GLOW = "#b6ff3c", "#8fd323", "rgba(182,255,60,0.35)"
AMBER, RED, BLUE, CYAN = "#ffb547", "#ff4d6d", "#4da6ff", "#7ce7ff"
MUTED = "#3a4b63"
TEXT, TEXT_DIM, TEXT_FAINT = "#f2f6fb", "rgba(242,246,251,0.62)", "rgba(242,246,251,0.38)"

SANS = "system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif"
MONO = "Menlo, 'SF Mono', Consolas, monospace"

WIDTH = 1200  # px; exported at 2x
PAD = 48      # outer padding, px

pio.templates["flow"] = go.layout.Template(layout=go.Layout(
    font=dict(family=SANS, size=15, color=TEXT),
    paper_bgcolor=NAVY_950, plot_bgcolor=NAVY_950,
    colorway=[NEON, AMBER, BLUE, CYAN, RED],
    xaxis=dict(gridcolor=LINE, zeroline=False, linecolor=LINE_STRONG, ticks="", showline=False,
               tickfont=dict(family=MONO, size=13, color=TEXT_DIM), title_font=dict(family=MONO, size=13,
                                                                                    color=TEXT_DIM)),
    yaxis=dict(gridcolor=LINE, zeroline=False, linecolor=LINE_STRONG, ticks="", showline=False,
               tickfont=dict(family=MONO, size=13, color=TEXT_DIM), title_font=dict(family=MONO, size=13,
                                                                                    color=TEXT_DIM)),
    legend=dict(orientation="h", x=0, xanchor="left", y=1.0, yanchor="bottom", bgcolor="rgba(0,0,0,0)",
                font=dict(family=MONO, size=13, color=TEXT_DIM), itemsizing="constant", traceorder="normal"),
    bargap=0.3, barcornerradius=3,
    hoverlabel=dict(bgcolor=NAVY_800, bordercolor=LINE_STRONG, font=dict(family=MONO, size=13, color=TEXT)),
))
pio.templates.default = "flow"


def _wrap(text: str, size: float, width_px: float, char_w: float = 0.52) -> list[str]:
    """Wrap to the pixel width, estimating each character at char_w × font size."""
    if not text:
        return []
    chars = max(20, int(width_px / (size * char_w)))
    return [ln for para in text.split("\n") for ln in (textwrap.wrap(para, chars) or [""])]


def mono(text: str) -> str:
    """Uppercase, the way the app sets its labels."""
    return text.upper()


def frame(fig: go.Figure, title: str, subtitle: str = "", note: str = "", plot_height: int = 440,
          legend: bool | None = None, left: int = 40, right: int = 0, xlabels: int = 44) -> go.Figure:
    """Kicker, title and subtitle at the top; footnote, rule and source line at the bottom.
    plot_height is the plot area in px; the figure grows to fit the header and footer.
    left/right add margin for long tick labels or end labels; xlabels is the room under the plot."""
    inner = WIDTH - 2 * PAD
    t_lines = _wrap(title, 28, inner, 0.48)
    s_lines = _wrap(subtitle, 16, inner, 0.5)
    n_lines = _wrap(note, 12, inner, 0.5)
    if legend is None:
        legend = any(t.name and t.showlegend is not False for t in fig.data)

    def esc(lines: list[str]) -> list[str]:  # "$" pairs would otherwise render as LaTeX
        return [ln.replace("$", "&#36;") for ln in lines]

    t_lines, s_lines, n_lines = esc(t_lines), esc(s_lines), esc(n_lines)
    items = []  # (text, x px from left, y px from top, xanchor, yanchor, font)
    y = PAD - 10
    items.append((KICKER, PAD, y, "left", "top", dict(family=MONO, size=12, color=NEON)))
    y += 24
    items.append(("<br>".join(t_lines), PAD, y, "left", "top", dict(family=SANS, size=28, color=TEXT, weight=700)))
    y += 36 * len(t_lines) + 8
    if s_lines:
        items.append(("<br>".join(s_lines), PAD, y, "left", "top", dict(family=SANS, size=16, color=TEXT_DIM)))
        y += 23 * len(s_lines)
    top = y + (56 if legend else 26)

    foot = 34 + 30 + (18 * len(n_lines) + 18 if n_lines else 0)
    bottom = foot + xlabels
    height = top + plot_height + bottom
    items += [(mono(SOURCE), PAD, height - 26, "left", "bottom", dict(family=MONO, size=11, color=TEXT_FAINT)),
              (mono(REPO), WIDTH - PAD, height - 26, "right", "bottom",
               dict(family=MONO, size=11, color=TEXT_FAINT))]
    rule_y = height - 54
    if n_lines:
        items.append(("<br>".join(n_lines), PAD, rule_y - 14, "left", "bottom",
                      dict(family=SANS, size=12, color=TEXT_DIM)))

    ml, mr = PAD + left, PAD + right
    plot_w = WIDTH - ml - mr

    def px(xp: float, yp: float) -> tuple[float, float]:
        return (xp - ml) / plot_w, 1 - (yp - top) / plot_height

    fig.update_layout(width=WIDTH, height=height, margin=dict(l=ml, r=mr, t=top, b=bottom, autoexpand=False),
                      showlegend=legend)
    if legend and fig.layout.legend.x in (None, 0):
        fig.update_layout(legend=dict(x=px(PAD - 8, 0)[0], xanchor="left", y=1, yanchor="bottom"))
    for text, xp, yp, xa, ya, font in items:
        x, y = px(xp, yp)
        fig.add_annotation(text=text, x=x, y=y, xref="paper", yref="paper", xanchor=xa, yanchor=ya,
                           align="left", showarrow=False, font=font)
    x0, y0 = px(PAD, rule_y)
    x1, _ = px(WIDTH - PAD, rule_y)
    fig.add_shape(type="line", xref="paper", yref="paper", x0=x0, x1=x1, y0=y0, y1=y0, line=dict(color=LINE,
                                                                                            width=1))
    return fig


def end_label(fig: go.Figure, x, y, text: str, color: str = TEXT_DIM, **kw) -> None:
    """A small monospaced data label."""
    fig.add_annotation(x=x, y=y, text=text, showarrow=False, font=dict(family=MONO, size=12, color=color), **kw)


def save(fig: go.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_image(path, scale=2)
    print(f"saved {path}")


# --- Chart builders -------------------------------------------------------------------------------

def label_width(labels, size: float = 15) -> int:
    """Left margin (px beyond PAD) to fit the longest category label."""
    return int(max(len(str(s)) for s in labels) * size * 0.52) + 14


def hbars(cats: list, series: list[tuple], fmt=lambda v: f"{v:.0%}", tickformat: str = ".0%",
          row_px: int = 46, xmax: float | None = None, label_texts: list | None = None,
          display: dict | None = None) -> tuple[go.Figure, int, int]:
    """Horizontal bars, one row per category, first category on top. series = [(name, values, color), ...]
    (several series are grouped; the first sits on top within its row). Returns (fig, plot_height, left)."""
    shown = [display.get(c, c) if display else c for c in cats]
    fig = go.Figure()
    for k, (name, vals, color) in enumerate(reversed(series)):
        vals = list(vals)
        texts = (label_texts[len(series) - 1 - k] if label_texts else [fmt(v) for v in vals])
        fig.add_bar(y=shown, x=vals, name=name, orientation="h", marker=dict(color=color, line=dict(width=0)),
                    text=texts, textposition="outside", cliponaxis=False,
                    textfont=dict(family=MONO, size=12, color=TEXT_DIM),
                    hovertemplate="%{y}: %{x:" + tickformat + "}<extra>" + (name or "") + "</extra>")
    top = max(max(v) for _, v, _ in series)
    fig.update_layout(barmode="group", bargap=0.32 if len(series) > 1 else 0.38, bargroupgap=0.12,
                      legend=dict(traceorder="reversed"))
    fig.update_yaxes(categoryorder="array", categoryarray=list(reversed(shown)), showgrid=False,
                     tickfont=dict(family=SANS, size=15, color=TEXT), ticksuffix="  ")
    fig.update_xaxes(tickformat=tickformat, range=[0, xmax or top * 1.14], showline=True)
    rows = len(cats) * (row_px + (14 * (len(series) - 1)))
    if len(series) == 1:
        fig.update_layout(showlegend=False)
    return fig, rows, label_width(shown)


def year_lines(t, groups: list[tuple], fmt=lambda v: f"{v:.2f}", tickformat: str = "") -> go.Figure:
    """One line per group over years, labeled at both ends. groups = [(column, label, color), ...]."""
    fig = go.Figure()
    for col, label, color in groups:
        fig.add_scatter(x=list(t.index), y=t[col], mode="lines+markers", name=label, showlegend=False,
                        line=dict(color=color, width=2.5), marker=dict(size=10, color=color,
                                                                       line=dict(width=2, color=NAVY_950)),
                        hovertemplate="%{x}: %{y:" + (tickformat or ".2f") + "}<extra>" + label + "</extra>")
        end_label(fig, t.index[-1], t[col].iloc[-1], f"{label.upper()}  {fmt(t[col].iloc[-1])}", color=color,
                  xanchor="left", xshift=12)
        end_label(fig, t.index[0], t[col].iloc[0], fmt(t[col].iloc[0]), xanchor="right", xshift=-12)
    fig.update_xaxes(tickvals=list(t.index), range=[t.index[0] - 0.6, t.index[-1] + 2.2], showgrid=False,
                     showline=True)
    fig.update_yaxes(tickformat=tickformat)
    return fig
