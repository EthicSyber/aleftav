# CLAUDE.md

Guidance for Claude (and any other contributor) working in this repository.

## What this project is

**Aleftav** (אֵת: *alef* + *tav*, the first and last Hebrew letters) is for reading and studying the Bible
in Hebrew, Aramaic and Greek, with transliteration and word meanings. It has three parts:

1. A **Python package** (`aleftav`) with a library and the `aleftav` command.
2. A **website** (`src/aleftav/web`): plain HTML, CSS and ES-module JavaScript. It has no build step and
   runs locally through `aleftav serve`. Later it can be hosted as a static site.
3. **Data packages** (`aleftav-bible`, `aleftav-parsha`, `aleftav-extra`), built from open sources.

The maintainer made this to honor God. Keep the tone reverent and plain in UI text, docs and commit
messages, with no jokes about Scripture. Describe other traditions neutrally.

## Scope rules (decided by the maintainer; don't change without asking)

- **Languages:** English, Hebrew, Aramaic and Greek only. Don't add other translation languages.
- **English translations:** BSB, KJV and YLT. All are public domain. Never add copyrighted translations.
- **Extra-biblical reading is kept separate from Scripture.** The included books are 1 Enoch, Jubilees,
  Jasher, and 1–4 Maccabees.
  - They live in their own section, module (`aleftav.extra`) and data package.
  - Every page and every CLI command shows `extra.NOTICE`.
  - Bible search leaves them out unless the user opts in.
  - Don't add any other book without the maintainer's explicit approval.
  - Don't present these books as Scripture, and don't merge them into Bible results.
- **Parsha:** the annual cycle and the triennial cycle (the Rabbinical Assembly's system, via Hebcal).
- **People and places of the extra reading:** never claim two people are the same without evidence.
  - One Bible person or place of a name: linked as the same.
  - Several: listed as namesakes ("not necessarily the same").
  - Maccabean figures who are not in the Bible are described by hand, with no namesakes (Judas Maccabeus is
    never tied to Judas Iscariot).
  - Edit `CURATED` in `scripts/build_xnames.py`, never the JSON.
- **A verse for today** comes from today's aliyah of the week's portion: Sunday the 1st through Shabbat the
  7th. It is not a "verse of the day" list. Edit the picks in `scripts/build_daily.py` (one per annual
  aliyah, checked to lie inside it), never the JSON.
- **Plain chapter pages** (`bible/<book>/<chapter>/`, `parsha/<portion>/`, `extra/<book>/<chapter>/`) are
  generated in the pages workflow, not kept in git. Extra pages always carry the "not Scripture" notice.
- **The names of God** (`#names`): edit the list in `scripts/build_godnames.py`, which takes the original and
  transliteration from each verse and refuses to write if a name isn't found there. Ehyeh asher Ehyeh stays
  lower case in the transliteration (the maintainer's decision, 2026-12-28).
- **History:** `setHash()` in app.js pushes a history entry when the page changes and replaces it for a verse
  or word on the same page. Use it instead of `history.replaceState` for navigation.
- **Psalms for today** (`tehillim.py`, `TEHILLIM` in app.js): keep the two division tables identical. The
  Python Hebrew calendar must match the browser's (`Intl` with `ca-hebrew`); the test covers known dates.
  Their canonical links and sitemap use `--site-url` (default `https://ethicsyber.github.io/aleftav/`).
- **Connections between the extra reading and the Bible go one way only.** They are shown on extra-reading
  pages, pointing to Bible passages. Bible pages, Bible search and `aleftav.bible` never link to the
  extra-biblical books (the maintainer's decision).
- The website is published with GitHub Pages (`.github/workflows/pages.yml`, which takes the data from the
  PyPI data packages). A custom domain may come later. Don't add analytics, tracking, accounts or external
  requests: the app must work fully offline and as a plain static site under a sub-path (`/aleftav/`), so
  keep every URL relative.

## Repository layout

```
src/aleftav/
  __init__.py       public API (re-exports from bible.py, plus the parsha and extra modules)
  bible.py          references, books, chapters, Verse/Word, lexicon, concordance, lookup, search
  parsha.py         Torah portions and schedule
  extra.py          extra-biblical reading and its word index
  _data.py          finds data: $ALEFTAV_DATA -> ./data (checkout) -> installed data packages
  server.py         `aleftav serve`: the app from web/, /data/* from the data roots
  cli.py            the `aleftav` command (argparse)
  web/              the website: index.html, app.js, spell.js, styles.css, favicon.svg, fonts/
packages/aleftav-{bible,parsha,extra}/   data package skeletons (data is copied in at release time)
scripts/            fetch sources, build data, build the word index, stage data for release
data/               built data, about 160 MB, NOT in git (see .gitignore)
docs/               python-reference.md, command-line.md
assets/             logo and banner (animated SVG, light and dark), social preview, screenshots
tests/              test_basic.py: runs against the built data
```

## Common commands

```bash
# run from a checkout (uses ./data)
./start.sh                                   # = PYTHONPATH=src python3 -m aleftav serve
PYTHONPATH=src python3 -m aleftav read "Gen 1:1" -o -t

# tests (need ./data or the installed data packages)
PYTHONPATH=src python3 -m pytest tests       # or: PYTHONPATH=src python3 tests/test_basic.py
node --check src/aleftav/web/app.js          # JS syntax check (there is no bundler)

# rebuild the data from the open sources
./scripts/fetch_sources.sh                   # clones STEPBible-Data etc. into ./sources (~500 MB)
python3 scripts/build_data.py                # Bible  -> data/
(cd scripts && npm install)                  # once, for Hebcal
node scripts/gen_parsha.mjs sources/hebcal/parsha_raw.json
python3 scripts/build_extra.py               # parsha + extra reading -> data/
python3 scripts/build_xindex.py              # extra-reading word index -> data/extra/idx/
PYTHONPATH=src python3 scripts/build_xrefs.py # connections to the Bible -> src/aleftav/web/xrefs.json (checked)
python3 scripts/build_xnames.py              # people and places -> src/aleftav/web/xnames.json (needs sources/stepbible/TIPNR.txt)
python3 scripts/build_daily.py               # a verse for today -> src/aleftav/web/daily.json (one per aliyah, checked)
python3 scripts/build_static.py _site        # plain chapter pages + sitemap (the pages workflow runs this)

# release (full steps: docs/releasing.md)
python3 scripts/stage_data.py                # data packages: copy data/ in, build, twine upload from the maintainer's Mac
git tag vX.Y.Z && git push origin vX.Y.Z     # program: .github/workflows/release.yml publishes to PyPI (trusted publishing)
```

The release workflow fails if the tag doesn't match the version in both `pyproject.toml` and
`src/aleftav/__init__.py`.

Versions:

- **Core:** semantic versioning in `pyproject.toml` and `src/aleftav/__init__.py`. Keep the two in step.
- **Data packages:** calendar versioning (`2026.12.0`). Bump them only when the data changes.
- **Dependency:** the core requires `aleftav-*>=2026.12`.

## Data model (what the build produces)

All JSON. Empty fields are left out to save space. Both `app.js` (`loadChapter`) and `bible.py` (`_word`)
fill the defaults back in, so if you add a field, add its default in both places.

- `index.json`: books, chapters, translations and attribution.
- `chapters/<Book>.<ch>.json`: `{book, bookName, chapter, lang: "hbo"|"grc", testament, lx, trNotes, verses: [{v, heb?, words: [...]}]}`.
  - Each word has `{i, text, translit, gloss, strong, grammar, sense?, lang?, parts?, editions?, type?}`.
  - `lx` maps a Strong's number to `[id, "Aramaic"?]`, for the loanword flag.
- `text/<TR>.json`: `[[ref, text], ...]` for BSB, KJV and YLT. Refs are `"Gen.1.1"`.
- `lex/<H04>.json`, `conc/<H04>.json`: lexicon entries and occurrences, split into buckets by the first
  3 characters of the extended Strong's number. Concordance rows are `[ref, word index, gloss]`.
- `lemmas.json` (id → `[lemma, translit, gloss, strong, count, firstRef, ...]`) and `forms.json` (folded
  form or transliteration → `[ids]`): the search indexes.
- `morph.json`: grammar code → description.
- `parsha.json`: `{portions: {name: {...}}, schedule: {diaspora: [[date, name]], israel: [...]}, triennial, special, attribution}`.
  - `triennial[where]` is a list of `{d: date, p: portion, y: 1-3, a: [{n, r, why?}], m?, mwhy?, h?, hwhy?}`.
  - `special[where][date]` is `{why?, h?, mwhy?, m?}`, the readings that replace the usual haftarah and
    maftir on special Sabbaths.
  - Ranges are always `[book, c1, v1, c2, v2]`, in English numbering.
- `src/aleftav/web/xrefs.json` (part of the code package, not a data package): `{kinds, links: [{x: span, k:
  kind, b: [Bible ranges], n: note}]}`. It is built and checked by `scripts/build_xrefs.py`; edit the list
  there, never the JSON.
- `extra/index.json`, `extra/<Book>.<ch>.json` (`{verses: [{v, tr: {src: text}, grc?}]}`), `extra/text.json`.
- `extra/idx/<Book>.json`: `{en: {key: [display, "c:v c:v ..."]}, grc: {key: [display, refs, [lemma ids]]}}`.

## Things that are easy to get wrong

- **Verse numbering.** Everything uses English (KJV-style) numbers.
  - Hebrew numbering is stored as `heb` on a verse ("3.1" for Joel 2:28).
  - Psalm titles are verse `0`.
  - In the STEPBible source, TAHOT puts the Hebrew number in `(…)` and TAGNT puts the KJV number in `[…]`.
    Greek words are keyed on the KJV number.
  - Parsha ranges come from Hebcal in Hebrew numbering and are converted at build time.
- **Text folding** must match across `build_data.py`, `build_xindex.py`, `bible.fold`, `extra._grc_key` and
  `spell.js fold`: NFD, drop combining marks, lower case, strip `\s . ' ’ ʼ - ־ / \ ׃ , ; : ·`. For Greek
  index keys, a final `σ` becomes `ς` and lunate `ϲ` becomes `σ`.
- **Maqaf.** Hebrew words ending in `־` join the next word with no space, both in `Verse.original` and in
  the transliteration line.
- **Names of God in transliteration.** The rules exist twice, as `respectful_reading()` in `bible.py` and
  `respectfulReading()` in `app.js`, and the two must stay identical. The rules:
  - The Name is written YHWH, and Yah is written YAH.
  - Other names are capitalized only where STEPBible's gloss capitalizes them ("God", "Lord", "Spirit").
  - *Bene ha-'elohim* stays lower case; this is the maintainer's decision.
  - The tests in `tests/test_basic.py` cover these rules. After changing either copy, compare the two
    across every verse.
  - In English glosses and lexicon text the Name is shown as LORD: `respect_text()` in `bible.py` and
    `respectText()` in `app.js`. These are applied when data is loaded, not stored in the data.
  - The translations (BSB, KJV, YLT) are never altered. They are shown exactly as published (the
    maintainer's decision).
  - "Hear it" never pronounces the Name: `speakText()` substitutes Adonai, or Elohim for H3069.
- **Unwritten Qere words** have `text == "[ ]"`. Skip them in transliteration.
- **Strong's numbers** are STEPBible's extended form: zero-padded to 4 digits, plus an optional sense
  letter (`H0430G`). `normalize_strong()` accepts loose input.
- **The website must be served over HTTP**, not opened as a file. The `/data/` URL path is mapped by
  `server.py` onto several folders, which overlay each other.
- **Optional data packages:** if extra or parsha data is missing, the app hides that section and the
  library raises `DataNotInstalled`. Keep it that way.

## Licensing rules

See `NOTICE.md`.

- Code is MIT. Fonts are OFL (keep the license files next to them).
- STEPBible and Hebcal data are CC BY 4.0. Keep the credit lines in the app footer, in `aleftav sources`
  and in each data package's `LICENSE.md`.
- **Swete's Greek (First1KGreek) is CC BY-SA 4.0.**
  - It and anything derived from it (the Greek word index) stay in `aleftav-extra` only.
  - Never copy it into the core package or `aleftav-bible`.
- Only add sources that are public domain or under a compatible open license. Record each one in `NOTICE.md`.
- Don't embed photos of real people, or copyrighted artwork, in the app or docs.

## Website conventions (`src/aleftav/web`)

- There is no framework and no bundler. `app.js` is one ES module, and `spell.js` holds letter spelling,
  transliteration and `fold`.
- Escape all text that goes into HTML with `esc()`. Data can contain `<`, `&` and quotes.
- State lives in `S`. User settings, notes and highlights are in `localStorage` under the `ss.` prefix:
  `ss.opts`, `ss.note.<ref>`, `ss.hl.<ref>`. Don't rename these keys, or users lose their notes.
- **Theme colours ("Sanctuary")** are CSS variables at the top of `styles.css`: gold (`--gold` for text,
  `--gold-2` for ornaments) and tekhelet blue (`--accent`). There are five themes, `light` (Day), `sepia`
  (Parchment), `dark` (Night), `tekhelet` (white, blue and gold) and `onyx` (black, white and gold); keep
  these internal names, because users' saved choice uses them. Onyx is the second dark theme: every
  `:root[data-theme="dark"] …` rule must also name `onyx`. Each theme has the verse behind its name
  (`THEME_VERSES` in app.js; the toggle names in `mkdocs.yml`): keep them in step when adding a theme.
  - Gold text must keep at least 4.5:1 contrast on its page colour.
  - Scripture pages carry the gold ornaments: the menorah under the title, gold verse numbers, and
    Psalm 119:105 at the foot.
  - Extra-biblical pages must stay plainer, with no gold and no ornaments, so they are set apart from
    Scripture.
- **Navigation** is two rows in `<header class="topbar">`:
  - `.nav-main` holds the brand, the sections, `.tools` (search and settings) and `.links` (GitHub and
    PyPI). The links use plain line icons, not the companies' logos.
  - `.nav-reading` holds book, chapter, view, Transliteration, the Hebrew/Greek chip and the
    translations. It is hidden on the parsha overview.
- The original-language column is shown when `S.opts.orig` is on (the chip before the translations, or `O`).
  With it off and transliteration on, the transliteration gets its own column.
- The transliteration line is shown when `S.opts.translit` is on. The top-bar **Transliteration** button
  or the `T` key toggles it. Greek in the extra-reading section is transliterated in the browser by
  `greekTranslit()`.
- After a UI change, check it in a real browser:
  - desktop around 1440px and a phone around 390px wide
  - light and dark themes
  - the browser console must stay free of errors

## Docs

- **The documentation website** (https://ethicsyber.github.io/aleftav/docs/) is built with MkDocs Material
  from `docs/`:
  - Configuration is in `mkdocs.yml`. The Sanctuary theme is in `docs/stylesheets/sanctuary.css`
    (Day/Parchment/Night map to Material's `default`/`parchment`/`slate` schemes; Tekhelet is `default` with
    primary `blue`, and Onyx is `slate` with primary `black`).
  - `mkdocs_overrides/partials/source.html` replaces Material's repository widget with plain GitHub and
    PyPI links, because the widget fetches counts from api.github.com and the docs must make no outside
    requests.
  - MkDocs is pinned below 2.0, which drops the plugin and theme system (`docs/requirements.txt`).
  - `pages.yml` runs `mkdocs build --strict` into `_site/docs/`. Broken links fail the build.
  - The same Markdown files are what GitHub shows, so links between docs must be relative `.md` links.
  - `docs/sources.md` includes `NOTICE.md`, so credits live in one place.

- `README.md` is the front page.
- `docs/python-reference.md` and `docs/command-line.md` must match the code. When you change an API or a
  command, update them and re-run their examples.
- The logo and banner are generated SVG, with text converted to paths so they look the same on GitHub.
  Use them via `<picture>` with light and dark variants. The animation respects `prefers-reduced-motion`.
