"""The `aleftav` command.

  aleftav today                     a verse for today from the week's Torah portion, and the portion
  aleftav serve                     open the website on this computer
  aleftav read "John 1:1-5"         read a passage (add --translit, --original, --tr KJV)
  aleftav words "Gen 1:1"           each Hebrew/Greek word: spelling, transliteration, meaning, Strong's
  aleftav word G3056                dictionary entry; also accepts λόγος, logos, ruach
  aleftav search "living water"     search the translations (quote it for an exact phrase)
  aleftav parsha                    this week's Torah portion (--israel, --date, --triennial, or a portion name)
  aleftav extra read "1 Mac 4:59"   extra-biblical reading (not Scripture)
  aleftav extra index 1Ma Judas     every verse of a book a word is in (English or Greek)
  aleftav extra links 1En           where a book quotes, retells or is quoted by the Bible
  aleftav extra names 1Ma [Judas]   the people and places of a book, and who they are
  aleftav sources                   data sources and licenses
"""
from __future__ import annotations

import argparse
import re
import sys
import textwrap

from . import __version__, _data


def _out(s: str = "") -> None:
    try:
        print(s)
    except UnicodeEncodeError:                     # old Windows consoles
        print(s.encode("ascii", "replace").decode())


def _wrap(s: str, indent: str = "    ") -> str:
    return textwrap.fill(s, width=92, initial_indent=indent, subsequent_indent=indent)


def cmd_serve(a):
    from .server import serve
    serve(a.port, a.host, not a.no_browser)


def cmd_read(a):
    from . import bible
    trs = [t.upper() for t in (a.tr or ["BSB"])]
    for v in bible.passage(a.ref):
        _out(f"{v.label}" + (f"  (Hebrew {v.hebrew_number.replace('.', ':')})" if a.original and v.hebrew_number else ""))
        if a.original:
            _out(_wrap(v.original))
        if a.translit:
            _out(_wrap(v.transliteration))
        for t in trs:
            txt = v.text(t)
            if txt:
                _out(_wrap(txt if len(trs) == 1 else f"{t}: {txt}"))
        _out()


def cmd_today(a):
    from . import bible, parsha
    t = parsha.today(a.date, a.israel, a.triennial)
    if not t:
        _out("The schedule runs to the end of 2036.")
        return 1
    p, sp = t.week.portion, t.week.special
    vs = bible.passage(t.verse)
    first, last = vs[0], vs[-1]
    _out(f"A verse for today · {first.label}" + (f"-{last.verse}" if last.verse != first.verse else ""))
    if a.original:
        _out(_wrap(" ".join(v.original for v in vs)))
    if a.translit:
        _out(_wrap(" ".join(v.transliteration for v in vs)))
    trs = [x.upper() for x in (a.tr or ["BSB"])]
    for tr in trs:
        txt = " ".join(v.text(tr) or "" for v in vs).strip()
        if txt:
            _out(_wrap(txt if len(trs) == 1 else f"{tr}: {txt}"))
    tri = f", triennial year {t.triennial_year}" if t.triennial_year else ""
    ords = ["", "1st", "2nd", "3rd", "4th", "5th", "6th", "7th"]
    _out(f"    From {t.weekday}'s reading of {p.name}: the {ords[t.aliyah]} aliyah{tri}, {t.reading}")
    _out()
    from . import tehillim
    ps = tehillim.today(a.date)
    _out(f"Psalms for today · {ps.hebrew_date.label}: {ps.label}")
    _out()
    label = sp and (sp.haftarah_why or sp.maftir_why)
    _out(f"This week's Torah portion · {p.name}  {p.hebrew}  · Shabbat {t.week.date}" + (f" · {label}" if label else ""))
    _out(f"    {p.summary}")
    _out("    aleftav parsha" + (" --triennial" if a.triennial else "") + " for the aliyot and haftarah")
    return 0


def cmd_words(a):
    from . import bible
    for v in bible.passage(a.ref):
        _out(v.label)
        for w in v.words:
            _out(f"  {w.text:<18} {w.reading:<18} {w.gloss:<28} {w.strong:<8} {w.lang}")
        _out()


def cmd_word(a):
    from . import bible
    hits = bible.lookup(a.word)
    if not hits:
        _out(f"No Hebrew or Greek word matches {a.word!r}.")
        return 1
    for h in hits[:8]:
        e = bible.lexicon(h["id"]) or {}
        reading = bible.respectful_reading(h["id"], h["translit"], h["gloss"]) or h["translit"].replace(".", "")
        _out(f"{h['lemma']}  {reading}  {h['id']}  ({e.get('lang', '')})")
        _out(f"  {h['gloss']} · {h['count']} times, first in {bible.ref_label(h['first'])}")
        if a.full and e.get("def"):
            plain = re.sub(r"<br\s*/?>", "\n", e["def"])
            plain = re.sub(r"<[^>]+>", "", plain)
            for line in plain.splitlines():
                if line.strip():
                    _out(_wrap(line.strip(), "  "))
        if a.refs:
            rows = bible.concordance(h["id"])
            _out(_wrap(", ".join(f"{bible.ref_label(r[0])}" for r in rows[: a.refs]) +
                       (f" … (+{len(rows) - a.refs})" if len(rows) > a.refs else ""), "  "))
        _out()


def cmd_search(a):
    from . import bible
    hits = bible.search(a.query, a.tr)
    for h in hits[: a.limit]:
        _out(f"{h.label} [{h.translation}]")
        _out(_wrap(h.text))
    _out(f"\n{len(hits)} verse{'s' if len(hits) != 1 else ''}" + (f" (showing {a.limit})" if len(hits) > a.limit else ""))


def cmd_parsha(a):
    from . import parsha
    if a.triennial:
        if a.name:
            _out("--triennial shows a week's reading: use it without a portion name, with --date if needed.")
            return 2
        t = parsha.triennial(a.date, a.israel)
        if not t:
            _out("The schedule runs to the end of 2036.")
            return 1
        p = t.portion
        _out(f"{p.name}  {p.hebrew}  · Shabbat {t.date} · triennial year {t.year} of 3")
        _out(f"  The whole portion: {p.summary}")
        for n, ref in enumerate(t.aliyot, 1):
            _out(f"    {n}: {ref}")
        if t.maftir:
            _out(f"    Maftir: {t.maftir}" + (f"  ({t.maftir_why})" if t.maftir_why else ""))
        haft = ", ".join(t.haftarah) if t.haftarah else p.haftarah
        _out(f"  Haftarah: {haft}" + (f"  ({t.haftarah_why})" if t.haftarah_why else ""))
        return 0
    if a.name:
        p = parsha.portion(a.name)
        date, sp = None, None
    else:
        wk = parsha.this_week(a.date, a.israel)
        if not wk:
            _out("The schedule runs to the end of 2036.")
            return 1
        p, date, sp = wk.portion, wk.date, wk.special
    label = sp and (sp.haftarah_why or sp.maftir_why)
    _out(f"{p.name}  {p.hebrew}" + (f"  · Shabbat {date}" if date else "") + (f" · {label}" if label else ""))
    _out(f"  Torah: {p.summary}")
    for al, ref in zip(p.aliyot, p.refs()):
        _out(f"    {al['n']}: {ref}")
    if sp and sp.maftir:
        _out(f"    Maftir: {sp.maftir}  ({sp.maftir_why})")
    if sp and sp.haftarah:
        _out(f"  Haftarah: {', '.join(sp.haftarah)}  ({sp.haftarah_why})")
    else:
        _out(f"  Haftarah: {p.haftarah}" + (f"  (Sephardic: {p.haftarah_sephardic})" if p.haftarah_sephardic != p.haftarah else ""))


def cmd_extra(a):
    from . import extra
    _out(f"[{extra.NOTICE}]\n")
    if a.action == "books":
        for b in extra.books():
            _out(f"{b.id:<4} {b.name}  ({len(b.chapters)} chapters{', with Greek' if b.greek else ''})")
            _out(_wrap(b.about))
    elif a.action == "read":
        vs = extra.passage(" ".join(a.args))
        for v in vs:
            _out(v.label)
            if v.greek and a.greek:
                _out(_wrap(v.greek))
            for k, t in v.texts.items():
                _out(_wrap(t if len(v.texts) == 1 else f"{k}: {t}"))
            for l in extra.bible_links(v.book, v.chapter, v.verse):
                if l.span[2] is not None and (l.span[1], l.span[2]) == (v.chapter, v.verse):
                    _out(f"    → {l.phrase} {', '.join(l.bible)}: {l.note}")
            _out()
    elif a.action == "names":
        if not a.args:
            _out("Usage: aleftav extra names BOOK [NAME]   e.g.  aleftav extra names 1Ma   or   aleftav extra names 1Ma Judas")
            return 2
        if len(a.args) > 1:
            n = extra.name(a.args[0], " ".join(a.args[1:]))
            _out(f"{n.name}  · {n.kind_label} · in {len(n.refs)} verse{'s' if len(n.refs) != 1 else ''} of {extra.book(n.book).name}")
            if n.note:
                _out(_wrap(n.note))
            if n.bible:
                _out("  In the Bible:" if n.same else "  Bible namesakes (not necessarily the same):")
                for x in n.bible:
                    _out(f"    {x.name} ({x.first}): {x.description}")
            _out(_wrap(", ".join(r.split(" ", 1)[1] for r in n.refs)))
            return 0
        kinds = [("person", "People"), ("person+place", "People and places"), ("place", "Places"),
                 ("people", "Peoples and nations"), ("angel", "Angels and spirits"), ("other", "Other names")]
        all_ = extra.names(a.args[0])
        for k, label in kinds:
            ns = [n for n in all_ if n.kind == k]
            if ns:
                _out(f"{label} ({len(ns)})")
                _out(_wrap(", ".join(f"{n.name} {len(n.refs)}" for n in ns)))
        _out(f"\n{len(all_)} names · aleftav extra names {a.args[0]} NAME for one of them")
    elif a.action == "links":
        if not a.args:
            _out("Usage: aleftav extra links BOOK [CHAPTER]   e.g.  aleftav extra links 1Ma 4")
            return 2
        links = extra.bible_links(a.args[0], int(a.args[1]) if len(a.args) > 1 else None)
        for l in links:
            _out(f"{l.passage} · {l.phrase} {', '.join(l.bible)}")
            _out(_wrap(l.note))
        _out(f"\n{len(links)} connection{'s' if len(links) != 1 else ''} to the Bible")
    elif a.action == "index":
        if not a.args:
            _out("Usage: aleftav extra index BOOK [WORD]   e.g.  aleftav extra index 1Ma Judas")
            return 2
        b = extra.book(a.args[0])
        if len(a.args) == 1:
            lang = "grc" if a.greek else "en"
            _out(f"Most frequent words in {b.name}:")
            _out(_wrap(", ".join(f"{e.display} {e.count}" for e in extra.top_words(b.id, lang, 80))))
        else:
            word = " ".join(a.args[1:])
            refs = extra.occurrences(word, b.id)
            _out(f"{word!r} in {b.name}: {len(refs)} verse{'s' if len(refs) != 1 else ''}")
            _out(_wrap(", ".join(r.split(".", 1)[1].replace(".", ":") for r in refs)))
            others = {bk.name: len(extra.occurrences(word, bk.id)) for bk in extra.books() if bk.id != b.id}
            others = {k: n for k, n in others.items() if n}
            if others:
                _out("Also in: " + ", ".join(f"{k} ({n})" for k, n in others.items()))
    elif a.action == "search":
        hits = extra.search(" ".join(a.args))
        for ref, src, t in hits[:30]:
            _out(f"{ref.replace('.', ' ', 1).replace('.', ':')} [{src}]")
            _out(_wrap(t))
        _out(f"\n{len(hits)} verses")


def cmd_sources(a):
    from . import bible, extra, parsha
    _out(f"Aleftav {__version__}. Code: MIT license. Fonts: SIL Open Font License 1.1.\n")
    groups = [("Bible (aleftav-bible)", "bible", lambda: bible._index()["attribution"]),
              ("Parsha (aleftav-parsha)", "parsha", lambda: [parsha.attribution()]),
              ("Extra-biblical reading (aleftav-extra)", "extra", extra.attribution)]
    for title, part, get in groups:
        _out(title)
        if not _data.has(part):
            _out(f"  not installed: pip install {_data.PIP_NAMES[part]}\n")
            continue
        for s in get():
            _out(f"  {s['name']}: {s['by']}. {s['license']}. {s['url']}")
            if s.get("changes"):
                _out(f"    Changes: {s['changes']}")
        _out()
    _out("Data folders: " + ", ".join(str(r) for r in _data.roots()))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="aleftav", description="Read and study the Bible in Hebrew, Aramaic and Greek, "
                                 "with transliteration, word meanings, parsha readings and extra-biblical reading.")
    ap.add_argument("--version", action="version", version=f"aleftav {__version__}")
    sub = ap.add_subparsers(dest="cmd")

    s = sub.add_parser("today", help="a verse for today from the week's Torah portion")
    s.add_argument("--date", help="YYYY-MM-DD")
    s.add_argument("--tr", action="append", help="translation: BSB (default), KJV, YLT; repeat for several")
    s.add_argument("--original", "-o", action="store_true", help="show the Hebrew/Aramaic or Greek")
    s.add_argument("--translit", "-t", action="store_true", help="show the transliteration")
    s.add_argument("--israel", action="store_true", help="use the Israel schedule")
    s.add_argument("--triennial", "-3", action="store_true", help="follow the triennial cycle")
    s.set_defaults(fn=cmd_today)

    s = sub.add_parser("serve", help="open the website on this computer")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to reach it from other devices on your network")
    s.add_argument("--no-browser", action="store_true")
    s.set_defaults(fn=cmd_serve)

    s = sub.add_parser("read", help="read a passage")
    s.add_argument("ref")
    s.add_argument("--tr", action="append", help="translation: BSB (default), KJV, YLT; repeat for several")
    s.add_argument("--original", "-o", action="store_true", help="show the Hebrew/Aramaic or Greek")
    s.add_argument("--translit", "-t", action="store_true", help="show the transliteration")
    s.set_defaults(fn=cmd_read)

    s = sub.add_parser("words", help="word-by-word Hebrew/Greek with meanings")
    s.add_argument("ref")
    s.set_defaults(fn=cmd_words)

    s = sub.add_parser("word", help="dictionary entry: G3056, λόγος, logos, ruach")
    s.add_argument("word")
    s.add_argument("--full", action="store_true", help="show the full definition")
    s.add_argument("--refs", type=int, default=0, metavar="N", help="list the first N places it occurs")
    s.set_defaults(fn=cmd_word)

    s = sub.add_parser("search", help="search the English translations")
    s.add_argument("query")
    s.add_argument("--tr", action="append")
    s.add_argument("--limit", type=int, default=25)
    s.set_defaults(fn=cmd_search)

    s = sub.add_parser("parsha", help="the weekly Torah portion")
    s.add_argument("name", nargs="?", help="a portion name, e.g. Bereshit; default: this week")
    s.add_argument("--date", help="YYYY-MM-DD")
    s.add_argument("--israel", action="store_true", help="use the Israel schedule")
    s.add_argument("--triennial", "-3", action="store_true", help="the triennial cycle: this week's third of the portion")
    s.set_defaults(fn=cmd_parsha)

    s = sub.add_parser("extra", help="extra-biblical reading (not Scripture)")
    s.add_argument("action", choices=["books", "read", "index", "search", "links", "names"])
    s.add_argument("args", nargs="*")
    s.add_argument("--greek", action="store_true", help="read: show the Greek; index: list Greek words")
    s.set_defaults(fn=cmd_extra)

    s = sub.add_parser("sources", help="data sources and licenses")
    s.set_defaults(fn=cmd_sources)

    a = ap.parse_args(argv)
    if not getattr(a, "fn", None):
        ap.print_help()
        return 0
    try:
        return a.fn(a) or 0
    except _data.DataNotInstalled as e:
        _out(str(e))
        return 1
    except (KeyError, ValueError) as e:
        _out(str(e.args[0]) if e.args else str(e))
        return 1
    except BrokenPipeError:                          # output piped into `head` etc.
        sys.stderr.close()
        return 0


if __name__ == "__main__":
    sys.exit(main())
