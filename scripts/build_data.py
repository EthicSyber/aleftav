#!/usr/bin/env python3
"""
Build the JSON data the web app reads.

Reads:
  sources/STEPBible-Data   (git clone of github.com/STEPBible/STEPBible-Data, CC BY 4.0)
  sources/bible_databases  (sparse clone of github.com/scrollmapper/bible_databases)

Writes (all under data/):
  index.json               books, chapters, translations, attribution
  chapters/<Book>.<ch>.json one file per chapter: every original-language word, plus each translation's verse
  lex/<H04>.json           lexicon entries, split into small files by Strong's number (H0400-H0499 -> H04)
  conc/<H04>.json          where each lemma occurs and how it is glossed there, split the same way
  text/<TR>.json           each translation's whole text, for full-text search
  lemmas.json              every lemma used, for searching Hebrew/Greek words
  forms.json               every spelling and transliteration that occurs -> its lemmas, for search
  morph.json               grammar codes expanded into plain English

The app loads only the files a page needs, so the whole Bible stays fast.

To build part of the Bible instead, edit PASSAGES, e.g. [("Gen", 1, 6), ("Jhn", 1, 21)].
  python3 scripts/build_data.py
"""
import glob
import html
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "sources")
STEP = os.path.join(SRC, "STEPBible-Data")
SM = os.path.join(SRC, "bible_databases", "formats", "json")
OUT = os.path.join(ROOT, "data")

# (STEP code, English name, chapters, original language, STEP source file)
BOOK_LIST = [
    ("Gen", "Genesis", 50, "hbo", "TAHOT Gen-Deu*"), ("Exo", "Exodus", 40, "hbo", "TAHOT Gen-Deu*"),
    ("Lev", "Leviticus", 27, "hbo", "TAHOT Gen-Deu*"), ("Num", "Numbers", 36, "hbo", "TAHOT Gen-Deu*"),
    ("Deu", "Deuteronomy", 34, "hbo", "TAHOT Gen-Deu*"), ("Jos", "Joshua", 24, "hbo", "TAHOT Jos-Est*"),
    ("Jdg", "Judges", 21, "hbo", "TAHOT Jos-Est*"), ("Rut", "Ruth", 4, "hbo", "TAHOT Jos-Est*"),
    ("1Sa", "1 Samuel", 31, "hbo", "TAHOT Jos-Est*"), ("2Sa", "2 Samuel", 24, "hbo", "TAHOT Jos-Est*"),
    ("1Ki", "1 Kings", 22, "hbo", "TAHOT Jos-Est*"), ("2Ki", "2 Kings", 25, "hbo", "TAHOT Jos-Est*"),
    ("1Ch", "1 Chronicles", 29, "hbo", "TAHOT Jos-Est*"), ("2Ch", "2 Chronicles", 36, "hbo", "TAHOT Jos-Est*"),
    ("Ezr", "Ezra", 10, "hbo", "TAHOT Jos-Est*"), ("Neh", "Nehemiah", 13, "hbo", "TAHOT Jos-Est*"),
    ("Est", "Esther", 10, "hbo", "TAHOT Jos-Est*"), ("Job", "Job", 42, "hbo", "TAHOT Job-Sng*"),
    ("Psa", "Psalms", 150, "hbo", "TAHOT Job-Sng*"), ("Pro", "Proverbs", 31, "hbo", "TAHOT Job-Sng*"),
    ("Ecc", "Ecclesiastes", 12, "hbo", "TAHOT Job-Sng*"), ("Sng", "Song of Songs", 8, "hbo", "TAHOT Job-Sng*"),
    ("Isa", "Isaiah", 66, "hbo", "TAHOT Isa-Mal*"), ("Jer", "Jeremiah", 52, "hbo", "TAHOT Isa-Mal*"),
    ("Lam", "Lamentations", 5, "hbo", "TAHOT Isa-Mal*"), ("Ezk", "Ezekiel", 48, "hbo", "TAHOT Isa-Mal*"),
    ("Dan", "Daniel", 12, "hbo", "TAHOT Isa-Mal*"), ("Hos", "Hosea", 14, "hbo", "TAHOT Isa-Mal*"),
    ("Jol", "Joel", 3, "hbo", "TAHOT Isa-Mal*"), ("Amo", "Amos", 9, "hbo", "TAHOT Isa-Mal*"),
    ("Oba", "Obadiah", 1, "hbo", "TAHOT Isa-Mal*"), ("Jon", "Jonah", 4, "hbo", "TAHOT Isa-Mal*"),
    ("Mic", "Micah", 7, "hbo", "TAHOT Isa-Mal*"), ("Nam", "Nahum", 3, "hbo", "TAHOT Isa-Mal*"),
    ("Hab", "Habakkuk", 3, "hbo", "TAHOT Isa-Mal*"), ("Zep", "Zephaniah", 3, "hbo", "TAHOT Isa-Mal*"),
    ("Hag", "Haggai", 2, "hbo", "TAHOT Isa-Mal*"), ("Zec", "Zechariah", 14, "hbo", "TAHOT Isa-Mal*"),
    ("Mal", "Malachi", 4, "hbo", "TAHOT Isa-Mal*"),
    ("Mat", "Matthew", 28, "grc", "TAGNT Mat-Jhn*"), ("Mrk", "Mark", 16, "grc", "TAGNT Mat-Jhn*"),
    ("Luk", "Luke", 24, "grc", "TAGNT Mat-Jhn*"), ("Jhn", "John", 21, "grc", "TAGNT Mat-Jhn*"),
    ("Act", "Acts", 28, "grc", "TAGNT Act-Rev*"), ("Rom", "Romans", 16, "grc", "TAGNT Act-Rev*"),
    ("1Co", "1 Corinthians", 16, "grc", "TAGNT Act-Rev*"), ("2Co", "2 Corinthians", 13, "grc", "TAGNT Act-Rev*"),
    ("Gal", "Galatians", 6, "grc", "TAGNT Act-Rev*"), ("Eph", "Ephesians", 6, "grc", "TAGNT Act-Rev*"),
    ("Php", "Philippians", 4, "grc", "TAGNT Act-Rev*"), ("Col", "Colossians", 4, "grc", "TAGNT Act-Rev*"),
    ("1Th", "1 Thessalonians", 5, "grc", "TAGNT Act-Rev*"), ("2Th", "2 Thessalonians", 3, "grc", "TAGNT Act-Rev*"),
    ("1Ti", "1 Timothy", 6, "grc", "TAGNT Act-Rev*"), ("2Ti", "2 Timothy", 4, "grc", "TAGNT Act-Rev*"),
    ("Tit", "Titus", 3, "grc", "TAGNT Act-Rev*"), ("Phm", "Philemon", 1, "grc", "TAGNT Act-Rev*"),
    ("Heb", "Hebrews", 13, "grc", "TAGNT Act-Rev*"), ("Jas", "James", 5, "grc", "TAGNT Act-Rev*"),
    ("1Pe", "1 Peter", 5, "grc", "TAGNT Act-Rev*"), ("2Pe", "2 Peter", 3, "grc", "TAGNT Act-Rev*"),
    ("1Jn", "1 John", 5, "grc", "TAGNT Act-Rev*"), ("2Jn", "2 John", 1, "grc", "TAGNT Act-Rev*"),
    ("3Jn", "3 John", 1, "grc", "TAGNT Act-Rev*"), ("Jud", "Jude", 1, "grc", "TAGNT Act-Rev*"),
    ("Rev", "Revelation", 22, "grc", "TAGNT Act-Rev*"),
]
BOOKS = {b[0]: {"name": b[1], "chapters": b[2], "lang": b[3], "src": b[4], "index": n,
                "testament": "OT" if n < 39 else "NT"} for n, b in enumerate(BOOK_LIST)}

# What to build: (book, first chapter, last chapter). Default: the whole Bible.
PASSAGES = [(b[0], 1, b[2]) for b in BOOK_LIST]

TRANSLATIONS = [
    # id, file in scrollmapper, display name, language code, language name, license note
    ("BSB", "BSB.json", "Berean Standard Bible", "en", "English", "Public domain (dedicated 2023)"),
    ("KJV", "KJV.json", "King James Version", "en", "English", "Public domain (outside the UK)"),
    ("YLT", "YLT.json", "Young's Literal Translation (1898)", "en", "English", "Public domain"),
]

AMALGAMATED = os.path.join(STEP, "Translators Amalgamated OT+NT")
LEX_DIR = os.path.join(STEP, "Lexicons")
MORPH_DIR = os.path.join(STEP, "Morphology codes")

# "Gen.31.55(32.1)#01=L": English numbering first, Hebrew numbering in brackets when it differs.
# Greek refs use NRSV numbering with the KJV number in square brackets, "2Co.13.13[13.14]#01=NKO".
# All five translations use KJV-style numbering, so Greek words are keyed on the bracketed number.
REF_RE = re.compile(r"^(\w{3})\.(\d+)\.(\d+)(?:\((\d+\.\d+)\)|\[(\d+\.\d+)\]|\{[^#]*)?#(\d+)=(\S+)$")
SEQ = [0]  # file order, so verses that merge or split under KJV numbering keep their word order


def next_seq():
    SEQ[0] += 1
    return SEQ[0]
ALL_EDITIONS = "NA28+NA27+Tyn+SBL+WH+Treg+TR+Byz"


def find_one(directory, pattern):
    hits = sorted(glob.glob(os.path.join(directory, pattern)))
    if not hits:
        sys.exit(f"Missing source file: {directory}/{pattern}. Run scripts/fetch_sources.sh first.")
    return hits[0]


def wanted(book, ch):
    return any(b == book and lo <= ch <= hi for b, lo, hi in PASSAGES)


def bucket(strong):
    """H0430G -> H04, G3056 -> G30. Lexicon and concordance files are split this way."""
    return strong[:3]


def fold(s):
    """Lower-case, no accents or vowel points: what the app's search compares."""
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if not unicodedata.category(c).startswith("M"))
    return re.sub(r"[\s.'’ʼ\-־/\\׃,;:·]", "", s.lower())

# ---------------------------------------------------------------------------
# Lexicons (TBESH = Hebrew/Aramaic, TBESG = Greek)
# ---------------------------------------------------------------------------
TAG_RE = re.compile(r"<(/?)(br|ref|b|i)\b([^>]*)>", re.I)


def clean_def(raw):
    """Turn lexicon HTML into a small safe subset: <b>, <i>, <br>, and verse links."""
    if not raw:
        return ""
    raw = raw.replace("<BR />", "<br>").replace("<BR>", "<br>").replace("<br />", "<br>")
    out, pos = [], 0
    for m in TAG_RE.finditer(raw):
        out.append(html.escape(html.unescape(raw[pos:m.start()]), quote=False))
        closing, name, attrs = m.group(1), m.group(2).lower(), m.group(3)
        if name == "br":
            out.append("<br>")
        elif name == "ref":
            if closing:
                out.append("</a>")
            else:
                ref = re.search(r"'([^']*)'", attrs)
                out.append(f'<a class="xref" data-ref="{html.escape(ref.group(1) if ref else "")}">')
        else:
            out.append(f"<{closing}{name}>")
        pos = m.end()
    out.append(html.escape(html.unescape(raw[pos:]), quote=False))
    text = "".join(out)
    text = re.sub(r"__", "", text)
    return text.strip()


def load_lexicon(path):
    entries = {}
    by_estrong = defaultdict(list)
    with open(path, encoding="utf-8") as f:
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 7 or not re.match(r"^[HG]\d{4}[A-Za-z]?$", cols[0]):
                continue
            estrong = cols[0]
            dparts = cols[1].split("=", 1)
            dstrong = dparts[0].strip()
            relation = dparts[1].strip() if len(dparts) > 1 else ""
            morph = cols[5].strip()
            lang = {"H": "Hebrew", "A": "Aramaic", "G": "Greek"}.get(morph.split(":")[0], "")
            definition = cols[7] if len(cols) > 7 else ""
            if estrong.startswith("G"):
                lang = "Greek"  # a Greek word; Hebrew/Aramaic origin is recorded in `loan`
            elif not lang:
                lang = "Hebrew"  # names (N:) are not language specific
            loan = None
            if estrong.startswith("G"):
                # Only look at the etymology right after the headword, e.g. "Κηφᾶς, -ᾶ, ὁ (Aram. כֵּיפָא)".
                head = re.sub(r"<[^>]+>", "", definition)[:220]
                if re.search(r"\(([^()]*\b)?Aram\.", head):
                    loan = "Aramaic"
                elif morph.startswith("H:") or re.search(r"\(([^()]*\b)?Heb\.", head):
                    loan = "Hebrew"
            entry = {
                "id": dstrong,
                "estrong": estrong,
                "relation": relation,
                "ustrong": cols[2].strip(),
                "lemma": cols[3].strip(),
                "translit": cols[4].strip(),
                "morph": morph,
                "lang": lang,
                "loan": loan,
                "gloss": cols[6].strip(),
                "def": clean_def(definition),
            }
            entries[dstrong] = entry
            by_estrong[estrong].append(dstrong)
    return entries, by_estrong


def load_morph(path):
    codes = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) >= 2 and cols[0] and "=" in cols[1] and " " not in cols[0]:
                codes[cols[0].strip()] = cols[1].strip()
    return codes


# ---------------------------------------------------------------------------
# Tagged texts
# ---------------------------------------------------------------------------
def split_strongs(field):
    """'H9003/{H7225G}\\H9016' -> list of (strong, is_main)."""
    parts = []
    for p in re.split(r"[/\\]", field):
        p = p.strip()
        if not p:
            continue
        main = p.startswith("{")
        parts.append((p.strip("{}+"), main))  # "+" marks one name written as two words (Tubal-cain)
    return parts



def compact(d):
    """Drop empty fields so the chapter files stay small. The app fills defaults back in."""
    return {k: v for k, v in d.items() if v not in ("", None, [], False)}


def parse_tahot(path, out):
    """Hebrew/Aramaic OT, one word per line. Appends to out[book][(ch, v)]; returns {(book,ch,v): hebrew ref}."""
    alt_refs = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not re.match(r"^\w{3}\.\d", line):
                continue
            cols = line.rstrip("\n").split("\t")
            m = REF_RE.match(cols[0])
            if not m:
                continue
            book, ch, vs, alt, idx, wtype = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4), int(m.group(6)), m.group(7)
            if not wanted(book, ch):
                continue
            if alt and alt != f"{ch}.{vs}":
                alt_refs[(book, ch, vs)] = alt
            hebrew = cols[1]
            strongs = split_strongs(cols[4])
            grammar = cols[5]
            expanded = cols[11] if len(cols) > 11 else ""
            # Parts of the word: prefix / main / suffix, each with its own Strong's and meaning.
            seg_text = re.split(r"[/\\]", hebrew)
            seg_gram = grammar.split("/")
            lang_prefix = grammar[:1] if grammar[:1] in ("H", "A") else "H"
            exp_parts = [p.strip("{}+") for p in re.split(r"[/\\]", expanded) if p.strip()]
            parts = []
            for i, (sid, is_main) in enumerate(strongs):
                exp = next((e for e in exp_parts if e.startswith(sid + "=")), "")
                e_bits = exp.split("=")
                parts.append(compact({
                    "strong": sid,
                    "main": is_main,
                    "text": seg_text[i] if i < len(seg_text) else "",
                    "gloss": e_bits[2] if len(e_bits) > 2 else "",
                    "grammar": (seg_gram[i] if i == 0 else lang_prefix + seg_gram[i]) if i < len(seg_gram) and seg_gram[i] else "",
                }))
            main = next((p for p in parts if p.get("main")), parts[0] if parts else {})
            out[book][(ch, vs)].append(compact({
                "i": idx, "seq": next_seq(),
                "type": "" if wtype == "L" else wtype,
                "text": hebrew.replace("/", "").replace("\\", ""),
                "translit": cols[2].replace("/", ""),
                "gloss": cols[3].replace("/ ", " ").replace("/", " ").strip(),
                "strong": main.get("strong", ""),
                "grammar": grammar,
                "lang": "Aramaic" if lang_prefix == "A" else "",
                "parts": parts,
                "meaningVariants": cols[6].strip(),
                "spellingVariants": cols[7].strip(),
            }))
    return alt_refs


def parse_tagnt(path, out):
    """Greek NT, one word per line."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not re.match(r"^\w{3}\.\d", line):
                continue
            cols = line.rstrip("\n").split("\t")
            m = REF_RE.match(cols[0])
            if not m:
                continue
            book, ch, vs, idx = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(6))
            if m.group(5):
                ch, vs = (int(x) for x in m.group(5).split("."))
            if not wanted(book, ch):
                continue
            gm = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", cols[1])
            greek, translit = (gm.group(1), gm.group(2)) if gm else (cols[1], "")
            # Crasis words (e.g. κἀγώ = καί + ἐγώ) carry several "Strong=Grammar" pairs joined by " + ".
            comps = []
            for piece in cols[3].split(" + "):
                sg = piece.split("=", 1)
                comps.append({"strong": sg[0].strip(), "grammar": sg[1].strip() if len(sg) > 1 else ""})
            eds = cols[5].strip()
            out[book][(ch, vs)].append(compact({
                "i": idx, "seq": next_seq(),
                "text": greek.strip(),
                "translit": translit,
                "gloss": cols[2].strip(),
                "strong": comps[0]["strong"],
                "grammar": comps[0]["grammar"],
                "parts": [dict(c, main=(n == 0)) for n, c in enumerate(comps)] if len(comps) > 1 else [],
                "editions": "" if eds == ALL_EDITIONS else (eds or "?"),
                "meaningVariants": cols[6].strip(),
                "spellingVariants": cols[7].strip(),
                "sense": cols[9].strip() if len(cols) > 9 else "",
            }))


def load_translation(filename):
    path = os.path.join(SM, filename)
    if not os.path.exists(path):
        print(f"  ! translation file missing: {filename} (skipped)")
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def verse_map(tdata, book_index):
    out = {}
    if not tdata:
        return out
    for c in tdata["books"][book_index]["chapters"]:
        for v in c["verses"]:
            out[(int(c["chapter"]), int(v["verse"]))] = v["text"].strip()
    return out


def write_json(path, data, pretty=False):
    with open(path, "w", encoding="utf-8") as f:
        if pretty:
            json.dump(data, f, ensure_ascii=False, indent=1)
        else:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------------------
def main():
    for sub in ("chapters", "lex", "conc", "text"):
        shutil.rmtree(os.path.join(OUT, sub), ignore_errors=True)
        os.makedirs(os.path.join(OUT, sub))
    for old in ("lexicon.json", "concordance.json"):  # files from the earlier single-file format
        if os.path.exists(os.path.join(OUT, old)):
            os.remove(os.path.join(OUT, old))

    print("Loading lexicons…")
    heb_lex, heb_groups = load_lexicon(find_one(LEX_DIR, "TBESH*"))
    grk_lex, grk_groups = load_lexicon(find_one(LEX_DIR, "TBESG*"))
    lex_all = {**heb_lex, **grk_lex}
    groups = {**heb_groups, **grk_groups}

    print("Loading grammar codes…")
    morph_all = {**load_morph(find_one(MORPH_DIR, "TEHMC*")), **load_morph(find_one(MORPH_DIR, "TEGMC*"))}

    print("Loading translations…")
    tdata = {t[0]: load_translation(t[1]) for t in TRANSLATIONS}
    tdata = {k: v for k, v in tdata.items() if v}

    print("Parsing Hebrew and Greek…")
    words = defaultdict(lambda: defaultdict(list))
    alt_refs = {}
    for src in sorted({BOOKS[b]["src"] for b, _, _ in PASSAGES}):
        path = find_one(AMALGAMATED, src)
        print(f"  {os.path.basename(path)[:40]}")
        if src.startswith("TAHOT"):
            alt_refs.update(parse_tahot(path, words))
        else:
            parse_tagnt(path, words)

    def resolve(sid):
        if sid in lex_all:
            return sid
        base = re.sub(r"[A-Za-z]$", "", sid)
        if base in lex_all:
            return base
        return groups[base][0] if groups.get(base) else None

    used_strongs, used_morph = set(), set()
    concordance = defaultdict(list)
    forms = defaultdict(set)
    text_out = {tid: [] for tid in tdata}
    chapters_index, books_index = [], []
    missing = defaultdict(list)

    for book, lo, hi in PASSAGES:
        B = BOOKS[book]
        tmaps = {tid: verse_map(tdata[tid], B["index"]) for tid in tdata}
        tr_notes = {}
        n_words = 0
        built = []
        for ch in range(lo, hi + 1):
            verse_nums = sorted({v for (c, v) in words[book] if c == ch} |
                                {v for t in tmaps.values() for (c, v) in t if c == ch})
            verses, lx = [], {}
            for v in verse_nums:
                ws = sorted(words[book][(ch, v)], key=lambda w: w.pop("seq"))
                if len({w["i"] for w in ws}) < len(ws):  # two source verses merged into one: renumber
                    for n, w in enumerate(ws, 1):
                        w["i"] = n
                ref = f"{book}.{ch}.{v}"
                for w in ws:
                    sid = w.get("strong", "")
                    for s in [sid] + [p.get("strong", "") for p in w.get("parts", [])]:
                        if s:
                            used_strongs.add(s)
                            r = resolve(s)
                            if r:
                                e = lex_all[r]
                                lx[s] = [e["estrong"]] + ([e["loan"]] if e.get("loan") else [])
                    used_morph.add(w.get("grammar", ""))
                    for p in w.get("parts", []):
                        used_morph.add(p.get("grammar", ""))
                    if sid and not re.match(r"^H9\d{3}", sid):
                        concordance[sid].append([ref, w["i"], w.get("gloss", "")])
                        for f_ in (fold(w["text"]), fold(w.get("translit", ""))):
                            if len(f_) >= 2:
                                forms[f_].add(sid)
                vd = {"v": v, "words": ws, "tr": {tid: tmaps[tid].get((ch, v), "") for tid in tmaps}}
                if (book, ch, v) in alt_refs:
                    vd["heb"] = alt_refs[(book, ch, v)]
                if not ws and v != 0:
                    missing["original"].append(ref)
                for tid in tmaps:
                    if vd["tr"][tid]:
                        text_out[tid].append([ref, vd["tr"][tid]])
                    elif v != 0:
                        missing[tid].append(ref)
                verses.append(vd)
                n_words += len(ws)
            write_json(os.path.join(OUT, "chapters", f"{book}.{ch}.json"),
                       {"book": book, "bookName": B["name"], "chapter": ch, "lang": B["lang"],
                        "testament": B["testament"], "lx": lx,
                        "trNotes": {tid: n for (c, tid), n in tr_notes.items() if c == ch}, "verses": verses})
            chapters_index.append({"id": f"{book}.{ch}", "book": book, "bookName": B["name"], "chapter": ch,
                                   "lang": B["lang"], "verses": len([x for x in verses if x["v"] != 0])})
            built.append(ch)
        books_index.append({"id": book, "name": B["name"], "testament": B["testament"], "lang": B["lang"],
                            "chapters": built})
        print(f"  {B['name']}: {len(built)} chapters, {n_words} words")

    # Lexicon: every used Strong's plus its sibling senses (same eStrong), split into buckets.
    lex_out = {}
    for sid in sorted(used_strongs):
        r = resolve(sid)
        if not r:
            continue
        entry = lex_all[r]
        siblings = [s for s in groups.get(entry["estrong"], []) if s in lex_all]
        senses = [{"id": s, "gloss": lex_all[s]["gloss"], "relation": lex_all[s]["relation"]} for s in siblings]
        for s in set([sid] + siblings):
            src_e = lex_all.get(s, entry)
            e = dict(src_e)
            e["senses"] = senses
            e.pop("ustrong", None)
            lex_out[s] = compact(e) | {"senses": senses}
    by_bucket = defaultdict(dict)
    for sid, e in lex_out.items():
        by_bucket[bucket(sid)][sid] = e
    for b, entries in by_bucket.items():
        write_json(os.path.join(OUT, "lex", f"{b}.json"), entries)

    conc_bucket = defaultdict(dict)
    for sid, rows in concordance.items():
        conc_bucket[bucket(sid)][sid] = rows
    for b, entries in conc_bucket.items():
        write_json(os.path.join(OUT, "conc", f"{b}.json"), entries)

    # Search indexes: lemmas (dictionary forms) and every form that occurs.
    lemmas = {}
    for sid, rows in concordance.items():
        e = lex_out.get(sid)
        if not e:
            continue
        lemmas[sid] = [e.get("lemma", ""), e.get("translit", ""), e.get("gloss", ""), e.get("estrong", sid),
                       len(rows), rows[0][0], rows[0][1]]
        for f_ in (fold(e.get("lemma", "")), fold(e.get("translit", ""))):
            if len(f_) >= 2:
                forms[f_].add(sid)
    write_json(os.path.join(OUT, "lemmas.json"), lemmas)
    write_json(os.path.join(OUT, "forms.json"), {k: sorted(v) for k, v in forms.items()})
    for tid, rows in text_out.items():
        write_json(os.path.join(OUT, "text", f"{tid}.json"), rows)

    # Grammar codes: whole codes and each part of a compound code.
    morph_out = {}
    for code in used_morph:
        if not code:
            continue
        for c in [code] + code.split("/"):
            if c in morph_all:
                morph_out[c] = morph_all[c]
            elif ("H" + c) in morph_all:
                morph_out["H" + c] = morph_all["H" + c]
    write_json(os.path.join(OUT, "morph.json"), morph_out)

    whole = len(chapters_index) == sum(b[2] for b in BOOK_LIST)
    write_json(os.path.join(OUT, "index.json"), {
        "built": __import__("datetime").date.today().isoformat(),
        "coverage": "the whole Bible" if whole else "",
        "books": books_index,
        "chapters": chapters_index,
        "translations": [{"id": t[0], "name": t[2], "lang": t[3], "langName": t[4], "license": t[5]}
                         for t in TRANSLATIONS if t[0] in tdata],
        "attribution": [
            {"name": "STEPBible Data: TAHOT, TAGNT, TBESH, TBESG, TEHMC, TEGMC",
             "by": "STEPBible.org, based on work at Tyndale House Cambridge",
             "license": "CC BY 4.0", "url": "https://github.com/STEPBible/STEPBible-Data",
             "changes": "Reformatted to JSON and split into files."},
            {"name": "Translation texts (BSB, KJV, YLT)",
             "by": "via scrollmapper/bible_databases", "license": "Public domain texts",
             "url": "https://github.com/scrollmapper/bible_databases"},
        ],
    }, pretty=True)

    print(f"Done: {len(books_index)} books, {len(chapters_index)} chapters, {len(lex_out)} lexicon entries, "
          f"{len(morph_out)} grammar codes, {len(forms)} searchable forms.")
    for k, refs in missing.items():
        print(f"  verses with no {k} text: {len(refs)} {refs[:12]}{' …' if len(refs) > 12 else ''}")


if __name__ == "__main__":
    main()
