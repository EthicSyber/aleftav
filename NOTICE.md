# Aleftav: sources, credits and licenses

Aleftav is made of three kinds of material, each under its own license. Every piece is either in the
public domain or under an open license that allows sharing, including on a public website, as long as
the credit below is kept. A website built from Aleftav must show these credits. The app already shows
them at the foot of every page.

## Code: MIT

The Python package `aleftav` and the web app in `src/aleftav/web` (HTML, CSS, JavaScript) are under the
MIT License. See `LICENSE`.

## Fonts: SIL Open Font License 1.1

Bundled in `src/aleftav/web/fonts`, each with its license file:

- Gentium Plus: SIL International
- Inter: The Inter Project Authors
- Noto Serif Hebrew: The Noto Project Authors
- Source Serif 4: Adobe (packaged by Fontsource)

## Bible data (package `aleftav-bible`): CC BY 4.0, with public-domain translations

| What | From | License |
|---|---|---|
| Hebrew and Aramaic Old Testament with word-by-word tagging (TAHOT), Greek New Testament with tagging (TAGNT), Hebrew and Greek lexicons (TBESH, TBESG), morphology codes (TEHMC, TEGMC) | STEPBible.org, based on work at Tyndale House, Cambridge. https://github.com/STEPBible/STEPBible-Data | CC BY 4.0. https://creativecommons.org/licenses/by/4.0/ |
| The Bible's people and places (TIPNR: Translators Individualised Proper Names with all References), used in the people and places index of the extra-biblical books (`src/aleftav/web/xnames.json`, in the `aleftav` package) | STEPBible.org, based on work at Tyndale House, Cambridge. https://github.com/STEPBible/STEPBible-Data | CC BY 4.0. https://creativecommons.org/licenses/by/4.0/ |
| Berean Standard Bible (BSB) | Berean Bible / Bible Hub, via scrollmapper/bible_databases | Public domain (dedicated April 2023) |
| King James Version (KJV) | via scrollmapper/bible_databases | Public domain (outside the UK, where it is under Crown patent) |
| Young's Literal Translation (1898) | via scrollmapper/bible_databases | Public domain |

Changes to the STEPBible data: converted to JSON, split into files by chapter and by Strong's number,
verse numbers aligned to English numbering (Hebrew numbering kept alongside), and a concordance,
word-form index and lemma index derived from it. From TIPNR, only each person's or place's name, short
description, first reference and number of references are used, matched to the names in the
extra-biblical books (some descriptions are written by hand for Aleftav). The STEPBible lexicons are themselves built on
public-domain works (Brown-Driver-Briggs, Abbott-Smith) with STEPBible's additions.

Credit line to show: *Hebrew, Aramaic and Greek data: STEPBible.org, based on work at Tyndale House
Cambridge, CC BY 4.0.*

## Parsha data (package `aleftav-parsha`): CC BY 4.0

| What | From | License |
|---|---|---|
| Weekly Torah portions, aliyot, haftarot, special Sabbaths, and the 2025–2036 reading schedule (Diaspora and Israel), annual and triennial | Hebcal.com, generated with @hebcal/core, @hebcal/leyning and @hebcal/triennial | CC BY 4.0 |

The Hebcal libraries were used only at build time to generate the data; none of their code is included.

Credit line to show: *Torah reading schedule: Hebcal.com, CC BY 4.0.*

## Extra-biblical reading (package `aleftav-extra`): public domain and CC BY-SA 4.0

These books are **not part of the Bible**. They are included as historical and background reading
and are kept apart from Scripture everywhere in Aleftav.

| What | From | License |
|---|---|---|
| 1 Enoch and Jubilees, translated by R. H. Charles; the Book of Jasher (1840 English) | via scrollmapper/bible_databases_deuterocanonical | Public domain |
| 1–2 Maccabees, KJV Apocrypha | via scrollmapper/bible_databases | Public domain |
| 1–4 Maccabees, Brenton's English Septuagint (1851) | eBible.org | Public domain |
| 1–4 Maccabees in Greek, Swete's Septuagint | First1KGreek (Open Greek and Latin; Harvard; Leipzig). https://github.com/OpenGreekAndLatin/First1KGreek | CC BY-SA 4.0. https://creativecommons.org/licenses/by-sa/4.0/ |

Changes to the Greek: converted to JSON by verse, editorial notes removed, encoded characters
decoded, Latin look-alike letters replaced with Greek, and a word index built from it.

**Share-alike:** the Greek text of 1–4 Maccabees, and the Greek part of the word index built from it,
must stay under CC BY-SA 4.0 (or a compatible license) when shared. This applies only to that Greek
material in `aleftav-extra`. It does not affect the code, the Bible data or the parsha data.

Credit line to show: *Septuagint Greek (Swete): First1KGreek, Open Greek and Latin, CC BY-SA 4.0.*
