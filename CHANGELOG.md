# Changelog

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
