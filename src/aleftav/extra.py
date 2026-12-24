"""Extra-biblical reading: 1 Enoch, Jubilees, Jasher and 1-4 Maccabees.

These books are NOT part of the Bible. They are included as historical and background reading and
are kept apart from Scripture everywhere in Aleftav: separate functions, separate data package,
and the NOTICE below on every page that shows them.

    >>> from aleftav import extra
    >>> extra.occurrences("Judas", book="1Ma")[:3]
    ['1Ma.2.4', '1Ma.2.66', '1Ma.3.1']
    >>> extra.word_index("1Ma", lang="grc")["ιουδας"].display
    'Ἰούδας'
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache

from . import _data
from .bible import fold

NOTICE = ("Extra-biblical reading. Not part of the Bible; included as historical and background reading, "
          "kept separate from Scripture.")


@dataclass
class ExtraBook:
    id: str
    name: str
    chapters: list[int]
    about: str
    translations: list[dict]
    greek: bool                 # Swete's Septuagint Greek is included (1-4 Maccabees)


@dataclass
class ExtraVerse:
    book: str
    chapter: int
    verse: int
    texts: dict[str, str]       # English: {"CHA": ...} / {"KJV": ..., "BRE": ...}
    greek: str = ""

    @property
    def ref(self) -> str:
        return f"{self.book}.{self.chapter}.{self.verse}"

    @property
    def label(self) -> str:
        return f"{book(self.book).name} {self.chapter}:{self.verse}"


@dataclass
class IndexEntry:
    """One word in a book's word index."""
    key: str                    # folded form used for lookup
    display: str                # how it is usually written
    refs: list[str]             # "chapter:verse", one per verse
    strongs: list[str] = field(default_factory=list)   # Greek only: dictionary words with the same spelling

    @property
    def count(self) -> int:
        return len(self.refs)


@lru_cache(maxsize=1)
def _index() -> dict:
    return _data.load("extra/index.json", "extra")


def books() -> list[ExtraBook]:
    return [ExtraBook(b["id"], b["name"], list(b["chapters"]), b.get("about", ""), b.get("translations", []),
                      bool(b.get("greek"))) for b in _index()["books"]]


_ALIASES = {"1en": "1En", "enoch": "1En", "1enoch": "1En", "jub": "Jub", "jubilees": "Jub", "jsr": "Jsr",
            "jasher": "Jsr", "yashar": "Jsr", "seferhayashar": "Jsr", "1ma": "1Ma", "1mac": "1Ma", "1macc": "1Ma",
            "1maccabees": "1Ma", "2ma": "2Ma", "2mac": "2Ma", "2macc": "2Ma", "2maccabees": "2Ma", "3ma": "3Ma",
            "3mac": "3Ma", "3macc": "3Ma", "3maccabees": "3Ma", "4ma": "4Ma", "4mac": "4Ma", "4macc": "4Ma",
            "4maccabees": "4Ma"}


def book(name: str) -> ExtraBook:
    bid = _ALIASES.get(name.lower().replace(" ", "").replace(".", ""), name)
    for b in books():
        if b.id == bid:
            return b
    raise KeyError(f"No extra-reading book called {name!r}. Books: " + ", ".join(b.name for b in books()))


_book = book      # occurrences() has a parameter called "book"


def chapter(book_name: str, number: int) -> list[ExtraVerse]:
    b = book(book_name)
    if int(number) not in b.chapters:
        raise KeyError(f"{b.name} has no chapter {number}")
    ch = _data.load(f"extra/{b.id}.{int(number)}.json", "extra")
    return [ExtraVerse(b.id, int(number), v["v"], dict(v.get("tr", {})), v.get("grc", "")) for v in ch["verses"]]


def passage(ref: str) -> list[ExtraVerse]:
    """"1 Maccabees 4:36-59", "Enoch 1:9", "Jub 2"."""
    m = re.match(r"^\s*([1-4]?\s*[A-Za-z][A-Za-z .]*?)\s*(\d+)(?:\s*:\s*(\d+)(?:\s*[-–]\s*(\d+))?)?\s*$", ref)
    if not m:
        raise ValueError(f"Can't read the reference {ref!r}")
    vs = chapter(m.group(1), int(m.group(2)))
    if m.group(3):
        lo = int(m.group(3))
        hi = int(m.group(4)) if m.group(4) else lo
        vs = [v for v in vs if lo <= v.verse <= hi]
    return vs


@lru_cache(maxsize=1)
def _all_text() -> list[list[str]]:
    return _data.load("extra/text.json", "extra")


def search(query: str, books_: list[str] | None = None) -> list[tuple[str, str, str]]:
    """English text search: [(ref, source id, text), ...]. Accents and case are ignored."""
    fq = fold(query)
    ids = {book(b).id for b in books_} if books_ else None
    return [tuple(r) for r in _all_text() if (ids is None or r[0].split(".")[0] in ids) and fq in fold(r[2])]


# --------------------------------------------------------------------------- word index
def _en_key(tok: str) -> str:
    t = tok.replace("’", "'").lower()
    if t.endswith("'s"):
        t = t[:-2]
    return t.strip("'")


def _grc_key(tok: str) -> str:
    k = fold(unicodedata.normalize("NFC", tok).replace("ϲ", "σ").replace("Ϲ", "Σ"))
    return k[:-1] + "ς" if k.endswith("σ") else k


@lru_cache(maxsize=None)
def _idx(bid: str) -> dict:
    return _data.load(f"extra/idx/{bid}.json", "extra")


def word_index(book_name: str, lang: str = "en") -> dict[str, IndexEntry]:
    """Every word in a book and the verses it is in. lang="en" (all books) or "grc" (1-4 Maccabees)."""
    b = book(book_name)
    raw = _idx(b.id).get(lang, {})
    return {k: IndexEntry(k, e[0], e[1].split(" ") if e[1] else [], list(e[2]) if len(e) > 2 else [])
            for k, e in raw.items()}


def _is_greek(word: str) -> bool:
    return any("\u0370" <= c <= "\u03ff" or "\u1f00" <= c <= "\u1fff" for c in word)


def occurrences(word: str, book: str | None = None) -> list[str]:
    """References ("1Ma.4.59") for a word, English or Greek, in one book or all of them."""
    lang = "grc" if _is_greek(word) else "en"
    key = _grc_key(word) if lang == "grc" else _en_key(word)
    out = []
    for b in ([_book(book)] if book else books()):
        e = word_index(b.id, lang).get(key)
        if e:
            out.extend(f"{b.id}.{r.replace(':', '.')}" for r in e.refs)
    return out


def top_words(book_name: str, lang: str = "en", n: int = 50) -> list[IndexEntry]:
    """The most frequent words in a book."""
    return sorted(word_index(book_name, lang).values(), key=lambda e: -e.count)[:n]


def attribution() -> list[dict]:
    return [dict(a) for a in _index().get("attribution", [])]


# --------------------------------------------------------------------------- connections to the Bible
@dataclass
class BibleLink:
    """A connection from an extra-reading passage to the Bible. One way only: the Bible never links back."""
    passage: str               # the extra-reading passage, e.g. "1 Maccabees 4:36-59" or "Jubilees 18"
    kind: str                  # quoted | quotes | retells | names | parallel | background
    phrase: str                # how it reads: "quoted in", "quotes", "retells", "recalls", "parallels", "background to"
    bible: list[str]           # Bible references, usable with aleftav.passage(): ["Jude 1:14-15"]
    note: str
    span: tuple                # (book id, chapter1, verse1 | None, chapter2, verse2 | None)


@lru_cache(maxsize=1)
def _xrefs() -> dict:
    import json
    from pathlib import Path
    p = Path(__file__).resolve().parent / "web" / "xrefs.json"
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _span_label(x) -> str:
    b, c1, v1, c2, v2 = x
    name = book(b).name
    if v1 is None:
        return f"{name} {c1}" if c1 == c2 else f"{name} {c1}-{c2}"
    if c1 == c2:
        return f"{name} {c1}:{v1}" if v1 == v2 else f"{name} {c1}:{v1}-{v2}"
    return f"{name} {c1}:{v1}-{c2}:{v2}"


def _bible_ref(r) -> str:
    b, c1, v1, c2, v2 = r
    if v1 is None:
        return f"{b} {c1}" if c1 == c2 else f"{b} {c1}-{c2}"
    if c1 == c2:
        return f"{b} {c1}:{v1}" if v1 == v2 else f"{b} {c1}:{v1}-{v2}"
    return f"{b} {c1}:{v1}-{c2}:{v2}"


def bible_links(book_name: str | None = None, chapter: int | None = None, verse: int | None = None) -> list[BibleLink]:
    """Connections from the extra reading to the Bible: passages these books quote, retell or recall, and
    Bible passages that quote or refer to them. Filter by book, chapter and verse."""
    data = _xrefs()
    want = _book(book_name).id if book_name else None
    out = []
    for l in data["links"]:
        b, c1, v1, c2, v2 = l["x"]
        if want and b != want:
            continue
        if chapter is not None and not (c1 <= int(chapter) <= c2):
            continue
        if verse is not None and chapter is not None and v1 is not None:
            lo = v1 if int(chapter) == c1 else 1
            hi = v2 if int(chapter) == c2 else 10 ** 6
            if not (lo <= int(verse) <= hi):
                continue
        out.append(BibleLink(_span_label(l["x"]), l["k"], data["kinds"].get(l["k"], l["k"]),
                             [_bible_ref(r) for r in l["b"]], l["n"], tuple(l["x"])))
    order = {b.id: n for n, b in enumerate(books())}
    out.sort(key=lambda x: (order.get(x.span[0], 99), x.span[1], x.span[2] or 0))
    return out


# --------------------------------------------------------------------------- people and places
@dataclass
class BibleNamesake:
    """A person or place in the Bible (from STEPBible's TIPNR, CC BY 4.0)."""
    name: str                  # the Bible's main name for them, e.g. "Israel" for Jacob
    kind: str                  # person | place | other
    description: str
    first: str                 # where they are first named, usable with aleftav.passage(): "Gen 25:26"
    verses: int                # how many verses name them


@dataclass
class Name:
    """A person, place, people or angel named in an extra-biblical book."""
    name: str
    book: str                  # book id, e.g. "1Ma"
    kind: str                  # person | place | person+place | people | angel | other
    kind_label: str            # "Person", "Place", "People or nation", "Angel or spirit" ...
    refs: list[str]            # every verse it is in, usable with extra.passage(): ["1Ma 2:4", ...]
    note: str                  # a description, where one has been written
    bible: list[BibleNamesake]
    same: bool                 # True: `bible` is this same person or place. False: only namesakes in the Bible


@lru_cache(maxsize=1)
def _xnames() -> dict:
    import json
    from pathlib import Path
    with open(Path(__file__).resolve().parent / "web" / "xnames.json", encoding="utf-8") as f:
        return json.load(f)


def _name(bid: str, name: str, e: list) -> Name:
    data = _xnames()
    kind, refs = e[0], e[1].split()
    note, ids, same = (e[2], e[3], bool(e[4])) if len(e) > 2 else ("", [], False)
    bible = []
    for i in ids:
        r = data["bible"].get(i)
        if r:
            bk, c, v = r[3].split(".")
            bible.append(BibleNamesake(r[0], r[1], r[2], f"{bk} {c}:{v}", r[4]))
    return Name(name, bid, kind, data["kinds"].get(kind, kind), [f"{bid} {r}" for r in refs], note,
                bible, same and bool(bible))


def names(book_name: str, kind: str | None = None) -> list[Name]:
    """Every person, place, people and angel named in a book, alphabetically. `kind` filters:
    "person", "place", "people", "angel" or "other"."""
    bid = _book(book_name).id
    out = [_name(bid, n, e) for n, e in _xnames()["books"].get(bid, {}).items()]
    return [n for n in out if kind is None or n.kind == kind or (kind in ("person", "place") and n.kind == "person+place")]


def name(book_name: str, who: str) -> Name:
    """One name in a book: extra.name("1Ma", "Judas"). Accents are optional ("Azazel" finds "Azâzêl")."""
    import unicodedata
    bid = _book(book_name).id
    fold_ = lambda s: "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()
    for n, e in _xnames()["books"].get(bid, {}).items():
        if fold_(n) == fold_(who):
            return _name(bid, n, e)
    raise KeyError(f"No one called {who!r} in {book(bid).name}")
