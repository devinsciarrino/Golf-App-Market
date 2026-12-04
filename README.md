# Golf GPS App Market, 2020–2026

How many golf GPS apps have launched since AI coding tools took off, how many will last, and what golfers
actually say about the popular ones. Built from public App Store and Google Play data (US stores), with no
paid data sources.

> **Disclosure:** I build [Flow Golf: GPS & AI Caddie](https://apps.apple.com/us/app/flow-golf-gps-ai-caddie/id6807183088),
> a phone-only golf GPS app released November 2026. I did this research after launch, to understand the market I had entered.
> Apart from a mention in section 8, everything here is about the rest of the market.

## Findings

### 1. The flood

Independent golf GPS app releases went from about 15–30 a year in 2020–24 to 60 in 2025 and 312 in 2026
(both stores, still listed today). An app on both the App Store and Google Play counts once, in the year it
first launched.

![Independent golf GPS apps by release year](figures/apps_per_year.png)

Adjusting for apps that have since been removed and for apps the search missed, that is roughly 55–80 a year
in 2020–24, about 110 in 2025 and about 475 in 2026. (For 2026 most of that adjustment is for missed apps;
few have been removed yet.) Compared at the same age, each store has 3.2–4.4 times as many under-one-year-old
independent golf apps today as in 2021. In 2026 alone, monthly releases rose from 6 in January to more than 40 a month from
September to November.

![Golf GPS apps released per month in 2026](figures/golf_gps_2026_monthly.png)

### 2. Most won't last

Of golf apps that were young in 2021, 38% are still listed five years later. Applying those rates to the
2025–26 wave, about 40% (≈149 of 369) should survive five years. That is probably an upper bound, because apps
that are cheap to build are also cheap to abandon. Already, 57% of the new apps have no ratings in either
store.

![Survival forecast for the 2025–26 apps](figures/eda/survival_forecast.png)

Apps that were never updated after launch survived at less than half the rate of updated ones. That is a sign of
whether the developer is still invested; the updates themselves don't cause survival.

### 3. What golfers complain about

Share of 1–2 star reviews, averaged across apps:

1. Price and subscriptions: 27% (31% for phone-only apps)
2. Bugs and crashes: 22%
3. Watch apps: 21%
4. Pairing and syncing hardware: 34% of hardware-companion apps' complaints (vs 8% for phone-only apps)
5. Updates that break things: 10%

![Top 5 complaints about golf GPS apps](figures/top5_complaints.png)

GPS accuracy, the core job, comes up in only about 5% of complaints. Hardware-companion apps' complaints
are dominated by the hardware itself.

![What 1–2 star reviews mention, hardware vs phone-only](figures/eda/complaint_drivers.png)

### 4. Hardware apps get harsher written reviews

In written reviews, apps that depend on external hardware (Garmin, Arccos, Shot Scope, Bushnell and others)
score lower than phone-only apps in every year since 2020: 0.3–0.8 stars lower on Google Play, about half a
star on average. Their store ratings, which include star-only ratings, are not lower (mean
of the reviewed listings, hardware vs phone-only: App Store 4.7 vs 4.8, Google Play 4.6 vs 4.2), so this is about what people bother to write, not the star average shoppers see.

![Mean rating per app](figures/eda/app_ratings.png)

![Rating trend, hardware vs phone-only](figures/eda/rating_trend_android.png)

### 5. Price complaints are about how apps charge

Among phone-only apps, 37% of price complaints are about trials, billing and cancelling. Only about 10% say
the app simply costs too much.

![Types of price complaints](figures/eda/price_complaint_types.png)

Reviewers who state a price typically pay $30–60 a year for a phone app and about $155 a year for Arccos.

![Prices stated in reviews](figures/eda/price_stated.png)

### 6. The bare minimum to compete

In top-rated phone apps, 4–5 star reviews praise being easy to use (22%), accurate yardages (13%),
scorekeeping (12%), a useful free version (11%), stats (10%), watch support (9%), handicap (6%) and
reliability (5%).

![The bare minimum to compete](figures/table_stakes.png)

![Praise themes, top-rated phone apps vs hardware apps](figures/eda/praise_themes.png)

### 7. Automatic shot tracking still needs fixing by hand

Among reviews that mention shot tracking, users of automatic hardware trackers write about fixing shots by hand
five times as often as users of phone apps (11% vs 2%), and about missed or wrong shots three times as often
(6% vs 2%). Effort complaints are similar for both (3%).

![Shot logging themes](figures/eda/shot_logging_themes.png)

### 8. How apps track shots

The established apps trade hardware for effort: to log shots with less tapping, users add a watch, sensors or
club tags. Several reviewers ask for logging from the Lock Screen. Three small apps, besides Flow, claim it;
none of the big apps offer it.

### 9. Smaller findings

**Green reading / 3D greens** comes up in about 1% of reviews (1.2% averaged across apps, 0.6% of all
reviews pooled). That is rare, but so is almost every feature except watch support (16%): green reading comes
up about as often as AI caddies and more than flyovers. A quarter of those reviews mention paying for it, and
a third of those say it isn't available for their course or is broken.

![How often features come up in reviews](figures/eda/greens_mentions.png)

![What green-reading mentions say](figures/eda/greens_stance.png)

**After the round**, people like reviewing their round; hardware users spend that time fixing shots and failed
syncs. AI round reports are untested in reviews: almost all AI mentions are about AI swing analysis.

![Post-round themes](figures/eda/round_report_themes.png)

## Data

| Source | What | How |
| --- | --- | --- |
| iTunes Search & Lookup API | iOS app inventory (43 search terms) | `src/collect_apps.py` |
| Google Play (via `google-play-scraper`) | Android inventory, search plus similar-app crawl | `src/collect_apps.py` |
| Google Play reviews | Reviews since Jan 2020 for 43 curated store listings | `src/collect_reviews.py` |
| Apple customer-reviews RSS feed | Newest ≤500 reviews per iOS app | `src/collect_reviews.py` |
| Kaggle snapshots ([Play, Jun 2021](https://www.kaggle.com/datasets/gauthamp10/google-playstore-apps), [App Store, Oct 2021](https://www.kaggle.com/datasets/gauthamp10/apple-appstore-apps)) | Full-store lists, for survivorship | `src/survivorship.py` |

- **Inventory:** 1,972 golf GPS listings (`data/processed/apps.csv`), classified by regex. Single-course /
  club apps, mostly from white-label vendors (1,273 listings), are flagged and kept separate. iOS games are
  excluded by primary category only (many course and GPS apps list Games as a second category).
- **Apps vs. listings:** an app on both stores has two listings. App counts merge them into one app
  (`src/unique_apps.py`): two listings match when they share a bundle ID, or the same title and developer.
  The rule is strict, so a few cross-store pairs with different names stay counted twice. Review analyses
  stay per listing, since each store has its own reviews.
- **Reviews:** about 32,000 reviews from 41 store listings (26 apps) in three groups: phone-only, hardware
  companion, and new entrants (2025+). About 82% are from Google Play. Raw review text is **not** in this
  repo; rerun `collect_reviews.py` to rebuild it.

## Method notes and caveats

- **Survivorship:** apps removed from the stores are invisible today. Removal rates come from comparing
  the 2021 snapshots with today's stores; those rates are used to adjust historical counts and to forecast
  the new wave. The adjusted counts also divide by the search's recall (the share of still-listed 2021 golf
  GPS apps it finds: 64–84% by store for independent apps), assuming it misses new apps at the same rate.
- **Review themes** are keyword-tagged (`src/aspects.py` and each analysis script), not hand-labeled. A review
  can match several themes. Shares are averaged across apps so that one high-volume app (Garmin) can't
  dominate. Keyword tags are approximate: in spot checks, fewer than half of "GPS accuracy" matches were
  accuracy complaints (so ~5% is an upper bound), "pairing & sync" also catches general connection errors,
  and about 37% of phone-only price complaints (45% for hardware) fit none of the price types.
- **iOS reviews** come from Apple's RSS feed, which only serves the newest ~500 per app, so trends over time
  use Android only.
- **Written reviews skew negative** compared with star-only ratings.
- **The competition map is judgment-coded:** positions come from store listings and reviews, and each
  placement's basis is in `config/competition_map_placements.csv`. Apps whose only evidence is their own
  listing are shown as "claimed".
- **Survival** means still listed in the US store, not still in active use.

## Reproduce

Requires [uv](https://docs.astral.sh/uv/) and Python 3.13.

```bash
uv sync
uv run python src/collect_apps.py --hops 0      # app inventory (the full crawl, --hops 2, takes hours)
uv run python src/collect_reviews.py            # reviews -> data/processed/reviews.parquet
# Kaggle snapshots (needs a Kaggle API token):
uvx --with six kaggle datasets download gauthamp10/google-playstore-apps -p data/raw/kaggle/playstore_2021 --unzip
uvx --with six kaggle datasets download gauthamp10/apple-appstore-apps -p data/raw/kaggle/appstore_2021 --unzip
uv run python src/survivorship.py all
```

Then any analysis or figure script, for example `uv run python src/eda_reviews.py`. Charts are drawn with Plotly
in a shared style (`src/flow_theme.py`) and saved as PNGs through Kaleido, which needs Google Chrome installed.

| Script | Output |
| --- | --- |
| `plot_apps_per_year.py`, `plot_2026_monthly.py` | Release counts |
| `survival_forecast.py` | Survival forecast, health of new competitors |
| `eda_reviews.py` | Ratings, complaint drivers, rating trend |
| `praise_reviews.py`, `price_reviews.py` | Praise and price deep dives |
| `plot_lists.py` | Top 5 complaints, bare minimum to compete |
| `shot_logging_reviews.py`, `round_report_reviews.py`, `greens_reviews.py` | Feature deep dives |
| `plot_competition_map.py` | Competition map |

Store data reflects December 2, 2026 (a top-up crawl on December 4 added apps the original filter had
skipped; counts stop at December 2). Store listings and reviews belong to their authors and the app stores;
figures quote only short excerpts.
