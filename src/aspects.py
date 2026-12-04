"""Keyword lexicon for review aspects (first-pass EDA tagging; refine with a model later)."""

import re

ASPECTS = {
    "gps_accuracy": r"accura|inaccura|\boff by\b|(yardage|distance|gps)s? (is|are|was|were) (off|wrong|way off|incorrect)|"
                    r"wrong (yardage|distance)|incorrect|precise|precision|spot on|dead on",
    "course_coverage": r"(my|the|our|local|home) course (is|isn'?t|was|wasn'?t|not)|missing course|"
                       r"courses? (not|isn'?t|aren'?t) (available|listed|mapped|there)|can'?t find|course map|"
                       r"\bmapped\b|outdated (map|course)|new (green|hole|layout)",
    "price_subscription": r"subscri|premium|paywall|\bpay\b|paid|pricey|price|expensive|money|free trial|"
                          r"\bcharg|refund|cancel|\bfee\b|\bcost",
    "ads": r"\bads?\b|advert|commercials?|pop-?ups?",
    "battery": r"battery|drain",
    "bugs_crashes": r"crash|freez|\bbug|glitch|won'?t (open|load|start)|does(n'?t| not) work|not working|"
                    r"stopped working|keeps? (closing|crashing)|unusable|broken",
    "update_regression": r"(after|since|latest|last|new|recent) (the )?update|update (ruined|broke)|used to (be|work)|"
                         r"old version",
    "watch": r"\bwatch|wear ?os|wearable",
    "hardware_sensors": r"sensors?|\btags?\b|bluetooth|\bpair|\bsync|connect|device|rangefinder|laser|clip",
    "shot_tracking": r"shot track|track(ing)? (my )?shots|club (distance|data)|auto(matic)?(ally)? (track|detect)|"
                     r"missed shots?|putts? (not|aren'?t) (track|record)",
    "stats_handicap": r"\bstats?\b|statistic|handicap|strokes gained|analytics|insight",
    "scorecard": r"score ?card|scoring|keep(ing)? score",
    "ease_ui": r"easy|intuitive|user[- ]friendly|interface|\bui\b|confusing|clutter|complicated|navigate|simple",
    "login_account": r"log ?in|sign ?in|account|password|log(ged)? (me )?out",
    "support": r"customer (service|support)|\bsupport\b|no response|never (responded|heard)|contacted",
    "speed_lag": r"\bslow|\blag|loading|takes forever|load time",
    "social_friends": r"friends|buddies|group|leaderboard|social|games? with|betting|skins",
    "ai_caddie": r"\bai\b|caddie advice|club recommend|recommend(s|ed)? (a )?club|virtual caddie",
}
ASPECT_RES = {k: re.compile(v, re.I) for k, v in ASPECTS.items()}


def tag(text: str) -> dict:
    t = text or ""
    return {k: bool(r.search(t)) for k, r in ASPECT_RES.items()}


# Praise themes for positive (4-5 star) reviews.
PRAISE = {
    "accuracy": r"accura|spot on|dead on|precise|exact (yardage|distance)|matches my|right on|reliable (yardage|distance|gps)",
    "free_value": r"\bfree\b|worth (it|every|the)|great value|good value|\bvalue\b|without paying|no (need to )?pay|"
                  r"cheap|affordable|reasonabl[ey] priced|for the price",
    "ease_of_use": r"easy|simple|intuitive|user[- ]friendly|straightforward|clean (interface|design|layout)|"
                   r"no learning curve|set ?up (was|is) (quick|easy)",
    "replaces_hardware": r"(don'?t|do not|no) (even )?need (a |my |for a |to buy a |an? )?(range ?finder|gps watch|laser|device)|"
                         r"instead of (a |my |buying )?(range ?finder|laser|garmin|bushnell|gps)|"
                         r"replace[sd]? (my|a|the) (range ?finder|laser|garmin|bushnell|watch|gps)|"
                         r"better than (my|a|the|any) (range ?finder|laser|garmin|bushnell|skycaddie|arccos|gps watch)|"
                         r"(sold|ditched|got rid of|left) my (range ?finder|laser|garmin|bushnell|skycaddie)|"
                         r"as (good|accurate) as (my|a|any) (range ?finder|laser|garmin|bushnell)|"
                         r"compared? (it )?(to|with|against) my (range ?finder|laser|garmin|bushnell)|"
                         r"(saves?|saved) (me )?(buying|money on|from buying)",
    "course_coverage": r"every course|all (the )?courses|any course|(found|had|has) (my|every|all)|"
                       r"courses? (i'?ve|i have) played|even (small|local|my local)|huge (database|selection)",
    "scorekeeping": r"score ?card|keep(s|ing)? (track|score)|scoring|track (my|of) (scores?|rounds?)",
    "stats_insight": r"\bstats?\b|statistic|strokes gained|insight|analy|improve (my|your) game|see where|track (my )?progress",
    "handicap": r"handicap",
    "watch": r"\bwatch|wear ?os|wearable",
    "maps_visuals": r"flyover|fly ?over|map|graphics|visual|3d|aerial|satellite|layout of the hole|hole layout|"
                    r"(see|view) the (hole|green)|hazards?",
    "club_advice": r"club (selection|recommend|suggest)|which club|caddie|plays like|\bwind\b|elevation|slope",
    "social_games": r"friends|buddies|group|leaderboard|compete|skins|side games?|betting|wager|tournament",
    "no_ads": r"no (ads|advert)|ad[- ]free|without ads|minimal ads",
    "support": r"customer (service|support)|support team|responsive|quick(ly)? (fix|respon)|developers? (listen|respon)",
    "reliability": r"never (crash|fail|had (an? )?(issue|problem))|reliable|works (great|well|perfectly|flawlessly)|no (issues|problems)",
}
PRAISE_RES = {k: re.compile(v, re.I) for k, v in PRAISE.items()}


def tag_praise(text: str) -> dict:
    t = text or ""
    return {k: bool(r.search(t)) for k, r in PRAISE_RES.items()}
