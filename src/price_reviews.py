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

import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).parent))
from aspects import ASPECT_RES, PRAISE, tag_praise  # noqa: E402
import flow_theme as ft  # noqa: E402
from eda_reviews import FIG, GROUP_COLOR, GROUP_LABEL, HW, OUT, PHONE  # noqa: E402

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
    none = ~r[r.neg_price][list(SUB)].any(axis=1)
    s.loc["(none matched)"] = none.groupby([r.group, r.store, r.app]).mean()[n >= 20].groupby(level=0).mean()
    s.to_csv(OUT / "price_subthemes.csv")
    return s


def fig_subthemes(s: pd.DataFrame) -> None:
    d = s.drop("(none matched)").sort_values("phone_only", ascending=False)
    fig, h, left = ft.hbars(list(d.index), [("Phone-only apps", d.phone_only, PHONE),
                                            ("Hardware companion apps", d.hardware, HW)], display=SUB_LABEL)
    ft.frame(fig, "Price anger is mostly about how apps charge, not how much",
             "Share of 1–2 star reviews that mention price, by what they complain about; average across apps",
             plot_height=h, left=left)
    ft.save(fig, FIG / "price_complaint_types.png")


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
    fig = ft.year_lines(t, [(g, GROUP_LABEL[g], GROUP_COLOR[g]) for g in ("phone_only", "hardware")],
                        fmt=lambda v: f"{v:.1%}", tickformat=".0%")
    fig.update_yaxes(range=[0, max(t.max()) * 1.25])
    ft.frame(fig, "Price complaints crept up for phone apps, then jumped for hardware in 2026",
             "Share of written Google Play reviews that are 1–2 stars and mention price; average across apps. "
             "2026 jump: Bushnell went paid", plot_height=360, left=30)
    ft.save(fig, FIG / "price_complaint_trend.png")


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
    s = s[s["size"] >= 4].sort_values("median", ascending=False)
    fig = go.Figure()
    for g in ("phone_only", "hardware"):
        pts = d[d.group == g].merge(s[s.group == g][["brand"]], on="brand")
        fig.add_scatter(x=pts.annualized, y=pts.brand, mode="markers", showlegend=False, hoverinfo="skip",
                        marker=dict(size=8, color=GROUP_COLOR[g], opacity=0.35, line=dict(width=0)))
        m = s[s.group == g]
        fig.add_scatter(x=m["median"], y=m.brand, mode="markers", name=GROUP_LABEL[g] + " (median)",
                        marker=dict(size=15, color=GROUP_COLOR[g], line=dict(width=2, color=ft.NAVY_950)),
                        hovertemplate="%{y}: median $%{x:.0f}/yr<extra></extra>")
    for row in s.itertuples():
        ft.end_label(fig, 1, row.brand, f"${row.median:.0f}  n={row.size}", xref="paper", xanchor="left",
                     xshift=12)
    fig.update_yaxes(categoryorder="array", categoryarray=list(reversed(list(s.brand))), showgrid=False,
                     tickfont=dict(family=ft.SANS, size=15, color=ft.TEXT), ticksuffix="  ")
    fig.update_xaxes(range=[0, 410], tickvals=list(range(0, 401, 50)),
                     ticktext=[f"&#36;{v}" for v in range(0, 401, 50)], showline=True,
                     title=dict(text=ft.mono("Price per year stated in review (monthly × 12)"), standoff=14))
    ft.frame(fig, "What reviewers say they pay: most phone apps $30–60/yr, hardware $100+",
             "Dollar amounts per year or month quoted in price-related reviews, 2020–2026 (apps with 4+ quotes)",
             plot_height=len(s) * 46, left=ft.label_width(s.brand), right=130, xlabels=70)
    ft.save(fig, FIG / "price_stated.png")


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
