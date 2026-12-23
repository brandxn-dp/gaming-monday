"""Awards, worked out from the check-in history (nothing extra is stored).

Badges are permanent: once the history earns one, later nights can't take it
away. Titles belong to whoever currently leads, and ties share them.

A "session" is a Monday where at least one person checked in.
"""

PARTY_SIZE = 5
EARLY_BIRD_NIGHTS = 5
COMEBACK_MISSES = 4
PERFECT_MONTH_MIN = 3

COUNT_BADGES = [
    ("count1", "🎮", "Player One", 1),
    ("count5", "🕹️", "Regular", 5),
    ("count10", "🔟", "Double Digits", 10),
    ("count25", "🎖️", "Veteran", 25),
    ("count50", "🏅", "Half Century", 50),
    ("count100", "💯", "Centurion", 100),
]
STREAK_BADGES = [
    ("streak3", "🎩", "Hat Trick", 3),
    ("streak5", "🎲", "On a Roll", 5),
    ("streak10", "🚀", "Unstoppable", 10),
    ("streak25", "🛡️", "Iron Gamer", 25),
]
SPECIAL_BADGES = [
    ("founder", "🏁", "Founder", "Check in on the very first Monday tracked"),
    ("early", "🐦", "Early Bird", f"Be the first to check in on {EARLY_BIRD_NIGHTS} Mondays"),
    ("party", "🎉", "Full Lobby", f"Play on a Monday with {PARTY_SIZE} or more people"),
    ("month", "📅", "Perfect Month",
     f"Make every Monday played in a month (at least {PERFECT_MONTH_MIN})"),
    ("comeback", "🔄", "Comeback Kid", f"Return after missing {COMEBACK_MISSES} or more Mondays in a row"),
    ("solo", "🐺", "Solo Queue", "Be the only one to check in all night"),
    ("holiday", "🎄", "Holiday Hero", "Play on a Monday between Dec 20 and Jan 2"),
]

BADGES = (
    [dict(id=i, icon=icon, name=name, desc="Check in for the first time" if n == 1 else f"Check in on {n} Mondays")
     for i, icon, name, n in COUNT_BADGES]
    + [dict(id=i, icon=icon, name=name, desc=f"Make {n} Mondays in a row") for i, icon, name, n in STREAK_BADGES]
    + [dict(id=i, icon=icon, name=name, desc=desc) for i, icon, name, desc in SPECIAL_BADGES]
)


def monday_streak(person_days, sessions, today):
    """Consecutive most-recent sessions this person attended.

    Tonight's session doesn't break a streak until it's over, so someone who
    hasn't checked in yet today keeps last week's streak.
    """
    streak = 0
    for d in reversed(sessions):
        if d in person_days:
            streak += 1
        elif d == today:
            continue
        else:
            break
    return streak


def compute_awards(people, checkins, today):
    """Badges per person plus the current titles.

    checkins: (person_id, day) pairs for Mondays only, in the order people
    checked in. today is the session still in progress, if there is one.
    """
    by_day = {}
    for person_id, day in checkins:
        by_day.setdefault(day, []).append(person_id)
    sessions = sorted(by_day)

    result = []
    for p in people:
        days = [d for d in sessions if p["id"] in by_day[d]]
        firsts = [d for d in days if by_day[d][0] == p["id"]]
        earned, best_streak = person_badges(days, firsts, by_day, sessions, today)

        progress = {i: [len(days), n] for i, _, _, n in COUNT_BADGES}
        progress.update({i: [best_streak, n] for i, _, _, n in STREAK_BADGES})
        progress["early"] = [len(firsts), EARLY_BIRD_NIGHTS]

        result.append({
            "id": p["id"], "name": p["name"], "active": p["active"],
            "earned": earned,
            "progress": {i: v for i, v in progress.items() if i not in earned},
            "total": len(days),
            "streak": monday_streak(set(days), sessions, today),
            "best_streak": best_streak,
            "firsts": len(firsts),
        })

    return {"badges": BADGES, "people": result, "titles": current_titles(result)}


def person_badges(days, firsts, by_day, sessions, today):
    """({badge id: day earned}, longest streak ever)"""
    earned = {}
    attended = set(days)

    for badge, _, _, n in COUNT_BADGES:
        if len(days) >= n:
            earned[badge] = days[n - 1]

    run = best = missed = 0
    for d in sessions:
        if d not in attended:
            run = 0
            missed += 1
            continue
        if run == 0 and d != days[0] and missed >= COMEBACK_MISSES:
            earned.setdefault("comeback", d)
        missed = 0
        run += 1
        best = max(best, run)
        for badge, _, _, n in STREAK_BADGES:
            if run == n:
                earned.setdefault(badge, d)

    if days and days[0] == sessions[0]:
        earned["founder"] = days[0]
    if len(firsts) >= EARLY_BIRD_NIGHTS:
        earned["early"] = firsts[EARLY_BIRD_NIGHTS - 1]

    for d in days:
        if len(by_day[d]) >= PARTY_SIZE:
            earned.setdefault("party", d)
        # Wait until the night is over: someone else may still show up.
        if len(by_day[d]) == 1 and d != today:
            earned.setdefault("solo", d)
        if "12-20" <= d[5:] or d[5:] <= "01-02":
            earned.setdefault("holiday", d)

    # Only finished months count, so a later miss can't take the badge back.
    for month in sorted({d[:7] for d in days}):
        played = [d for d in sessions if d[:7] == month]
        if month < today[:7] and len(played) >= PERFECT_MONTH_MIN and attended.issuperset(played):
            earned.setdefault("month", played[-1])

    return earned, best


def current_titles(people):
    def title(icon, name, desc, key, unit, minimum=1):
        active = [p for p in people if p["active"]]
        top = max((p[key] for p in active), default=0)
        holders = [p["id"] for p in active if p[key] == top] if top >= minimum else []
        return dict(icon=icon, name=name, desc=desc, unit=unit, value=top, holders=holders)

    return [
        title("👑", "MVP", "Most Mondays attended", "total", "Mondays"),
        title("🔥", "On Fire", "Longest streak right now", "streak", "in a row", 2),
        title("🏆", "Record Holder", "Longest streak ever", "best_streak", "in a row", 2),
        title("🚪", "Door Opener", "First to check in most often", "firsts", "times first"),
    ]
