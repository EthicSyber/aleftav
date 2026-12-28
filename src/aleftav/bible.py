"""The Bible: Hebrew, Aramaic and Greek words with transliteration and meanings, the BSB, KJV and YLT,
a Strong's-keyed lexicon, a concordance, and search.

    >>> import aleftav
    >>> aleftav.text("John 1:1", "KJV")
    'In the beginning was the Word, and the Word was with God, and the Word was God.'
    >>> v = aleftav.verse("Gen 1:1")
    >>> v.transliteration
    "bereshit bara' 'Elohim 'et hashamayim ve'et ha'aretz"
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache

from . import _data

ALL_EDITIONS = "NA28+NA27+Tyn+SBL+WH+Treg+TR+Byz"

EXTRA_ALIASES = {
    "gn": "Gen", "ge": "Gen", "ex": "Exo", "exod": "Exo", "lv": "Lev", "nm": "Num", "dt": "Deu", "deut": "Deu",
    "josh": "Jos", "judg": "Jdg", "jg": "Jdg", "ru": "Rut", "ps": "Psa", "psalm": "Psa", "pss": "Psa", "pr": "Pro",
    "prov": "Pro", "eccl": "Ecc", "qoh": "Ecc", "song": "Sng", "sos": "Sng", "songofsolomon": "Sng",
    "canticles": "Sng", "is": "Isa", "ezek": "Ezk", "eze": "Ezk", "ez": "Ezk", "dn": "Dan", "joel": "Jol",
    "am": "Amo", "ob": "Oba", "obad": "Oba", "jnh": "Jon", "nah": "Nam", "zeph": "Zep", "zech": "Zec", "mt": "Mat",
    "matt": "Mat", "mk": "Mrk", "mar": "Mrk", "lk": "Luk", "jn": "Jhn", "joh": "Jhn", "ac": "Act", "ro": "Rom",
    "phil": "Php", "phlm": "Phm", "philem": "Phm", "jude": "Jud", "apoc": "Rev", "revelations": "Rev",
    "1jn": "1Jn", "2jn": "2Jn", "3jn": "3Jn", "1sam": "1Sa", "2sam": "2Sa", "1kgs": "1Ki", "2kgs": "2Ki",
    "1chr": "1Ch", "2chr": "2Ch", "1cor": "1Co", "2cor": "2Co", "1thess": "1Th", "2thess": "2Th",
    "1tim": "1Ti", "2tim": "2Ti", "1pet": "1Pe", "2pet": "2Pe",
}


def fold(s: str) -> str:
    """Lower-case, without accents or vowel points: how search compares words."""
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if not unicodedata.category(c).startswith("M"))
    return re.sub(r"[\s.'’ʼ\-־/\\׃,;:·]", "", s.lower())


# --------------------------------------------------------------------------- names of God
# In the transliteration, names of God are written with capitals:
#   - the Name (יהוה) as YHWH, and its short form Yah as YAH: all capitals, like LORD in English Bibles;
#   - other names (Elohim, Eloah, El, Elyon, Adonai, Shaddai; Greek Theos, Kyrios, Pneuma, Pater,
#     Christos, Iesous) with a capital, but only where the word refers to God. STEPBible's English gloss
#     tells which: it writes "God", "Lord", "Spirit", "Father" with a capital for God and "gods", "lord",
#     "spirit", "father" in lower case otherwise.
#   - bene ha-'elohim ("sons of God", Gen 6:2, Job 1:6) stays lower case, as the maintainer asked.
# Prefixes are joined with a hyphen (la-YHWH, ha-'Elohim); where the prefix swallows the alef, an
# apostrophe marks the join (l'Elohim, l'Adonai).
NAME_STRONGS = ("H3068", "H3069")
YAH_STRONGS = ("H3050",)
HEB_NAMES = {"H0430": "el", "H0433": "el", "H0426": "el", "H0410": "el", "H5945": "elyon",
             "H0136": "adon", "H0113": "adon", "H7706": "shaddai"}
GRK_NAMES = ("G2316", "G2962", "G4151", "G3962", "G5547", "G2424")
_DIVINE_GLOSS = re.compile(r"\b(God|Lord|LORD|Almighty|Most High|Yahweh|Spirit|Father|Christ|Messiah|Jesus)\b")
_SONS_OF = ("H1121", "H1247")          # ben / bar: "sons of", "son of"
_TZEVAOT = "H6635"                     # tzeva'ot, "hosts": part of the title YHWH Tzeva'ot


# The Name in English text from the lexicon and glosses (not in the translations, which are shown exactly
# as their translators published them): "Yahweh"/"Jehovah" are shown as LORD, the way English Bibles print
# it, and the Name written in transliteration (ye.ho.vah) as YHWH.
_NAME_TEXT = [
    (re.compile(r"YHWH\|Yahweh"), "LORD"),
    (re.compile(r"<i>ye\.ho\.v[ai]h</i>"), "<i>YHWH</i>"),
    (re.compile(r"\b(?:Yahweh|Jehovah|JEHOVAH|YAHWEH)\b"), "LORD"),
]


def respect_text(s: str) -> str:
    """English gloss or definition text with the Name shown as LORD (see above)."""
    if not s or not ("ahweh" in s or "ehovah" in s or "EHOVAH" in s or "ye.ho.v" in s or "AHWEH" in s):
        return s
    for pat, rep in _NAME_TEXT:
        s = pat.sub(rep, s)
    return s


def _cap(s: str) -> str:
    """Capitalise the first letter, skipping a leading apostrophe (alef/ayin)."""
    for n, c in enumerate(s):
        if c.isalpha():
            return s[:n] + c.upper() + s[n + 1:]
    return s


def _join(prefix: str, stem: str) -> str:
    return f"{prefix}-{stem}" if prefix else stem


def respectful_reading(strong: str, translit: str, gloss: str, prev_strong: str = "") -> str | None:
    """The reading of a word with names of God capitalised, or None if the word isn't one."""
    if not translit:
        return None
    base = strong[:5]
    plain = translit.replace(".", "")
    if base.startswith("G"):
        if base in GRK_NAMES and _DIVINE_GLOSS.search(gloss or ""):
            return _cap(plain)
        return None
    low = plain.lower()
    if base == _TZEVAOT and prev_strong[:5] in NAME_STRONGS + ("H0430",):
        return _cap(low)
    if base in NAME_STRONGS:
        m = re.search(r"yahweh|yehovah|yehovih|yehowah|yahveh", low)   # however the vowels are written
        if m:
            rest = re.sub(r"(\s+)(\S)", lambda x: x.group(1) + x.group(2).upper(), low[m.end():])   # YHWH Tzeva'ot
            return _join(low[:m.start()], "YHWH") + rest
        m = re.match(r"(ha)(shem.*)$", low)                                                     # ha-Shem
        return _join(m.group(1), _cap(m.group(2))) if m else low.upper()
    if base in YAH_STRONGS:
        m = re.search(r"yah", low)
        return _join(low[:m.start()], "YAH") + low[m.end():] if m else low.upper()
    kind = HEB_NAMES.get(base)
    if not kind or not _DIVINE_GLOSS.search(gloss or "") or prev_strong.startswith(_SONS_OF):
        return None
    if kind == "shaddai":
        m = re.search(r"shad", low)
        return _join(low[:m.start()], _cap(low[m.start():])) if m else _cap(low)
    if kind == "elyon":
        m = re.search(r"'?el(?=yon)", low)
        return _join(low[:m.start()], _cap(low[m.start():])) if m else _cap(low)
    first = "e" if kind == "el" else "a"
    nxt = "l" if kind == "el" else "d"
    m = re.search(rf"'{first}(?={nxt})", low)                     # 'elohim, ha'elohim, 'adonai
    if m:
        return _join(low[:m.start()], _cap(low[m.start():]))
    m = re.match(rf"^(.+?){first}({nxt}.*)$", low)               # lelohim -> l'Elohim, ladonai -> l'Adonai
    if m:
        return f"{m.group(1)}'{first.upper()}{m.group(2)}"
    return _cap(low)


# --------------------------------------------------------------------------- models
@dataclass
class Book:
    id: str            # "Gen", "Jhn"
    name: str          # "Genesis"
    testament: str     # "OT" | "NT"
    lang: str          # "hbo" (Hebrew/Aramaic) | "grc" (Greek)
    chapters: list[int]

    def __str__(self):
        return self.name


@dataclass
class Word:
    """One Hebrew, Aramaic or Greek word as written in the verse."""
    i: int                    # position in the verse, from 1
    text: str                 # as written (Hebrew with vowel points and cantillation; Greek with accents)
    translit: str             # STEP style: syllables split by dots; a capital marks the stressed Hebrew syllable
    gloss: str                # English meaning in this verse
    strong: str               # extended Strong's number, e.g. "H7225G", "G3056"
    grammar: str              # morphology code; see describe_grammar()
    lang: str                 # "Hebrew" | "Aramaic" | "Greek"
    sense: str = ""           # dictionary meaning of the main word
    parts: list[dict] = field(default_factory=list)   # prefixes/suffixes for Hebrew, or crasis parts for Greek
    editions: str = ""        # Greek: which printed editions include the word
    raw: dict = field(default_factory=dict, repr=False)
    prev_strong: str = field(default="", repr=False)   # the previous word's Strong's number (for "sons of God")

    @property
    def reading(self) -> str:
        """Transliteration for reading aloud: no syllable dots. Hebrew is lower case (STEP's capitals only
        mark stress); Greek keeps the capitals of proper names. Names of God are capitalised: YHWH, YAH,
        'Elohim, 'Adonai, Theos, Kyrios ... (see respectful_reading)."""
        r = respectful_reading(self.strong, self.translit, self.gloss, self.prev_strong)
        if r is not None:
            return r
        plain = self.translit.replace(".", "")
        return plain if self.lang == "Greek" else plain.lower()

    def lexicon(self) -> dict | None:
        return lexicon(self.strong)


@dataclass
class Verse:
    book: str
    chapter: int
    verse: int                  # 0 = a psalm's title
    words: list[Word]
    translations: dict[str, str]
    hebrew_number: str = ""     # "32.4" where Hebrew Bibles number the verse differently

    @property
    def ref(self) -> str:
        return f"{self.book}.{self.chapter}.{self.verse}"

    @property
    def label(self) -> str:
        return ref_label(self.ref)

    @property
    def original(self) -> str:
        """The Hebrew/Aramaic or Greek text of the verse."""
        out = ""
        for n, w in enumerate(self.words):
            if n and not self.words[n - 1].text.endswith("־"):
                out += " "
            out += w.text
        return out

    @property
    def transliteration(self) -> str:
        """The whole verse in English letters, as the reader's transliteration line shows it."""
        ws = [w for w in self.words if w.translit and w.text != "[ ]"]
        out = ""
        for n, w in enumerate(ws):
            if n:                                   # words joined by a maqaf (־) are read as one: bekhol-libekha
                out += " " if not ws[n - 1].text.endswith("־") else "" if out.endswith("-") else "-"
            out += w.reading
        return out

    def text(self, translation: str = "BSB") -> str:
        return self.translations.get(translation.upper(), "")


# --------------------------------------------------------------------------- index / books
@lru_cache(maxsize=1)
def _index() -> dict:
    return _data.load("index.json")


def books() -> list[Book]:
    """All 66 books, Genesis to Revelation."""
    return [Book(b["id"], b["name"], b["testament"], b["lang"], list(b["chapters"])) for b in _index()["books"]]


def translations() -> list[dict]:
    """The English translations: id, name, license."""
    return [dict(t) for t in _index()["translations"]]


@lru_cache(maxsize=1)
def _aliases() -> dict[str, str]:
    a = {}
    for b in _index()["books"]:
        a[b["id"].lower()] = b["id"]
        a[b["name"].lower().replace(" ", "")] = b["id"]
    a.update(EXTRA_ALIASES)
    return a


def book(name: str) -> Book:
    """A book by id, name or common abbreviation: "Gen", "Genesis", "1 Cor", "Ps", "II Kings", "1st John"."""
    low = re.sub(r"\s+", " ", name.lower().replace(".", " ")).strip()
    low = re.sub(r"^(iii|3rd|third) (?=[a-z])", "3 ", re.sub(r"^(ii|2nd|second) (?=[a-z])", "2 ",
                 re.sub(r"^(i|1st|first) (?=[a-z])", "1 ", low)))
    tok = low.replace(" ", "")
    bid = _aliases().get(tok)
    if not bid and len(tok.lstrip("123")) >= 2:
        bid = next((b["id"] for b in _index()["books"] if b["name"].lower().replace(" ", "").startswith(tok)), None)
    for b in books():
        if b.id == bid:
            return b
    raise KeyError(f"No book called {name!r}")


_REF = re.compile(r"^\s*([1-3]?\s*[A-Za-z][A-Za-z .]*?)\s*(\d+)(?:\s*[:.]\s*(\d+))?"
                  r"(?:\s*[-–]\s*(\d+)(?:\s*[:.]\s*(\d+))?)?\s*$")


def parse_ref(ref: str) -> tuple[str, int, int | None, int, int | None]:
    """"John 3:16" -> ("Jhn", 3, 16, 3, 16); "Gen 1" -> ("Gen", 1, None, 1, None);
    "Gen 1:31-2:3" -> ("Gen", 1, 31, 2, 3); "Jude 5" -> ("Jud", 1, 5, 1, 5)."""
    m = _REF.match(ref.replace("–", "-"))
    if not m:
        raise ValueError(f"Can't read the reference {ref!r}")
    b = book(m.group(1))
    c1, v1 = int(m.group(2)), (int(m.group(3)) if m.group(3) else None)
    if len(b.chapters) == 1 and v1 is None and c1 > 1:     # "Jude 5" means verse 5
        c1, v1 = 1, c1
    if m.group(4):
        if m.group(5):
            c2, v2 = int(m.group(4)), int(m.group(5))
        elif v1 is not None:
            c2, v2 = c1, int(m.group(4))
        else:
            c2, v2 = int(m.group(4)), None
    else:
        c2, v2 = c1, v1
    if c1 not in b.chapters:
        raise ValueError(f"{b.name} has no chapter {c1}")
    return b.id, c1, v1, c2, v2


def ref_label(ref: str) -> str:
    """"Jhn.3.16" -> "John 3:16"."""
    parts = ref.split(".")
    name = next((b["name"] for b in _index()["books"] if b["id"] == parts[0]), parts[0])
    if len(parts) == 2:
        return f"{name} {parts[1]}"
    return f"{name} {parts[1]}, title" if parts[2] == "0" else f"{name} {parts[1]}:{parts[2]}"


# --------------------------------------------------------------------------- chapters & verses
@lru_cache(maxsize=None)
def _text(tr: str) -> dict[str, str]:
    return {r[0]: r[1] for r in _data.load(f"text/{tr}.json")}


@lru_cache(maxsize=64)
def _chapter(bid: str, c: int) -> dict:
    return _data.load(f"chapters/{bid}.{c}.json")


def _word(w: dict, heb: bool) -> Word:
    parts = [dict(p) for p in w.get("parts", [])]
    for p in parts:
        if "gloss" in p:
            p["gloss"] = respect_text(p["gloss"])
    sense = respect_text(w.get("sense", ""))
    if heb and not sense:
        main = next((p for p in parts if p.get("main")), parts[0] if parts else None)
        sense = (main or {}).get("gloss", "")
    return Word(
        i=w["i"], text=w.get("text") or "[ ]", translit=w.get("translit", ""), gloss=respect_text(w.get("gloss", "")),
        strong=w.get("strong", ""), grammar=w.get("grammar", ""),
        lang=w.get("lang") or ("Hebrew" if heb else "Greek"), sense=sense, parts=parts,
        editions="" if heb else w.get("editions", ALL_EDITIONS), raw=w)


def chapter(book_name: str, number: int) -> list[Verse]:
    """Every verse of a chapter, with original-language words and all translations."""
    b = book(book_name)
    ch = _chapter(b.id, int(number))
    heb = ch["lang"] == "hbo"
    trs = [t["id"] for t in _index()["translations"]]
    out = []
    for v in ch["verses"]:
        ref = f"{b.id}.{number}.{v['v']}"
        words = [_word(w, heb) for w in v["words"]]
        for prev, w in zip(words, words[1:]):
            w.prev_strong = prev.strong
        out.append(Verse(b.id, int(number), v["v"], words,
                         {t: _text(t)[ref] for t in trs if ref in _text(t)}, v.get("heb", "")))
    return out


def passage(ref: str) -> list[Verse]:
    """Verses for a reference: "Ps 23", "John 3:16", "1 Cor 13:4-7", "Gen 1:31-2:3"."""
    bid, c1, v1, c2, v2 = parse_ref(ref)
    out = []
    for c in range(c1, c2 + 1):
        for v in chapter(bid, c):
            if c == c1 and v1 is not None and v.verse < v1:
                continue
            if c == c2 and v2 is not None and v.verse > v2:
                continue
            out.append(v)
    return out


def verse(ref: str) -> Verse:
    """One verse: verse("John 3:16")."""
    vs = passage(ref)
    if not vs:
        raise KeyError(f"No verse {ref!r}")
    return vs[0]


def text(ref: str, translation: str = "BSB") -> str:
    """English text of a reference, verses joined by spaces: text("Ps 23:1-3", "KJV")."""
    return " ".join(v.text(translation) for v in passage(ref) if v.text(translation))


# --------------------------------------------------------------------------- lexicon & concordance
def normalize_strong(s: str) -> str:
    """"h430" -> "H0430"; "G3056" -> "G3056"; keeps a trailing sense letter: "H7225g" -> "H7225G"."""
    m = re.fullmatch(r"\s*([GHgh])0*(\d{1,4})([A-Za-z]?)\s*", s)
    if not m:
        raise ValueError(f"Not a Strong's number: {s!r}")
    return f"{m.group(1).upper()}{int(m.group(2)):04d}{m.group(3).upper()}"


def _bucket(kind: str, sid: str) -> dict:
    try:
        return _data.load(f"{kind}/{sid[:3]}.json")
    except FileNotFoundError:
        return {}


def lexicon(strong: str) -> dict | None:
    """Dictionary entry for a Strong's number: lemma, transliteration, gloss, definition (HTML), senses."""
    sid = normalize_strong(strong)
    b = _bucket("lex", sid)
    if sid in b:
        return _respect_entry(b[sid])
    for k in sorted(b):                        # "H0430" -> its first sense "H0430G"
        if k.startswith(sid):
            return _respect_entry(b[k])
    return None


def _respect_entry(e: dict) -> dict:
    e = dict(e)
    for k in ("gloss", "def"):
        if k in e:
            e[k] = respect_text(e[k])
    if "senses" in e:
        e["senses"] = [dict(x, gloss=respect_text(x.get("gloss", ""))) for x in e["senses"]]
    return e


def lexicon_all(strong: str) -> list[dict]:
    """Every entry under a Strong's number (one per sense letter)."""
    sid = normalize_strong(strong)
    seen, out = set(), []
    for k, v in sorted(_bucket("lex", sid).items()):
        if k.startswith(sid) and v.get("id", k) not in seen:
            seen.add(v.get("id", k))
            out.append(_respect_entry(v))
    return out


def concordance(strong: str) -> list[tuple[str, int, str]]:
    """Every place a word occurs: [(ref, word position, gloss there), ...]."""
    sid = normalize_strong(strong)
    out = []
    for k, rows in sorted(_bucket("conc", sid).items()):
        if k.startswith(sid):
            out.extend((r[0], r[1], respect_text(r[2])) for r in rows)
    return out


@lru_cache(maxsize=1)
def _morph() -> dict:
    return _data.load("morph.json")


def describe_grammar(code: str) -> str:
    """Plain description of a morphology code (Hebrew codes are per part, joined by '/')."""
    m = _morph()
    return " | ".join(m.get(c if c in m else "H" + c, c) for c in code.split("/")) if code.startswith("H") else m.get(code, code)


# --------------------------------------------------------------------------- search
@dataclass
class Hit:
    ref: str
    translation: str
    text: str

    @property
    def label(self) -> str:
        return ref_label(self.ref)


@lru_cache(maxsize=None)
def _folded(tr: str) -> list[tuple[str, str, str]]:
    return [(ref, t, " " + re.sub(r"[^\w\s]", " ", t.lower()) + " ") for ref, t in _text(tr).items()]


def search(query: str, translations: list[str] | None = None, limit: int | None = None) -> list[Hit]:
    """Verses containing every word of the query (whole words, any order).
    Put the query in quotes for an exact phrase: search('"living water"')."""
    trs = [t.upper() for t in (translations or [t["id"] for t in _index()["translations"]])]
    phrase = query.strip().startswith('"') and query.strip().endswith('"')
    q = re.sub(r"[^\w\s]", " ", query.lower()).split()
    if not q:
        return []
    out = []
    for tr in trs:
        for ref, t, f in _folded(tr):
            if (f" {' '.join(q)} " in f) if phrase else all(f" {w} " in f for w in q):
                out.append(Hit(ref, tr, t))
                if limit and len(out) >= limit:
                    return out
    return out


@lru_cache(maxsize=1)
def _lemmas() -> dict:
    return _data.load("lemmas.json")


@lru_cache(maxsize=1)
def _forms() -> dict:
    return _data.load("forms.json")


def lookup(word: str) -> list[dict]:
    """Dictionary words matching a Hebrew/Greek spelling (accents optional), a transliteration
    ("logos", "ruach") or a Strong's number. Each: strong, lemma, translit, gloss, count, first."""
    try:
        sid = normalize_strong(word)
        ids = [k for k in _lemmas() if k.startswith(sid)]
    except ValueError:
        ids = list(_forms().get(fold(word), []))
    out = []
    for i in ids:
        L = _lemmas().get(i)
        if L:
            out.append({"id": i, "lemma": L[0], "translit": L[1], "gloss": respect_text(L[2]), "strong": L[3],
                        "count": L[4], "first": L[5]})
    return out
