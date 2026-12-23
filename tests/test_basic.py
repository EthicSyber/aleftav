"""Quick checks against the built data:  python3 -m pytest tests  (or just run this file)."""
import aleftav
from aleftav import extra, parsha


def test_verse_and_translit():
    v = aleftav.verse("Gen 1:1")
    assert v.text("KJV") == "In the beginning God created the heaven and the earth."
    assert v.transliteration.startswith("bereshit bara'")
    assert v.words[0].strong == "H7225G"


def test_ranges_and_numbering():
    assert len(aleftav.passage("Gen 1:31-2:3")) == 4
    assert aleftav.verse("Mal 4:5").hebrew_number == "3.23"
    assert aleftav.parse_ref("Jude 5")[:3] == ("Jud", 1, 5)


def test_lexicon_concordance_search():
    assert aleftav.fold(aleftav.lexicon("G3056")["lemma"]) == "λογος"
    assert len(aleftav.concordance("G3056")) > 300
    assert any(h.ref == "Jhn.4.10" for h in aleftav.search("living water"))


def test_extra_index():
    assert "1Ma.4.59" in extra.occurrences("Judas", book="1Ma")
    assert extra.word_index("1Ma", "grc")["ιουδας"].count > 50
    assert "1En.1.9" in extra.occurrences("ungodly", book="1 Enoch")


def test_parsha():
    assert parsha.this_week("2026-12-22").name == "Vayechi"
    assert parsha.portion("lech lecha").summary.startswith("Genesis 12")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
