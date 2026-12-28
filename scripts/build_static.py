"""Build plain, ready-to-read pages for every Bible chapter, so search engines can find Aleftav.

The study reader builds each chapter in the browser, so a search engine sees little of it. These pages
carry the same text as plain HTML: the Hebrew/Aramaic or Greek, its transliteration, the KJV and the BSB,
with a link that opens the chapter in the study reader. They need no JavaScript (a one-line script only
picks the colour theme) and make no outside requests.

  python3 scripts/build_static.py OUT_DIR [--site-url URL]

Writes, inside OUT_DIR (the website's folder, e.g. _site):
  bible/index.html                     every book and chapter
  bible/<book>/<chapter>/index.html    one page per chapter, e.g. bible/genesis/1/
  extra/<book>/<chapter>/index.html    the extra-biblical reading, labelled as not Scripture, e.g. extra/1-maccabees/4/
  parsha/<portion>/index.html          each weekly Torah portion, e.g. parsha/vayechi/
  sitemap.xml, robots.txt

--site-url (default https://ethicsyber.github.io/aleftav/) is the address the site is published at.
It is only used for the canonical links and the sitemap; change it if the site moves to its own domain.
"""
import argparse
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://ethicsyber.github.io/aleftav/"
TRANSLATIONS = ["KJV", "BSB"]
CANT = re.compile("[\u0591-\u05AF\u05BD\u05C0\u05C3-\u05C6]")     # as the reader: accents, meteg, paseq, sof pasuq
esc = html.escape


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def word_text(w, heb: bool) -> str:
    """As the reader shows it by default: vowel points, no cantillation, no paragraph marks."""
    t = w.text.replace("\\", "").replace("¶", "")
    if heb:
        t = re.sub(r"\s+[פס]$", "", t)
        t = CANT.sub("", t)
    return t


def original(v, heb: bool) -> str:
    out, ws = "", [w for w in v.words if w.text != "[ ]"]
    for n, w in enumerate(ws):
        if n and not ws[n - 1].text.endswith("־"):
            out += " "
        out += word_text(w, heb)
    return out.strip()


THEME = ('<script>try{document.documentElement.dataset.theme=localStorage.getItem("ss.theme")||'
         '(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light")}catch(e){}</script>')


def page(title, desc, canonical, up, body, extra_head=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Aleftav">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}fonts/fonts.css">
<link rel="stylesheet" href="{up}styles.css">
<link rel="stylesheet" href="{up}page.css">
{extra_head}{THEME}
</head>
<body class="plain">
<header class="plain-top">
  <a class="brand" href="{up}"><img class="brand-mark" src="{up}favicon.svg" alt="" width="26" height="27">Aleftav</a>
  <nav><a href="{up}bible/">Bible</a><a href="{up}parsha/">Parsha</a><a href="{up}extra/">Extra reading</a><a href="{up}docs/">Docs</a></nav>
</header>
<main class="plain-main">
{body}
</main>
</body>
</html>
"""


def attribution_x():
    try:
        from aleftav import extra
        return "<br>".join(f'{esc(x["name"])}: {esc(x.get("by", ""))}, {esc(x.get("license", ""))}.' for x in extra.attribution())
    except Exception:  # noqa: BLE001
        return ""


def bible_href(up, ref):
    """A link to a Bible chapter page (and verse) from a reference such as "Isaiah 42:5-43:10"."""
    import aleftav
    try:
        b, c, v, _, _ = aleftav.parse_ref(ref)
    except (KeyError, ValueError):
        return None
    bk = aleftav.book(b)
    return f"{up}bible/{slug(bk.name)}/{c}/" + (f"#v{v}" if v else "")


def haftarah_links(up, text):
    """ "Jeremiah 2:4-28, 3:4" -> two links; a part with no book ("3:4") is in the book before it."""
    out, last = [], ""
    for sep, part in re.findall(r"(^|[;,])\s*([^;,]+)", text):
        part = part.strip()
        m = re.match(r"^(.*?[A-Za-z])\s+\d", part)
        if m:
            last = m.group(1)
            ref = part
        else:
            ref = f"{last} {part}"
        href = bible_href(up, ref)
        out.append((sep + " " if sep else "") + (f'<a href="{href}">{esc(part)}</a>' if href else esc(part)))
    return "".join(out)


def ref_label(ref):
    """ "Jhn 10:22" -> "John 10:22", "Gen 47:28-48:9" -> "Genesis 47:28–48:9"."""
    import aleftav
    b, c1, v1, c2, v2 = aleftav.parse_ref(ref)
    name = aleftav.book(b).name
    if v1 is None:
        return f"{name} {c1}" if c1 == c2 else f"{name} {c1}–{c2}"
    if (c1, v1) == (c2, v2):
        return f"{name} {c1}:{v1}"
    return f"{name} {c1}:{v1}–{v2}" if c1 == c2 else f"{name} {c1}:{v1}–{c2}:{v2}"


def ref_link(up, ref):
    """A link to the Bible page, shown with the book's full name."""
    href = bible_href(up, ref)
    return f'<a href="{href}">{esc(ref_label(ref))}</a>' if href else esc(ref)


def build_extra(out, base, attribution, page):
    """Plain pages for the extra-biblical books: clearly labelled as not Scripture."""
    from aleftav import extra
    try:
        books = extra.books()
    except Exception:  # noqa: BLE001  (no extra data installed)
        return []
    urls = [base + "extra/"]
    banner = ('<p class="xnotice"><strong>Extra-biblical reading.</strong> Not part of the Bible; included as '
              'historical and background reading, kept separate from Scripture.</p>')
    for b in books:
        names = {t["id"]: t["name"] for t in b.translations}
        for n, c in enumerate(b.chapters):
            vs = extra.chapter(b.id, c)
            up = "../../../"
            path = f"extra/{slug(b.name)}/{c}/"
            prev = b.chapters[n - 1] if n else None
            nxt = b.chapters[n + 1] if n + 1 < len(b.chapters) else None
            cols = list(names)
            rows = []
            for v in vs:
                cells = [f'<div class="pv-n"><a href="#v{v.verse}">{v.verse}</a></div>']
                if b.greek:
                    cells.append(f'<div class="pv-o"><p class="grc" lang="grc">{esc(v.greek or "")}</p></div>')
                for t in cols:
                    cells.append(f'<div class="pv-t"><span class="pv-lab">{esc(t)}</span>{esc(v.texts.get(t) or "")}</div>')
                rows.append(f'<section class="pv{" pv-x" if not b.greek else ""}" id="v{v.verse}">{"".join(cells)}</section>')
            links = extra.bible_links(b.id, c)
            conn = ""
            if links:
                conn = '<div class="xconn"><h2>Connections to the Bible</h2><ul>' + "".join(
                    f'<li><strong>{esc(l.passage)}</strong> {esc(l.phrase)} '
                    + ", ".join(ref_link(up, r) for r in l.bible)
                    + f'<br><span>{esc(l.note)}</span></li>' for l in links) + "</ul></div>"
            head = "".join(f"<div>{esc(names[t])}</div>" for t in cols)
            first = next((t for v in vs for t in v.texts.values() if t), "")
            desc = f"{b.name} {c}, extra-biblical reading (not Scripture). {first}"
            desc = desc if len(desc) <= 300 else desc[:297].rsplit(" ", 1)[0] + "…"
            lnk = lambda ch, rel: f'<a rel="{rel}" href="{up}extra/{slug(b.name)}/{ch}/">{esc(b.name)} {ch}</a>'
            body = f"""<nav class="crumbs"><a href="{up}extra/">Extra-biblical reading</a> › <a href="{up}extra/#{slug(b.name)}">{esc(b.name)}</a></nav>
<h1>{esc(b.name)} {c}</h1>
{banner}
<p class="sub">{esc(b.about)}</p>
<p class="open"><a class="btn" href="{up}#X-{b.id}.{c}">Open in the study reader</a> <span>With the word index, people and places, and connections to the Bible.</span></p>
{conn}
<div class="pv-head{" pv-x" if not b.greek else ""}"><div></div>{"<div>Greek (Swete)</div>" if b.greek else ""}{head}</div>
{"".join(rows)}
<nav class="pager">{lnk(prev, "prev") if prev else "<span></span>"}{lnk(nxt, "next") if nxt else "<span></span>"}</nav>
<footer class="footer-attr">{attribution}</footer>"""
            os.makedirs(os.path.join(out, path), exist_ok=True)
            with open(os.path.join(out, path, "index.html"), "w", encoding="utf-8") as f:
                f.write(page(f"{b.name} {c} · extra-biblical reading · Aleftav", desc, base + path, up, body))
            urls.append(base + path)
    items = "".join(
        f'<section class="bk" id="{slug(b.name)}"><h3>{esc(b.name)}</h3><p class="xabout">{esc(b.about)}</p><p>'
        + "".join(f'<a href="{slug(b.name)}/{c}/">{c}</a>' for c in b.chapters) + "</p></section>" for b in books)
    body = f"""<h1>Extra-biblical reading</h1>
{banner}
<p class="sub">1 Enoch, Jubilees, Jasher and 1–4 Maccabees, with the Greek of Maccabees: books read for history and background, kept apart from Scripture.</p>
{items}"""
    os.makedirs(os.path.join(out, "extra"), exist_ok=True)
    with open(os.path.join(out, "extra", "index.html"), "w", encoding="utf-8") as f:
        f.write(page("Extra-biblical reading: 1 Enoch, Jubilees, Jasher, 1–4 Maccabees · Aleftav",
                     "Extra-biblical books for history and background, kept apart from Scripture.", base + "extra/", "../", body))
    return urls


def build_parsha(out, base, page):
    """A page for each weekly Torah portion: aliyot, maftir, haftarah, and the Shabbat dates it is read."""
    from aleftav import parsha
    try:
        portions = parsha.portions()
    except Exception:  # noqa: BLE001
        return []
    import datetime as dt
    dates = {}
    for israel in (False, True):
        for w in parsha.schedule(israel):
            dates.setdefault(w.name, {}).setdefault("israel" if israel else "diaspora", []).append(w.date)
    urls = [base + "parsha/"]
    fmt = lambda d: (lambda x: f"{x.day} {x:%b %Y}")(dt.date.fromisoformat(d))
    for p in portions:
        up = "../../"
        path = f"parsha/{slug(p.name)}/"
        al = "".join(f'<li><span>{a["n"]}</span>{ref_link(up, r)}</li>'
                     for a, r in zip(p.aliyot, p.refs()))
        maftir = " ".join(map(str, p.maftir)) if p.maftir else ""
        mref = parsha._ref(p.maftir) if p.maftir else ""
        hafs = [("Haftarah", p.haftarah)] + ([("Sephardi haftarah", p.haftarah_sephardic)]
                                            if p.haftarah_sephardic and p.haftarah_sephardic != p.haftarah else [])
        haf = "".join(f'<li><span>{esc(k)}</span>' + haftarah_links(up, v) + "</li>" for k, v in hafs if v)
        ds = dates.get(p.name, {})
        when = ""
        if ds:
            dia, isr = ds.get("diaspora", []), ds.get("israel", [])
            when = f'<h2>Read on Shabbat</h2><p class="dates">{", ".join(fmt(d) for d in dia)}</p>'
            if isr and isr != dia:
                when += f'<p class="dates"><strong>In Israel:</strong> {", ".join(fmt(d) for d in isr)}</p>'
        else:
            when = '<p class="sub">Read together with the next portion in some years, or on a festival.</p>'
        body = f"""<nav class="crumbs"><a href="{up}parsha/">The weekly Torah portions</a></nav>
<h1>Parashat {esc(p.name)} <span class="he" lang="he" dir="rtl">{esc(p.hebrew)}</span></h1>
<p class="sub">{ref_link(up, p.summary)}{f" · portion {p.number} of 54" if isinstance(p.number, int) else " · two portions read together in some years"}</p>
<p class="open"><a class="btn" href="{up}#parsha/{esc(p.name)}">Open in the study reader</a> <span>Read it in Hebrew with the transliteration, aliyah by aliyah.</span></p>
<h2>The seven aliyot</h2><ol class="aliyot">{al}</ol>
{f'<h2>Maftir</h2><ul class="aliyot"><li><span>M</span>{ref_link(up, mref)}</li></ul>' if mref else ""}
<h2>Haftarah</h2><ul class="aliyot">{haf}</ul>
{when}
<footer class="footer-attr">Torah portions, aliyot and haftarot: Hebcal.com, CC BY 4.0.</footer>"""
        os.makedirs(os.path.join(out, path), exist_ok=True)
        with open(os.path.join(out, path, "index.html"), "w", encoding="utf-8") as f:
            f.write(page(f"Parashat {p.name} ({p.summary}): aliyot and haftarah · Aleftav",
                         f"Parashat {p.name} ({p.hebrew}), {p.summary}: the seven aliyot, maftir and haftarah, in Hebrew with transliteration and the KJV and BSB.",
                         base + path, up, body))
        urls.append(base + path)
    groups = [("Weekly portions", [p for p in portions if isinstance(p.number, int)]),
              ("Read together in some years", [p for p in portions if not isinstance(p.number, int)])]
    body = """<h1>The weekly Torah portions</h1>
<p class="sub">The Torah is read through each year, a portion each Shabbat. Each portion is divided into seven aliyot, with a reading from the Prophets, the haftarah.</p>
""" + "".join(f'<h2>{esc(g)}</h2><div class="plist">' + "".join(
        f'<a href="{slug(p.name)}/"><strong>{esc(p.name)}</strong> <span lang="he" dir="rtl">{esc(p.hebrew)}</span><small>{esc(p.summary)}</small></a>'
        for p in ps) + "</div>" for g, ps in groups if ps)
    os.makedirs(os.path.join(out, "parsha"), exist_ok=True)
    with open(os.path.join(out, "parsha", "index.html"), "w", encoding="utf-8") as f:
        f.write(page("The weekly Torah portions (parashot) · Aleftav",
                     "Every weekly Torah portion with its aliyot and haftarah, in Hebrew with transliteration.",
                     base + "parsha/", "../", body))
    return urls


def build_names(out, base, page):
    """The names and titles of God (src/aleftav/web/godnames.json) as a plain page: names-of-god/."""
    import aleftav
    p = os.path.join(ROOT, "src", "aleftav", "web", "godnames.json")
    if not os.path.exists(p):
        return []
    data = json.load(open(p, encoding="utf-8"))
    up = "../"
    def vref(r):
        b, c, v = r
        return f'<a href="{up}bible/{slug(aleftav.book(b).name)}/{c}/#v{v}">{esc(aleftav.book(b).name)} {c}:{v}</a>'
    secs = []
    for g in data["groups"]:
        cards = "".join(
            f'<section class="gn"><h3>{esc(n["name"])} <small>{esc(n["means"])}</small></h3>'
            f'<p class="{n["lang"]}" lang="{n["lang"]}" dir="{"rtl" if n["lang"] == "hbo" else "ltr"}">{esc(n["orig"])}</p>'
            f'<p class="tlline">{esc(n["tl"])}</p>' + (f'<p>{esc(n["note"])}</p>' if n["note"] else "")
            + f'<p class="refs">{", ".join(vref(r) for r in [n["ref"]] + n["more"])}</p></section>'
            for n in data["names"] if n["g"] == g["id"])
        secs.append(f'<h2>{esc(g["title"])}</h2><p class="sub">{esc(g["about"])}</p><div class="gn-list">{cards}</div>')
    body = f"""<h1>The names of God</h1>
<p class="sub">“O LORD our Lord, how excellent is thy name in all the earth!” (Psalm 8:1). The names and titles of God in
Hebrew, Aramaic and Greek, with their meaning and the verses where they are found. The Name is written YHWH and read as Adonai.</p>
<p class="open"><a class="btn" href="{up}#names">Open in the study reader</a></p>
{"".join(secs)}"""
    os.makedirs(os.path.join(out, "names-of-god"), exist_ok=True)
    with open(os.path.join(out, "names-of-god", "index.html"), "w", encoding="utf-8") as f:
        f.write(page("The names of God in Hebrew, Aramaic and Greek · Aleftav",
                     "YHWH, El Shaddai, El Elyon, Adonai, YHWH Yireh, Abba, Alpha and Omega: the names and titles of God, with their meaning and verses.",
                     base + "names-of-god/", up, body))
    return [base + "names-of-god/"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out")
    ap.add_argument("--site-url", default=SITE_URL)
    a = ap.parse_args()
    base = a.site_url.rstrip("/") + "/"

    sys.path.insert(0, os.path.join(ROOT, "src"))
    if os.path.isdir(os.path.join(ROOT, "data")):
        os.environ.setdefault("ALEFTAV_DATA", os.path.join(ROOT, "data"))
    import aleftav
    from aleftav import bible

    index = bible._index()
    trs = {t["id"]: t for t in index["translations"]}
    attribution = "<br>".join(f'{esc(x["name"])}: {esc(x["by"])}, <a href="{esc(x["url"])}">{esc(x["license"])}</a>.'
                              for x in index["attribution"])
    books = aleftav.books()
    chapters = [(b, c) for b in books for c in b.chapters]
    urls = [base, base + "bible/"]
    total = 0

    for n, (b, c) in enumerate(chapters):
        heb = b.lang == "hbo"
        name = "Psalm" if b.id == "Psa" else b.name          # "Psalm 23", as people search for it
        vs = aleftav.chapter(b.id, c)
        aram = any(w.lang == "Aramaic" for v in vs for w in v.words)
        lang_name = ("Hebrew and Aramaic" if aram else "Hebrew") if heb else "Greek"
        path = f"bible/{slug(b.name)}/{c}/"
        up = "../../../"
        prev = chapters[n - 1] if n else None
        nxt = chapters[n + 1] if n + 1 < len(chapters) else None
        link = lambda bc, rel: f'<a rel="{rel}" href="{up}bible/{slug(bc[0].name)}/{bc[1]}/">{"Psalm" if bc[0].id == "Psa" else esc(bc[0].name)} {bc[1]}</a>'
        rows = []
        for v in vs:
            o = original(v, heb)
            tl = v.transliteration
            label = str(v.verse) if v.verse else "title"
            cells = [f'<div class="pv-n"><a href="#v{v.verse}" aria-label="Verse {label}">{label}</a></div>',
                     f'<div class="pv-o"><p class="{"hbo" if heb else "grc"}" lang="{"hbo" if heb else "grc"}" dir="{"rtl" if heb else "ltr"}">{esc(o)}</p>'
                     + (f'<p class="tlline">{esc(tl)}</p>' if tl else "") + "</div>"]
            for t in TRANSLATIONS:
                txt = v.text(t)
                none = "In this translation the title is part of verse 1" if v.verse == 0 else "No verse with this number here"
                cells.append(f'<div class="pv-t"><span class="pv-lab">{t}</span>{esc(txt) if txt else f"<span class=missing>{none}</span>"}</div>')
            rows.append(f'<section class="pv" id="v{v.verse}">{"".join(cells)}</section>')
        first = next((v.text("KJV") for v in vs if v.verse and v.text("KJV")), "")
        desc = (f"{name} {c} in {lang_name} with transliteration, beside the King James Version and the "
                f"Berean Standard Bible. {first}")
        desc = desc if len(desc) <= 300 else desc[:297].rsplit(" ", 1)[0] + "…"
        body = f"""<nav class="crumbs"><a href="{up}bible/">The Bible</a> › <a href="{up}bible/#{slug(b.name)}">{esc(b.name)}</a></nav>
<h1>{esc(name)} {c}</h1>
<p class="sub">The {lang_name} {"of the Leningrad Codex" if heb else "New Testament"} with transliteration, beside the King James Version and the Berean Standard Bible.</p>
<p class="open"><a class="btn" href="{up}#{b.id}.{c}">Open in the study reader</a> <span>Tap any word there to spell it out and see its meaning.</span></p>
<div class="pv-head"><div></div><div>{lang_name}</div>{"".join(f"<div>{esc(trs[t]['name'])}</div>" for t in TRANSLATIONS)}</div>
{"".join(rows)}
<nav class="pager">{link(prev, "prev") if prev else "<span></span>"}{link(nxt, "next") if nxt else "<span></span>"}</nav>
<div class="closing"><img src="{up}favicon.svg" alt="" aria-hidden="true"><q>Thy word is a lamp unto my feet, and a light unto my path.</q><cite>Psalm 119:105</cite></div>
<footer class="footer-attr">{attribution}</footer>"""
        title = f"{name} {c} in {'Hebrew' if heb else 'Greek'} with transliteration, KJV and BSB · Aleftav"
        out = os.path.join(a.out, path)
        os.makedirs(out, exist_ok=True)
        doc = page(title, desc, base + path, up, body)
        with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
            f.write(doc)
        total += len(doc.encode())
        urls.append(base + path)

    # the list of books and chapters
    groups = []
    for t, label in (("OT", "The Hebrew Bible (Old Testament)"), ("NT", "The New Testament")):
        items = "".join(
            f'<section class="bk" id="{slug(b.name)}"><h3>{esc(b.name)}</h3><p>'
            + "".join(f'<a href="{slug(b.name)}/{c}/">{c}</a>' for c in b.chapters) + "</p></section>"
            for b in books if b.testament == t)
        groups.append(f"<h2>{label}</h2>{items}")
    body = f"""<h1>The Bible</h1>
<p class="sub">Every chapter of Genesis to Revelation in Hebrew, Aramaic and Greek with transliteration, beside the King James Version and the Berean Standard Bible.</p>
<p class="open"><a class="btn" href="../">Open the study reader</a></p>
{"".join(groups)}
<footer class="footer-attr">{attribution}</footer>"""
    os.makedirs(os.path.join(a.out, "bible"), exist_ok=True)
    with open(os.path.join(a.out, "bible", "index.html"), "w", encoding="utf-8") as f:
        f.write(page("The Bible in Hebrew, Aramaic and Greek with transliteration · Aleftav",
                     "Every chapter of the Bible in the original languages with transliteration, beside the KJV and BSB.",
                     base + "bible/", "../", body))

    urls += build_extra(a.out, base, attribution_x(), page)
    urls += build_parsha(a.out, base, page)
    urls += build_names(a.out, base, page)

    with open(os.path.join(a.out, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        f.write("".join(f"  <url><loc>{esc(u)}</loc></url>\n" for u in urls))
        f.write("</urlset>\n")
    # robots.txt only counts at the root of a domain: it takes effect once the site has its own domain
    with open(os.path.join(a.out, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n")
    print(f"{len(chapters)} chapter pages ({total / 1e6:.0f} MB), bible/index.html, sitemap.xml ({len(urls)} addresses)")


if __name__ == "__main__":
    main()
