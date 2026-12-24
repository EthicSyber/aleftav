"""Build plain, ready-to-read pages for every Bible chapter, so search engines can find Aleftav.

The study reader builds each chapter in the browser, so a search engine sees little of it. These pages
carry the same text as plain HTML: the Hebrew/Aramaic or Greek, its transliteration, the KJV and the BSB,
with a link that opens the chapter in the study reader. They need no JavaScript (a one-line script only
picks the colour theme) and make no outside requests.

  python3 scripts/build_static.py OUT_DIR [--site-url URL]

Writes, inside OUT_DIR (the website's folder, e.g. _site):
  bible/index.html                     every book and chapter
  bible/<book>/<chapter>/index.html    one page per chapter, e.g. bible/genesis/1/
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
  <nav><a href="{up}bible/">All books</a><a href="{up}#parsha">Parsha</a><a href="{up}docs/">Docs</a></nav>
</header>
<main class="plain-main">
{body}
</main>
</body>
</html>
"""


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
