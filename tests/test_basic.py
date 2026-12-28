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


def test_names_of_god():
    assert aleftav.verse("Num 6:24").transliteration == "yevarekhkha YHWH veyishmerekha"
    assert aleftav.verse("Gen 1:1").transliteration.startswith("bereshit bara' 'Elohim")
    assert "YHWH 'Eloheinu" in aleftav.verse("Deu 6:4").transliteration
    assert "la-YHWH Tzeva'ot" in aleftav.verse("1 Sam 1:3").transliteration
    assert "halu-YAH" in aleftav.verse("Ps 150:6").transliteration
    assert "ha-'Elohim" in aleftav.verse("1 Kgs 18:39").transliteration
    # lower case where the word does not name God, and for bene ha-'elohim
    assert "ha'elohim" in aleftav.verse("Gen 6:2").transliteration
    assert "benei ha'elohim" in aleftav.verse("Job 1:6").transliteration
    assert "'elohim 'acherim" in aleftav.verse("Exo 20:3").transliteration
    assert "ladoni" in aleftav.verse("Ps 110:1").transliteration
    # Greek
    assert "ton Theon kai Theos" in aleftav.verse("John 1:1").transliteration
    assert "Iēsoun" in aleftav.verse("Acts 2:36").transliteration
    # the Name in English glosses and the dictionary: LORD; translations untouched
    assert aleftav.verse("Ps 23:1").words[0].gloss == "LORD"
    assert "Yahweh" not in aleftav.lexicon("H0430")["def"] and "<i>YHWH</i>" in aleftav.lexicon("H0430")["def"]
    assert all("ahweh" not in g and "ehovah" not in g for _, _, g in aleftav.concordance("H3068"))
    assert "Jehovah" in aleftav.text("Ps 23:1", "YLT")


def test_triennial_and_special_sabbaths():
    if not parsha.has_triennial():          # needs aleftav-parsha 2026.12.1
        return
    t = parsha.triennial("2026-12-22")
    assert (t.name, t.year, t.refs()[0]) == ("Vayechi", 2, "Gen 49:1-4")
    sp = parsha.this_week("2027-01-05").special
    assert sp.haftarah == ["Isa 66:1-24"] and sp.maftir == "Num 28:9-15"
    assert parsha.triennial("2027-01-05").haftarah == ["Isa 66:1-24"]


def test_bible_links_one_way():
    assert extra.bible_links("1En", 1, 9)[0].bible == ["Jud 1:14-15"]
    assert extra.bible_links("1Ma", 4, 59)[0].bible == ["Jhn 10:22"]
    assert len(extra.bible_links()) >= 100
    # every linked Bible passage exists
    for l in extra.bible_links():
        for ref in l.bible:
            assert aleftav.passage(ref), ref


def test_verse_for_today():
    import json
    from pathlib import Path
    assert len(json.loads((Path(aleftav.__file__).parent / "web" / "daily.json").read_text())["verses"]) == 378
    t = parsha.today("2026-12-24")                       # a Thursday: the 5th aliyah of Vayechi
    assert (t.weekday, t.aliyah, t.week.name, t.reading, t.verse) == ("Thursday", 5, "Vayechi", "Gen 49:19-26", "Gen 49:25")
    assert parsha.today("2026-12-26").aliyah == 7         # Shabbat
    assert parsha.verse_for_today("2026-12-20")[0].label == "Genesis 48:3"   # Sunday
    if parsha.has_triennial():
        t3 = parsha.today("2026-12-24", triennial_cycle=True)
        assert t3.triennial_year == 2 and t3.verse.startswith("Gen 49")


def test_psalms_for_today():
    from aleftav import tehillim
    assert tehillim.hebrew_date("2026-09-12").label == "1 Tishrei 5787"      # Rosh Hashanah
    assert tehillim.hebrew_date("2026-04-02").label == "15 Nisan 5786"       # Passover
    t = tehillim.today("2026-12-28")
    assert (t.hebrew_date.label, t.label, t.refs) == ("18 Tevet 5787", "Psalms 88–89", ["Psa 88", "Psa 89"])
    # every day of a year: the whole book, once a month, with a 29-day month reading the 29th and 30th together
    import datetime as dt
    d, seen = dt.date(2027, 1, 1), set()
    while d.year == 2027:
        t = tehillim.today(d)
        assert t.refs and aleftav.passage(t.refs[0])
        if t.hebrew_date.day == 29 and t.hebrew_date.days_in_month == 29:
            assert t.days == [29, 30] and t.refs[-1] == "Psa 150"
        seen.update(t.refs)
        d += dt.timedelta(1)
    assert len({r for r in seen if ":" not in r}) == 149                      # 149 whole psalms + 119 in two parts


def test_names_of_god():
    import json
    from pathlib import Path
    d = json.loads((Path(aleftav.__file__).parent / "web" / "godnames.json").read_text(encoding="utf-8"))
    names = {n["name"]: n for n in d["names"]}
    assert len(names) >= 40
    assert names["YHWH"]["tl"] == "YHWH" and names["YHWH"]["count"][1] > 6000
    import unicodedata
    nfc = lambda t: unicodedata.normalize("NFC", t)
    assert nfc(names["El Shaddai"]["orig"]) == nfc("אֵל שַׁדַּי")
    for n in d["names"]:                                   # every verse exists
        b, c, v = n["ref"]
        assert aleftav.verse(f"{b} {c}:{v}")


def test_people_and_places():
    j = extra.name("1Ma", "Judas")
    assert j.kind == "person" and not j.bible and "Maccabeus" in j.note     # never tied to Judas Iscariot
    jer = extra.name("1Ma", "Jerusalem")
    assert jer.same and jer.bible[0].name == "Jerusalem"
    assert extra.name("1En", "azazel").name == "Azâzêl"                        # accents optional
    assert extra.name("Jub", "Jacob").same
    z = extra.name("1Ma", "Zacharias")
    assert not z.same and len(z.bible) >= 2                                   # namesakes only
    assert {"person", "place", "people"} <= {n.kind for n in extra.names("1Ma")}
    for n in extra.names("4Ma"):
        for b in n.bible:
            assert aleftav.passage(b.first), b.first


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
