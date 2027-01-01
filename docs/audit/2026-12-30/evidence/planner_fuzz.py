"""Random plans, reviews and days, checked against what the documents promise. No database."""
import random, zoneinfo
from datetime import UTC, date, datetime, timedelta
from thinktrace_api.activity import local_day, start_of_day, start_of_day_after
from thinktrace_api.plan.builder import *
from thinktrace_api.plan.builder import SHARES
from thinktrace_api.spaced_review import *
R = random.Random(20261230); bad = {}
def check(ok, what, *got):
    if not ok: bad.setdefault(what, []).append(got)
KIND = {"problems": "problem", "lessons": "lesson", "knowledge": "questions", "about_you": "questions", "design": "problem", "drills": "drills"}
over = []
for n in range(20_000):
    start = date(2026, 1, 1) + timedelta(days=R.randrange(1500)); far = R.choice([None, 0, 1, 2, 3, 7, 8, R.randrange(1, 120), 400])
    w = Wish(R.choice(list(SHARES)), start, None if far is None else start + timedelta(days=far), R.randint(1, 7), R.choice([10, 15, 30, 45, 60, 90, 180, 240]), frozenset(R.sample(["coding", "explaining", "knowledge", "about_you", "design", "mock"], R.randint(0, 6))))
    sup = Supply({a: [Step(KIND[a], f"{a}{i}", R.choice([5, 10, 15, 20, 30, 40]), (Item(f"{a}{i}", "", i),)) for i in range(R.choice([0, 3, 30, 60]))] for a in SHARES["job"]}, R.randint(0, 4))
    p = build(w, sup); check(p == build(w, sup), "same facts, same plan", w)
    check(p[0].starts_on == start and all(x.ends_on + timedelta(days=1) == y.starts_on for x, y in zip(p, p[1:])), "weeks follow each other", w)
    check(all(x.starts_on <= x.ends_on for x in p) and len(p) <= MAX_WEEKS, "length", w)
    if far and far > 0: check(p[-1].ends_on < w.interview_on, "ends before the interview", w)
    titles = [s.title for x in p for s in x.steps if s.kind != "mock"]; check(len(titles) == len(set(titles)), "nothing twice", w)
    for x in p:
        days = max(1, round(w.days_a_week * ((x.ends_on - x.starts_on).days + 1) / 7)); cap = min(600, days * w.minutes_a_day); m = sum(s.minutes for s in x.steps)
        if m > cap: over.append((m - cap, m, cap, w.days_a_week, w.minutes_a_day, len(x.steps)))
    for area in SHARES["job"]:
        if area not in shares(w): check(not any(t.startswith(area) for t in titles), "an area with no share is left out", w)
print("plans 20000; weeks with more than the minutes asked for:", len(over), "worst", sorted(over, reverse=True)[:3])
print("  of these with a single step that is longer than the week:", sum(o[5] == 1 for o in over))
few = [o for o in over if o[5] > 1]; print("  with several steps:", len(few), few[:4])
for _ in range(50_000):
    s = NEW
    for _ in range(R.randint(1, 25)):
        r, due = R.randint(0, 3), R.random() < .7; t = next_schedule(s, r, due=due)
        check((t is None) == (r > 0 and not due), "early practice leaves the date")
        if t:
            check(1 <= t.interval_days <= 180 and 1.3 <= t.ease <= 3.0, "limits", s, r, t)
            if r == 0: check(t.interval_days == 1, "0 is tomorrow")
            if r >= 2: check(t.interval_days >= min(s.interval_days, 180), "a good answer never shortens", s, r, t)
            s = t
zones = [zoneinfo.ZoneInfo(z) for z in sorted(zoneinfo.available_timezones())]
for z in zones:
    for d in range(0, 1100):
        day = date(2025, 6, 1) + timedelta(days=d); a, b = start_of_day(day, z), start_of_day(day + timedelta(days=1), z)
        check(b > a and timedelta(hours=20) <= b - a <= timedelta(hours=28), "a day is about a day", z.key, day, b - a)
        check(local_day(a, z) == day and local_day(a - timedelta(seconds=1), z) < day, "it starts at its first moment", z.key, day, str(a.astimezone(z)))
print("zones", len(zones), "days", 1100 * len(zones))
for k, v in bad.items(): print("BROKEN", k, len(v), v[:4])
if not bad: print("no rule broken")
