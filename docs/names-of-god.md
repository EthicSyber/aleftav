# The names of God

Aleftav is made to honor God, and that includes how His names are written and read. This page explains
the conventions used in the website, the command line and the Python library.

For every name and title of God in the Bible, with its meaning and the verses where it is found (El Shaddai,
YHWH Yireh, the Ancient of Days, Abba, Alpha and Omega …), see
[The names of God](https://ethicsyber.github.io/aleftav/#names) on the website. This page explains how
Aleftav writes them.

## The Name: YHWH

The Name of God, יהוה, appears about 6,800 times in the Hebrew Bible.

In the Hebrew text, the four letters carry the vowel marks of *Adonai* ("my Lord"). This is a sign from
the scribes to read the Name aloud as *Adonai* instead of pronouncing it. Where *Adonai* already stands
beside it, the Name carries the vowels of *Elohim* instead, and is read as *Elohim*.

This is why sources spell the Name differently:

- **Jehovah** or *yehovah* comes from putting the four letters together with the borrowed vowels of *Adonai*.
- **Yahweh** is a modern scholarly reconstruction of how the Name may once have been pronounced.

Neither is what the text asks a reader to say. So Aleftav:

| Where | How the Name appears |
|---|---|
| Transliteration (the line of English letters under each verse) | **YHWH**: the four letters, however a source writes the vowels |
| Word meanings, the concordance and the dictionary | **LORD**, the way English Bibles print it |
| The website's **Hear it** button | Read aloud as ***Adonai***, or *Elohim* where *Adonai* comes before it |
| The short form *Yah* (as in *hallelu-Yah*) | **YAH** |

A prefix is joined with a hyphen: *la-YHWH* ("to the LORD"), *ba-YHWH* ("in the LORD").

```text
Numbers 6:24   yevarekhkha YHWH veyishmerekha
               The LORD bless thee, and keep thee:
Psalm 150:6    kol haneshamah tehalel YAH halu-YAH
```

## Other names of God

Other names are written with a capital letter wherever they refer to God, and in lower case where the
same word means something else, such as "gods" or a human "lord". Aleftav follows STEPBible's English
meaning for each word, which writes "God", "Lord" or "Spirit" with a capital only when the word refers to God.

| Hebrew and Aramaic | | Greek | |
|---|---|---|---|
| *'Elohim*, *'Eloah*, *'Elah* | God | *Theos* | God |
| *'El*, *'El 'Elyon* | God, God Most High | *Kyrios* | Lord |
| *'Adonai* | Lord | *Patēr* | Father |
| *Shaddai* | Almighty | *Pneuma* | Spirit (the Holy Spirit) |
| *YHWH Tzeva'ot* | LORD of Hosts | *Christos*, *Iēsous* | Christ, Jesus |

```text
Deuteronomy 6:4   shema' yisra'el YHWH 'Eloheinu YHWH 'echad
John 1:1          En archē ēn ho logos kai ho logos ēn pros ton Theon kai Theos ēn ho logos
Exodus 20:3       lo' yihyeh-lekha 'elohim 'acherim 'al-panai        (other gods: lower case)
```

Where a prefix takes the place of a name's first letter, an apostrophe marks the join: *l'Elohim*,
*l'Adonai*.

*Bene ha-'elohim*, "sons of God" (Genesis 6:2, 6:4; Job 1:6), is kept in lower case.

## The translations are left as published

The Berean Standard Bible, the King James Version and Young's Literal Translation are shown exactly as
their translators published them, so they match printed copies. Young's Literal Translation writes
"Jehovah", and the King James Version has "JEHOVAH" in a few verses, such as Exodus 6:3 and Psalm 83:18.

## In the Python library

```python
>>> import aleftav
>>> aleftav.verse("Ps 23:1").transliteration
"YHWH ro'i lo' 'echsar"
>>> aleftav.verse("Ps 23:1").words[0].gloss
'LORD'
>>> aleftav.respectful_reading("H0430G", "'E.lo.Him", "God")
"'Elohim"
>>> aleftav.respect_text("praise Yahweh")
'praise LORD'
```

`Word.translit` keeps STEPBible's original spelling, for anyone who needs the source data unchanged.
See the [Python reference](python-reference.md) for details.
