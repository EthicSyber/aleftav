---
title: Home
---

<div class="hero" markdown>

<img src="assets/menorah.svg" alt="">

<h1>Aleftav <span lang="he">אֵת</span></h1>

Read and study the Bible in Hebrew, Aramaic and Greek, with transliteration and the meaning of every word.

[Read the Bible](https://ethicsyber.github.io/aleftav/){ .md-button .md-button--primary }
[Install](#install){ .md-button }

</div>

Aleftav is a website for reading the whole Bible, Genesis to Revelation, in the original Hebrew,
Aramaic and Greek, side by side with the Berean Standard Bible, the King James Version and Young's
Literal Translation. It's also a command-line tool and a Python library. It works offline, and
everything in it is public domain or openly licensed.

*Alef* (א) and *tav* (ת) are the first and last letters of the Hebrew alphabet. Together they spell
אֵת (*'et*), which stands untranslated twice in Genesis 1:1. The first and the last, the beginning and
the end: *"I am Alpha and Omega, the beginning and the end, the first and the last"* (Revelation 22:13).

<div class="cards" markdown>

<a href="https://ethicsyber.github.io/aleftav/"><strong>Read the Bible</strong><span>The website: original languages, transliteration, word study, parsha</span></a>
<a href="command-line/"><strong>Command line</strong><span>Read, search and study from the terminal with the <code>aleftav</code> command</span></a>
<a href="python-reference/"><strong>Python reference</strong><span>Every function and field of the <code>aleftav</code> library, with examples</span></a>
<a href="names-of-god/"><strong>The names of God</strong><span>How the Name and the other names of God are written and read</span></a>

</div>

## Install

You need Python 3.10 or newer.

```bash
pipx install aleftav        # or: python3 -m pip install aleftav
aleftav serve               # opens the website on your computer, at http://localhost:8000
```

Or read it online with nothing to install: [ethicsyber.github.io/aleftav](https://ethicsyber.github.io/aleftav/).

## A first look

```bash
aleftav read "Gen 1:1" --original --translit --tr KJV
```

```
Genesis 1:1
    בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים אֵ֥ת הַשָּׁמַ֖יִם וְאֵ֥ת הָאָֽרֶץ׃
    bereshit bara' 'Elohim 'et hashamayim ve'et ha'aretz
    In the beginning God created the heaven and the earth.
```

```python
import aleftav

v = aleftav.verse("Ps 23:1")
v.transliteration          # "YHWH ro'i lo' 'echsar"
v.text("KJV")              # 'A Psalm of David. The Lord is my shepherd; I shall not want.'
v.words[0].gloss           # 'LORD'
```

## What's inside

| | |
|---|---|
| **The Bible** | All 66 books: the Hebrew and Aramaic Old Testament (Leningrad Codex) and the Greek New Testament, every word tagged (STEPBible), with the BSB, KJV and YLT |
| **Word study** | Spelling letter by letter, meaning in each verse, every dictionary sense, grammar, and every place a word occurs |
| **Parsha** | The weekly Torah portion, annual cycle, Diaspora and Israel, with aliyot and haftarot, 2025–2036 |
| **Extra-biblical reading** | 1 Enoch, Jubilees, Jasher and 1–4 Maccabees, kept apart from Scripture, each with a word index |

## Help and source

- The source code is on [GitHub](https://github.com/EthicSyber/aleftav), and the package is on [PyPI](https://pypi.org/project/aleftav/).
- To report a problem with a verse, a word or the website, [open an issue](https://github.com/EthicSyber/aleftav/issues).
- Credits for every text and dataset are on [Sources & licenses](sources.md).

<div class="closing">Thy word is a lamp unto my feet, and a light unto my path.<cite>Psalm 119:105</cite></div>
