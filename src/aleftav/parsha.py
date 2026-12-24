"""Weekly Torah portions (parsha): the annual cycle and the triennial cycle, with aliyot, maftir and
haftarah, including the special readings of Sabbaths such as Rosh Chodesh, Shekalim and Chanukah.
Schedule from Hebcal.com (CC BY 4.0) for 2025-2036, Diaspora and Israel. The triennial readings follow the
Rabbinical Assembly's system, as published by Hebcal.

    >>> from aleftav import parsha
    >>> wk = parsha.this_week("2026-12-22")
    >>> wk.name, wk.date, wk.portion.summary
    ('Vayechi', '2026-12-26', 'Genesis 47:28-50:26')
    >>> t = parsha.triennial("2026-12-22")
    >>> t.year, t.refs()[0]
    (2, 'Gen 49:1-4')
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from functools import lru_cache

from . import _data


@dataclass
class Portion:
    name: str                 # "Bereshit"
    hebrew: str               # "בְּרֵאשִׁית"
    number: int               # 1-54; combined portions have their own entries
    parts: list[str]          # ["Vayakhel", "Pekudei"] for a double portion
    summary: str              # "Genesis 1:1-6:8"
    aliyot: list[dict]        # [{"n": 1, "r": ["Gen", 1, 1, 2, 3]}, ...]  r = [book, ch1, v1, ch2, v2]
    maftir: list
    haftarah: str             # "Isaiah 42:5-43:10"
    haftarah_sephardic: str
    raw: dict = field(repr=False)

    def ranges(self) -> list[list]:
        """The aliyot as [book, ch1, v1, ch2, v2] ranges, in English verse numbering."""
        return [a["r"] for a in self.aliyot]

    def refs(self) -> list[str]:
        """Each aliyah as a reference string usable with aleftav.passage(): ["Gen 1:1-2:3", ...]."""
        return [_ref(r) for r in self.ranges()]


def _ref(r) -> str:
    b, c1, v1, c2, v2 = r
    return f"{b} {c1}:{v1}-{v2}" if c1 == c2 else f"{b} {c1}:{v1}-{c2}:{v2}"


@dataclass
class Special:
    """A special Sabbath's readings, which replace the usual maftir and/or haftarah."""
    haftarah_why: str = ""            # "Shabbat Rosh Chodesh", "Shabbat Shekalim", ...
    haftarah: list[str] = field(default_factory=list)
    maftir_why: str = ""
    maftir: str = ""


@dataclass
class TriennialWeek:
    """One Shabbat in the triennial cycle: a third of the portion, read in year 1, 2 or 3 of the cycle."""
    date: str
    name: str
    year: int                          # 1, 2 or 3
    aliyot: list[str]                  # seven references, usable with aleftav.passage()
    maftir: str
    maftir_why: str                    # set when a special Sabbath replaces the maftir
    haftarah: list[str]                # empty: read the portion's usual haftarah (see portion)
    haftarah_why: str
    portion: Portion

    def refs(self) -> list[str]:
        return list(self.aliyot)


@dataclass
class Week:
    date: str                 # the Shabbat, ISO date
    name: str
    portion: Portion
    special: Special | None = None    # Rosh Chodesh, Shekalim, Chanukah ...: replaces maftir and/or haftarah


@lru_cache(maxsize=1)
def _p() -> dict:
    return _data.load("parsha.json", "parsha")


def _portion(name: str, d: dict) -> Portion:
    return Portion(name, d.get("he", ""), d.get("num", 0), list(d.get("parts", [name])), d.get("summary", ""),
                   list(d.get("aliyot", [])), d.get("maftir", []), d.get("haftara", ""),
                   d.get("sephardic") or d.get("haftara", ""), d)


def portions() -> list[Portion]:
    """All portions in order, including the combined (double) portions."""
    return [_portion(k, v) for k, v in _p()["portions"].items()]


def portion(name: str) -> Portion:
    """A portion by name, ignoring case, spaces and hyphens: "Lech Lecha", "lech-lecha"."""
    want = name.lower().replace("-", "").replace(" ", "").replace("'", "")
    for k, v in _p()["portions"].items():
        if k.lower().replace("-", "").replace(" ", "").replace("'", "") == want:
            return _portion(k, v)
    raise KeyError(f"No portion called {name!r}")


def _special(date: str, israel: bool) -> Special | None:
    sp = (_p().get("special") or {}).get("israel" if israel else "diaspora", {}).get(date)
    if not sp:
        return None
    return Special(sp.get("why", ""), [_ref(r) for r in sp.get("h", [])], sp.get("mwhy", ""),
                   _ref(sp["m"]) if sp.get("m") else "")


def schedule(israel: bool = False) -> list[Week]:
    """Every Shabbat reading from 2025 to 2036 (annual cycle)."""
    rows = _p()["schedule"]["israel" if israel else "diaspora"]
    return [Week(d, n, portion(n), _special(d, israel)) for d, n in rows]


def _when(date) -> str:
    return date if isinstance(date, str) else (date or _dt.date.today()).isoformat()


def this_week(date: _dt.date | str | None = None, israel: bool = False) -> Week | None:
    """The portion read on the coming Shabbat (or on `date` if it is a Shabbat), annual cycle."""
    d = _when(date)
    for d2, n in _p()["schedule"]["israel" if israel else "diaspora"]:
        if d2 >= d:
            return Week(d2, n, portion(n), _special(d2, israel))
    return None


def _tri(row: dict) -> TriennialWeek:
    return TriennialWeek(row["d"], row["p"], row["y"], [_ref(a["r"]) for a in row["a"]],
                         _ref(row["m"]) if row.get("m") else "", row.get("mwhy", ""),
                         [_ref(r) for r in row.get("h", [])], row.get("hwhy", ""), portion(row["p"]))


def has_triennial() -> bool:
    return bool(_p().get("triennial"))


def triennial_schedule(israel: bool = False) -> list[TriennialWeek]:
    """Every Shabbat from 2025 to 2036 in the triennial cycle."""
    rows = (_p().get("triennial") or {}).get("israel" if israel else "diaspora")
    if rows is None:
        raise KeyError("This version of the parsha data has no triennial cycle: pip install -U aleftav-parsha")
    return [_tri(r) for r in rows]


def triennial(date: _dt.date | str | None = None, israel: bool = False) -> TriennialWeek | None:
    """The triennial reading for the coming Shabbat (or on `date` if it is a Shabbat)."""
    d = _when(date)
    for w in triennial_schedule(israel):
        if w.date >= d:
            return w
    return None


def attribution() -> dict:
    return dict(_p().get("attribution", {}))


# --------------------------------------------------------------------------- a verse for today
# Each day of the week reads one aliyah of the coming Shabbat's portion: the first on Sunday, the second on
# Monday ... the seventh on Shabbat. scripts/build_daily.py chose one verse for every aliyah of the annual
# cycle; the verse for today is the one in today's aliyah.
WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Shabbat"]


@dataclass
class Today:
    date: str                  # today, "YYYY-MM-DD"
    weekday: str               # "Sunday" ... "Shabbat"
    aliyah: int                # 1-7: today's aliyah of the week's portion
    week: Week                 # the coming Shabbat and its portion
    reading: str               # today's aliyah, usable with aleftav.passage(): "Gen 49:19-26"
    verse: str                 # the verse for today, usable with aleftav.passage(): "Gen 49:25"
    triennial_year: int | None = None   # 1-3 when following the triennial cycle


@lru_cache(maxsize=1)
def _daily() -> list:
    import json
    from pathlib import Path
    with open(Path(__file__).resolve().parent / "web" / "daily.json", encoding="utf-8") as f:
        return json.load(f)["verses"]


def _pick(rng: list, n: int, week_rng: list | None = None) -> list:
    """The chosen verse inside `rng` [book, c1, v1, c2, v2]; else one of those inside the week's reading;
    else the first verse of `rng`."""
    def inside(r, k):
        return k[0] == r[0] and (r[1], r[2]) <= (k[1], k[2]) and (k[1], k[3]) <= (r[3], r[4])
    hits = [k for k in _daily() if inside(rng, k)]
    if hits:
        return hits[0]
    if week_rng:
        hits = [k for k in _daily() if inside(week_rng, k)]
        if hits:
            return hits[(n - 1) % len(hits)]
    return [rng[0], rng[1], rng[2], rng[2]]


def today(date: _dt.date | str | None = None, israel: bool = False, triennial_cycle: bool = False) -> Today | None:
    """Today's aliyah of the week's portion and the verse for today. With triennial_cycle=True, from the
    triennial reading (needs aleftav-parsha 2026.12.1)."""
    d = _dt.date.fromisoformat(_when(date))
    n = (d.weekday() + 1) % 7 + 1                       # Sunday 1 ... Shabbat 7
    wk = this_week(d, israel)
    if not wk:
        return None
    rows = None
    if triennial_cycle and has_triennial():
        rows = next((r for r in _p()["triennial"]["israel" if israel else "diaspora"] if r["d"] == wk.date), None)
    al = [a["r"] for a in (rows["a"] if rows else _p()["portions"][wk.name]["aliyot"])]
    rng = al[n - 1]
    own = [r for r in al if r[0] == al[0][0]]           # (a special reading from another book doesn't count)
    week_rng = [al[0][0], al[0][1], al[0][2], own[-1][3], own[-1][4]]
    b, c, v1, v2 = _pick(rng, n, week_rng)
    return Today(d.isoformat(), WEEKDAYS[n - 1], n, wk, _ref(rng),
                 f"{b} {c}:{v1}" + (f"-{v2}" if v2 != v1 else ""), rows["y"] if rows else None)


def verse_for_today(date: _dt.date | str | None = None, israel: bool = False, triennial_cycle: bool = False) -> list:
    """The verse for today (one to three verses) as aleftav Verse objects, from today's aliyah."""
    from . import bible
    t = today(date, israel, triennial_cycle)
    return bible.passage(t.verse) if t else []
