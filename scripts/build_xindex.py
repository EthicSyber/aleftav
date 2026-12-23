#!/usr/bin/env python3
"""
Build the word index (concordance) for the Extra-Biblical Reading books.

Run after build_extra.py. It reads only the built files, so it needs no sources:
  python3 scripts/build_xindex.py

Reads:
  data/extra/index.json, data/extra/<Book>.<ch>.json
  data/forms.json, data/lemmas.json   (to match Greek word forms to dictionary words)

Writes data/extra/idx/<Book>.json:
  {
    "book": "1Ma",
    "en":  { "<word>": ["<display>", "1:1 1:5 ..."] },            every English word
    "grc": { "<folded form>": ["<display form>", "1:1 ...", ["G0080", ...]] }   Greek (Maccabees)
  }
References are "chapter:verse", separated by spaces, one per verse (a verse that uses a word
twice is listed once). Every English word is indexed, including small words like "the";
the app shows the most frequent words with their counts.

The Greek lemma ids are a best-effort match: a Maccabees form is linked to a dictionary word
only when exactly the same spelling (ignoring accents) occurs in the tagged Greek New Testament.
Forms with no match are still indexed, just without a meaning.
"""
import json
import os
import re
import unicodedata
from collections import defaultdict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
XDIR = os.path.join(DATA, "extra")

EN_WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")
GRC_WORD = re.compile(r"[^\W\d_]+(?:[ʼ’'][^\W\d_]*)?")


def fold(s):
    """Same as fold() in build_data.py and spell.js: lower-case, no accents, no punctuation."""
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if not unicodedata.category(c).startswith("M"))
    return re.sub(r"[\s.'’ʼ\-־/\\׃,;:·]", "", s.lower())


def en_key(tok):
    t = tok.replace("’", "'").lower()
    if t.endswith("'s"):
        t = t[:-2]
    return t.strip("'")


def grc_key(tok):
    tok = tok.replace("ϲ", "σ").replace("Ϲ", "Σ")          # lunate sigma in Swete's text
    k = fold(tok)
    if k.endswith("σ"):
        k = k[:-1] + "ς"
    return k


def main():
    index = json.load(open(os.path.join(XDIR, "index.json"), encoding="utf-8"))
    forms = json.load(open(os.path.join(DATA, "forms.json"), encoding="utf-8"))
    lemmas = json.load(open(os.path.join(DATA, "lemmas.json"), encoding="utf-8"))
    odir = os.path.join(XDIR, "idx")
    os.makedirs(odir, exist_ok=True)
    summary = []
    for b in index["books"]:
        en_refs, en_shape = defaultdict(list), defaultdict(Counter)
        gr_refs, gr_shape = defaultdict(list), defaultdict(Counter)
        for c in b["chapters"]:
            ch = json.load(open(os.path.join(XDIR, f"{b['id']}.{c}.json"), encoding="utf-8"))
            for v in ch["verses"]:
                ref = f"{c}:{v['v']}"
                seen = set()
                for txt in (v.get("tr") or {}).values():
                    for m in EN_WORD.finditer(txt or ""):
                        tok = m.group(0)
                        k = en_key(tok)
                        if not k:
                            continue
                        en_shape[k][tok.replace("’", "'").removesuffix("'s")] += 1
                        if k not in seen:
                            seen.add(k)
                            en_refs[k].append(ref)
                gseen = set()
                for m in GRC_WORD.finditer(unicodedata.normalize("NFC", v.get("grc") or "")):
                    tok = m.group(0)
                    k = grc_key(tok)
                    if not k:
                        continue
                    gr_shape[k][tok.replace("ϲ", "σ").lower() if tok.isupper() else tok] += 1
                    if k not in gseen:
                        gseen.add(k)
                        gr_refs[k].append(ref)

        def display_en(k):
            shapes = en_shape[k]
            lower = sum(n for s, n in shapes.items() if s[:1].islower())
            if lower >= sum(shapes.values()) * 0.25:
                return k
            return shapes.most_common(1)[0][0]

        out = {"book": b["id"], "en": {k: [display_en(k), " ".join(r)] for k, r in sorted(en_refs.items())}}
        matched = 0
        if gr_refs:
            grc = {}
            for k, r in sorted(gr_refs.items()):
                ids = [i for i in forms.get(k, []) if i.startswith("G") and i in lemmas]
                matched += bool(ids)
                grc[k] = [gr_shape[k].most_common(1)[0][0], " ".join(r), ids]
            out["grc"] = grc
        with open(os.path.join(odir, f"{b['id']}.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        summary.append((b["id"], len(en_refs), len(gr_refs), matched))
    for bid, ne, ng, nm in summary:
        extra = f", {ng} Greek forms ({nm} matched to a dictionary word)" if ng else ""
        print(f"{bid}: {ne} English words{extra}")


if __name__ == "__main__":
    main()
