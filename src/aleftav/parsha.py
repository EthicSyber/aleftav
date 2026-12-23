"""Weekly Torah portions (parsha), annual cycle, with aliyot and haftarah readings.
Schedule from Hebcal.com (CC BY 4.0) for 2025-2036, Diaspora and Israel.

    >>> from aleftav import parsha
    >>> wk = parsha.this_week("2026-12-22")
    >>> wk.name, wk.date, wk.portion.summary
    ('Vayechi', '2026-12-26', 'Genesis 47:28-50:26')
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
        out = []
        for b, c1, v1, c2, v2 in self.ranges():
            out.append(f"{b} {c1}:{v1}-{v2}" if c1 == c2 else f"{b} {c1}:{v1}-{c2}:{v2}")
        return out


@dataclass
class Week:
    date: str                 # the Shabbat, ISO date
    name: str
    portion: Portion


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


def schedule(israel: bool = False) -> list[Week]:
    """Every Shabbat reading from 2025 to 2036."""
    rows = _p()["schedule"]["israel" if israel else "diaspora"]
    return [Week(d, n, portion(n)) for d, n in rows]


def this_week(date: _dt.date | str | None = None, israel: bool = False) -> Week | None:
    """The portion read on the coming Shabbat (or on `date` if it is a Shabbat)."""
    d = date if isinstance(date, str) else (date or _dt.date.today()).isoformat()
    for d2, n in _p()["schedule"]["israel" if israel else "diaspora"]:
        if d2 >= d:
            return Week(d2, n, portion(n))
    return None


def attribution() -> dict:
    return dict(_p().get("attribution", {}))
