"""Deep dive on price / subscription mentions in golf GPS app reviews.

  1. Sub-themes of negative (1-2 star) price reviews, phone-only vs hardware (app-weighted)
  2. Price-complaint rate per store listing and over time (Android, full history)
  3. Prices reviewers state ($/year, $/month) per app
  4. What positive price reviews say is worth paying for

Outputs figures/eda/price_*.png, data/processed/price_*.csv (aggregates only; no review text).
Run: uv run python src/price_reviews.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from aspects import ASPECT_RES, PRAISE, tag_praise  # noqa: E402
from eda_reviews import FIG, GROUP_COLOR, GROUP_LABEL, GRID, HW, OUT, PHONE, TEXT, TEXT_2, style, titles  # noqa: E402

PAID = r"(paid|pay(ing)? for|premium|subscri|\bpro\b|upgrade|plus|gold|member)"
BROKEN = r"(bug|crash|does(n'?t| not) work|not working|broken|slow|won'?t|glitch|lost|freez|issue|problem|fails?)"
SUB = {
    "billing_trial_cancel": r"refund|cancel|unsubscri|auto[- ]?renew|charg(ed|ing) (me|my)|billing|\btrial\b|"
                            r"took my money|stole|scam|can'?t (get it )?stop|hidden|upfront|without (my )?(permission|consent)",
    "paid_but_broken": rf"{PAID}.{{0,80}}{BROKEN}|{BROKEN}.{{0,80}}{PAID}|paid .{{0,20}}(but|and) (did not|didn'?t) get",
    "too_expensive": r"too expensive|overpriced|over priced|not worth|rip ?off|ripoff|greed|money grab|cash grab|"
                     r"price (increase|hike|went up|doubled)|raised (the )?price|\bexpensive|outrageous|ridiculous",
    "paywall_basics": r"(have|need|had) to (pay|subscribe|buy)|pay ?wall|locked|only (available )?(with|in|for) (the )?"
                      r"(premium|pro|paid|subscription|plus)|requires? (a )?(subscription|premium|payment)|"
                      r"without (paying|premium|a subscription)|pay for every",
    "free_alternatives": r"(other|another|many|plenty of|lots of) (free )?apps?.{0,40}free|for free|free (alternative|app)s?|"
                         r"(18 ?birdies|golf ?pad|swing ?u|hole ?19|golfshot|grint|garmin).{0,40}free",
    "ads_upsell_nag": r"\bads?\b|advert|pop-?ups?|upsell|keeps? (asking|pushing|prompting)|nag|constant(ly)? (asking|pushing)",
    "moved_to_paid": r"used to be free|was free|were free|no longer free|now (you )?(have to|must|need to) pay|took away|"
                     r"bait and switch",
    "hardware_plus_sub": r"(bought|paid for|purchased|spent|already (paid|bought)).{0,80}(sensor|device|watch|rangefinder|"
                         r"tags?|hardware|unit|speaker|monitor).{0,100}(subscri|membership|annual|monthly)|"
                         r"subscri.{0,60}(on top|after (buying|paying))",
}
SUB_RES = {k: re.compile(v, re.I) for k, v in SUB.items()}
SUB_LABEL = {
    "billing_trial_cancel": "Billing, trials & cancelling", "paid_but_broken": "Paid, but it's broken",
    "too_expensive": "Too expensive / not worth it", "paywall_basics": "Basics behind a paywall",
    "free_alternatives": "Free alternatives exist", "ads_upsell_nag": "Ads & upgrade nagging",
    "moved_to_paid": "Free features moved to paid", "hardware_plus_sub": "Subscription on top of hardware",
}
DOLLAR = re.compile(r"(?:\$|usd ?)(\d{1,3}(?:\.\d{2})?)\s*(?:/|a |per |an? |each )?\s*(year|yr|annual|month|mo\b)", re.I)


def load() -> pd.DataFrame:
    r = pd.read_parquet(OUT / "reviews.parquet")
    r["full"] = (r.title.fillna("") + " " + r.text.fillna("")).str.strip()
    r["price"] = r.full.str.contains(ASPECT_RES["price_subscription"])
    r["neg_price"] = r.price & (r.rating <= 2)
    for k, rx in SUB_RES.items():
        r[k] = r.full.str.contains(rx) & r.price
    return r[r.group != "new_entrant_2025plus"]


def subthemes(r: pd.DataFrame) -> pd.DataFrame:
    n = r[r.neg_price].groupby(["group", "store", "app"]).size()
    per = r[r.neg_price].groupby(["group", "store", "app"])[list(SUB)].mean()[n >= 20]
    s = per.groupby("group").mean().T
    s.loc["(none matched)"] = (~r[r.neg_price][list(SUB)].any(axis=1)).groupby(r.group).mean()
    s.to_csv(OUT / "price_subthemes.csv")
    return s


def fig_subthemes(s: pd.DataFrame) -> None:
    d = s.drop("(none matched)").sort_values("phone_only")
    fig, ax = plt.subplots(figsize=(9, 0.5 * len(d) + 1.9), dpi=200)
    h, y = 0.38, range(len(d))
    ax.barh([i + h / 2 for i in y], d.phone_only, height=h, color=PHONE, edgecolor="white", linewidth=1,
            label="Phone-only apps")
    ax.barh([i - h / 2 for i in y], d.hardware, height=h, color=HW, edgecolor="white", linewidth=1,
            label="Hardware companion apps")
    for i, (a, b) in enumerate(zip(d.phone_only, d.hardware)):
        ax.text(a + 0.004, i + h / 2, f"{a:.0%}", va="center", fontsize=8.5, color=TEXT_2)
        ax.text(b + 0.004, i - h / 2, f"{b:.0%}", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_yticks(list(y))
    ax.set_yticklabels([SUB_LABEL[k] for k in d.index], color=TEXT)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    style(ax)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    titles(fig, ax, "Price anger is mostly about how apps charge, not how much",
           "Share of 1–2 star reviews that mention price, by what they complain about; average across apps")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "price_complaint_types.png", facecolor="white")
    plt.close(fig)


def rates(r: pd.DataFrame) -> pd.DataFrame:
    a = r.groupby(["group", "store", "app"]).agg(reviews=("rating", "size"), price_neg_rate=("neg_price", "mean"),
                                                 price_any_rate=("price", "mean")).reset_index()
    a = a[a.reviews >= 100].sort_values("price_neg_rate", ascending=False)
    a.to_csv(OUT / "price_rates_by_app.csv", index=False)
    andr = r[r.store == "android"]
    per = andr.groupby(["group", "app", andr.date.dt.year]).agg(n=("rating", "size"), rate=("neg_price", "mean"))
    t = per[per.n >= 20].groupby(["date", "group"]).rate.mean().unstack()
    t.to_csv(OUT / "price_neg_rate_trend_android.csv")
    return a, t


def fig_trend(t: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
    for g in ("phone_only", "hardware"):
        ax.plot(t.index, t[g], color=GROUP_COLOR[g], linewidth=2, marker="o", markersize=7,
                markeredgecolor="white", markeredgewidth=2)
        ax.text(t.index[-1] + 0.12, t[g].iloc[-1], f"{GROUP_LABEL[g]}  {t[g].iloc[-1]:.1%}", va="center",
                color=TEXT, fontsize=9.5)
        ax.text(t.index[0] - 0.12, t[g].iloc[0], f"{t[g].iloc[0]:.1%}", va="center", ha="right", color=TEXT_2,
                fontsize=9)
    ax.set_ylim(0, max(t.max()) * 1.25)
    ax.set_xlim(t.index[0] - 0.7, t.index[-1] + 1.9)
    ax.set_xticks(t.index)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    style(ax, "y")
    titles(fig, ax, "Price complaints crept up for phone apps, then jumped for hardware in 2026",
           "Share of written Google Play reviews that are 1–2 stars and mention price; average across apps. "
           "2026 jump: Bushnell went paid")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "price_complaint_trend.png", facecolor="white")
    plt.close(fig)


def stated_prices(r: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for x in r[r.price].itertuples():
        for m in DOLLAR.finditer(x.full):
            per = {"yr": "year", "annual": "year", "mo": "month"}.get(m.group(2).lower(), m.group(2).lower())
            amt = float(m.group(1))
            rows.append({"group": x.group, "store": x.store, "app": x.app, "rating": x.rating,
                         "year": x.date.year, "period": per, "amount": amt,
                         "annualized": amt * 12 if per == "month" else amt})
    d = pd.DataFrame(rows)
    d = d[d.annualized.between(5, 400)]
    d["brand"] = d.app.str.split(r"[:\-–]| Golf GPS| GPS| Golf$", regex=True).str[0].str.strip()
    d.to_csv(OUT / "price_stated_amounts.csv", index=False)
    return d


def fig_prices(d: pd.DataFrame) -> None:
    s = d.groupby(["group", "brand"]).annualized.agg(["median", "size"]).reset_index()
    s = s[s["size"] >= 4].sort_values("median")
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(s) + 1.9), dpi=200)
    for i, row in enumerate(s.itertuples()):
        pts = d[(d.brand == row.brand) & (d.group == row.group)].annualized
        ax.scatter(pts, [i] * len(pts), s=18, color=GROUP_COLOR[row.group], alpha=0.35, linewidth=0)
        ax.scatter(row.median, i, s=80, color=GROUP_COLOR[row.group], edgecolor="white", linewidth=2, zorder=3)
        ax.text(415, i, f"\\${row.median:.0f}  (n={row.size})", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_yticks(range(len(s)))
    ax.set_yticklabels(s.brand, color=TEXT)
    ax.set_xlim(0, 480)
    ax.set_xticks(range(0, 401, 50))
    ax.xaxis.set_major_formatter(lambda v, _: f"\\${v:.0f}")
    ax.set_xlabel("Price per year stated in review (monthly × 12)", color=TEXT_2)
    style(ax)
    for g in ("phone_only", "hardware"):
        ax.scatter([], [], s=80, color=GROUP_COLOR[g], label=GROUP_LABEL[g] + " (median)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=2, frameon=False, fontsize=9)
    titles(fig, ax, "What reviewers say they pay: most phone apps \\$30–60/yr, hardware \\$100+",
           "Dollar amounts per year or month quoted in price-related reviews, 2020–2026 (apps with 4+ quotes)")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "price_stated.png", facecolor="white")
    plt.close(fig)


def worth_paying_for(r: pd.DataFrame) -> pd.DataFrame:
    """Among positive reviews that mention price, which praise themes come up (vs all positive reviews)."""
    pos = r[(r.rating >= 4) & (r.full.str.split().str.len() >= 5)]
    tags = pd.DataFrame([tag_praise(t) for t in pos.full], index=pos.index)
    out = pd.DataFrame({"positive_mentioning_price": tags[pos.price].mean(), "all_positive": tags.mean()})
    out["lift"] = out.positive_mentioning_price / out.all_positive
    out = out.drop(index="free_value").sort_values("lift", ascending=False)
    out.to_csv(OUT / "price_worth_paying_for.csv")
    return out


def main() -> None:
    r = load()
    print(f"price mentions: {r.price.sum():,} ({r.price.mean():.1%} of reviews); "
          f"negative: {r.neg_price.sum():,}")
    s = subthemes(r)
    print("\nSub-themes of negative price reviews (app-weighted):")
    print((s * 100).round(0).sort_values("phone_only", ascending=False).to_string())
    fig_subthemes(s)
    a, t = rates(r)
    print("\nNegative-price-review rate by listing:")
    print(a.head(12).round(3).to_string(index=False))
    print("\nAndroid trend:"); print((t * 100).round(1).to_string())
    fig_trend(t)
    d = stated_prices(r)
    print("\nStated annual price (median) by brand:")
    print(d.groupby(["group", "brand"]).annualized.agg(["median", "size"]).query("size >= 4")
          .sort_values("median").round(0).to_string())
    fig_prices(d)
    w = worth_paying_for(r)
    print("\nPraise themes in positive reviews that mention price (lift vs all positive):")
    print(w.round(2).to_string())


if __name__ == "__main__":
    main()
