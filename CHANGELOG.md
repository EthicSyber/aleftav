# Changelog

## 0.1.11

- **The names of God:** a page of 42 names and titles in Hebrew, Aramaic and Greek.
  - Groups: the Name (YHWH, Yah), El, Elohim and the names joined to them (El Shaddai, El Elyon, El Roi …),
    the names joined to the Name (YHWH Yireh, Nissi, Shalom, Tzidkenu, Shammah …), titles (the Holy One of
    Israel, the Ancient of Days, Immanuel …), and the New Testament (Abba, Logos, Alpha and Omega,
    Pantokratōr …).
  - Each card gives the meaning, a note and the verses, and counts the words used only of God (YHWH
    appears 6,834 times).
  - The original and its transliteration are taken from each verse (`scripts/build_godnames.py`, which
    checks them).
  - Open it from "The names of God" on the home page, or at `#names`. There is also a plain page,
    `names-of-god/`.
- **The browser's Back button** now goes back to the page you came from (a chapter, a portion, the names,
  the home page) instead of leaving the site. Choosing a verse or a word on the same page doesn't add to the
  history.

## 0.1.10

- **The Psalms for today**, on the home page and in `aleftav today`.
  - The whole book of Psalms is read each Hebrew month, a portion a day, in the traditional division:
    1–9 on the 1st … Psalm 119 over the 25th and 26th … 145–150 on the 30th. At the end of a 29-day month,
    the 29th and 30th are read together.
  - The card shows the Hebrew date and buttons for each psalm.
  - In Python: `tehillim.today()` and `tehillim.hebrew_date()`. The Hebrew calendar arithmetic is checked
    against the browser's Hebrew calendar for every day from 2000 to 2050.
  - The Hebrew date here changes at midnight; the Hebrew day really begins at sunset.
- **Plain pages for search engines, for the weekly portions and the extra reading:**
  - `parsha/<portion>/` has the aliyot, maftir and haftarah, each linked to its Bible chapter, and the
    Shabbat dates it is read, Diaspora and Israel.
  - `extra/<book>/<chapter>/` has the English, the Greek of Maccabees, and the connections to the Bible.
    Every page is labelled as extra-biblical reading, not Scripture.
  - Both have index pages, and are in the sitemap.
- **References like `II Kings 2`, `I Samuel 3` and `1st John 4`** now work in Python and the command line,
  as they do in the website's search box.
- **`assets/social-preview-onyx.png`:** a black-and-gold social preview, beside the Day one
  (`assets/social-preview.png`).

## 0.1.9

- **Each theme carries the verse behind its name.** In ⚙︎ Settings, under the theme buttons, with a link to
  open it. Point at another theme to preview its verse. The docs site shows them in the theme button's
  tooltip.
  - **Day:** “And God called the light Day” (Genesis 1:5)
  - **Parchment:** “the books, but especially the parchments” (2 Timothy 4:13)
  - **Night:** “in his law doth he meditate day and night” (Psalm 1:2)
  - **Tekhelet:** “a ribband of blue” (Numbers 15:38)
  - **Onyx:** “two onyx stones … the names of the children of Israel” (Exodus 28:9)
- **Fix:** on a phone, the settings menu no longer runs off the left edge of the screen.

## 0.1.8

- **Go to any book, chapter or verse from the search box.** It suggests them as you type: `ge` → Genesis,
  `1 co` → 1 Corinthians, `jn 3 16` → John 3:16, `Psalm 23`, `1st John 4`, `II Kings 2`. A chapter or verse
  that doesn't exist says so ("John has 21 chapters"). Pick a suggestion, use the arrow keys, or press
  Enter; a whole book name opens the book, and a word search is always the last suggestion.
- **Previous and next chapter at the end of every chapter**, in the Bible and the extra reading, so you
  don't have to scroll back up, which matters most on a phone.
- **Two more themes:**
  - **Tekhelet:** white, with tekhelet blue and gold.
  - **Onyx:** black, with white and gold.

  They are in ⚙︎ Settings, beside Day, Parchment and Night, and on the docs site.

## 0.1.7

- **A home page**, under the animated menorah in a soft, slowly breathing light (still for anyone who asks
  their device for reduced motion), with:
  - **A verse for today, from the week's Torah portion.**
    - Each day reads one aliyah of the coming Shabbat's portion: the first on Sunday through the seventh
      on Shabbat, the traditional daily division.
    - The card shows a verse from today's aliyah, in the Hebrew with the transliteration and the English,
      with a button to read the whole aliyah.
    - One verse for each of the 378 aliyot of the annual cycle, chosen by hand and checked
      (`scripts/build_daily.py`). The triennial cycle uses those in its own reading.
  - **This week's Torah portion**, following your Diaspora/Israel and annual/triennial choices.
  - **Continue reading**, where you left off.
  - **About Aleftav.**
  - The Aleftav name in the top left opens it.
  - `aleftav today`, and `parsha.today()` / `parsha.verse_for_today()` in Python.
- **A plain page for every Bible chapter** (`bible/genesis/1/` and so on):
  - The Hebrew or Greek, the transliteration, the KJV and the BSB, with a link into the study reader.
  - A sitemap, so search engines can find the site.
  - The pages workflow builds them (`scripts/build_static.py`). They need no JavaScript and make no
    outside requests.
- **People and places of the extra-biblical books:** every person, place, people and angel each book
  names, and every verse they are in.
  - On the website: "People and places" beside the word index, and on each chapter.
  - Elsewhere: `aleftav extra names` and `extra.names()` / `extra.name()`.
  - **Matching to the Bible** (STEPBible's TIPNR, CC BY 4.0):
    - Where the Bible has exactly one person or place of a name, it is linked.
    - Otherwise the Bible's namesakes are listed, marked as not necessarily the same.
    - The main figures of the Maccabees who are not in the Bible are described by hand, with no namesakes.
  - Links go one way, from these books to the Bible.
- **Fix:** in the transliteration, Hebrew words joined by a maqaf are now joined by a hyphen
  (*bekhol-libekha*, not *bekhollibekha*).

## 0.1.6

Needs the `aleftav-parsha` 2026.12.1 data.

- **Triennial parsha cycle.** The cycle reads one third of each portion a year and the whole Torah over
  three years. Aleftav follows the Rabbinical Assembly's system, as published by Hebcal, for Diaspora and
  Israel, 2025–2036.
  - The website has an Annual / Triennial switch, and the triennial year (1, 2 or 3) is shown with the
    readings.
  - `aleftav parsha --triennial`, and `parsha.triennial()` / `parsha.triennial_schedule()` in Python.
- **Special Sabbaths** in both cycles: the haftarah and maftir of Rosh Chodesh, Machar Chodesh, Shekalim,
  Zachor, Parah, HaChodesh, HaGadol, Chanukah and others now replace the usual ones.
  - In Python, `Week.special` holds them.
- **Connections to the Bible from the extra-biblical books:** 102 links where these books quote, retell
  or recall the Bible, or where the Bible quotes or refers to them.
  - Examples: Jude 14–15 quotes 1 Enoch 1:9; John 10:22 mentions the Feast of Dedication of
    1 Maccabees 4; 4 Maccabees 18 quotes Isaiah, the Psalms, Proverbs, Ezekiel and Deuteronomy;
    Jubilees and Jasher retell Genesis to Joshua.
  - On the website they appear on extra-reading pages only. Bible pages are unchanged and don't link to
    these books.
  - Every link is checked against the texts when it is built (`scripts/build_xrefs.py`).
  - `aleftav extra links`, and `extra.bible_links()` in Python.

## 0.1.5

- **Documentation website** at https://ethicsyber.github.io/aleftav/docs/, in the Sanctuary theme (Day,
  Parchment, Night). It has search, a side menu and copy buttons on code. It covers getting started, the
  command line, the Python reference, the names of God, releasing, and sources & licenses. It is built
  from the same files GitHub shows, and makes no requests to other sites.
- A **Docs** link in the website's top-right corner, beside GitHub and PyPI.
- New page: *The names of God*, explaining how the Name and the other names of God are written and read.

## 0.1.4

- **Sanctuary theme**, made in reverence for the Word of God: the gold of the menorah and tekhelet, the
  blue of the Tabernacle (Exodus 26:1, 28:31), on parchment by day and a deep night blue by night.
  - A small gold menorah under each chapter title, gold verse numbers and column rules, and Psalm 119:105
    at the foot of each chapter.
  - Three themes: **Day**, **Parchment** and **Night**. On a first visit the site follows the device's
    light or dark setting.
  - Extra-biblical reading is shown deliberately plainer, without gold or ornaments, so it is clearly set
    apart from Scripture.
  - All text colors meet the WCAG AA contrast level.
- **Navigation in two rows.**
  - The top row has the name, the sections (Bible, Parsha, Extra Reading), and in the corner search,
    settings and links to the project on **GitHub** and **PyPI**.
  - The second row has the reading controls: book, chapter, view, Transliteration, Hebrew/Greek and
    the translations.
  - On a phone the links show as icons.

## 0.1.3

- Python 3.10 or newer is now required. Python 3.9 reached end of life in October 2025 and is no longer
  available on GitHub's build machines. The automatic checks test 3.10 and 3.14.
- The package lists the Python versions it supports (3.10 to 3.14), so the README's Python badge shows them.

## 0.1.2

- **Hebrew / Greek column on and off:** a chip before the translations (or the `O` key). With it off, read
  in English only, or in English with the transliteration in its own column. The choice is remembered.
- The top bar keeps search and settings together and fits on one row at 1440px and wider.

## 0.1.1

- **Names of God are capitalized in the transliteration**: the Name (יהוה) as **YHWH** and Yah as **YAH**,
  like LORD in English Bibles; Elohim, Adonai, El, Elyon, Shaddai and Tzeva'ot (after the Name), and in
  Greek Theos, Kyrios, Pneuma, Patēr, Christos and Iēsous, wherever the word refers to God. *Bene
  ha-'elohim* ("sons of God") stays lower case.
- Greek transliteration keeps the capitals of proper names (Iēsous, Israēl).
- **The Name in word meanings and the dictionary** is shown as **LORD**, the way English Bibles print it
  (it was "Yahweh"/"Jehovah"). The translations are unchanged and appear exactly as published.
- **Hear it** reads the Name aloud as *Adonai*, as is traditional.
- The website can be published with GitHub Pages (`.github/workflows/pages.yml`).

## 0.1.0 (2026-12-22)

The first release, with data packages at `2026.12.0`.

- The whole Bible, Genesis to Revelation: Hebrew and Aramaic (Leningrad Codex) and Greek NT, tagged word
  by word (STEPBible), with the BSB, KJV and YLT.
- **Transliteration on and off:** a line under every verse; the top-bar button or the `T` key.
- Word study: spelling, meaning in context, lexicon senses, grammar, word parts, manuscript editions,
  and a concordance grouped by rendering.
- Search by English, Hebrew, Greek, transliteration, Strong's number or reference.
- Parsha: the annual cycle with aliyot and haftarot, 2025–2036, Diaspora and Israel.
- Extra-biblical reading, kept separate from Scripture: 1 Enoch, Jubilees, Jasher, 1–4 Maccabees (with
  Swete's Greek), each with a word index.
- Python library, the `aleftav` command, and `aleftav serve`.
- Menorah logo and banner.
