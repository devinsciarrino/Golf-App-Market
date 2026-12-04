<!--
LinkedIn article draft. To publish:
- Paste the text into LinkedIn's article editor (Write article). Use the editor's heading style for the ## lines.
- Where you see [IMAGE: ...], upload that PNG from the repo and paste the caption under it.
- Cover image: figures/cover.png (1920×1080; source in src/cover/, re-render with `sh src/cover/render.sh`).
- Numbers are as of the Dec 2, 2026 store crawl. Check any you change against the repo.
-->

# 312 golf GPS apps launched this year. Here's what 32,000 reviews say golfers actually want.

*Full code, data pipeline and charts: [github.com/devinsciarrino/Golf-App-Market](https://github.com/devinsciarrino/Golf-App-Market)*

Disclosure up front: I build a golf GPS app, [Flow Golf](https://apps.apple.com/us/app/flow-golf-gps-ai-caddie/id6807183088).
I started it in March and released it on Thanksgiving. Once it was out, I wanted to know what I'd walked into: how
crowded the market had become since AI coding tools took off, and what golfers love and hate about the apps they already
use. So I pulled every golf GPS app I could find in the US App Store and Google Play, plus about 32,000 reviews of the
popular ones, and analyzed them. Here's what I found.

## 1. The flood is real

From 2020 to 2024, about 15–30 new independent golf GPS apps a year (counting only the ones still listed today) hit
the App Store and Google Play. In 2025 it was 60. In 2026, so far, it's 312. (An app on both stores counts once.)

While my own app was still in development, the name I'd picked was taken by someone else. Twice. I thought I was
imagining the crowd. Then I started downloading the competition, and a lot of it felt rushed: thin features,
AI-generated listings, apps that look abandoned weeks after launch. The numbers back that up: 57% of the golf GPS apps
released in 2025–26 don't have a single rating in either store.

[IMAGE: figures/apps_per_year.png]
*Independent golf GPS apps by first release year (club-branded white-label apps shown separately). Both stores, an app on both counted once, apps still listed in December 2026.*

Some of that gap is survivorship: old apps that died aren't in the store anymore. To correct for that, I compared the
stores today with full snapshots taken in 2021, which also showed how many apps my search misses. Even after
adjusting for both, each store has 3.2–4.4 times as many under-one-year-old independent golf apps today as in 2021,
and releases went from about 55–80 a year to about 475 in 2026.

The month-by-month picture is sharper still. Six new apps launched in January. From September to November it was
more than 40 a month.

[IMAGE: figures/golf_gps_2026_monthly.png]
*New golf GPS apps per month in 2026, with the release of Claude Opus 4.7 and Claude Design (April 16–17), and my own start and launch dates.*

## 2. Most of them won't last

Making an app is cheap now. Keeping one alive isn't. Of the golf apps that were less than two years old in 2021, only 38%
are still listed today.

Applying those survival rates to this year's wave, about 40% of the 2025–26 apps, around 149 of 369, should still be
listed in five years. That's probably optimistic, because an app built in a weekend is also easy to walk away from.
Beyond the 57% with no ratings, 44% of the new iOS apps older than three months haven't been updated in 90 days
or more.

[IMAGE: figures/eda/survival_forecast.png]
*Share of young golf apps in 2021 that were still listed in 2026, by early signals, and today's new apps in each group.*

Apps that were never updated after launch survived at less than half the rate of apps that were. The updates aren't
what keeps an app alive. They're a sign the person behind it hasn't moved on. Apps die when their developers get bored
or decide the costs aren't worth it.

## 3. What golfers complain about

I tagged every 1–2 star review by topic and averaged across apps so that no single big app dominates.

[IMAGE: figures/top5_complaints.png]
*Top 5 complaints, as a share of 1–2 star reviews.*

A few things stood out:

- **Price is the #1 complaint, but it's mostly about how apps charge, not how much.** Among phone-only apps, 37% of
  price complaints are about trials that convert, billing surprises and hard-to-cancel plans. Unfortunately, a lot of
  that is built into the stores: a free trial takes your payment details at sign-up and converts automatically unless
  you cancel, and cancelling happens in your phone's settings, not in the app. Developers can't change that, but they
  can soften it with a reminder before the trial ends and a clear "Manage subscription" link in the app. Only about 10%
  of price complaints say the app simply costs too much. Reviewers who mention a price typically pay $30–60 a year for
  a phone app, and about $155 a year for Arccos.
- **GPS accuracy, the core job, barely comes up**: about 5% of complaints. Accurate yardages are table stakes, and most
  apps meet them, since phone GPS is now accurate to within a few yards on an open course.
- **Hardware brings its own problems.** For apps tied to sensors, watches or rangefinders, pairing and syncing problems
  appear in 34% of complaints, compared with 8% for phone-only apps. In written reviews, hardware-companion apps have
  scored lower than phone-only apps in every year since 2020, by about half a star. (Their store ratings, which
  include star-only ratings, aren't lower: this is about what frustrated owners take the time to write.)

[IMAGE: figures/eda/complaint_drivers.png]
*What 1–2 star reviews mention, hardware-companion vs phone-only apps.*

## 4. The bare minimum to compete

Flip it around: what do happy users of the top-rated phone apps praise?

[IMAGE: figures/table_stakes.png]
*What reviewers praise most in the top-rated phone apps, and how often its absence shows up in complaints.*

Ease of use leads by a wide margin (22% of praise), then accurate yardages, scorekeeping and a free version that's
actually useful. None of these will make a new app stand out. Missing any of them will sink it.

## 5. "Automatic" shot tracking still means work

Shot tracking is where hardware is supposed to earn its place: clip sensors to your clubs or wear a watch, and every
shot logs itself. The reviews tell a messier story.

[IMAGE: figures/eda/shot_logging_themes.png]
*Themes in reviews that mention shot tracking: phone apps with manual logging vs automatic hardware trackers.*

Users of automatic trackers write about fixing missed or wrong shots by hand five times as often as phone-app users
(11% vs 2% of shot-tracking reviews). "Post-round editing after every round is necessary." "I had to spend 30 minutes
editing shots after my round." Meanwhile, complaints about effort are the same for both (3%).

A few smaller findings:

- **Green reading / 3D greens** comes up in about 1% of reviews, about as often as AI caddies and more than
  flyovers; apart from watch support, every feature is rare in reviews. A quarter of those reviews mention paying
  for it, and a third of those say their course isn't covered or the feature broke. It's a niche paid add-on,
  not a must-have.
- **Post-round reviews** are popular. People love seeing their round on a map. But hardware users spend much of that
  time fixing data and fighting failed syncs.
- **AI round reports** are still untested. Almost every AI mention in reviews is about AI swing analysis. A few golfers
  are already exporting their data to AI tools on their own.

## 6. Where that left me

The established apps trade hardware for effort: to stop tapping your phone, you buy a watch, sensors or tags. It was
good to see that several reviewers ask for exactly what I'd already built Flow around: logging shots from the Lock
Screen without unlocking. One tap per shot, no hardware.

To be fair about it: I'm not the only one. When I searched every listing, I found three small apps that also claim
Lock Screen shot logging, all with fewer than 20 ratings. None of the big apps offer it yet. That's a head start, not
a moat, which brings me back to section 2: what matters is who's still shipping in two years.

## How I did this

- **Apps:** iTunes Search/Lookup API and Google Play, 43 search terms plus a similar-app crawl. That gave 1,972 golf GPS
  listings, classified by regex, with single-course club apps separated out. Apps on both stores were merged
  into one app by bundle ID or title and developer. The crawl alone ran for more than
  five hours.
- **Reviews:** about 32,000 reviews of 26 apps: Google Play reviews since 2020 (82% of the total) and the newest ~500
  App Store reviews per app.
- **Survivorship:** full-store snapshots from 2021 (Kaggle) compared with today's stores, to estimate both removals
  and how many apps my search misses.
- **Themes:** keyword tagging, averaged per app. It's not hand-labeled, so treat the percentages as directional
  (spot checks show some tags, like GPS accuracy, overcount).
- No paid data. Everything is reproducible from the repo.

All the code, the methods and every chart (including the ones I left out here) are on GitHub:
[github.com/devinsciarrino/Golf-App-Market](https://github.com/devinsciarrino/Golf-App-Market)

If you're building in a crowded market too, or you think I got something wrong, I'd like to hear it.

#Golf #GolfTech #AppDevelopment #IndieDev #MobileApps #iOSDev #AI #VibeCoding #MarketResearch #DataAnalysis #ProductManagement #Startups #MarketingAnalytics
