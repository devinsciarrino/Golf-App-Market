"""Competition map: hardware needed (x) vs. effort to log a shot (y).

Placements are researcher-coded (judgment), from each app's store description and what its reviewers
report, not measured. Basis for every placement is in PLACEMENTS. Apps without enough evidence on how
shot tracking works are left off (listed in EXCLUDED). Marker size = total store ratings (popularity).

Run: uv run python src/plot_competition_map.py  ->  figures/competition_map.png
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
PHONE, HW, NEW = "#257de0", "#f47230", "#00b894"
TEXT, TEXT_2, GRID = "#191919", "#666666", "#e6e6e6"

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

    fig, ax = plt.subplots(figsize=(11, 7.2), dpi=200)
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(-0.5, 3.5)
    for v in np.arange(0.5, 3.5, 1):
        ax.axvline(v, color=GRID, linewidth=1, zorder=0)
        ax.axhline(v, color=GRID, linewidth=1, zorder=0)
    # the target niche: phone only, low effort
    ax.add_patch(Rectangle((-0.5, 1.5), 1, 2, facecolor="#e8f1fc", edgecolor="none", zorder=0))
    ax.text(-0.46, 3.42, "Low effort, no hardware", fontsize=9, color=PHONE, fontweight="bold", va="top")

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
    for a, b in UPGRADES:
        (x0, y0), (x1, y1) = pos[a], pos[b]
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=12, color="#9a9a9a",
                                     linewidth=1.2, linestyle=(0, (3, 2)), shrinkA=10, shrinkB=14, zorder=1,
                                     connectionstyle=("arc3,rad=-0.12" if x1 - x0 > 2 else "arc3,rad=0.25") if y1 > y0 else "arc3,rad=0"))
    for label, hx, ey, group, *_rest in PLACEMENTS:
        verified = _rest[2]
        x, y = pos[label]
        if group == "mine":
            ax.scatter(x, y, marker="*", s=700, color=TEXT, edgecolor="white", linewidth=1.5, zorder=4)
            ax.text(x, y - 0.2, "Flow Golf (you)", ha="center", va="top", fontsize=10, fontweight="bold", color=TEXT)
            continue
        s = 30 + 170 * np.sqrt(pop[label] / max(pop.values()))
        c = colors[group]
        ax.scatter(x, y, s=s, color=c if verified else "white", edgecolor=c if not verified else "white",
                   linewidth=2 if not verified else 1.5, zorder=3)
        if label_side[label] == "right":
            ax.text(x + 0.05 + np.sqrt(s) / 220, y, label, ha="left", va="center", fontsize=7.8, color=TEXT)
        elif label_side[label] == "above":
            ax.text(x, y + 0.06 + np.sqrt(s) / 90, label, ha="center", va="bottom", fontsize=7.8, color=TEXT)
        else:
            ax.text(x, y - 0.06 - np.sqrt(s) / 90, label, ha="center", va="top", fontsize=7.8, color=TEXT)

    ax.set_xticks(range(4))
    ax.set_xticklabels(HARDWARE, color=TEXT, fontsize=9.5)
    ax.set_yticks(range(4))
    ax.set_yticklabels(EFFORT, color=TEXT, fontsize=9.5)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel("Hardware needed to track shots  →  more", color=TEXT_2, labelpad=10)
    ax.set_ylabel("Effort to log a shot  →  less", color=TEXT_2, labelpad=10)

    auto_miss = miss.reindex(["Arccos", "Shot Scope", "Garmin"]).dropna()
    phone_max = miss.reindex(["18Birdies", "Golf Pad", "SwingU", "Hole19"]).max()
    ax.text(3.46, 1.4, "Reviews mentioning missed shots\nor manual fixes:\n" + "\n".join(f"  {k}  {v:.1%}"
            for k, v in auto_miss.items()) + f"\n  phone-only apps  ≤{phone_max:.1%}", ha="right", va="top",
            fontsize=8, color=TEXT_2,
            bbox=dict(facecolor="white", edgecolor=GRID, boxstyle="round,pad=0.4"))

    for g, lab in (("phone_only", "Phone-only app"), ("hardware", "Hardware companion"),
                   ("new_entrant_2025plus", "Newer / small app")):
        ax.scatter([], [], s=90, color=colors[g], label=lab)
    ax.scatter([], [], s=90, color="white", edgecolor=NEW, linewidth=2, label="Claimed, not confirmed by reviews")
    ax.plot([], [], color="#9a9a9a", linestyle=(0, (3, 2)), label="Paid / hardware upgrade path")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=5, frameon=False, fontsize=8.5,
              handletextpad=0.4, columnspacing=1.2)

    xy = dict(xy=(0.01, 1), xycoords=("figure fraction", "axes fraction"), textcoords="offset points", ha="left")
    ax.annotate("The big apps trade hardware for effort. Flow logs a shot in one tap with none.",
                xytext=(0, 34), fontsize=13.5, fontweight="bold", color=TEXT, **xy)
    ax.annotate("How golf GPS apps track shots. Positions coded from store listings and reviews (judgment, "
                "not measured); marker size = store ratings.", xytext=(0, 16), fontsize=9.5, color=TEXT_2, **xy)
    fig.text(0.01, 0.01, "Not shown (too little evidence on how shot tracking works): " + ", ".join(EXCLUDED) + ".",
             fontsize=7.5, color=TEXT_2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    out = ROOT / "figures/competition_map.png"
    fig.savefig(out, facecolor="white")
    pd.DataFrame(PLACEMENTS, columns=["label", "hardware_level", "effort_level", "group", "ios_id", "android_id",
                                      "verified", "basis"]).to_csv(ROOT / "config/competition_map_placements.csv",
                                                                   index=False)
    print(f"saved {out}")


if __name__ == "__main__":
    main()
