#!/usr/bin/env python3
"""
Build the cross-references from the Extra-Biblical Reading books to the Bible.

The links go ONE way: an extra-reading passage points to the Bible passages it quotes, retells, names or
parallels. Bible pages never link to the extra-biblical books (the maintainer's decision), so Scripture
stays separate.

Every entry is checked against the texts before anything is written: a keyword must appear in the
extra-reading passage, and another in the KJV text of each Bible passage. If any check fails, nothing is
written. Run after the data is built (it reads ./data through the aleftav package):

  PYTHONPATH=src python3 scripts/build_xrefs.py

Writes src/aleftav/web/xrefs.json (used by the website and by aleftav.extra.bible_links()).

Kinds:
  quoted     the Bible quotes this passage
  quotes     this passage quotes the Bible
  retells    this passage retells a Bible account
  names      this passage names (recalls) Bible people or events
  parallel   the same events or phrase appear in the Bible
  background a Bible passage refers to what this passage tells
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import aleftav  # noqa: E402
from aleftav import extra  # noqa: E402

OUT = os.path.join(ROOT, "src", "aleftav", "web", "xrefs.json")

# (extra-reading passage, keyword in it), kind, [(Bible passage, keyword in its KJV text), ...], note
X = [
    # ---------------------------------------------------------------- 1 Enoch
    (("1En 1:9", "ten thousands"), "quoted", [("Jude 1:14-15", "ten thousands")],
     "Jude 14–15 quotes this verse, introducing it as the prophecy of Enoch, “the seventh from Adam”."),
    (("1En 1:2", "Enoch"), "names", [("Gen 5:21-24", "Enoch")],
     "Enoch, who “walked with God” (Genesis 5:21–24)."),
    (("1En 12:1", "hidden"), "names", [("Gen 5:24", "took him")],
     "Enoch “was hidden”: compare Genesis 5:24, “he was not; for God took him”."),
    (("1En 60:8", "seventh from Adam"), "names", [("Gen 5:24", "Enoch"), ("Jude 1:14", "seventh from Adam")],
     "Enoch, “taken up, the seventh from Adam”."),
    (("1En 6:1-8", "children of men"), "retells", [("Gen 6:1-4", "daughters of men")],
     "An expanded retelling of Genesis 6:1–4."),
    (("1En 10:4-12", "darkness"), "background", [("Jude 1:6", "darkness"), ("2 Pet 2:4", "darkness")],
     "Jude 6 and 2 Peter 2:4 speak of angels held in chains of darkness until the judgment."),
    (("1En 46:1-3", "head of days"), "parallel", [("Dan 7:9", "Ancient of days"), ("Dan 7:13", "Son of man")],
     "“One who had a head of days” and “that Son of Man” echo Daniel 7:9 and 7:13."),
    (("1En 106:1-3", "Lamech"), "retells", [("Gen 5:28-29", "Noah")],
     "The birth of Noah to Lamech."),
    # ---------------------------------------------------------------- Jubilees (a retelling of Genesis and Exodus)
    (("Jub 1:1-4", "Moses"), "retells", [("Exo 24:12-18", "Moses")], "Moses on the mountain for forty days."),
    (("Jub 2", "day"), "retells", [("Gen 1:1-2:3", "day")], "The days of creation and the Sabbath."),
    (("Jub 3", "Adam"), "retells", [("Gen 2:4-3:24", "Adam")], "Adam and Eve in the garden of Eden."),
    (("Jub 4", "Cain"), "retells", [("Gen 4:1-5:32", "Cain")], "Cain and Abel, and the generations to Noah."),
    (("Jub 5", "flood"), "retells", [("Gen 6:1-8:14", "flood")], "The corruption of the earth and the flood."),
    (("Jub 6", "flood"), "retells", [("Gen 8:15-9:17", "covenant")], "After the flood: Noah's offering and the covenant."),
    (("Jub 7", "vine"), "retells", [("Gen 9:18-29", "vineyard")], "Noah's vineyard and his sons."),
    (("Jub 8-9", "Shem"), "retells", [("Gen 10", "Shem")], "The sons of Noah and the dividing of the earth."),
    (("Jub 10:18-26", "tower"), "retells", [("Gen 11:1-9", "tower")], "The tower of Babel."),
    (("Jub 11-12", "Terah"), "retells", [("Gen 11:10-32", "Terah")], "Terah's family and the young Abram."),
    (("Jub 13", "Abram"), "retells", [("Gen 12:1-14:24", "Abram")], "Abram's journeys, Lot, and the war of the kings."),
    (("Jub 14", "Hagar"), "retells", [("Gen 15:1-16:16", "Hagar")], "God's covenant with Abram, and Hagar."),
    (("Jub 15", "circumcis"), "retells", [("Gen 17", "circumcis")], "The covenant of circumcision."),
    (("Jub 16", "Sodom"), "retells", [("Gen 18:1-19:38", "Sodom"), ("Gen 21:1-7", "Isaac")],
     "The visitors at Mamre, Sodom, and the birth of Isaac."),
    (("Jub 17", "Hagar"), "retells", [("Gen 21:8-21", "Hagar")], "Hagar and Ishmael sent away."),
    (("Jub 18", "Isaac"), "retells", [("Gen 22:1-19", "Isaac")], "The binding of Isaac."),
    (("Jub 19", "Sarah"), "retells", [("Gen 23", "Sarah"), ("Gen 25:19-28", "Esau")],
     "The death of Sarah, and the birth of Esau and Jacob."),
    (("Jub 23:1-7", "Abraham"), "retells", [("Gen 25:7-10", "Abraham")], "The death of Abraham."),
    (("Jub 24", "birthright"), "retells", [("Gen 25:29-26:33", "birthright")], "Esau sells his birthright; Isaac in Gerar."),
    (("Jub 26", "bless"), "retells", [("Gen 27:1-40", "bless")], "Jacob receives Isaac's blessing."),
    (("Jub 27", "Bethel"), "retells", [("Gen 27:41-28:22", "Beth–el")], "Jacob's flight and his dream at Bethel."),
    (("Jub 28", "Rachel"), "retells", [("Gen 29-30", "Rachel")], "Jacob's marriages and children."),
    (("Jub 29", "Laban"), "retells", [("Gen 31", "Laban")], "Jacob leaves Laban."),
    (("Jub 30", "Dinah"), "retells", [("Gen 34", "Dinah")], "Dinah and Shechem."),
    (("Jub 31-32", "Bethel"), "retells", [("Gen 35", "Beth–el")], "Jacob returns to Bethel."),
    (("Jub 34:10-19", "Joseph"), "retells", [("Gen 37", "Joseph")], "Joseph sold by his brothers."),
    (("Jub 39", "Joseph"), "retells", [("Gen 39", "Joseph")], "Joseph in Potiphar's house."),
    (("Jub 40", "Pharaoh"), "retells", [("Gen 40-41", "Pharaoh")], "Joseph interprets dreams and rules Egypt."),
    (("Jub 41", "Tamar"), "retells", [("Gen 38", "Tamar")], "Judah and Tamar."),
    (("Jub 42-43", "Joseph"), "retells", [("Gen 42-45", "Joseph")], "Joseph's brothers in Egypt."),
    (("Jub 44-45", "Egypt"), "retells", [("Gen 46-47", "Egypt")], "Jacob goes down to Egypt."),
    (("Jub 46", "Egypt"), "retells", [("Exo 1", "Egypt")], "Israel enslaved in Egypt."),
    (("Jub 47", "Pharaoh"), "retells", [("Exo 2", "Pharaoh")], "The birth and youth of Moses."),
    (("Jub 48", "Egypt"), "retells", [("Exo 4:19-14:31", "Egypt")], "The plagues and the crossing of the sea."),
    (("Jub 49", "passover"), "retells", [("Exo 12:1-28", "passover")], "The Passover."),
    (("Jub 50", "sabbath"), "retells", [("Exo 20:8-11", "sabbath")], "The Sabbath."),
    # ---------------------------------------------------------------- Jasher (a later retelling of Genesis to Joshua)
    (("Jsr 1", "Cain"), "retells", [("Gen 1:26-2:25", "image"), ("Gen 4:1-16", "Cain")], "The creation of man; Cain and Abel."),
    (("Jsr 3", "Enoch"), "retells", [("Gen 5:21-24", "Enoch")], "Enoch, who walked with God."),
    (("Jsr 5-6", "ark"), "retells", [("Gen 6:9-8:19", "ark")], "Noah, the ark and the flood."),
    (("Jsr 7:23-30", "Nimrod"), "retells", [("Gen 10:8-10", "Nimrod")], "Nimrod."),
    (("Jsr 9:20-39", "tower"), "retells", [("Gen 11:1-9", "tower")], "The tower of Babel."),
    (("Jsr 19", "Sodom"), "retells", [("Gen 19", "Sodom")], "The destruction of Sodom; Lot's wife."),
    (("Jsr 23", "Moriah"), "retells", [("Gen 22:1-19", "Moriah")], "The binding of Isaac."),
    (("Jsr 26", "Esau"), "retells", [("Gen 25:19-34", "Esau")], "The birth of Esau and Jacob."),
    (("Jsr 29", "blessing"), "retells", [("Gen 27", "blessing")], "Jacob receives the blessing."),
    (("Jsr 32", "Esau"), "retells", [("Gen 32-33", "Esau")], "Jacob meets Esau."),
    (("Jsr 33", "Shechem"), "retells", [("Gen 34", "Shechem")], "Dinah and Shechem."),
    (("Jsr 41-42", "Joseph"), "retells", [("Gen 37", "Joseph")], "Joseph's dreams; Joseph sold."),
    (("Jsr 44", "Potiphar"), "retells", [("Gen 39", "Potiphar")], "Joseph in Potiphar's house."),
    (("Jsr 79", "bush"), "retells", [("Exo 3:1-4:17", "bush")], "The burning bush."),
    (("Jsr 81", "Red Sea"), "retells", [("Exo 14", "sea")], "The crossing of the Red Sea."),
    (("Jsr 82:1-10", "Sinai"), "retells", [("Exo 19-20", "Sinai")], "The Ten Commandments at Sinai."),
    (("Jsr 88:1-21", "Jericho"), "retells", [("Josh 6", "Jericho")], "The fall of Jericho."),
    (("Jsr 88:50-65", "sun"), "retells", [("Josh 10:1-14", "Jasher")],
     "The sun stands still. Joshua 10:13 says this is written “in the book of Jasher”; this later book takes "
     "that name but is not the book Joshua cites."),
    # ---------------------------------------------------------------- 1 Maccabees
    (("1Ma 1:1-9", "Alexander"), "parallel", [("Dan 8:5-8", "goat"), ("Dan 8:21-22", "Grecia"), ("Dan 11:3-4", "kingdom")],
     "Alexander the Great and the dividing of his kingdom, as in the visions of Daniel 8 and 11."),
    (("1Ma 1:54-59", "abomination"), "parallel", [("Dan 9:27", "abomination"), ("Dan 11:31", "abomination"), ("Dan 12:11", "abomination")],
     "“The abomination of desolation”: the phrase of Daniel 9:27, 11:31 and 12:11."),
    (("1Ma 2:24-26", "Phinees"), "names", [("Num 25:6-13", "Phinehas")], "Phinees (Phinehas) and his zeal."),
    (("1Ma 2:52", "Abraham"), "names", [("Gen 22:1-18", "tempt"), ("Gen 15:6", "righteousness")],
     "Abraham, tested and found faithful, “imputed unto him for righteousness”."),
    (("1Ma 2:53", "Joseph"), "names", [("Gen 39-41", "Joseph")], "Joseph, made lord of Egypt."),
    (("1Ma 2:54", "Phinees"), "names", [("Num 25:10-13", "priesthood")], "Phinees and the covenant of an everlasting priesthood."),
    (("1Ma 2:55", "Jesus"), "names", [("Num 27:18-23", "Joshua"), ("Josh 1:1-9", "Joshua")],
     "“Jesus” here is the Greek form of the name Joshua."),
    (("1Ma 2:56", "Caleb"), "names", [("Num 14:6-24", "Caleb"), ("Josh 14:6-14", "Caleb")], "Caleb and his inheritance."),
    (("1Ma 2:57", "David"), "names", [("2 Sam 7:12-16", "throne")], "David and the throne of an everlasting kingdom."),
    (("1Ma 2:58", "Elias"), "names", [("2 Kgs 2:11", "Elijah")], "Elias (Elijah) taken up into heaven."),
    (("1Ma 2:59", "flame"), "names", [("Dan 3:19-27", "fire")], "Ananias, Azarias and Misael (Hananiah, Azariah and Mishael) in the furnace."),
    (("1Ma 2:60", "lions"), "names", [("Dan 6:16-23", "lions")], "Daniel delivered from the lions."),
    (("1Ma 4:36-59", "dedication"), "background", [("John 10:22", "dedication")],
     "John 10:22 mentions “the feast of the dedication” in winter: the festival begun here (Hanukkah)."),
    (("1Ma 4:46", "prophet"), "background", [("Deu 18:15-18", "Prophet")],
     "Waiting “until there should come a prophet”; compare Deuteronomy 18:15–18."),
    (("1Ma 14:41", "prophet"), "background", [("Deu 18:15-18", "Prophet")],
     "“Until there should arise a faithful prophet”; compare Deuteronomy 18:15–18."),
    # ---------------------------------------------------------------- 2 Maccabees
    (("2Ma 6:18-31", "Eleazar"), "background", [("Heb 11:35-38", "tortured")],
     "Hebrews 11:35 speaks of those “tortured, not accepting deliverance; that they might obtain a better "
     "resurrection”. 2 Maccabees 6–7 tells such accounts."),
    (("2Ma 7", "brethren"), "background", [("Heb 11:35-38", "tortured")],
     "The mother and her seven sons, who hoped in the resurrection; compare Hebrews 11:35."),
    (("2Ma 10:1-8", "eight days"), "background", [("John 10:22", "dedication")],
     "The cleansing of the temple; John 10:22 mentions “the feast of the dedication”."),
    # ---------------------------------------------------------------- 3 Maccabees
    (("3Ma 2:4", "giants"), "names", [("Gen 6:4-7:24", "giants")], "The giants and the flood."),
    (("3Ma 2:5", "Sodom"), "names", [("Gen 19:24-25", "brimstone")], "Sodom destroyed with fire and brimstone."),
    (("3Ma 2:6-7", "Pharaoh"), "names", [("Exo 14:21-31", "Pharaoh")], "Pharaoh and the crossing of the sea."),
    (("3Ma 6:4", "Pharaoh"), "names", [("Exo 14:21-31", "Pharaoh")], "Pharaoh and his chariots destroyed."),
    (("3Ma 6:6", "furnace"), "names", [("Dan 3:19-27", "furnace")], "The three friends in the fiery furnace."),
    (("3Ma 6:7", "lions"), "names", [("Dan 6:16-23", "lions")], "Daniel among the lions."),
    (("3Ma 6:8", "Jonah"), "names", [("Jon 1:17-2:10", "fish")], "Jonah in the belly of the great fish."),
    # ---------------------------------------------------------------- 4 Maccabees
    (("4Ma 2:2-4", "Joseph"), "names", [("Gen 39:7-12", "Joseph")], "Joseph's self-control."),
    (("4Ma 2:17", "Dathan"), "names", [("Num 16:1-35", "Dathan")], "Moses, Dathan and Abiram."),
    (("4Ma 2:19-20", "Simeon"), "names", [("Gen 34:25-31", "Simeon"), ("Gen 49:5-7", "Simeon")], "Jacob rebukes Simeon and Levi."),
    (("4Ma 3:6-16", "David"), "names", [("2 Sam 23:13-17", "drink"), ("1 Chr 11:15-19", "drink")], "David's thirst and the water he poured out to God."),
    (("4Ma 16:20", "Isaac"), "names", [("Gen 22:1-19", "Isaac")], "Abraham and the binding of Isaac."),
    (("4Ma 16:21", "Daniel"), "names", [("Dan 6:16-23", "lions"), ("Dan 3:19-27", "furnace")], "Daniel among the lions; the three in the furnace."),
    (("4Ma 18:11", "Abel"), "names", [("Gen 4:8", "Abel"), ("Gen 22:1-19", "Isaac"), ("Gen 39:20", "prison")],
     "Abel, Isaac and Joseph."),
    (("4Ma 18:12", "Phinehas"), "names", [("Num 25:7-13", "Phinehas"), ("Dan 3:19-27", "fire")], "Phinehas; the three in the fire."),
    (("4Ma 18:13", "Daniel"), "names", [("Dan 6:16-23", "lions")], "Daniel in the den of lions."),
    (("4Ma 18:14", "fire"), "quotes", [("Isa 43:2", "fire")], "Quotes Isaiah 43:2."),
    (("4Ma 18:15", "afflictions"), "quotes", [("Psa 34:19", "afflictions")], "Quotes Psalm 34:19."),
    (("4Ma 18:16", "tree of life"), "quotes", [("Pro 3:18", "tree of life")], "Quotes Proverbs 3:18."),
    (("4Ma 18:17", "dry bones"), "quotes", [("Ezk 37:3", "bones")], "Quotes Ezekiel 37:3."),
    (("4Ma 18:18", "kill"), "quotes", [("Deu 32:39", "kill")], "Quotes Deuteronomy 32:39."),
    (("4Ma 18:19", "length of our days"), "quotes", [("Deu 30:20", "length of thy days")], "Quotes Deuteronomy 30:20."),
]

_XREF = re.compile(r"^\s*([1-4]?\s*[A-Za-z]+)\s+(\d+)(?::(\d+)(?:-(\d+))?|-(\d+))?\s*$")


def parse_x(s):
    """'Jub 2' | 'Jub 8-9' | '1Ma 2:24-26' | '1En 1:9' -> [book, c1, v1, c2, v2] (v None = whole chapter)."""
    m = _XREF.match(s)
    if not m:
        raise ValueError(s)
    b = extra.book(m.group(1)).id
    c1 = int(m.group(2))
    if m.group(3):
        v1 = int(m.group(3))
        return [b, c1, v1, c1, int(m.group(4) or v1)]
    return [b, c1, None, int(m.group(5) or c1), None]


def x_text(r):
    b, c1, v1, c2, v2 = r
    out = []
    for c in range(c1, c2 + 1):
        for v in extra.chapter(b, c):
            if (v1 is None or c > c1 or v.verse >= v1) and (v2 is None or c < c2 or v.verse <= v2):
                out.append(" ".join(v.texts.values()))
    return " ".join(out)


def main():
    rows, problems = [], []
    for (xs, xk), kind, targets, note in X:
        try:
            xr = parse_x(xs)
            if xk.lower() not in x_text(xr).lower():
                problems.append(f"{xs}: keyword {xk!r} not in the text")
        except Exception as e:                       # noqa: BLE001
            problems.append(f"{xs}: {e}")
            continue
        refs = []
        for ref, bk in targets:
            try:
                bid, c1, v1, c2, v2 = aleftav.parse_ref(ref)
                txt = aleftav.text(ref, "KJV")
                if not txt:
                    problems.append(f"{xs} -> {ref}: no text")
                elif bk.lower() not in txt.lower():
                    problems.append(f"{xs} -> {ref}: keyword {bk!r} not in KJV text")
                refs.append([bid, c1, v1, c2, v2])
            except Exception as e:                   # noqa: BLE001
                problems.append(f"{xs} -> {ref}: {e}")
        rows.append({"x": xr, "k": kind, "b": refs, "n": note})
    if problems:
        print("Not written; fix these first:")
        for p in problems:
            print("  ", p)
        sys.exit(1)
    data = {"about": "Cross-references from the extra-biblical reading to the Bible. One way only: Bible pages "
                     "do not link to these books. Compiled for Aleftav; each link checked against the texts.",
            "kinds": {"quoted": "quoted in", "quotes": "quotes", "retells": "retells",
                      "names": "recalls", "parallel": "parallels", "background": "background to"},
            "links": rows}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    by = {}
    for r in rows:
        by[r["x"][0]] = by.get(r["x"][0], 0) + 1
    print(f"{len(rows)} links written to {os.path.relpath(OUT, ROOT)}:", ", ".join(f"{k} {v}" for k, v in by.items()))


if __name__ == "__main__":
    main()
