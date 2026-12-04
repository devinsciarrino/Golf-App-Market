"""Feature checklist scored from app store descriptions (capability axis of the competition map)."""

import re

FEATURES = {
    "gps_yardages": r"\bgps\b|yardage|range ?finder|distances? to (the )?(green|pin|hazard|front|back|center|middle)|front,? (middle|center)",
    "hole_maps": r"flyover|fly-over|hole maps?|course maps?|aerial|satellite|3d (course|map|hole)|hole (layout|view)",
    "scorecard": r"score ?card|keep(s|ing)? score|scoring",
    "stats_handicap": r"\bstats?\b|statistic|handicap|fairways? hit|greens in regulation|\bgir\b|putts per",
    "shot_tracking": r"shot track|track(s|ing)? (every|each|your|all)? ?shots?|club distances?|(record|log)s? (every|each|your)? ?shots?|"
                     r"how far you hit|shot (history|log)|dispersion",
    "auto_shot_tracking": r"automatic(ally)? (shot )?(track|detect|record|captur)|auto[- ]?(shot )?(track|detect)|"
                          r"passive(ly)? track|no (need to )?(tap|input)|hands[- ]free",
    "strokes_gained": r"strokes[- ]gained",
    "club_recommend": r"club (recommend|suggest|select)|recommends? (a |the )?club|which club|what club",
    "plays_like": r"plays[- ]like|elevation|slope|\bwind\b|weather[- ]adjust",
    "green_reading": r"green (read|map|contour|slope)|putt(ing)? (line|break|read)|heat ?maps?",
    "ai_caddie": r"\bai\b|artificial intelligence|smart caddie|virtual caddie|caddie (ai|chat)",
    "watch_app": r"apple watch|wear ?os|galaxy watch|smart ?watch|watch app",
}
FEATURE_RES = {k: re.compile(v, re.I) for k, v in FEATURES.items()}


def features(text: str) -> dict:
    t = text or ""
    return {k: bool(r.search(t)) for k, r in FEATURE_RES.items()}
