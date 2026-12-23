#!/usr/bin/env python3
"""
Build the parsha (weekly Torah portion) data and the Extra-Biblical Reading library.

Run after build_data.py (it reads the built Bible chapters to convert Hebrew verse numbers):
  node scripts/gen_parsha.mjs sources/hebcal/parsha_raw.json   # needs `npm install` in scripts/ once
  python3 scripts/build_extra.py                 # or --parsha-only to rebuild just data/parsha.json

Reads (all public domain or openly licensed; see README):
  sources/hebcal/parsha_raw.json        Hebcal portions + schedule (CC BY 4.0, credit Hebcal.com)
  sources/deuterocanonical/sources/en   1 Enoch, Jubilees (R. H. Charles), Jasher (1840), via scrollmapper
  sources/bible_databases/formats/json/KJVA.json   KJV Apocrypha: 1-2 Maccabees
  sources/brenton/*.usfm                Brenton's English Septuagint (1851): 1-4 Maccabees
  sources/First1KGreek/data/tlg0527     Swete's Septuagint Greek, First1KGreek (CC BY-SA 4.0)

Writes:
  data/parsha.json
  data/extra/index.json, data/extra/<Book>.<ch>.json, data/extra/text.json
"""
import glob
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "sources")
OUT = os.path.join(ROOT, "data")
CHAPTERS = os.path.join(OUT, "chapters")

# ---------------------------------------------------------------------------
# Parsha
# ---------------------------------------------------------------------------
HEBCAL_BOOKS = {
    "Genesis": "Gen", "Exodus": "Exo", "Leviticus": "Lev", "Numbers": "Num", "Deuteronomy": "Deu",
    "Joshua": "Jos", "Judges": "Jdg", "I Samuel": "1Sa", "II Samuel": "2Sa", "I Kings": "1Ki",
    "II Kings": "2Ki", "Isaiah": "Isa", "Jeremiah": "Jer", "Ezekiel": "Ezk", "Hosea": "Hos",
    "Joel": "Jol", "Amos": "Amo", "Obadiah": "Oba", "Jonah": "Jon", "Micah": "Mic", "Nahum": "Nam",
    "Habakkuk": "Hab", "Nachum": "Nam", "Zephaniah": "Zep", "Haggai": "Hag", "Zechariah": "Zec", "Malachi": "Mal",
}


def hebrew_to_english_map():
    """(book, 'ch.v' in Hebrew numbering) -> (ch, v) in the English numbering the app uses."""
    rev = {}
    for path in glob.glob(os.path.join(CHAPTERS, "*.json")):
        with open(path, encoding="utf-8") as f:
            ch = json.load(f)
        if ch["lang"] != "hbo":
            continue
        for v in ch["verses"]:
            if v["v"] == 0:
                continue
            h = v.get("heb") or f"{ch['chapter']}.{v['v']}"
            rev.setdefault((ch["book"], h), (ch["chapter"], v["v"]))
    return rev


def convert_range(r, rev, warnings):
    book = HEBCAL_BOOKS.get(r["k"])
    if not book:
        warnings.append(f"unknown book {r['k']}")
        return None
    out = [book]
    for part in (r["b"], r["e"]):
        c, v = part.split(":")
        v = re.sub(r"\D", "", v)          # "5a" (first half of verse 5) -> verse 5
        key = (book, f"{int(c)}.{int(v)}")
        if key not in rev:
            warnings.append(f"no English verse for Hebrew {book} {c}:{v}")
            out += [int(c), int(v)]
        else:
            out += list(rev[key])
    return out  # [book, startCh, startV, endCh, endV]


def build_parsha():
    raw_path = os.path.join(SRC, "hebcal", "parsha_raw.json")
    if not os.path.exists(raw_path):
        print("! sources/hebcal/parsha_raw.json missing: run `node scripts/gen_parsha.mjs sources/hebcal/parsha_raw.json`")
        return
    with open(raw_path, encoding="utf-8") as f:
        raw = json.load(f)
    rev = hebrew_to_english_map()
    warnings, portions = [], {}
    for name, p in raw["portions"].items():
        portions[name] = {
            "en": p["en"], "he": p["he"], "num": p["num"], "parts": p["parts"], "summary": p["summary"],
            "aliyot": [dict(n=a["n"], r=convert_range(a, rev, warnings)) for a in p["aliyot"]],
            "maftir": convert_range(p["maftir"], rev, warnings) if p["maftir"] else None,
            "haft": [convert_range(h, rev, warnings) for h in p["haft"]], "haftara": p["haftara"],
            "seph": [convert_range(h, rev, warnings) for h in p["seph"]], "sephardic": p["sephardic"],
        }
    # Triennial cycle: each week reads one third of the portion; ranges converted like the annual ones
    tri = {}
    for where, weeks in (raw.get("triennial") or {}).items():
        rows = []
        for wk in weeks:
            row = {"d": wk["date"], "p": wk["name"], "y": wk["year"],
                   "a": [dict(n=a["n"], r=convert_range(a, rev, warnings), **({"why": a["reason"]} if a.get("reason") else {}))
                         for a in wk["aliyot"]]}
            if wk.get("maftir"):
                row["m"] = convert_range(wk["maftir"], rev, warnings)
                if wk["maftir"].get("reason"):
                    row["mwhy"] = wk["maftir"]["reason"]
            if wk.get("haft"):
                # skip a range that names a verse that doesn't exist (Hebcal's data has "Isaiah 4:20" as part
                # of a Ki Teitzei haftarah; Isaiah 4 has 6 verses), rather than guess what was meant
                def verse_key(x):                       # "4:5a" -> "4.5" (no backslash in f-strings before 3.12)
                    c, v = x.split(":")
                    return f"{int(c)}.{int(re.sub(r'[^0-9]', '', v))}"
                ok = [h for h in wk["haft"] if HEBCAL_BOOKS.get(h["k"]) and all(
                    (HEBCAL_BOOKS[h["k"]], verse_key(x)) in rev for x in (h["b"], h["e"]))]
                for h in wk["haft"]:
                    if h not in ok:
                        warnings.append(f"skipped haftarah range {h['k']} {h['b']}-{h['e']} ({wk['name']})")
                if ok:
                    row["h"] = [convert_range(h, rev, warnings) for h in ok]
                    if wk.get("hwhy"):
                        row["hwhy"] = wk["hwhy"]
            rows.append(row)
        tri[where] = rows
    # Special Sabbaths: the haftarah and/or maftir that replace the usual ones on a given date
    special = {}
    for where, days in (raw.get("special") or {}).items():
        special[where] = {}
        for d, sp in days.items():
            row = {}
            if sp.get("haft"):
                row.update(why=sp["why"], h=[convert_range(h, rev, warnings) for h in sp["haft"]])
            if sp.get("maftir"):
                row.update(mwhy=sp["mwhy"], m=convert_range(sp["maftir"], rev, warnings))
            special[where][d] = row
    data = {"portions": portions, "schedule": raw["schedule"], **({"triennial": tri} if tri else {}),
            **({"special": special} if special else {}),
            "attribution": {"name": "Torah reading schedule and aliyot", "by": "Hebcal.com",
                            "license": "CC BY 4.0", "url": "https://www.hebcal.com/"}}
    with open(os.path.join(OUT, "parsha.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Parsha: {len(portions)} portions, {len(raw['schedule']['diaspora'])} weeks (Diaspora), "
          f"{len(raw['schedule']['israel'])} weeks (Israel); triennial: "
          f"{', '.join(f'{k} {len(v)}' for k, v in tri.items()) or 'none'}; {len(warnings)} warnings {warnings[:5]}")


# ---------------------------------------------------------------------------
# Extra-Biblical Reading
# ---------------------------------------------------------------------------
SOURCES = {
    "CHA": {"name": "R. H. Charles", "license": "Public domain"},
    "JSH": {"name": "1840 English translation (Noah & Gould)", "license": "Public domain"},
    "KJV": {"name": "King James Version Apocrypha (1611, 1769 text)", "license": "Public domain (outside the UK)"},
    "BRE": {"name": "Brenton's English Septuagint (1851)", "license": "Public domain"},
    "GRC": {"name": "Septuagint Greek, Swete's edition (via First1KGreek)", "license": "CC BY-SA 4.0"},
}
BOOKS = [
    {"id": "1En", "name": "1 Enoch", "tr": {"CHA": ("dc", "1-enoch")},
     "trNames": {"CHA": "R. H. Charles (1912; SPCK edition 1917)"},
     "about": "Preserved complete only in Ge'ez (Ethiopic); Aramaic fragments were found among the Dead Sea Scrolls. "
              "Jude 14–15 quotes it. It is in the canon only of the Ethiopian Orthodox Church. Charles moved "
              "91:12–17 to follow chapter 93; here verses are in number order. Chapter 44 (one verse) is "
              "missing from the source text."},
    {"id": "Jub", "name": "Jubilees", "tr": {"CHA": ("dc", "book-of-jubilees")},
     "trNames": {"CHA": "R. H. Charles (1913)"},
     "about": "A retelling of Genesis and the start of Exodus, dated in 'jubilees' of 49 years. Complete only in "
              "Ge'ez; Hebrew fragments were found among the Dead Sea Scrolls. The bracketed 'Anno Mundi' dates "
              "are Charles's."},
    {"id": "Jsr", "name": "Jasher (Sefer haYashar)", "tr": {"JSH": ("dc", "book-of-jasher")},
     "trNames": {"JSH": "1840 translation (Noah & Gould)"},
     "about": "A Hebrew retelling of Genesis to Joshua, first printed in Venice in 1625 and generally dated to the "
              "Middle Ages. Despite its title it is not the lost 'Book of Jasher' named in Joshua 10:13 and "
              "2 Samuel 1:18."},
    {"id": "1Ma", "name": "1 Maccabees", "tr": {"KJV": ("kjva", "I Maccabees"), "BRE": ("usfm", "52-1MA")},
     "grc": "tlg023",
     "about": "A history of the Maccabean revolt and the Hasmonean leaders (about 175–134 BC). Probably written in "
              "Hebrew; it survives in Greek."},
    {"id": "2Ma", "name": "2 Maccabees", "tr": {"KJV": ("kjva", "II Maccabees"), "BRE": ("usfm", "53-2MA")},
     "grc": "tlg024",
     "about": "A separate account of the revolt's early years, written in Greek, including the martyrdoms of "
              "Eleazar and the seven brothers."},
    {"id": "3Ma", "name": "3 Maccabees", "tr": {"BRE": ("usfm", "57-3MA")}, "grc": "tlg025",
     "about": "Set in Egypt under Ptolemy IV, a generation before the Maccabees despite its name. In the "
              "Septuagint, not in the KJV Apocrypha."},
    {"id": "4Ma", "name": "4 Maccabees", "tr": {"BRE": ("usfm", "59-4MA")}, "grc": "tlg026",
     "about": "A philosophical sermon on reason mastering the passions, built on the martyrdoms told in "
              "2 Maccabees 6–7. In the Septuagint, not in the KJV Apocrypha."},
]
BANNER = ("Extra-biblical reading. This book is not part of the Bible; it is included as historical and "
          "background reading, kept separate from Scripture.")


def load_dc(slug):
    path = os.path.join(SRC, "deuterocanonical", "sources", "en", slug, f"{slug}.json")
    with open(path, encoding="utf-8") as f:
        book = json.load(f)["books"][0]
    out = {}
    for c in book["chapters"]:
        for v in c["verses"]:  # some poetic verses come in several pieces with the same number: join them
            key = (int(c["chapter"]), int(v["verse"]))
            out[key] = (out[key] + " " + v["text"].strip()) if key in out else v["text"].strip()
    return out


_kjva = None


def load_kjva(name):
    global _kjva
    if _kjva is None:
        with open(os.path.join(SRC, "bible_databases", "formats", "json", "KJVA.json"), encoding="utf-8") as f:
            _kjva = json.load(f)["books"]
    book = next(b for b in _kjva if b["name"] == name)
    return {(int(c["chapter"]), int(v["verse"])): v["text"].strip() for c in book["chapters"] for v in c["verses"]}


def load_usfm(prefix):
    path = glob.glob(os.path.join(SRC, "brenton", f"{prefix}*.usfm"))[0]
    with open(path, encoding="utf-8") as f:
        t = f.read()
    t = re.sub(r"\\f .*?\\f\*", "", t, flags=re.S)                 # footnotes
    t = re.sub(r"\\(add|sc|nd|wj|it|bd)\*?", "", t)                 # character styles: keep the words
    out, ch = {}, 0
    for m in re.finditer(r"\\c (\d+)|\\v (\d+)\s+(.*?)(?=\\v \d|\\c \d|\Z)", t, flags=re.S):
        if m.group(1):
            ch = int(m.group(1))
        else:
            txt = re.sub(r"\\[a-z0-9]+\*?", " ", m.group(3))
            out[(ch, int(m.group(2)))] = re.sub(r"\s+", " ", txt).strip()
    return out


# The scanned Greek sometimes uses Latin capitals that look like Greek ones ("ΚAI" with a Latin A).
LATIN_TO_GREEK = str.maketrans("ABEZHIKMNOPTYX", "ΑΒΕΖΗΙΚΜΝΟΡΤΥΧ")


def fix_homoglyphs(text):
    def word(m):
        w = m.group(0)
        return w.translate(LATIN_TO_GREEK) if re.search(r"[\u0370-\u03ff\u1f00-\u1fff]", w) else w
    return re.sub(r"\S+", word, text)


def load_greek(tlg):
    path = os.path.join(SRC, "First1KGreek", "data", "tlg0527", tlg, f"tlg0527.{tlg}.1st1K-grc1.xml")
    with open(path, encoding="utf-8") as f:
        x = f.read()
    while True:  # apparatus notes can be nested: remove the innermost ones until none are left
        y = re.sub(r"<note\b[^>]*>(?:(?!<note\b).)*?</note>", "", x, flags=re.S)
        if y == x:
            break
        x = y
    x = re.sub(r"<pb[^>]*/>|<lb[^>]*/>|<milestone[^>]*/>", "", x)
    out = {}
    for cm in re.finditer(r'<div type="textpart" subtype="chapter" n="(\d+)">(.*?)(?=<div type="textpart" subtype="chapter"|</body>)', x, flags=re.S):
        for vm in re.finditer(r'<div type="textpart" subtype="verse" n="(\d+)[a-z]?">(.*?)</div>', cm.group(2), flags=re.S):
            txt = re.sub(r"U\+([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), re.sub(r"<[^>]+>", " ", vm.group(2)))
            txt = fix_homoglyphs(txt)
            key = (int(cm.group(1)), int(vm.group(1)))
            out[key] = (out.get(key, "") + " " + re.sub(r"\s+", " ", txt)).strip()
    return out


def build_extra():
    xdir = os.path.join(OUT, "extra")
    shutil.rmtree(xdir, ignore_errors=True)
    os.makedirs(xdir)
    loaders = {"dc": load_dc, "kjva": load_kjva, "usfm": load_usfm}
    index, search = [], []
    for B in BOOKS:
        trs = {tid: loaders[kind](arg) for tid, (kind, arg) in B["tr"].items()}
        grc = load_greek(B["grc"]) if B.get("grc") else {}
        keys = set(grc)
        for t in trs.values():
            keys |= set(t)
        chapters = sorted({c for c, v in keys})
        for c in chapters:
            verses = []
            for v in sorted(v for (cc, v) in keys if cc == c):
                vd = {"v": v, "tr": {tid: t.get((c, v), "") for tid, t in trs.items()}}
                if grc:
                    vd["grc"] = grc.get((c, v), "")
                verses.append(vd)
                for tid, txt in vd["tr"].items():
                    if txt:
                        search.append([f"{B['id']}.{c}.{v}", tid, txt])
            with open(os.path.join(xdir, f"{B['id']}.{c}.json"), "w", encoding="utf-8") as f:
                json.dump({"book": B["id"], "bookName": B["name"], "chapter": c, "verses": verses},
                          f, ensure_ascii=False, separators=(",", ":"))
        counts = {tid: len(t) for tid, t in trs.items()} | ({"GRC": len(grc)} if grc else {})
        index.append({"id": B["id"], "name": B["name"], "chapters": chapters, "about": B["about"],
                      "translations": [{"id": tid, "name": B.get("trNames", {}).get(tid, SOURCES[tid]["name"]),
                                        "license": SOURCES[tid]["license"]} for tid in trs],
                      "greek": bool(grc)})
        print(f"  {B['name']}: {len(chapters)} chapters, verses per source {counts}")
    with open(os.path.join(xdir, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"banner": BANNER, "books": index, "sources": SOURCES, "attribution": [
            {"name": "1 Enoch, Jubilees (R. H. Charles), Jasher (1840)", "by": "via scrollmapper/bible_databases_deuterocanonical",
             "license": "Public domain", "url": "https://github.com/scrollmapper/bible_databases_deuterocanonical"},
            {"name": "KJV Apocrypha", "by": "via scrollmapper/bible_databases", "license": "Public domain",
             "url": "https://github.com/scrollmapper/bible_databases"},
            {"name": "Brenton's English Septuagint (1851)", "by": "eBible.org", "license": "Public domain",
             "url": "https://ebible.org/find/details.php?id=eng-Brenton"},
            {"name": "Septuagint Greek (Swete)", "by": "First1KGreek, Open Greek and Latin / Harvard / Leipzig",
             "license": "CC BY-SA 4.0", "url": "https://github.com/OpenGreekAndLatin/First1KGreek",
             "changes": "Converted to JSON by verse; editorial notes removed."},
        ]}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(xdir, "text.json"), "w", encoding="utf-8") as f:
        json.dump(search, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    import sys
    build_parsha()
    if "--parsha-only" not in sys.argv:
        print("Extra-Biblical Reading:")
        build_extra()
