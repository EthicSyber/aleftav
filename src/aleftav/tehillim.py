"""The Psalms for today, by the day of the Hebrew month, and the Hebrew date.

The whole book of Psalms is read each Hebrew month, a portion a day, in the traditional division (the same in
Ashkenazi and Sephardi prayer books): 1-9 on the 1st, 10-17 on the 2nd ... Psalm 119 over the 25th and 26th
... 145-150 on the 30th. In a month of 29 days, the 29th reads the portions of both the 29th and the 30th.

    >>> from aleftav import tehillim
    >>> t = tehillim.today("2026-12-28")
    >>> t.hebrew_date.label, t.label, t.refs
    ('18 Tevet 5787', 'Psalms 88–89', ['Psa 88', 'Psa 89'])

The Hebrew date here changes at midnight, not at sunset as the Hebrew day does. The calendar arithmetic is
the standard one (as in Reingold and Dershowitz, *Calendrical Calculations*), checked against the browser's
Hebrew calendar for 2000-2050 by the test suite's tools.
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass

# The traditional division: day of the month -> (first psalm, last psalm), or a part of Psalm 119
DIVISION = {
    1: (1, 9), 2: (10, 17), 3: (18, 22), 4: (23, 28), 5: (29, 34), 6: (35, 38), 7: (39, 43), 8: (44, 48),
    9: (49, 54), 10: (55, 59), 11: (60, 65), 12: (66, 68), 13: (69, 71), 14: (72, 76), 15: (77, 78),
    16: (79, 82), 17: (83, 87), 18: (88, 89), 19: (90, 96), 20: (97, 103), 21: (104, 105), 22: (106, 107),
    23: (108, 112), 24: (113, 118), 25: "Psa 119:1-96", 26: "Psa 119:97-176", 27: (120, 134), 28: (135, 139),
    29: (140, 144), 30: (145, 150),
}

# --------------------------------------------------------------------------- the Hebrew calendar
_EPOCH = -1373427          # R.D. of 1 Tishrei AM 1 (Calendrical Calculations); R.D. = date.toordinal()
# months numbered from Nisan, as in Calendrical Calculations: 1 Nisan ... 7 Tishrei ... 12 Adar, 13 Adar II
_NAMES = {1: "Nisan", 2: "Iyar", 3: "Sivan", 4: "Tamuz", 5: "Av", 6: "Elul", 7: "Tishrei", 8: "Cheshvan",
          9: "Kislev", 10: "Tevet", 11: "Shevat", 12: "Adar", 13: "Adar II"}


def _leap(y: int) -> bool:
    return (7 * y + 1) % 19 < 7


def _elapsed(y: int) -> int:
    months = (235 * y - 234) // 19
    parts = 12084 + 13753 * months
    day = months * 29 + parts // 25920
    return day + 1 if (3 * (day + 1)) % 7 < 3 else day


def _delay(y: int) -> int:
    ny0, ny1, ny2 = _elapsed(y - 1), _elapsed(y), _elapsed(y + 1)
    return 2 if ny2 - ny1 == 356 else 1 if ny1 - ny0 == 382 else 0


def _new_year(y: int) -> int:
    return _EPOCH + _elapsed(y) + _delay(y)


def _days_in_year(y: int) -> int:
    return _new_year(y + 1) - _new_year(y)


def _month_length(m: int, y: int) -> int:
    if m in (2, 4, 6, 10, 13) or (m == 12 and not _leap(y)):
        return 29
    if m == 8 and _days_in_year(y) % 10 != 5:           # Cheshvan is long only in 355- and 385-day years
        return 29
    if m == 9 and _days_in_year(y) % 10 == 3:           # Kislev is short in 353- and 383-day years
        return 29
    return 30


def _fixed(m: int, d: int, y: int) -> int:
    total = _new_year(y) + d - 1
    last = 13 if _leap(y) else 12
    if m < 7:
        total += sum(_month_length(mm, y) for mm in range(7, last + 1))
        total += sum(_month_length(mm, y) for mm in range(1, m))
    else:
        total += sum(_month_length(mm, y) for mm in range(7, m))
    return total


@dataclass
class HebrewDate:
    year: int
    month: int                 # 1 Nisan ... 7 Tishrei ... 12 Adar (Adar I in a leap year), 13 Adar II
    day: int
    month_name: str            # "Tevet", "Adar I", "Adar II" ...
    days_in_month: int         # 29 or 30

    @property
    def label(self) -> str:
        return f"{self.day} {self.month_name} {self.year}"


def hebrew_date(date: _dt.date | str | None = None) -> HebrewDate:
    """The Hebrew date of a (civil) day. The Hebrew day really begins at the sunset before."""
    if date is None:
        date = _dt.date.today()
    elif isinstance(date, str):
        date = _dt.date.fromisoformat(date)
    rd = date.toordinal()
    y = int((rd - _EPOCH) // (35975351 / 98496))          # an estimate, then the last year begun by `rd`
    while _new_year(y + 1) <= rd:
        y += 1
    while _new_year(y) > rd:
        y -= 1
    start = 7 if rd < _fixed(1, 1, y) else 1
    m = start
    while rd > _fixed(m, _month_length(m, y), y):
        m += 1
    d = rd - _fixed(m, 1, y) + 1
    name = _NAMES[m]
    if m == 12 and _leap(y):
        name = "Adar I"
    return HebrewDate(y, m, d, name, _month_length(m, y))


# --------------------------------------------------------------------------- the Psalms for today
@dataclass
class Psalms:
    hebrew_date: HebrewDate
    days: list[int]            # the portions read: [18], or [29, 30] at the end of a 29-day month
    refs: list[str]            # usable with aleftav.passage(): ["Psa 88", "Psa 89"] or ["Psa 119:1-96"]
    label: str                 # "Psalms 88–89", "Psalm 119:1–96"


def _portion(day: int) -> list[str]:
    p = DIVISION[day]
    return [p] if isinstance(p, str) else [f"Psa {n}" for n in range(p[0], p[1] + 1)]


def today(date: _dt.date | str | None = None) -> Psalms:
    """The Psalms read today in the monthly cycle."""
    h = hebrew_date(date)
    days = [29, 30] if h.day == 29 and h.days_in_month == 29 else [h.day]
    refs = [r for d in days for r in _portion(d)]
    if refs[0].startswith("Psa 119:"):
        v = refs[0].split(":")[1].replace("-", "–")
        label = f"Psalm 119:{v}"
    else:
        a, b = refs[0].split()[1], refs[-1].split()[1]
        label = f"Psalms {a}–{b}" if a != b else f"Psalm {a}"
    return Psalms(h, days, refs, label)
