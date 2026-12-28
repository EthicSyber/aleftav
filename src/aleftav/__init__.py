"""Aleftav: read and study the Bible in Hebrew, Aramaic and Greek.

Aleftav (אֵת, alef-tav) is named for the first and last letters of the Hebrew alphabet.

    import aleftav

    aleftav.text("John 3:16", "KJV")              # English text
    v = aleftav.verse("Gen 1:1")
    v.original                                    # בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים ...
    v.transliteration                             # bereshit bara' 'Elohim ...
    for w in v.words: print(w.text, w.reading, w.gloss, w.strong)
    aleftav.lexicon("H7225")                      # dictionary entry
    aleftav.concordance("G3056")                  # every place a word occurs
    aleftav.search("living water")                # search the translations

    from aleftav import parsha, extra, tehillim
    parsha.this_week()                            # this week's Torah portion
    tehillim.today()                              # the Psalms for today, by the Hebrew date
    extra.occurrences("Judas", book="1Ma")        # extra-biblical reading word index (not Scripture)

Run `aleftav serve` to open the website, or `aleftav --help` for the command line.
"""
__version__ = "0.1.10"

from .bible import (  # noqa: E402
    Book, Hit, Verse, Word, book, books, chapter, concordance, describe_grammar, fold, lexicon,
    lexicon_all, lookup, parse_ref, passage, ref_label, respect_text, respectful_reading, search, text, translations, verse,
)
from ._data import DataNotInstalled  # noqa: E402
from . import parsha, extra, tehillim  # noqa: E402,F401

__all__ = [
    "Book", "Hit", "Verse", "Word", "book", "books", "chapter", "concordance", "describe_grammar", "fold",
    "lexicon", "lexicon_all", "lookup", "parse_ref", "passage", "ref_label", "respect_text", "respectful_reading", "search", "text", "translations",
    "verse", "parsha", "extra", "tehillim", "DataNotInstalled", "__version__",
]
