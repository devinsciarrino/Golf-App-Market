"""Competition map: hardware needed (x) vs. effort to log a shot (y).

Placements are researcher-coded (judgment), from each app's store description and what its reviewers
report, not measured. Basis for every placement is in PLACEMENTS. Apps without enough evidence on how
shot tracking works are left off (listed in EXCLUDED). Marker size = total store ratings (popularity).

Run: uv run python src/plot_competition_map.py  ->  figures/competition_map.png
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).parent))
import flow_theme as ft  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PHONE, HW, NEW = ft.NEON, ft.AMBER, ft.BLUE
TEXT, TEXT_2 = ft.TEXT, ft.TEXT_DIM

HARDWARE = ["Phone only", "Smartwatch\n(one you may own)", "Golf device /\nwearable", "Sensors on\nevery club"]
EFFORT = ["Score only\n(no shot tracking)", "Unlock, open the app,\ntap for each shot", "One tap per shot,\nno unlocking",
          "Automatic"]

# (label, hardware level, effort level, group, ios_id, android_id, verified, basis)
PLACEMENTS = [
    ("Flow Golf", 0, 2, "mine", "6807183088", None, True,
     "own listing: one tap per shot; Live Activity LOG button on the Lock Screen; no sensors"),
    ("18Birdies", 0, 1, "phone_only", "892700751", "com.squarevalley.i8birdies", True,
     "reviews: 'track shots manually depending how much you want to input'"),
    ("18Birdies\n+ watch", 1, 3, "phone_only", None, None, True,
     "listing: Apple Watch automatic swing detection; reviews: auto track often wrong/missed"),
    ("Golf Playbook", 0, 2, "new_entrant_2025plus", "1557162395", None, False,
     "listing: 'Record shots from your lock screen with one tap' (2024; 19 ratings, none mention it)"),
    ("Golf Scout", 0, 2, "new_entrant_2025plus", "6720764908", None, False,
     "listing (Pro): 'tap Mark shot ... from the Lock Screen and Dynamic Island without unlocking' (2024; 0 ratings)"),
    ("Golf Tournament Stats", 0, 2, "new_entrant_2025plus", "6777778349", None, False,
     "listing: 'Put Tag a Shot on the Action Button, Control Center, or the Lock Screen' (2026; 4 ratings)"),
    ("Teech", 0, 1, "new_entrant_2025plus", "6499589827", None, True,
     "listing: '\"At my ball\" mode: one tap per shot' inside the app"),
    ("Golf Pad", 0, 1, "phone_only", "446320556", "com.contorra.golfpad", True,
     "reviews: 'enter which club I use each time I take a shot'; watch tracking is premium"),
    ("Golf Pad\n+ Tags", 3, 2, "phone_only", None, None, True,
     "NFC tag on each club, tap it to the phone in your pocket; reviews: 'tags make it super easy', "
     "some 'broke off' or are 'fiddly to get them to respond'"),
    ("SwingU", 0, 1, "phone_only", "332116103", "com.swingbyswing", True,
     "listing: shot tracking with club distances; no automatic claim"),
    ("Hole19", 0, 1, "phone_only", "794462227", "com.hole19golf.hole19.beta", True,
     "reviews: 'have to enter the club and the lie of previous shot'"),
    ("Golfshot", 0, 1, "phone_only", "622851626", "com.shotzoom.golfshot2", True,
     "listing: phone shot tracking; auto tracking only via Apple Watch (Pro)"),
    ("Golfshot + Apple\nWatch (Pro)", 1, 3, "phone_only", None, None, True,
     "listing: Auto Shot Tracking via Apple Watch ML; reviews: 'failed to record about 1/3 of my shots'"),
    ("GolfLogix", 0, 1, "phone_only", "322399059", "com.golflogix.ui", True,
     "reviews: 'select a club and chart its yardage'"),
    ("TheGrint", 0, 1, "phone_only", "532085262", None, True,
     "reviews: 'forget to pick a club'; 'too many taps'"),
    ("mScorecard", 0, 1, "phone_only", None, "com.velocor.mScorecard", True,
     "reviews: mark location and select club per shot"),
    ("GHIN", 0, 0, "phone_only", "491796218", "com.advancedmobile.android.ghin", True,
     "listing: score posting, handicap, GPS; no shot tracking"),
    ("Golf GameBook", 0, 0, "phone_only", None, "com.freedropinnovations.gamebookInter", True,
     "listing: scorecard + measure a shot; no shot-by-shot tracking"),
    ("WhyGolf", 0, 1, "new_entrant_2025plus", "6474037999", "com.whygolf.mobileapp", True,
     "listing claims automatic, but reviews describe 'marking and tracking the ball across each hole'"),
    ("Putty", 0, 1, "new_entrant_2025plus", None, "com.WilliamJones.PuttyGolf", True,
     "listing: 'log shots with club, distance, and result'; no hardware"),
    ("Barkie (claimed)", 0, 3, "new_entrant_2025plus", "6754779305", None, False,
     "listing claims phone-only background tracking 'while not tapping a screen'; 20 reviews never mention it"),
    ("Arccos Air", 2, 3, "hardware", "841396631", "com.arccosgolf.androidFlagship", True,
     "listing: pocket wearable auto-detects shots (first year free); reviews: missed shots, manual fixes"),
    ("Arccos sensors", 3, 3, "hardware", None, None, True,
     "listing: Smart Sensors on every club; reviews: 'manually adding shots and trying to catch up'"),
    ("Garmin Golf", 2, 3, "hardware", "1192480582", "com.garmin.android.apps.golf", True,
     "requires a Garmin golf watch/device; reviews: 'auto shot tracking', 'correct autoshot problems'"),
    ("Shot Scope", 3, 3, "hardware", "1144077203", "com.shotscope", True,
     "listing: shot tracking device with club tags; reviews: 'adding missed shots after the round'"),
    ("Blue Tees", 2, 1, "hardware", "6448720121", "com.bluetees", True,
     "device companion; reviews: 'you have to input each club that you used at each hit'"),
]
EXCLUDED = ["Bushnell", "TAG Heuer", "Voice Caddie", "Grassy", "GCaddie", "Matchups", "GolfN", "Pinned",
            "Yards Golf"]
UPGRADES = [("Golf Pad", "Golf Pad\n+ Tags"), ("18Birdies", "18Birdies\n+ watch"), ("Golfshot", "Golfshot + Apple\nWatch (Pro)"),
            ("Arccos Air", "Arccos sensors")]
MISSED = re.compile(r"miss(es|ed|ing)? (a lot of |many |some )?shots|didn'?t (pick up|record|register|detect|track)|"
                    r"(not|never) (pick|record|detect|track)(ing|ed|s)? (up )?(my |the |a )?shots?|"
                    r"(add|adding|added|enter|entering) (the )?(missed |missing )?shots|manually (add|enter|record)|"
                    r"ghost shots?|phantom", re.I)


def popularity() -> dict:
    ios = json.loads((ROOT / "data/raw/appstore/apps.json").read_text())
    andr = json.loads((ROOT / "data/raw/playstore/apps.json").read_text())
    out = {}
    for label, *_ , ios_id, and_id, _v, _b in [(p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7]) for p in PLACEMENTS]:
        n = (ios.get(ios_id or "", {}).get("userRatingCount") or 0) + (andr.get(and_id or "", {}).get("ratings") or 0)
        out[label] = n
    for a, b in UPGRADES:  # upgrade modes share the parent app's size
        out[b] = out[a]
    return out


def missed_shot_rates() -> pd.Series:
    r = pd.read_parquet(ROOT / "data/processed/reviews.parquet")
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    r["brand"] = r.app.str.extract(r"^(Arccos|Garmin|Golfshot|Shot Scope|18Birdies|Golf Pad|SwingU|Hole19)",
                                   expand=False)
    r = r.dropna(subset=["brand"])
    return r.groupby("brand").full.apply(lambda s: s.str.contains(MISSED).mean())


def main() -> None:
    pop = popularity()
    miss = missed_shot_rates()
    print("Share of reviews mentioning missed shots / manual fixes:\n", (miss * 100).round(1).to_string())

    fig = go.Figure()
    for v in np.arange(0.5, 3.5, 1):
        fig.add_shape(type="line", x0=v, x1=v, y0=-0.5, y1=3.5, line=dict(color=ft.LINE, width=1), layer="below")
        fig.add_shape(type="line", x0=-0.5, x1=3.5, y0=v, y1=v, line=dict(color=ft.LINE, width=1), layer="below")
    # the target niche: phone only, low effort
    fig.add_shape(type="rect", x0=-0.5, x1=0.5, y0=1.5, y1=3.5, fillcolor="rgba(182,255,60,0.07)",
                  line=dict(color=ft.NEON_GLOW, width=1), layer="below")
    fig.add_annotation(x=-0.46, y=3.44, text=ft.mono("Low effort, no hardware"), xanchor="left", yanchor="top",
                       showarrow=False, font=dict(family=ft.MONO, size=12, color=PHONE, weight=700))

    # spread markers sharing a cell. Crowded cells: two columns, labels to the right of each marker.
    cells: dict = {}
    for p in PLACEMENTS:
        cells.setdefault((p[1], p[2]), []).append(p)
    upgrade_sources = {a for a, _ in UPGRADES}
    pos, label_side = {}, {}
    for (hx, ey), items in cells.items():
        n = len(items)
        if any(q[3] == "mine" for q in items):  # Flow's cell: star on the left, others listed on the right
            others = sorted((q for q in items if q[3] != "mine"), key=lambda q: -pop[q[0]])
            pos["Flow Golf"] = (hx - 0.12, ey - 0.12)
            for k, p in enumerate(others):
                pos[p[0]] = (hx - 0.42, ey + 0.4 - k * 0.15)
                label_side[p[0]] = "right"
            continue
        items = sorted(items, key=lambda q: -pop[q[0]])
        if n > 3:
            per_col = int(np.ceil(n / 2))
            # upgrade sources go to the top of the right column so their arrows don't cross other labels
            src = [q for q in items if q[0] in upgrade_sources]
            rest = [q for q in items if q[0] not in upgrade_sources]
            items = rest[:per_col] + src + rest[per_col:]
            for k, p in enumerate(items):
                col, row = divmod(k, per_col)
                pos[p[0]] = (hx - 0.4 + col * 0.48, ey + 0.36 - row * 0.72 / max(per_col - 1, 1))
                label_side[p[0]] = "right"
        else:
            items = sorted(items, key=lambda q: q[0] in upgrade_sources)  # sources sit next to their target
            for k, p in enumerate(items):
                pos[p[0]] = (hx + (k - (n - 1) / 2) * 0.48, ey + 0.08)
                label_side[p[0]] = "above" if p[0] in {b for _, b in UPGRADES if "\n" in b} else "below"

    colors = {"phone_only": PHONE, "hardware": HW, "new_entrant_2025plus": NEW}
    arrow = "rgba(242,246,251,0.45)"
    for a, b in UPGRADES:
        (x0, y0), (x1, y1) = pos[a], pos[b]
        dx, dy = x1 - x0, y1 - y0
        L = np.hypot(dx, dy)
        x0, y0 = x0 + dx / L * 0.09, y0 + dy / L * 0.09  # start just off the source marker
        x1, y1 = x1 - dx / L * 0.1, y1 - dy / L * 0.1
        rad = (-0.12 if dx > 2 else 0.25) if y1 > y0 else 0
        cx, cy = (x0 + x1) / 2 + rad * dy, (y0 + y1) / 2 - rad * dx  # quadratic control point (arc3)
        fig.add_shape(type="path", path=f"M {x0},{y0} Q {cx},{cy} {x1},{y1}",
                      line=dict(color=arrow, width=1.5, dash="dash"))
        t = 0.92  # arrowhead: point along the curve's last stretch
        ax_ = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1
        ay_ = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1
        fig.add_annotation(x=x1, y=y1, ax=ax_, ay=ay_, axref="x", ayref="y", text="", showarrow=True,
                           arrowhead=2, arrowsize=1.3, arrowwidth=1.5, arrowcolor=arrow)
    vmax = max(pop.values())
    for label, hx, ey, group, *_rest in PLACEMENTS:
        verified = _rest[2]
        x, y = pos[label]
        text = label.replace("\n", "<br>")
        if group == "mine":
            fig.add_scatter(x=[x], y=[y], mode="markers", showlegend=False, hoverinfo="skip",
                            marker=dict(symbol="star", size=34, color=TEXT, line=dict(width=2, color=ft.NAVY_950)))
            fig.add_annotation(x=x, y=y, yshift=-24, text="Flow Golf (you)", yanchor="top", showarrow=False,
                               font=dict(family=ft.SANS, size=15, color=TEXT, weight=700))
            continue
        size = 9 + 24 * np.sqrt(pop[label] / vmax)
        c = colors[group]
        fig.add_scatter(x=[x], y=[y], mode="markers", showlegend=False,
                        marker=dict(size=size, color=c if verified else ft.NAVY_950,
                                    line=dict(width=2.5 if not verified else 1.5,
                                              color=c if not verified else ft.NAVY_950)),
                        hovertemplate=f"{label.replace(chr(10), ' ')}: {pop[label]:,} ratings<extra></extra>")
        font = dict(family=ft.SANS, size=13, color=TEXT)
        if label_side[label] == "right":
            fig.add_annotation(x=x, y=y, xshift=size / 2 + 7, text=text, xanchor="left", showarrow=False,
                               font=font)
        elif label_side[label] == "above":
            fig.add_annotation(x=x, y=y, yshift=size / 2 + 5, text=text, yanchor="bottom", showarrow=False,
                               font=font)
        else:
            fig.add_annotation(x=x, y=y, yshift=-(size / 2 + 5), text=text, yanchor="top", showarrow=False,
                               font=font)

    tick = dict(family=ft.SANS, size=14, color=TEXT)
    fig.update_xaxes(range=[-0.5, 3.5], tickvals=list(range(4)), ticktext=[h.replace("\n", "<br>") for h in HARDWARE],
                     showgrid=False, zeroline=False, tickfont=tick,
                     title=dict(text=ft.mono("Hardware needed to track shots  →  more"), standoff=16))
    fig.update_yaxes(range=[-0.5, 3.5], tickvals=list(range(4)), ticktext=[e.replace("\n", "<br>") for e in EFFORT],
                     showgrid=False, zeroline=False, tickfont=tick, ticksuffix="  ",
                     title=dict(text=ft.mono("Effort to log a shot  →  less"), standoff=8))

    auto_miss = miss.reindex(["Arccos", "Shot Scope", "Garmin"]).dropna()
    phone_max = miss.reindex(["18Birdies", "Golf Pad", "SwingU", "Hole19"]).max()
    fig.add_annotation(x=3.46, y=1.42, xanchor="right", yanchor="top", align="right", showarrow=False,
                       bgcolor=ft.NAVY_900, bordercolor=ft.LINE_STRONG, borderwidth=1, borderpad=8,
                       font=dict(family=ft.MONO, size=12, color=TEXT_2),
                       text="REVIEWS MENTIONING MISSED<br>SHOTS OR MANUAL FIXES<br>" + "<br>".join(
                           f"{k}  <span style='color:{HW}'>{v:.1%}</span>" for k, v in auto_miss.items())
                       + f"<br>phone-only apps  <span style='color:{PHONE}'>≤{phone_max:.1%}</span>")

    for g, lab in (("phone_only", "Phone-only app"), ("hardware", "Hardware companion"),
                   ("new_entrant_2025plus", "Newer / small app")):
        fig.add_scatter(x=[None], y=[None], mode="markers", name=lab, marker=dict(size=12, color=colors[g]))
    fig.add_scatter(x=[None], y=[None], mode="markers", name="Claimed, not confirmed",
                    marker=dict(size=12, color=ft.NAVY_950, line=dict(width=2.5, color=NEW)))
    fig.add_scatter(x=[None], y=[None], mode="lines", name="Upgrade path", line=dict(color=arrow, dash="dash"))

    ft.frame(fig, "The big apps trade hardware for effort. Flow logs a shot in one tap with none.",
             "How golf GPS apps track shots. Positions coded from store listings and reviews (judgment, not "
             "measured); marker size = store ratings.",
             note="Not shown (too little evidence on how shot tracking works): " + ", ".join(EXCLUDED) + ".",
             plot_height=640, left=200, xlabels=96)
    out = ROOT / "figures/competition_map.png"
    ft.save(fig, out)
    pd.DataFrame(PLACEMENTS, columns=["label", "hardware_level", "effort_level", "group", "ios_id", "android_id",
                                      "verified", "basis"]).to_csv(ROOT / "config/competition_map_placements.csv",
                                                                   index=False)


if __name__ == "__main__":
    main()
