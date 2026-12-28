# Using Aleftav from the command line

The `aleftav` command reads the Bible in Hebrew, Aramaic and Greek, with transliteration and meanings.
It can also show this week's Torah portion, search the extra-biblical reading, and start the website.
Everything works offline once it's installed.

**Contents**

- [Install](#install)
- [Quick tour](#quick-tour)
- [Writing references](#writing-references)
- [`aleftav serve`: the website](#aleftav-serve-the-website)
- [`aleftav read`: read a passage](#aleftav-read-read-a-passage)
- [`aleftav words`: word by word](#aleftav-words-word-by-word)
- [`aleftav word`: dictionary entry](#aleftav-word-dictionary-entry)
- [`aleftav search`: search the translations](#aleftav-search-search-the-translations)
- [`aleftav parsha`: the weekly Torah portion](#aleftav-parsha-the-weekly-torah-portion)
- [`aleftav extra`: extra-biblical reading](#aleftav-extra-extra-biblical-reading)
- [`aleftav sources`: credits and licenses](#aleftav-sources-credits-and-licenses)
- [Tips](#tips)
- [Troubleshooting](#troubleshooting)

---

## Install

You need Python 3.10 or newer. On a Mac, `python3` is already there.

**Recommended: pipx**, which keeps Aleftav in its own space and puts the `aleftav` command on your path:

```bash
brew install pipx          # macOS, once
pipx ensurepath            # once; then open a new Terminal window
pipx install aleftav
```

**Or with pip**, in a virtual environment:

```bash
python3 -m venv ~/.aleftav
~/.aleftav/bin/pip install aleftav
~/.aleftav/bin/aleftav --version
```

Installing brings in four packages: the program, plus the Bible, parsha and extra-reading data (about
35 MB to download). To update later: `pipx upgrade aleftav`, or `pip install -U aleftav`.

If the `aleftav` command isn't found, `python3 -m aleftav` does exactly the same thing.

Check it works:

```bash
aleftav --version
aleftav read "Gen 1:1" --original --translit
```

---

## Quick tour

```bash
aleftav today                                 # a verse for today from the week's Torah portion
aleftav serve                                 # open the website in your browser
aleftav read "John 1:1-5" -o -t               # Greek, transliteration, English
aleftav words "Gen 1:1"                       # each Hebrew word: sound, meaning, Strong's number
aleftav word chesed                           # what a word means, and how often it occurs
aleftav search '"living water"'               # find a phrase
aleftav parsha                                # this week's Torah portion
aleftav extra index 1Ma Judas                 # every verse in 1 Maccabees that mentions Judas
aleftav extra names 1Ma Judas                 # who Judas is, and every verse he is in
aleftav sources                               # where the texts come from
```

Every command has its own help: `aleftav read --help`.

---

## Writing references

Write references the way you normally would. Put them in quotes when they contain spaces.

| Example | Means |
|---|---|
| `"John 3:16"` `"Jn 3:16"` `"jhn 3.16"` | one verse |
| `"Ps 23"` | a whole chapter |
| `"1 Cor 13:4-7"` | verses in one chapter |
| `"Gen 1:31-2:3"` | across chapters |
| `"Gen 1-3"` | several chapters |
| `"Jude 5"` | in one-chapter books, the number is the verse |

Book names can be full (`"Song of Songs"`), abbreviated (`"Matt"`, `"1 Kgs"`, `"Phil"`, `"Deut"`), or the
three-letter ids used throughout Aleftav (`"Sng"`, `"Mat"`, `"1Ki"`).

Verse numbers follow English Bibles. Where Hebrew Bibles number a verse differently, `read --original`
shows the Hebrew number too.

---

## `aleftav serve`: the website

```bash
aleftav serve
```

```
Aleftav is running at http://localhost:8000/  (press Ctrl+C to stop)
```

Your browser opens the site. The top row has the sections, search, settings, and links to the project on GitHub and PyPI. The second row has the reading controls:

- **Bible / Parsha / Extra Reading** switch sections.
- **Parallel / Interlinear** switch between columns and word cards.
- **Transliteration** shows or hides how the Hebrew and Greek sound, under every verse. The `T` key does the same.
- **Hebrew / Greek** (the first chip before the translations) shows or hides the original-language column. With it off you can read in English only, or in English with the transliteration in its own column. The `O` key does the same.
- **BSB / KJV / YLT** choose which translations to show.
- **The search box** goes straight to a book, chapter or verse: as you type it suggests them (`ge` → Genesis,
  `jn 3 16` → John 3:16, `1st John 4`, `II Kings 2`, `Psalm 23`). Pick one, or press Enter. A word search is
  always the last suggestion.
- **Previous / Next** buttons are at the top and at the end of every chapter.
- **⚙︎ Settings** has the theme (Day, Parchment, Night, Tekhelet or Onyx), each with the verse behind its
  name (Onyx: the two onyx stones of Exodus 28:9), Hebrew vowel points and accent marks, and text size.
- Tap any Hebrew, Aramaic or Greek word to study it. Tap a verse number for notes and highlights.

| Option | Default | |
|---|---|---|
| `--port N` | `8000` | Use another port if 8000 is busy |
| `--host ADDR` | `127.0.0.1` | `0.0.0.0` lets phones and tablets on your home network open it at `http://<your computer's IP>:8000` |
| `--no-browser` | | Don't open a browser window |

Press `Ctrl+C` to stop. Notes and highlights are saved in your browser, so they're kept between visits
on the same browser and device.

---

## `aleftav read`: read a passage

```bash
aleftav read REF [--tr BSB|KJV|YLT ...] [--original | -o] [--translit | -t]
```

| Option | |
|---|---|
| `--tr X` | Translation: `BSB` (default), `KJV` or `YLT`. Repeat it to show several: `--tr KJV --tr YLT` |
| `-o`, `--original` | Show the Hebrew/Aramaic or Greek |
| `-t`, `--translit` | Show the transliteration: the verse in English letters |

```bash
$ aleftav read "Num 6:24-26" -t --tr KJV
Numbers 6:24
    yevarekhkha YHWH veyishmerekha
    The Lord bless thee, and keep thee:

Numbers 6:25
    ya'er YHWH panav 'eleikha vichuneka
    The Lord make his face shine upon thee, and be gracious unto thee:

Numbers 6:26
    yisa' YHWH panav 'eleikha veyasem lekha shalom
    The Lord lift up his countenance upon thee, and give thee peace.
```

```bash
$ aleftav read "Rev 22:13" -o -t --tr KJV
Revelation 22:13
    ἐγὼ εἰμί τὸ ἄλφα καὶ τὸ ὦ, ὁ πρῶτος καὶ ὁ ἔσχατος, ἡ ἀρχὴ καὶ τὸ τέλος.¶
    egō eimi to alpha kai to ō ho prōtos kai ho eschatos hē archē kai to telos
    I am Alpha and Omega, the beginning and the end, the first and the last.
```

With several translations, each line is labelled:

```bash
$ aleftav read "Gen 1:1" --tr KJV --tr YLT
Genesis 1:1
    KJV: In the beginning God created the heaven and the earth.
    YLT: In the beginning of God's preparing the heavens and the earth--
```

**How to read the transliteration.** It follows the STEPBible style:

- `'` stands for alef or ayin.
- `ch` is a throaty *h* (as in Bach), and `kh` is the soft *k*.
- `ē` and `ō` are long vowels.
- Words joined by a Hebrew maqaf are written with a hyphen: `'al-penei`.

**Names of God** are written with capitals:

- **The Name** (יהוה) appears as **YHWH**, and its short form *Yah* as **YAH**, all in capitals, the way
  English Bibles print LORD.
- **Other names** are capitalized where they refer to God: *'Elohim*, *'Adonai*, *'El*, *'Elyon*,
  *Shaddai*, *Tzeva'ot* after the Name, and in Greek *Theos*, *Kyrios*, *Patēr*, *Pneuma*, *Christos*
  and *Iēsous*. The same word stays lower case when it means something else ("other gods", "my lord").
- *Bene ha-'elohim* ("sons of God", Genesis 6:2, Job 1:6) is kept lower case.
- A prefix is joined with a hyphen (`la-YHWH`, `ha-'Elohim`). Where the prefix takes the place of the
  first letter, an apostrophe marks the join (`l'Elohim`, `l'Adonai`).
- In word meanings and dictionary entries, the Name is shown as **LORD**, the way English Bibles print it
  (`aleftav words "Ps 23:1"` shows `YHWH` with the meaning `LORD`).
- The translations themselves are shown exactly as their translators published them. Young's Literal
  Translation has "Jehovah", and the KJV has "JEHOVAH" in a few verses.
- On the website, the **Hear it** button reads the Name aloud as *Adonai*, as is traditional.

---

## `aleftav words`: word by word

```bash
aleftav words REF
```

Each original-language word with its transliteration, its meaning in this verse, its Strong's number
and its language.

```bash
$ aleftav words "Gen 1:1"
Genesis 1:1
  בְּרֵאשִׁ֖ית       bereshit           in beginning                 H7225G   Hebrew
  בָּרָ֣א            bara'              he created                   H1254A   Hebrew
  אֱלֹהִ֑ים          'elohim            God                          H0430G   Hebrew
  אֵ֥ת               'et                <obj.>                       H0853    Hebrew
  הַשָּׁמַ֖יִם       hashamayim         the heavens                  H8064    Hebrew
  וְאֵ֥ת             ve'et              and <obj.>                   H0853    Hebrew
  הָאָֽרֶץ׃          ha'aretz           the earth                    H0776G   Hebrew
```

`<obj.>` marks אֵת (*'et*), the untranslated word that points to the object of the verb. It's the
word the project is named for.

In Daniel and Ezra the last column shows **Aramaic** for the Aramaic passages.

---

## `aleftav word`: dictionary entry

```bash
aleftav word WORD [--full] [--refs N]
```

`WORD` can be:

- a Strong's number: `G3056`, `H430`
- Hebrew or Greek, with or without vowels and accents: `λόγος`, `λογος`, `רוח`
- a transliteration: `logos`, `ruach`, `chesed`

| Option | |
|---|---|
| `--full` | The full lexicon definition (Brown-Driver-Briggs for Hebrew, Abbott-Smith for Greek) |
| `--refs N` | List the first N places the word occurs |

```bash
$ aleftav word logos --refs 5
λόγος  logos  G3056  (Greek)
  word · 332 times, first in Matthew 5:32
  Matthew 5:32, Matthew 5:37, Matthew 7:24, Matthew 7:26, Matthew 7:28 … (+327)
```

A spelling can match more than one dictionary word, and each is listed:

```bash
$ aleftav word chesed --full
חֶ֫סֶד  chesed  H2617A  (Hebrew)
  kindness · 245 times, first in Genesis 19:19
  goodness, kindness, faithfulness

חֶ֫סֶד  chesed  H2617B  (Hebrew)
  shame · 2 times, first in Leviticus 20:17
  a reproach, shame
...
```

The letter at the end (`H2617A`, `H2617B`) is STEPBible's extended Strong's number. It separates
different words, senses or people that share one classic Strong's number.

---

## `aleftav search`: search the translations

```bash
aleftav search QUERY [--tr BSB|KJV|YLT ...] [--limit N]
```

Finds verses that contain **every word** of the query, in any order. Put the query in double quotes,
inside single quotes, to search for an **exact phrase**. Case and punctuation don't matter. Without
`--tr` it searches all three translations. `--limit` sets how many to show (default 25); the total is
always printed.

```bash
$ aleftav search "faith hope love" --limit 2
1 Corinthians 13:13 [BSB]
    And now these three remain: faith, hope, and love; but the greatest of these is love.
Colossians 1:5 [BSB]
    the faith and love proceeding from the hope stored up for you in heaven, of which you
    have already heard in the word of truth, the gospel

9 verses (showing 2)
```

```bash
aleftav search '"living water"' --tr KJV
```

To search by a **Hebrew or Greek word**, use `aleftav word ... --refs N`, or the website's search box,
which takes Hebrew, Greek, transliterations and Strong's numbers.

---

## `aleftav today`: a verse for today

Each day of the week reads one aliyah of the coming Shabbat's portion: the first on Sunday, the second on
Monday, through the seventh on Shabbat. `aleftav today` shows a verse from today's aliyah, chosen by hand
for that reading, the same one the website's home page shows. Then it shows the Psalms for today (the whole
book is read each Hebrew month, a portion a day) and this week's portion.

```bash
aleftav today [--date YYYY-MM-DD] [-o] [-t] [--tr KJV] [--israel] [--triennial]
```

```bash
$ aleftav today -t --date 2026-12-24
A verse for today · Genesis 49:25
    me-'El 'avikha veya'zereka ve'et Shadai vivarekheka birkhot shamayim me'al birkhot tehom
    rovetzet tachat birkhot shadayim varacham
    by the God of your father who helps you, and by the Almighty who blesses you, with
    blessings of the heavens above, with blessings of the depths below, with blessings of
    the breasts and womb.
    From Thursday's reading of Vayechi: the 5th aliyah, Gen 49:19-26

Psalms for today · 14 Tevet 5787: Psalms 72–76

This week's Torah portion · Vayechi  וַיְחִי  · Shabbat 2026-12-26
    Genesis 47:28-50:26
    aleftav parsha for the aliyot and haftarah
```

`-o` adds the Hebrew or Greek, `-t` the transliteration, and `--tr` chooses the translations (as in
`aleftav read`). `--israel` uses the Israel schedule, and `--triennial` takes today's aliyah from the
triennial reading.

---

## `aleftav parsha`: the weekly Torah portion

```bash
aleftav parsha [NAME] [--date YYYY-MM-DD] [--israel] [--triennial]
```

With no name, it shows the portion for the coming Shabbat. It lists the seven aliyot as references
you can pass to `aleftav read`, and the haftarah.

```bash
$ aleftav parsha
Vayechi  וַיְחִי  · Shabbat 2026-12-26
  Torah: Genesis 47:28-50:26
    1: Gen 47:28-48:9
    2: Gen 48:10-16
    3: Gen 48:17-22
    4: Gen 49:1-18
    5: Gen 49:19-26
    6: Gen 49:27-50:20
    7: Gen 50:21-26
  Haftarah: I Kings 2:1-12
```

| | |
|---|---|
| `NAME` | A portion by name: `Bereshit`, `"Lech Lecha"`, `Vayakhel-Pekudei` |
| `--date` | The portion for the Shabbat on or after that date |
| `--israel` | Use the Israel schedule. It differs from the Diaspora schedule in some weeks after festivals |
| `--triennial`, `-3` | The triennial cycle: this week's third of the portion, and which year of the three-year cycle it is |

On a **special Sabbath** (Rosh Chodesh, Shekalim, Chanukah and others), the maftir and haftarah it
replaces are shown with the reason:

```bash
$ aleftav parsha --date 2027-01-05
Vaera  וָאֵרָא  · Shabbat 2027-01-09 · Shabbat Rosh Chodesh
  Torah: Exodus 6:2-9:35
    ...
    Maftir: Num 28:9-15  (Shabbat Rosh Chodesh)
  Haftarah: Isa 66:1-24  (Shabbat Rosh Chodesh)
```

The **triennial cycle** (the Rabbinical Assembly's system, as published by Hebcal) reads one third of each
portion a year, so the whole Torah is read over three years:

```bash
$ aleftav parsha --triennial
Vayechi  וַיְחִי  · Shabbat 2026-12-26 · triennial year 2 of 3
  The whole portion: Genesis 47:28-50:26
    1: Gen 49:1-4
    ...
    7: Gen 49:22-26
    Maftir: Gen 49:22-26
  Haftarah: 1Ki 2:1-12
```

Read an aliyah straight away:

```bash
aleftav read "Gen 47:28-48:9" -o -t
```

The schedule runs from 2025 to the end of 2036 (annual cycle), from Hebcal.com. Portion boundaries are
given in English verse numbers. In a few places they start one verse off from a Hebrew Bible: for
example, Vayishlach starts at Genesis 32:3 in English, which is 32:4 in Hebrew.

---

## `aleftav extra`: extra-biblical reading

> These books are **not part of the Bible**. They're included as historical and background reading,
> and every `extra` command prints a notice saying so.

```bash
aleftav extra books
aleftav extra read REF [--greek]
aleftav extra index BOOK [WORD] [--greek]
aleftav extra search TEXT
aleftav extra links BOOK [CHAPTER]
```

The books are 1 Enoch (`1En`), Jubilees (`Jub`), Jasher (`Jsr`), and 1–4 Maccabees (`1Ma`, `2Ma`, `3Ma`,
`4Ma`). Names like `"1 Maccabees"`, `"1 Macc"`, `Enoch` and `Jasher` work too.

### `extra books`

Lists each book with its chapters and a short background note.

### `extra read`

```bash
$ aleftav extra read "1 Mac 4:59" --greek
[Extra-biblical reading. Not part of the Bible; included as historical and background reading, kept separate from Scripture.]

1 Maccabees 4:59
    καὶ ἔστησεν Ἰούδας καὶ οἱ ἀδελφοὶ αὐτοῦ καὶ πᾶσα ἐκκλησία Ἰσραήλ, ...
    KJV: Moreover Judas and his brethren with the whole congregation of Israel ordained,
    that the days of the dedication of the altar should be kept in their season ...
    BRE: ...
```

`--greek` adds Swete's Septuagint Greek, which is available for 1–4 Maccabees.

### `extra index`: the word index

This is every verse of a book that contains a word, and which other extra-reading books use it.

```bash
$ aleftav extra index 1Ma Judas
'Judas' in 1 Maccabees: 88 verses
    2:4, 2:66, 3:1, 3:11, 3:12, 3:13, 3:14, 3:16, 3:17, 3:18, 3:25, 3:26, 3:42, 3:55, 3:58,
    4:3, 4:5, ...
Also in: 2 Maccabees (45)
```

Type the word in **Greek** to search the Greek text of Maccabees. It's matched by word form, and
accents are optional:

```bash
$ aleftav extra index 1Ma Ἰούδας
'Ἰούδας' in 1 Maccabees: 57 verses
    2:4, 2:66, 3:1, ...
Also in: 2 Maccabees (16)
```

Leave out the word to see a book's most frequent words. Add `--greek` for the Greek ones:

```bash
aleftav extra index 1En
aleftav extra index 4Ma --greek
```

### `extra names`: people and places

Every person, place, people and angel named in a book, and every verse they are in:

```bash
$ aleftav extra names 1Ma Judas
Judas  · Person · in 88 verses of 1 Maccabees
    Judas Maccabeus, the third son of Mattathias, who led the revolt against Antiochus IV. Not in
    the Bible.
    2:4, 2:66, 3:1, ...
```

Without a name, it lists them all by kind. Where a name is also in the Bible, the Bible's person or place
is shown from STEPBible's index of proper names: one when the Bible has exactly one of that name (or when
it has been checked by hand), otherwise the Bible's namesakes, which are **not necessarily the same
person**. The main figures of the Maccabees who are not in the Bible (Judas, Lysias, Nicanor ...) are
described, with no namesakes, so they are never confused with people of the same name in the New
Testament.

```bash
$ aleftav extra names 1Ma Zacharias
Zacharias  · Person · in 2 verses of 1 Maccabees
  Bible namesakes (not necessarily the same):
    Zechariah (Luk 1:5): Priest, father of John the Baptist
    ...
```

### `extra links`: connections to the Bible

These are the places where a book quotes, retells or recalls the Bible, and where the Bible quotes or refers
to it. `extra read` also shows a connection under the verse where it starts.

```bash
$ aleftav extra links 1En
1 Enoch 1:2 · recalls Gen 5:21-24
    Enoch, who “walked with God” (Genesis 5:21–24).
1 Enoch 1:9 · quoted in Jud 1:14-15
    Jude 14–15 quotes this verse, introducing it as the prophecy of Enoch, “the seventh from Adam”.
...
8 connections to the Bible
```

The links go one way, from the extra reading to the Bible. The Bible commands never point to these books.

### `extra search`

A plain text search of the English. The first 30 results are printed, with the total.

```bash
aleftav extra search Watchers
```

---

## `aleftav sources`: credits and licenses

This lists every text and dataset with its source and license, plus the folders the data is loaded from.
If you share or publish anything made with Aleftav, these are the credits to keep.

---

## Tips

- **Hebrew and Greek in Terminal.** macOS Terminal and iTerm show both. In Terminal, Hebrew is printed
  in logical order. A long Hebrew line may wrap differently from a printed Bible, but the words are
  right. For comfortable reading of Hebrew, use `aleftav serve`.
- **Save to a file:** `aleftav read "Ps 119" -o -t > psalm119.txt`
- **Page through long output:** `aleftav read "Gen 1-11" -t | less`
- **Combine with other tools:** `aleftav search love --tr KJV --limit 1000 | grep -c "\[KJV\]"`
- **Use it from Python** for anything the commands don't cover. See the [Python reference](python-reference.md).

## Troubleshooting

| Problem | Fix |
|---|---|
| `command not found: aleftav` | Run `pipx ensurepath` and open a new Terminal, or use `python3 -m aleftav` |
| `The bible data is not installed` | `pip install aleftav-bible` (or reinstall `aleftav`) |
| `Address already in use` | `aleftav serve --port 8001` |
| `No book called '…'` | Check the spelling, or use the three-letter id (`Sng`, `Ezk`, `Jhn`) |
| The website shows "Couldn't load the Bible data" | Open it through `aleftav serve`, not by double-clicking `index.html` |
| Hebrew shows as boxes in Terminal | Change Terminal's font to one with Hebrew (Menlo or SF Mono both work) |

Exit codes: `0` success, `1` a reference, word or data package wasn't found, `2` wrong usage.
