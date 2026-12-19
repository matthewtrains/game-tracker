"""Optional completion-time lookup from HowLongToBeat.

HowLongToBeat has no official public API, so this uses the community library
`howlongtobeatpy`, which reads the public website. It is looked up once per game
and cached in the database. If the site changes or is unreachable, the lookup
quietly returns None and the app keeps working.
"""


def _hours(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return round(v, 1) if v > 0 else None


def lookup(title):
    try:
        from howlongtobeatpy import HowLongToBeat
        results = HowLongToBeat().search(title)
    except Exception:
        return None
    if not results:
        return None
    best = max(results, key=lambda e: getattr(e, "similarity", 0))
    info = {
        "hltb_id": getattr(best, "game_id", None),
        "hltb_name": getattr(best, "game_name", None),
        "hltb_main": _hours(getattr(best, "main_story", None)),
        "hltb_extra": _hours(getattr(best, "main_extra", None)),
        "hltb_completionist": _hours(getattr(best, "completionist", None)),
    }
    if not (info["hltb_main"] or info["hltb_extra"] or info["hltb_completionist"]):
        return None
    return info
