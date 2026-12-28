"""Build the names and titles of God: src/aleftav/web/godnames.json.

Each entry names a verse where the name or title is found and the Strong's numbers of its words. The script
finds those words in the verse and takes the Hebrew, Aramaic or Greek and its transliteration from the text
itself (so the spelling is exactly the Leningrad Codex's or the Greek New Testament's, and the Name follows
Aleftav's rules: YHWH in the transliteration). It refuses to write anything if a name is not found where the
list says it is. The English names, meanings and notes are written here.

  python3 scripts/build_godnames.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "aleftav", "web", "godnames.json")
CANT = re.compile("[\u0591-\u05AF\u05BD\u05C0\u05C3-\u05C6]")

GROUPS = [
    ("name", "The Name", "The personal Name of God, given to Moses (Exodus 3:15). It is not pronounced: it is read "
     "as Adonai, and English Bibles print it LORD."),
    ("el", "God: El, Elohim, Eloah", "The words for God, and the names joined to them."),
    ("yhwh", "Names joined to the Name", "Names given at the places where God revealed Himself, or by the prophets."),
    ("titles", "Titles", "How the Scriptures speak of Him."),
    ("greek", "In the New Testament", "The Greek of the New Testament."),
]

# (group, name, meaning, verse, Strong's numbers of its words in order ("*" = any word; "~" before a number:
# found in the verse but not shown), note, more verses, count)
# `count`: (the word counted, [Strong's numbers]) counted throughout the Bible, for words used only of God.
NAMES = [
    ("name", "YHWH", "the LORD", "Exo 3:15", ["H3068"],
     "“This is my name for ever, and this is my memorial unto all generations.” First at Genesis 2:4.",
     ["Gen 2:4", "Exo 6:3", "Deu 6:4"], ("YHWH", ["H3068", "H3069"])),
    ("name", "Yah", "the LORD (short form)", "Exo 15:2", ["H3050"],
     "The short form of the Name, as in Hallelu-Yah, “praise the LORD”.", ["Psa 68:4", "Psa 150:6"], ("Yah", ["H3050"])),
    ("name", "Ehyeh asher Ehyeh", "I AM THAT I AM", "Exo 3:14", ["H1961", "H0834", "H1961"],
     "God's answer when Moses asks His name. Some count it among the names of God.", [], None),
    ("el", "El", "God, the Mighty One", "Num 23:19", ["H0410"],
     "The oldest word for God, found alone and in many of His names: “God is not a man, that he should lie.”",
     ["Gen 14:18", "Psa 19:1"], None),
    ("el", "Elohim", "God", "Gen 1:1", ["H0430"],
     "The usual word for God, plural in form but used with a singular verb when it means the one God.",
     ["Deu 6:4", "Psa 46:10"], None),
    ("el", "Eloah", "God", "Deu 32:15", ["H0433"], "Most often in Job.", ["Job 19:26", "Psa 18:31"], ("Eloah", ["H0433"])),
    ("el", "Elah", "God (Aramaic)", "Dan 2:20", ["H0426"],
     "The Aramaic word for God, in Ezra and Daniel: “the God of heaven”.", ["Ezr 7:12", "Dan 2:44"], None),
    ("el", "El Elyon", "God Most High", "Gen 14:22", ["H0410", "H5945"],
     "Melchizedek was “the priest of the most high God” (Genesis 14:18).", ["Gen 14:18", "Psa 78:35"], None),
    ("el", "El Shaddai", "God Almighty", "Gen 17:1", ["H0410", "H7706"],
     "How God made Himself known to Abraham, Isaac and Jacob (Exodus 6:3).", ["Gen 35:11", "Exo 6:3"], ("Shaddai", ["H7706"])),
    ("el", "El Roi", "the God who sees me", "Gen 16:13", ["H0410", "H7210"],
     "The name Hagar gave to the LORD who spoke to her in the wilderness.", [], None),
    ("el", "El Olam", "the Everlasting God", "Gen 21:33", ["H0410", "H5769"],
     "Abraham called on this name at Beersheba.", ["Isa 40:28"], None),
    ("el", "El Kanna", "a jealous God", "Exo 34:14", ["H0410", "H7067"],
     "“The LORD, whose name is Jealous, is a jealous God.”", ["Exo 20:5", "Deu 4:24"], None),
    ("el", "El Chai", "the living God", "Jos 3:10", ["H0410", "H2416"],
     "", ["Psa 42:2", "Psa 84:2"], None),
    ("el", "El Gibbor", "the Mighty God", "Isa 9:6", ["H0410", "H1368"],
     "One of the names of the child to be born.", ["Isa 10:21"], None),
    ("el", "Adonai", "Lord", "Gen 15:2", ["H0136"],
     "“My Lord”, used only of God; it is also what is read in place of the Name.", ["Psa 8:1", "Isa 6:1"], ("Adonai", ["H0136"])),
    ("yhwh", "YHWH Yireh", "the LORD will provide (will see)", "Gen 22:14", ["H3068", "H7200"],
     "The name Abraham gave the place where God provided the ram instead of Isaac.", [], None),
    ("yhwh", "YHWH Rophekha", "the LORD who heals you", "Exo 15:26", ["H0589", "H3068", "H7495"],
     "Spoken at the bitter waters of Marah.", [], None),
    ("yhwh", "YHWH Nissi", "the LORD is my banner", "Exo 17:15", ["H3068", "H5251"],
     "The name Moses gave the altar after the victory over Amalek.", [], None),
    ("yhwh", "YHWH Mekaddishkhem", "the LORD who sanctifies you", "Exo 31:13", ["H0589", "H3068", "H6942"],
     "Given with the Sabbath, “a sign between me and you”.", ["Lev 20:8"], None),
    ("yhwh", "YHWH Shalom", "the LORD is peace", "Jdg 6:24", ["H3068", "H7965"],
     "The name Gideon gave his altar at Ophrah.", [], None),
    ("yhwh", "YHWH Tzeva'ot", "the LORD of Hosts", "1Sa 1:11", ["H3068", "H6635"],
     "The LORD of the armies of heaven. First named at Shiloh (1 Samuel 1:3); here Hannah prays to Him.",
     ["1Sa 1:3", "Psa 24:10", "Isa 6:3"], None),
    ("yhwh", "YHWH Ro'i", "the LORD is my shepherd", "Psa 23:1", ["H3068", "H7462"], "", [], None),
    ("yhwh", "YHWH Tzidkenu", "the LORD our righteousness", "Jer 23:6", ["H3068", "H6664"],
     "The name of the righteous Branch of David.", ["Jer 33:16"], None),
    ("yhwh", "YHWH Shammah", "the LORD is there", "Ezk 48:35", ["H3068", "H8033"],
     "The name of the city in Ezekiel's vision, the last words of the book.", [], None),
    ("titles", "Kedosh Yisrael", "the Holy One of Israel", "Isa 1:4", ["H6918", "H3478"],
     "Isaiah's name for God, all through his book.", ["Psa 71:22", "Isa 41:14"], None),
    ("titles", "Kadosh, kadosh, kadosh", "Holy, holy, holy", "Isa 6:3", ["H6918", "H6918", "H6918"],
     "The song of the seraphim; the living creatures sing it in Revelation 4:8.", ["Rev 4:8"], None),
    ("titles", "Tzur", "the Rock", "Deu 32:4", ["H6697"],
     "“He is the Rock, his work is perfect.”", ["Psa 18:2", "Isa 26:4"], None),
    ("titles", "Avinu", "our Father", "Isa 63:16", ["H0001"],
     "“Thou, O LORD, art our father, our redeemer.”", ["Isa 64:8"], None),
    ("titles", "Go'el", "Redeemer", "Job 19:25", ["H1350"],
     "“I know that my redeemer liveth.”", ["Isa 44:6"], None),
    ("titles", "Attik Yomin", "the Ancient of Days (Aramaic)", "Dan 7:22", ["H6268", "H3118"],
     "Daniel's vision of God on His throne.", ["Dan 7:9", "Dan 7:13"], None),
    ("titles", "Immanuel", "God with us", "Isa 7:14", ["H6005", "H6005"],
     "The sign of the child to be born of a virgin; Matthew 1:23.", ["Isa 8:8", "Mat 1:23"], None),
    ("greek", "Theos", "God", "1Jn 4:8", ["G2316", "~G0026"], "“God is love.”", ["Jhn 1:1", "Rom 8:31"], None),
    ("greek", "Kyrios", "Lord", "Mrk 12:29", ["G2962", "*", "G2316", "*", "G2962", "G1520"],
     "In the Greek, “Lord” stands for the Name, as in the Shema Jesus quotes here.", ["Php 2:11"], None),
    ("greek", "Abba, ho Patēr", "Abba, Father", "Mrk 14:36", ["G0005", "*", "G3962"],
     "Jesus' prayer in Gethsemane; the Aramaic word for “father”, then the Greek.", ["Rom 8:15", "Gal 4:6"], ("Abba", ["G0005"])),
    ("greek", "Patēr", "Father", "Mat 6:9", ["G3962"], "“Our Father which art in heaven.”", ["Jhn 17:1"], None),
    ("greek", "Pneuma Hagion", "the Holy Spirit", "Luk 1:35", ["G4151", "G0040"], "", ["Mat 28:19", "Act 2:4"], None),
    ("greek", "Logos", "the Word", "Jhn 1:1", ["G3056"], "“In the beginning was the Word.”", ["Jhn 1:14"], None),
    ("greek", "Egō eimi", "I am", "Jhn 8:58", ["G1473", "G1510"], "“Before Abraham was, I am.”", [], None),
    ("greek", "To Alpha kai to Ō", "the Alpha and the Omega", "Rev 1:8", ["*", "G0001", "*", "*", "G5598"],
     "The first and last letters of the Greek alphabet: the beginning and the ending.", ["Rev 21:6", "Rev 22:13"], None),
    ("greek", "Ho ōn kai ho ēn kai ho erchomenos", "which is, and which was, and which is to come", "Rev 1:8",
     ["*", "G1510", "*", "*", "G1510", "*", "*", "G2064"], "", ["Rev 1:4"], None),
    ("greek", "Pantokratōr", "the Almighty", "Rev 1:8", ["G3841"],
     "In the Greek Old Testament it stands for Shaddai and for “of Hosts”.", ["2Co 6:18", "Rev 4:8"], ("Pantokratōr", ["G3841"])),
    ("greek", "Basileus basileōn kai Kyrios kyriōn", "King of kings, and Lord of lords", "Rev 19:16",
     ["G0935", "G0935", "*", "G2962", "G2962"], "", ["1Ti 6:15"], None),
]


def main():
    sys.path.insert(0, os.path.join(ROOT, "src"))
    os.environ.setdefault("ALEFTAV_DATA", os.path.join(ROOT, "data"))
    import aleftav

    errors, out = [], []
    counts = {}
    wanted = {k for e in NAMES if e[7] for k in e[7][1]}
    if wanted:                                        # count every word with these Strong's numbers
        counts = {k: 0 for k in wanted}
        for b in aleftav.books():
            for c in b.chapters:
                for v in aleftav.chapter(b.id, c):
                    for w in v.words:
                        for k in wanted:
                            if (w.strong or "").startswith(k):
                                counts[k] += 1
    for group, name, meaning, ref, pattern, note, more, count in NAMES:
        try:
            v = aleftav.verse(ref)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{name}: {ref}: {e}")
            continue
        ws = [w for w in v.words if w.text != "[ ]"]
        hit = None
        for i in range(len(ws) - len(pattern) + 1):
            if all(p == "*" or (ws[i + j].strong or "").startswith(p.lstrip("~")) for j, p in enumerate(pattern)):
                hit = [ws[i + j] for j, p in enumerate(pattern) if not p.startswith("~")]
                break
        if not hit:
            errors.append(f"{name}: not found in {ref} ({' '.join(pattern)})")
            continue
        heb = v.book in [b.id for b in aleftav.books() if b.lang == "hbo"]
        text = ""
        for n, w in enumerate(hit):
            t = w.text.replace("\\", "").replace("¶", "")
            t = re.sub(r"\s+[פס]$", "", t)
            t = CANT.sub("", t) if heb else re.sub(r"[,.;:·]$", "", t)
            text += ("" if n and hit[n - 1].text.endswith("־") else " " if n else "") + t
        reading = ""
        for n, w in enumerate(hit):
            r = w.reading.rstrip(",.;:")
            if n:
                reading += "" if (hit[n - 1].text.endswith("־") and reading.endswith("-")) else "-" if hit[n - 1].text.endswith("־") else " "
            reading += r
        for m in more:
            try:
                aleftav.verse(m)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{name}: also {m}: {e}")
        b, c, vv, _, _ = aleftav.parse_ref(ref)
        out.append({"g": group, "name": name, "means": meaning, "orig": text.strip(), "tl": reading,
                    "lang": "hbo" if heb else "grc", "ref": [b, c, vv], "note": note,
                    "more": [list(aleftav.parse_ref(m)[:3]) for m in more],
                    "count": [count[0], sum(counts[k] for k in count[1])] if count else None})
    if errors:
        print("\n".join(errors))
        sys.exit("godnames.json not written")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"groups": [{"id": g, "title": t, "about": a} for g, t, a in GROUPS], "names": out}, f,
                  ensure_ascii=False, separators=(",", ":"))
    print(f"godnames.json: {len(out)} names and titles")
    for e in out:
        print(f"  {e['name']:36} {e['orig']:28} {e['tl']:32} {e['count'] or ''}")


if __name__ == "__main__":
    main()
