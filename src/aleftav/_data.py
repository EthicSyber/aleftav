"""Find the data files: a source checkout's ./data folder, $ALEFTAV_DATA, or the installed data packages.

The data is split into three packages so each carries its own license:
  aleftav-bible   original-language Bible, translations, lexicon, concordance   (CC BY 4.0 + public domain)
  aleftav-parsha  weekly Torah portions and schedule                              (CC BY 4.0, Hebcal.com)
  aleftav-extra   extra-biblical reading: 1 Enoch, Jubilees, Jasher, 1-4 Maccabees (public domain + CC BY-SA 4.0)
"""
from __future__ import annotations

import functools
import importlib
import json
import os
from pathlib import Path

PACKAGES = {"bible": "aleftav_bible", "parsha": "aleftav_parsha", "extra": "aleftav_extra"}
PIP_NAMES = {"bible": "aleftav-bible", "parsha": "aleftav-parsha", "extra": "aleftav-extra"}


class DataNotInstalled(RuntimeError):
    def __init__(self, part: str):
        super().__init__(f"The {part} data is not installed. Install it with:  pip install {PIP_NAMES[part]}")
        self.part = part


@functools.lru_cache(maxsize=None)
def roots() -> tuple[Path, ...]:
    """Folders to look in, in order. Each holds part of the same tree (index.json, chapters/, extra/, parsha.json ...)."""
    found: list[Path] = []
    env = os.environ.get("ALEFTAV_DATA")
    if env:
        found.append(Path(env).expanduser().resolve())
    checkout = Path(__file__).resolve().parents[2] / "data"     # running from a source checkout
    if (checkout / "index.json").exists():
        found.append(checkout)
    for mod in PACKAGES.values():
        try:
            found.append(Path(importlib.import_module(mod).DATA))
        except ImportError:
            pass
    return tuple(found)


def find(rel: str) -> Path | None:
    """The first existing file for a path like 'chapters/Gen.1.json', or None."""
    rel = rel.lstrip("/")
    if ".." in Path(rel).parts:
        return None
    for root in roots():
        p = root / rel
        if p.is_file():
            return p
    return None


def has(part: str) -> bool:
    probe = {"bible": "index.json", "parsha": "parsha.json", "extra": "extra/index.json"}[part]
    return find(probe) is not None


@functools.lru_cache(maxsize=256)
def _load(rel: str):
    p = find(rel)
    if p is None:
        raise FileNotFoundError(rel)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load(rel: str, part: str = "bible"):
    """Parsed JSON for a data file (cached). Raises DataNotInstalled if that part of the data is missing."""
    try:
        return _load(rel)
    except FileNotFoundError:
        if not has(part):
            raise DataNotInstalled(part) from None
        raise
