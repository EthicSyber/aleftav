# Python reference

Everything Aleftav can do from Python. The examples show real output from the installed data.

```python
import aleftav                         # the Bible
from aleftav import parsha, extra      # Torah portions; extra-biblical reading (not Scripture)
```

**Contents**

- [Getting started](#getting-started)
- [References: how to name a passage](#references-how-to-name-a-passage)
- [Reading the Bible](#reading-the-bible): `text`, `verse`, `passage`, `chapter`
- [Verses and words](#verses-and-words): `Verse`, `Word`
- [Books and translations](#books-and-translations): `books`, `book`, `translations`, `parse_ref`, `ref_label`
- [Dictionary and concordance](#dictionary-and-concordance): `lexicon`, `lexicon_all`, `concordance`, `lookup`, `describe_grammar`
- [Search](#search): `search`, `Hit`, `fold`
- [Parsha: `aleftav.parsha`](#parsha-aleftavparsha)
- [Extra-biblical reading: `aleftav.extra`](#extra-biblical-reading-aleftavextra)
- [Psalms for today: `aleftav.tehillim`](#psalms-for-today-aleftavtehillim)
- [Errors](#errors)
- [Where the data comes from at run time](#where-the-data-comes-from-at-run-time)
- [Recipes](#recipes)

---

## Getting started

```bash
pip install aleftav
```

```python
>>> import aleftav
>>> aleftav.text("John 3:16", "KJV")
'For God so loved the world, that he gave his only begotten Son, that whosoever believeth in him should not perish, but have everlasting life.'

>>> v = aleftav.verse("Gen 1:1")
>>> v.original
'בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים אֵ֥ת הַשָּׁמַ֖יִם וְאֵ֥ת הָאָֽרֶץ׃'
>>> v.transliteration
"bereshit bara' 'Elohim 'et hashamayim ve'et ha'aretz"
>>> [(w.reading, w.gloss) for w in v.words][:3]
[('bereshit', 'in beginning'), ("bara'", 'he created'), ("'elohim", 'God')]
```

Data loads lazily: nothing is read until you ask for it, and files already read are cached.

---

## References: how to name a passage

Every function that takes a reference accepts the forms people usually write:

| You write | Means |
|---|---|
| `"John 3:16"`, `"Jn 3:16"`, `"jhn 3.16"` | one verse |
| `"Ps 23"`, `"Psalm 23"` | a whole chapter |
| `"1 Cor 13:4-7"`, `"I Corinthians 13:4-7"`, `"First Corinthians 13:4-7"` | a range of verses in one chapter |
| `"Gen 1:31-2:3"` | a range across chapters |
| `"Gen 1-3"` | several whole chapters |
| `"Jude 5"`, `"Obadiah 3"` | one-chapter books: the number is the verse |

Books can be given by name (`"Song of Songs"`), by the three-letter id (`"Sng"`), by common abbreviations
(`"Matt"`, `"1 Kgs"`, `"Phil"`, `"Rev"`), or by any unambiguous start of the name (`"Deut"`, `"Eccles"`).

Internally a verse is identified by a **ref string** `"Book.chapter.verse"` using the three-letter book id:
`"Jhn.3.16"`, `"Gen.1.1"`, `"Psa.3.0"`. Chapters are `"Jhn.3"`.

**Verse numbers** follow the English (KJV-style) numbering. Where Hebrew Bibles number a verse
differently, `Verse.hebrew_number` gives the Hebrew number. **Psalm titles** are verse `0`.

---

## Reading the Bible

### `aleftav.text(ref, translation="BSB") -> str`

English text of a reference, verses joined by spaces.

```python
>>> aleftav.text("Ps 23:1", "KJV")             # the KJV text puts the psalm title in verse 1
'A Psalm of David. The Lord is my shepherd; I shall not want.'
>>> aleftav.text("Gen 1:1-2", "YLT")[:80]
"In the beginning of God's preparing the heavens and the earth-- the earth hath ex"
```

`translation` is `"BSB"` (Berean Standard Bible), `"KJV"` or `"YLT"` (Young's Literal Translation).

### `aleftav.verse(ref) -> Verse`

One verse. If `ref` is a range, the first verse is returned.

```python
>>> v = aleftav.verse("John 1:1")
>>> v.label
'John 1:1'
>>> v.transliteration
'en archē ēn ho logos kai ho logos ēn pros ton theon kai theos ēn ho logos'
```

### `aleftav.passage(ref) -> list[Verse]`

Every verse in a reference.

```python
>>> [v.label for v in aleftav.passage("Gen 1:31-2:3")]
['Genesis 1:31', 'Genesis 2:1', 'Genesis 2:2', 'Genesis 2:3']
```

### `aleftav.chapter(book, number) -> list[Verse]`

Every verse of one chapter. `book` is anything `aleftav.book()` accepts.

```python
>>> len(aleftav.chapter("Psalms", 119))
176
>>> aleftav.chapter("Ps", 3)[0].verse          # Psalm 3 starts with its title
0
```

---

## Verses and words

### `class Verse`

| Field / property | Type | Meaning |
|---|---|---|
| `book` | `str` | Book id, e.g. `"Gen"` |
| `chapter` | `int` | Chapter number |
| `verse` | `int` | Verse number; `0` is a psalm's title |
| `words` | `list[Word]` | The Hebrew/Aramaic or Greek words, in order |
| `translations` | `dict[str, str]` | `{"BSB": ..., "KJV": ..., "YLT": ...}` |
| `hebrew_number` | `str` | `"3.1"` when the Hebrew Bible numbers this verse differently (here Joel 2:28 = Hebrew 3:1); otherwise `""` |
| `ref` | `str` | `"Gen.1.1"` |
| `label` | `str` | `"Genesis 1:1"`; titles read `"Psalms 3, title"` |
| `original` | `str` | The original-language text, with Hebrew words joined by a maqaf (־) kept together |
| `transliteration` | `str` | The whole verse in English letters, the same line the website shows when **Transliteration** is on |
| `text(translation="BSB")` | `str` | One translation's text, or `""` |

```python
>>> v = aleftav.verse("Mal 4:5")
>>> v.hebrew_number
'3.23'
```

### `class Word`

One word as written in the verse.

| Field / property | Type | Meaning |
|---|---|---|
| `i` | `int` | Position in the verse, from 1 |
| `text` | `str` | As written: Hebrew with vowel points and cantillation marks; Greek with accents |
| `translit` | `str` | STEP-style transliteration: syllables split by dots, the stressed Hebrew syllable capitalised (`"ba.Ra'"`) |
| `reading` | `str` | The same, for reading aloud: no dots; Hebrew in lower case, with **names of God capitalized** (`"bara'"`, `"YHWH"`, `"la-YHWH"`, `"'Elohim"`, `"Theos"`; see below) |
| `gloss` | `str` | English meaning **in this verse** (`"he created"`) |
| `sense` | `str` | The dictionary meaning of the main word (`"to create"`) |
| `strong` | `str` | Extended Strong's number (`"H1254A"`, `"G3056"`); the trailing letter picks one sense or person |
| `grammar` | `str` | Morphology code (`"HVqp3ms"`, `"N-NSM"`); see `describe_grammar()` |
| `lang` | `str` | `"Hebrew"`, `"Aramaic"` or `"Greek"` |
| `parts` | `list[dict]` | Hebrew prefixes and suffixes (`{"text": "בְּ", "gloss": "in", "strong": "H9003", ...}`), or the parts of a Greek crasis word |
| `editions` | `str` | Greek only: the printed editions that include the word, e.g. `"NA28+NA27+Tyn+SBL+WH+Treg+TR+Byz"` |
| `lexicon()` | `dict \| None` | Shortcut for `aleftav.lexicon(word.strong)` |

```python
>>> w = aleftav.verse("Gen 1:1").words[1]
>>> w.text, w.reading, w.gloss, w.strong, w.lang
('בָּרָ֣א', "bara'", 'he created', 'H1254A', 'Hebrew')
>>> aleftav.describe_grammar(w.grammar)
'Function=Verb ; Stem=Qal (hence Action=Simple; Voice=Active); Form=Perfect (hence Tense=Past/present; Mood=Indicative); Person=Third; Gender=Masculine; Number=Singular'
```

A word that is read but not written (a few *Qere* places in the Hebrew) has `text == "[ ]"`.

**Names of God in `reading` and `Verse.transliteration`.**

- The Name (יהוה, `H3068`/`H3069`) is written **YHWH**, and *Yah* (`H3050`) **YAH**.
- Other names are capitalized only where the word refers to God. The test is the word's gloss, which
  STEPBible writes as "God", "Lord", "Spirit", "Father" for God and as "gods", "lord", "spirit" otherwise.
  The names covered are:
  - Hebrew and Aramaic: Elohim, Eloah, Elah, El, Elyon, Adonai and Adon, Shaddai, and Tzeva'ot after the Name;
  - Greek: Theos, Kyrios, Pneuma, Patēr, Christos and Iēsous.
- *Bene ha-'elohim* ("sons of God", Genesis 6:2, Job 1:6) stays lower case.
- `Word.translit` keeps STEPBible's original spelling.
- **In English text from the lexicon** (`Word.gloss`, `Word.sense`, word parts, `concordance()`,
  `lexicon()`, `lookup()`), the Name is shown as **LORD**, the way English Bibles print it. The Name
  written in transliteration inside definitions is shown as YHWH. `aleftav.respect_text(s)` applies the
  same rule to any text.
- **The translations** (`Verse.translations`, `text()`, `search()`) are left exactly as published.

```python
>>> aleftav.verse("Deu 6:4").transliteration
"shema' yisra'el YHWH 'Eloheinu YHWH 'echad"
>>> aleftav.verse("Ps 29:1").transliteration
"havu la-YHWH benei 'elim havu la-YHWH kavod va'oz"
>>> aleftav.respectful_reading("H0430G", "'E.lo.Him", "God")
"'Elohim"
```

---

## Books and translations

### `aleftav.books() -> list[Book]`

All 66 books, Genesis to Revelation.

### `aleftav.book(name) -> Book`

One book, by name, id or abbreviation. Raises `KeyError` if nothing matches.

```python
>>> aleftav.book("1 Cor")
Book(id='1Co', name='1 Corinthians', testament='NT', lang='grc', chapters=[1, 2, ..., 16])
```

`class Book` fields: `id`, `name`, `testament` (`"OT"`/`"NT"`), `lang` (`"hbo"` for Hebrew/Aramaic,
`"grc"` for Greek), `chapters` (`list[int]`).

### `aleftav.translations() -> list[dict]`

```python
>>> [(t["id"], t["name"]) for t in aleftav.translations()]
[('BSB', 'Berean Standard Bible'), ('KJV', 'King James Version'), ('YLT', "Young's Literal Translation (1898)")]
```

Each also has `license`, `lang` and `langName`.

### `aleftav.parse_ref(ref) -> tuple`

`(book_id, chapter1, verse1, chapter2, verse2)`. Verses are `None` when the reference names whole chapters.

```python
>>> aleftav.parse_ref("Gen 1:31-2:3")
('Gen', 1, 31, 2, 3)
>>> aleftav.parse_ref("Ps 23")
('Psa', 23, None, 23, None)
>>> aleftav.parse_ref("Jude 5")
('Jud', 1, 5, 1, 5)
```

### `aleftav.ref_label(ref) -> str`

```python
>>> aleftav.ref_label("Jhn.3.16"), aleftav.ref_label("Psa.3.0")
('John 3:16', 'Psalms 3, title')
```

---

## Dictionary and concordance

Strong's numbers can be written loosely: `"h430"`, `"H0430"`, `"H430G"` and `"G3056"` all work.
Aleftav uses STEPBible's **extended** Strong's numbers, where a trailing letter separates senses or
people that share one classic number (`H0430G` "God", `H0430H` in a compound name, and so on).

### `aleftav.lexicon(strong) -> dict | None`

The dictionary entry. If you give a plain number, you get its first sense.

```python
>>> e = aleftav.lexicon("H7225")
>>> e["lemma"], e["translit"], e["gloss"], e["lang"]
('רֵאשִׁית', 're.shit', 'first: beginning', 'Hebrew')
>>> [s["gloss"] for s in e["senses"]]
['first: beginning', 'first: best']
```

Keys: `id`, `estrong`, `lemma`, `translit`, `gloss`, `lang`, `morph`, `def` (the full definition as HTML,
from Brown-Driver-Briggs for Hebrew or Abbott-Smith for Greek, with STEPBible's additions), `senses`.

### `aleftav.lexicon_all(strong) -> list[dict]`

Every entry under a number, one per sense letter.

```python
>>> [x["id"] for x in aleftav.lexicon_all("H0430")]
['H0430G', 'H0430H', 'H0430I']
```

### `aleftav.concordance(strong) -> list[tuple[str, int, str]]`

Every place a word occurs: `(ref, word position, gloss there)`. A plain number covers all its senses.

```python
>>> aleftav.concordance("H7225")[:3]
[('Gen.1.1', 1, 'in beginning'), ('Gen.10.10', 2, '[the] beginning of'), ('Gen.49.3', 5, 'and [the] beginning of')]
>>> len(aleftav.concordance("G3056"))
332
```

To get the verse: `aleftav.verse(ref).words[position - 1]`.

### `aleftav.lookup(word) -> list[dict]`

Find dictionary words from a Hebrew or Greek spelling (accents and vowel points optional), a
transliteration, or a Strong's number.

```python
>>> [(x["lemma"], x["gloss"], x["count"]) for x in aleftav.lookup("ruach")]
[('רִיחַ', 'to smell', 11), ('רוּחַ', 'spirit', 216), ('רוּחַ', 'spirit: breath', 145), ...]
>>> aleftav.lookup("λογος")[0]["strong"]
'G3056'
```

Each result: `id`, `lemma`, `translit`, `gloss`, `strong`, `count` (occurrences), `first` (ref of the first one).

### `aleftav.describe_grammar(code) -> str`

A morphology code in plain words. Hebrew codes with several parts (`"HR/Ncfsa"`) are described part by part,
separated by `" | "`.

```python
>>> aleftav.describe_grammar("N-DSF")
'Function=Noun; Case=Dative; Number=Singular; Gender=Feminine'
```

---

## Search

### `aleftav.search(query, translations=None, limit=None) -> list[Hit]`

Verses whose text contains **every word** of the query as whole words, in any order. Wrap the query in
double quotes for an exact phrase. Case and punctuation are ignored. Searches all three translations
unless you pass a list.

```python
>>> hits = aleftav.search('"living water"', translations=["KJV"])
>>> [h.label for h in hits]
['John 4:10', 'John 4:11', 'John 7:38']
>>> len(aleftav.search("faith hope love"))       # verses with all three words, across BSB, KJV and YLT
9
```

### `class Hit`

`ref`, `translation`, `text`, and the property `label` (`"John 4:10"`).

To search the **Hebrew or Greek**, use `lookup()` to find the word, then `concordance()` for every place
it occurs.

### `aleftav.fold(s) -> str`

The normalisation search uses: lower case, accents and vowel points removed, punctuation removed.

```python
>>> aleftav.fold("Λόγος"), aleftav.fold("רוּחַ")
('λογος', 'רוח')
```

---

## Parsha: `aleftav.parsha`

Weekly Torah portions from Hebcal.com, in the **annual** cycle and the **triennial** cycle (the Rabbinical
Assembly's system), including the special readings of Sabbaths such as Rosh Chodesh, Shekalim and
Chanukah. The schedule covers 2025–2036, for the Diaspora and for Israel. Verse ranges are in English
numbering, so they work directly with `aleftav.passage()`.

### `parsha.this_week(date=None, israel=False) -> Week | None`

The portion for the coming Shabbat, or for `date` if it is a Shabbat. `date` can be a `datetime.date` or
an ISO string. Returns `None` after the end of the schedule.

```python
>>> wk = parsha.this_week("2026-12-22")
>>> wk.date, wk.name, wk.portion.summary
('2026-12-26', 'Vayechi', 'Genesis 47:28-50:26')
```

### `parsha.portion(name) -> Portion`

By name, ignoring case, spaces and hyphens: `"Lech Lecha"`, `"lech-lecha"`. Combined portions have their own
entries: `"Vayakhel-Pekudei"`.

### `parsha.portions() -> list[Portion]`

All portions in order, including the combined ones.

### `parsha.schedule(israel=False) -> list[Week]`

Every Shabbat reading in the schedule.

### `class Week`

`date` (ISO string), `name`, `portion`, and `special`: a `Special`, or `None` on an ordinary Sabbath.

### `class Special`

The readings of a special Sabbath, which replace the usual ones: `haftarah_why` ("Shabbat Rosh Chodesh"),
`haftarah` (references), `maftir_why`, `maftir` (a reference, or `""`).

```python
>>> parsha.this_week("2027-01-05").special
Special(haftarah_why='Shabbat Rosh Chodesh', haftarah=['Isa 66:1-24'], maftir_why='Shabbat Rosh Chodesh', maftir='Num 28:9-15')
```

### The triennial cycle

The triennial cycle reads one third of each portion a year, so the whole Torah is read over three years.

#### `parsha.triennial(date=None, israel=False) -> TriennialWeek | None`

The triennial reading for the coming Shabbat, or for `date` if it is a Shabbat.

```python
>>> t = parsha.triennial("2026-12-22")
>>> t.name, t.year, t.refs()[:2]
('Vayechi', 2, ['Gen 49:1-4', 'Gen 49:5-7'])
```

#### `parsha.triennial_schedule(israel=False) -> list[TriennialWeek]`

Every Shabbat from 2025 to 2036. `parsha.has_triennial()` says whether the installed data includes it
(it needs `aleftav-parsha` 2026.12.1 or newer).

#### `class TriennialWeek`

| Field / method | Meaning |
|---|---|
| `date`, `name`, `portion` | As in `Week` |
| `year` | 1, 2 or 3: the year of the three-year cycle |
| `aliyot` | The seven aliyot, as references |
| `maftir`, `maftir_why` | The maftir, and the reason when a special Sabbath replaces it |
| `haftarah`, `haftarah_why` | The haftarah; when empty, read the portion's usual one (`portion.haftarah`) |
| `refs()` | The aliyot, ready for `aleftav.passage()` |

### A verse for today

Each day of the week reads one aliyah of the coming Shabbat's portion: Sunday the first through Shabbat the
seventh. One verse has been chosen in every aliyah of the annual cycle (`scripts/build_daily.py`).

#### `parsha.today(date=None, israel=False, triennial_cycle=False) -> Today | None`

```python
>>> t = parsha.today("2026-12-24")
>>> t.weekday, t.aliyah, t.week.name, t.reading, t.verse
('Thursday', 5, 'Vayechi', 'Gen 49:19-26', 'Gen 49:25')
```

`Today` has `date`, `weekday` ("Sunday" … "Shabbat"), `aliyah` (1–7), `week` (the coming Shabbat's `Week`),
`reading` (today's aliyah), `verse` (both usable with `aleftav.passage()`) and `triennial_year`. With
`triennial_cycle=True`, today's aliyah comes from the triennial reading, and the verse is one of the chosen
verses inside it (or inside that week's reading).

#### `parsha.verse_for_today(date=None, israel=False, triennial_cycle=False) -> list[Verse]`

The verse itself, as `Verse` objects.

### `class Portion`

| Field / method | Meaning |
|---|---|
| `name`, `hebrew` | `"Bereshit"`, `"בְּרֵאשִׁית"` |
| `number` | 1–54 in the annual cycle |
| `parts` | The single portions that make up a combined one |
| `summary` | `"Genesis 1:1-6:8"` |
| `aliyot` | `[{"n": 1, "r": ["Gen", 1, 1, 2, 3]}, ...]`; `r` is `[book, chapter1, verse1, chapter2, verse2]` |
| `maftir` | The maftir range, in the same form |
| `haftarah`, `haftarah_sephardic` | Haftarah readings (Sephardic is the same as Ashkenazi unless it differs) |
| `ranges()` | The aliyot ranges as lists |
| `refs()` | The aliyot as reference strings, ready for `aleftav.passage()` |

```python
>>> p = parsha.portion("Vayechi")
>>> p.refs()[:2]
['Gen 47:28-48:9', 'Gen 48:10-16']
>>> for v in aleftav.passage(p.refs()[0])[:1]:
...     print(v.label, v.transliteration)
```

### `parsha.attribution() -> dict`

The credit line for the schedule (Hebcal.com, CC BY 4.0).

---

## Extra-biblical reading: `aleftav.extra`

> **Not part of the Bible.** 1 Enoch, Jubilees, Jasher and 1–4 Maccabees are included as historical and
> background reading. They're kept apart from Scripture: separate module, separate data package, and
> `extra.NOTICE` to show with them.

```python
>>> extra.NOTICE
'Extra-biblical reading. Not part of the Bible; included as historical and background reading, kept separate from Scripture.'
```

### Books

| id | Book | Chapters | English | Greek |
|---|---|---|---|---|
| `1En` | 1 Enoch | 107 (no 44) | `CHA` R. H. Charles | — |
| `Jub` | Jubilees | 50 | `CHA` R. H. Charles | — |
| `Jsr` | Jasher (Sefer haYashar) | 91 | `JSH` 1840 translation | — |
| `1Ma` | 1 Maccabees | 16 | `KJV` Apocrypha, `BRE` Brenton | Swete |
| `2Ma` | 2 Maccabees | 15 | `KJV`, `BRE` | Swete |
| `3Ma` | 3 Maccabees | 7 | `BRE` | Swete |
| `4Ma` | 4 Maccabees | 18 | `BRE` | Swete |

### `extra.books() -> list[ExtraBook]` / `extra.book(name) -> ExtraBook`

`book()` accepts ids and names: `"1Ma"`, `"1 Maccabees"`, `"1 Macc"`, `"Enoch"`, `"Jubilees"`, `"Jasher"`.

`class ExtraBook`: `id`, `name`, `chapters`, `about` (a short neutral background note), `translations`
(list of `{"id", "name", "license"}`), `greek` (`True` for 1–4 Maccabees).

### `extra.chapter(book, number) -> list[ExtraVerse]` / `extra.passage(ref) -> list[ExtraVerse]`

```python
>>> v = extra.passage("1 Maccabees 4:59")[0]
>>> v.label, list(v.texts)
('1 Maccabees 4:59', ['KJV', 'BRE'])
>>> v.greek[:39]
'καὶ ἔστησεν Ἰούδας καὶ οἱ ἀδελφοὶ αὐτοῦ'
```

`passage()` takes `"Book chapter"`, `"Book chapter:verse"` or `"Book chapter:verse-verse"`.

`class ExtraVerse`: `book`, `chapter`, `verse`, `texts` (`{source id: English text}`), `greek` (`""` when
there is none), and the properties `ref` (`"1Ma.4.59"`) and `label`.

### Word index

Every English word in every book, and for 1–4 Maccabees every Greek word form, with each verse it is in.

#### `extra.occurrences(word, book=None) -> list[str]`

Refs for a word, in one book or in all of them. Greek is detected automatically; accents are optional.

```python
>>> extra.occurrences("Judas", book="1Ma")[:3]
['1Ma.2.4', '1Ma.2.66', '1Ma.3.1']
>>> extra.occurrences("Ἰούδας", book="1Ma")[:3]
['1Ma.2.4', '1Ma.2.66', '1Ma.3.1']
>>> len(extra.occurrences("Watchers", book="1 Enoch"))
14
```

English words are matched whole and without case; a possessive `'s` is dropped (`Judas's` counts as
`judas`). Greek is matched by **form** (`Ἰούδας`, `Ἰούδα` and `Ἰούδαν` are separate entries).

#### `extra.word_index(book, lang="en") -> dict[str, IndexEntry]`

The whole index for a book. `lang` is `"en"` or `"grc"` (Maccabees only). Keys are folded forms.

```python
>>> e = extra.word_index("1Ma", "grc")["ιουδας"]
>>> e.display, e.count, e.refs[:3], e.strongs[:2]
('Ἰούδας', 57, ['2:4', '2:66', '3:1'], ['G2455G', 'G2455H'])
```

`class IndexEntry`: `key`, `display` (the usual spelling), `refs` (`"chapter:verse"` strings, one per
verse), `count`, `strongs`. For Greek, `strongs` lists New Testament dictionary words spelled the same
way. That match is **by spelling only**, so check the context; use `aleftav.lexicon()` on one of them for a
meaning.

#### `extra.top_words(book, lang="en", n=50) -> list[IndexEntry]`

The most frequent words. Small words like *the* and *and* are included, so filter them if you need to.

### `extra.search(query, books_=None) -> list[tuple[str, str, str]]`

English text search: `(ref, source id, text)`. Accents and case are ignored.

```python
>>> extra.search("Watchers", ["1 Enoch"])[0][:2]
('1En.1.5', 'CHA')
```

### Connections to the Bible

#### `extra.bible_links(book=None, chapter=None, verse=None) -> list[BibleLink]`

Where these books quote, retell or recall the Bible, and where the Bible quotes or refers to them. The
links go one way: from the extra reading to the Bible. Nothing in the Bible functions links back.

```python
>>> l = extra.bible_links("1En", 1, 9)[0]
>>> l.phrase, l.bible, l.note
('quoted in', ['Jud 1:14-15'], 'Jude 14–15 quotes this verse, introducing it as the prophecy of Enoch, “the seventh from Adam”.')
>>> [l.bible for l in extra.bible_links("1Ma", 4, 59)]
[['Jhn 10:22']]
```

`class BibleLink` fields:

| Field | Meaning |
|---|---|
| `passage` | The extra-reading passage, e.g. `"1 Maccabees 4:36-59"`, or `"Jubilees 18"` for a whole chapter |
| `kind` | `quoted`, `quotes`, `retells`, `names`, `parallel` or `background` |
| `phrase` | How it reads: "quoted in", "quotes", "retells", "recalls", "parallels", "background to" |
| `bible` | Bible references, usable with `aleftav.passage()` |
| `note` | A short explanation |
| `span` | `(book id, chapter1, verse1, chapter2, verse2)`; the verses are `None` for whole chapters |

### People and places

#### `extra.names(book, kind=None) -> list[Name]`

Every person, place, people and angel named in a book, alphabetically. `kind` filters: `"person"`,
`"place"`, `"people"`, `"angel"` or `"other"`.

#### `extra.name(book, name) -> Name`

```python
>>> n = extra.name("1Ma", "Judas")
>>> n.kind_label, len(n.refs), n.note[:40]
('Person', 88, 'Judas Maccabeus, the third son of Mattath')
>>> j = extra.name("Jub", "Jacob")
>>> j.same, j.bible[0].description
(True, 'Patriarch, son of Isaac, father of twelve tribes')
```

Accents are optional: `extra.name("1En", "Azazel")` finds Charles's *Azâzêl*.

`class Name` fields:

| Field | Meaning |
|---|---|
| `name`, `book` | The name as the text spells it, and the book id |
| `kind`, `kind_label` | `person`, `place`, `person+place`, `people`, `angel` or `other`, and how it reads |
| `refs` | Every verse it is in, usable with `extra.passage()` |
| `note` | A description, where one has been written |
| `bible` | `BibleNamesake` entries: `name`, `kind`, `description`, `first` (usable with `aleftav.passage()`), `verses` |
| `same` | `True` when `bible` is this same person or place; `False` when they are only namesakes in the Bible |

Bible people and places come from STEPBible's TIPNR (CC BY 4.0). The index is built by
`scripts/build_xnames.py`.

### `extra.attribution() -> list[dict]`

Credits and licenses for every extra-reading source.

---

## Psalms for today: `aleftav.tehillim`

The whole book of Psalms is read each Hebrew month, a portion a day, in the traditional division (the same
in Ashkenazi and Sephardi prayer books): 1–9 on the 1st, 10–17 on the 2nd … Psalm 119 over the 25th and
26th … 145–150 on the 30th. At the end of a 29-day month, the 29th and 30th are read together.

```python
>>> from aleftav import tehillim
>>> t = tehillim.today("2026-12-28")
>>> t.hebrew_date.label, t.label, t.refs
('18 Tevet 5787', 'Psalms 88–89', ['Psa 88', 'Psa 89'])
>>> tehillim.hebrew_date("2026-09-12").label
'1 Tishrei 5787'
```

`tehillim.today(date=None)` returns `Psalms`: `hebrew_date`, `days` (`[18]`, or `[29, 30]`), `refs` (usable
with `aleftav.passage()`) and `label`. `tehillim.hebrew_date(date=None)` returns `HebrewDate`: `year`,
`month` (1 Nisan … 7 Tishrei … 12 Adar, 13 Adar II), `day`, `month_name`, `days_in_month` and `label`.
The date changes at midnight; the Hebrew day really begins at sunset the evening before.

## Errors

| Exception | When |
|---|---|
| `KeyError` | Unknown book (`"No book called 'Hezekiah'"`), portion, or extra-reading book or chapter |
| `ValueError` | A reference that can't be read, a chapter the book doesn't have, or something that isn't a Strong's number |
| `aleftav.DataNotInstalled` | A data package is missing; the message says what to `pip install` (it is a `RuntimeError`) |

---

## Where the data comes from at run time

Aleftav looks for its data in this order, and uses the first place that has each file:

1. The folder in the environment variable `ALEFTAV_DATA`, if set.
2. `./data` next to `src/` when running from a source checkout.
3. The installed packages `aleftav-bible`, `aleftav-parsha` and `aleftav-extra`.

```bash
ALEFTAV_DATA=~/my-aleftav-build python -c "import aleftav; print(aleftav.text('Gen 1:1'))"
```

Each section works on its own: without `aleftav-extra` installed, the Bible and parsha still work, and
`aleftav.extra` raises `DataNotInstalled`.

---

## Recipes

**Print a passage with transliteration under each verse**

```python
for v in aleftav.passage("Num 6:24-26"):
    print(v.label)
    print("  ", v.original)
    print("  ", v.transliteration)
    print("  ", v.text("KJV"))
```

**Every English rendering of a Hebrew word, with counts**

Glosses are the phrase used in each verse, so they include small words like "his" or "your".

```python
from collections import Counter
print(Counter(g.strip(",.;:") for _, _, g in aleftav.concordance("H2617")).most_common(3))   # chesed
# [('covenant loyalty his', 54), ('covenant loyalty', 44), ('covenant loyalty your', 32)]
```

**This week's portion, aliyah by aliyah**

```python
wk = parsha.this_week()
for n, ref in enumerate(wk.portion.refs(), 1):
    verses = aleftav.passage(ref)
    print(f"Aliyah {n}: {ref} ({len(verses)} verses)")
```

**Which extra-reading books mention a name, and how often**

```python
for b in extra.books():
    n = len(extra.occurrences("Michael", book=b.id))
    if n:
        print(b.name, n)
```

**Export a chapter to JSON**

```python
import json, dataclasses
rows = [dict(ref=v.ref, translit=v.transliteration, kjv=v.text("KJV"),
             words=[dict(text=w.text, reading=w.reading, gloss=w.gloss, strong=w.strong) for w in v.words])
        for v in aleftav.chapter("Ps", 23)]
json.dump(rows, open("psalm23.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
```
