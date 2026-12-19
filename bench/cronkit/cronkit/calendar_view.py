"""Group run times for the calendar view."""
from collections import OrderedDict


def by_day(times):
    out = OrderedDict()
    for t in sorted(times):
        out.setdefault(t.date(), []).append(t)
    return out


def busiest_hour(times):
    counts = {}
    for t in times:
        counts[t.hour] = counts.get(t.hour, 0) + 1
    if not counts:
        return None
    return max(sorted(counts), key=lambda h: counts[h])


def gaps(times):
    """Longest pause between consecutive runs, as (start, end)."""
    ts = sorted(times)
    best = None
    for a, b in zip(ts, ts[1:]):
        if best is None or b - a > best[1] - best[0]:
            best = (a, b)
    return best
