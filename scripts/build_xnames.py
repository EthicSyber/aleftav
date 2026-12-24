"""Build the people and places index of the extra-biblical books: src/aleftav/web/xnames.json.

For each book (1 Enoch, Jubilees, Jasher, 1-4 Maccabees), every proper name in its English texts and every
verse it is in, marked as a person, a place, a people, an angel or another name.

Where a name is also in the Bible, the Bible person or place is given from STEPBible's TIPNR (Translators
Individualised Proper Names, CC BY 4.0): one link when the Bible has exactly one person or place of that name;
otherwise the Bible's namesakes are listed side by side, as namesakes, without claiming they are the same.
Names in the CURATED list below are described by hand. For the Maccabean figures who are not in the Bible
(Judas Maccabeus, Lysias, Nicanor ...) no namesakes are shown, so they are never confused with people of the
same name in the New Testament. The links go one way only, from these books to the Bible.

  # once: STEPBible's proper names file into sources/stepbible/TIPNR.txt
  git clone --depth 1 --filter=blob:none --sparse https://github.com/STEPBible/STEPBible-Data.git /tmp/sbd
  git -C /tmp/sbd sparse-checkout set --no-cone '*TIPNR*'
  mkdir -p sources/stepbible && cp /tmp/sbd/"Proper Nouns"/TIPNR*.txt sources/stepbible/TIPNR.txt

  python3 scripts/build_xnames.py
"""
import collections
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIPNR = os.path.join(ROOT, "sources", "stepbible", "TIPNR.txt")
OUT = os.path.join(ROOT, "src", "aleftav", "web", "xnames.json")
EXTRA = os.path.join(os.environ.get("ALEFTAV_DATA", os.path.join(ROOT, "data")), "extra")

KINDS = {"person": "Person", "place": "Place", "people": "People or nation", "angel": "Angel or spirit",
         "other": "Other name"}
RETELLINGS = {"Jub", "Jsr"}                    # books that retell Genesis to Joshua
MACCABEES = {"1Ma", "2Ma", "3Ma", "4Ma"}

# Words that are capitalised in these texts but are titles of God, reverent words or ordinary words.
STOP = set("""God Lord LORD Almighty Most High Holy Spirit Spirits Creator Father Son Man One King Elect Head
Days Glory Great Divine Providence Saviour Ruler Governor Majesty Greatest Righteousness Justice Reason Heaven
Heavens Eternal Mighty Name Parable Watchers Law Christ Messiah Behold Amen Sabbath Sabbaths Passover Pentecost
Hallelujah Selah Mount River Sea Valley Gate Tower Temple Sanctuary Book Covenant Oath Well Garden Lady Queen
Prince Princes Kings Judge Judges Prophet Prophets Priest Priests Elders Elder Chief Captain Commandments
Testimony Tabernacle Ark Feast Day Night Morning Evening Lords Mine Thine Truth Wisdom Power Light Word
Heavenly Fathers Sons Brethren Angel Angels Hosts Host Throne Kingdom Empire Majesty’s Everlasting Living
Sovereign Supreme Universe Nature Fortune Fate Destiny Grace Mercy Peace Love Faith Hope Glory’s Jubilee Jubilees
Year Years Week Weeks Month Months Firstfruits Tablets Heavens’ Eden’s Happy Unless Deal Anointed Parables Red
Indian Elect’s Lord’s God’s Myself Wilt Jewish Greekish Hasten Wait Whosoever Canaanitish""".split())
STOP |= set("""I O A An And But For The This That These Those Then Now When Where What Who Whom Which Why How
He She It We They You Ye Thou Thee Thy Thine His Her Him Them Their Our My Me Us Your Yea Nay Not No Nor So As
If Let Lo Oh Also Even Yet All Every Some Many Much More Less Both Either Neither Each Here There Hence Thus
Therefore Wherefore Because Unto Upon Into With From Of In On At By To After Before Again Moreover Surely Verily
Hear Know See Come Go Take Give Make Say Said Being Having Is Are Was Were Be Been Am Shall Will May Might Must
Do Did Does Done Cursed Blessed Woe Praise Obey Consent Remember Ye’""".split())

# Hand-written entries: (kind, note, Bible ids). An empty list of Bible ids means "show no Bible namesakes".
# Keys are "*" (every book), "retell" (Jubilees, Jasher), "macc" (1-4 Maccabees) or a book id.
# Names are matched without accents, so "Sariel" also matches Charles's "Sariêl".
P = "person"
CURATED = {
    "*": {
        "Michael": ("angel", "The archangel Michael (Daniel 10:13, Jude 9, Revelation 12:7).", ["H4317Q"]),
        "Gabriel": ("angel", "The angel Gabriel (Daniel 8:16, Luke 1:19).", ["H1403"]),
        "Belial": ("angel", "A name for the evil one; Paul uses it in 2 Corinthians 6:15.", []),
        "Beliar": ("angel", "A name for the evil one; Paul uses it in 2 Corinthians 6:15.", []),
        "Satan": ("angel", "Satan, the adversary.", ["H7854"]),
        "Israel": ("people", "The people of Israel; also Jacob, who was named Israel (Genesis 32:28).", ["H3478"]),
        "Mastema": ("angel", "In Jubilees, the chief of the evil spirits. Not named in the Bible.", []),
    },
    "1En": {
        "Uriel": ("angel", "An archangel in 1 Enoch, set over the lights of heaven. Not the same as the Levites called Uriel in Chronicles.", []),
        "Raphael": ("angel", "An archangel in 1 Enoch, set over the spirits of men and the healing of the earth. Not named in the Bible.", []),
        "Raguel": ("angel", "An archangel in 1 Enoch. Not named in the Bible.", []),
        "Remiel": ("angel", "An archangel in 1 Enoch. Not named in the Bible.", []),
        "Saraqael": ("angel", "An archangel in 1 Enoch. Not named in the Bible.", []),
        "Phanuel": ("angel", "An archangel in 1 Enoch. Not the same as Phanuel, the father of Anna (Luke 2:36).", []),
        "Azazel": ("angel", "In 1 Enoch, a leader of the fallen Watchers. The name recalls Azazel of the Day of Atonement (Leviticus 16:8).", []),
        "Semjaza": ("angel", "In 1 Enoch, the leader of the fallen Watchers. Not named in the Bible.", []),
        **{n: ("angel", "One of the fallen Watchers named in 1 Enoch 6 and 8. Not named in the Bible.", [])
           for n in ["Armaros", "Baraqijal", "Kokabel", "Tamiel", "Ramiel", "Danel", "Ezeqeel", "Batarel", "Ananel",
                     "Zaqiel", "Samsapeel", "Satarel", "Turel", "Jomjael", "Sariel", "Arakiba", "Rameel", "Asael",
                     "Armers", "Batarjal", "Gadreel", "Penemue", "Kasdeja", "Kasbeel", "Sariel", "Shamsiel", "Araqiel"]},
        "Satans": ("angel", "In 1 Enoch, the satans: angels who accuse and punish.", []),
        "Seraphin": ("angel", "The seraphim, who stand about the throne (Isaiah 6:2).", []),
        "Cherubin": ("angel", "The cherubim.", []),
        "Ophannin": ("angel", "The ophannim (“wheels”): an order of angels in 1 Enoch, from the wheels of Ezekiel 1.", []),
        "Erythraean": ("place", "The Erythraean Sea: the Red Sea and the waters beyond it.", []),
        "Enoch": (P, "Enoch, son of Jared, who “walked with God” (Genesis 5:18–24).", ["H2585H"]),
        "Lamech": (P, "Lamech, son of Methuselah and father of Noah (Genesis 5:25–31).", ["H3929H"]),
        "Dan": ("place", "The waters of Dan, by Mount Hermon (1 Enoch 13:7).", ["H1835G"]),
        "Samjaza": ("angel", "Semjaza, the leader of the fallen Watchers.", []),
        "Dudael": ("place", "Dudael, the desert where Azazel is bound (1 Enoch 10:4).", []),
        "Duidain": ("place", "Duidain, the desert where Behemoth dwells, east of the garden (1 Enoch 60:8).", []),
        "Noah": (P, None, ["H5146"]), "Adam": (P, None, ["H0121G"]), "Abel": (P, None, ["H1893"]),
        "Mahalalel": (P, None, ["H4111G"]), "Cainan": (P, "Kenan, son of Enosh (Genesis 5:9).", ["H7018"]),
    },
    "Jub": {
        "Enoch": (P, "Most often Enoch, son of Jared (Genesis 5:18–24); Jubilees also names Enoch, son of Cain (Genesis 4:17).", ["H2585H", "H2585G"]),
    },
    "3Ma": {
        "Hermon": (P, "Hermon, keeper of the king's elephants (3 Maccabees 5). Not Mount Hermon.", []),
    },
    "retell": {name: (P, None, [ref]) for name, ref in {
        "Jacob": "H3478", "Israel": None, "Joseph": "H3130G", "Judah": "H3063G", "Levi": "H3878", "Simeon": "H8095G",
        "Benjamin": "H1144G", "Dan": "H1835H", "Gad": "H1410G", "Issachar": "H3485G", "Noah": "H5146",
        "Ishmael": "H3458G", "Pharaoh": None, "Joshua": "H3091G", "Caleb": "H3612G", "Adam": "H0121G",
        "Laban": "H3837A", "Eleazar": "H0499G", "Phinehas": "H6372G", "Abel": "H1893", "Cain": "H7014B",
        "Esau": "H6215G", "Canaan": None, "Lot": "H3876G", "Sarah": "H8283", "Reuben": "H7205",
        "Naphtali": "H5321G", "Asher": "H0836", "Zebulun": "H2074", "Abraham": "H0085", "Isaac": "H3327",
        "Moses": "H4872", "Aaron": "H0175", "Rebecca": "H7259", "Rachel": "H7354", "Leah": "H3812",
        "Shem": "H8035", "Ham": "H2526G", "Japheth": "H3315", "Seth": "H8352", "Methuselah": "H4968",
    }.items() if ref},
    "macc": {
        "Judas": (P, "Judas Maccabeus, the third son of Mattathias, who led the revolt against Antiochus IV. Not in the Bible.", []),
        "Maccabeus": (P, "“The Hammer”: the name of Judas, son of Mattathias. Not in the Bible.", []),
        "Mattathias": (P, "A priest of Modein, father of Judas Maccabeus and his brothers, who began the revolt. Not the same as the Mattathias of Luke 3.", []),
        "Jonathan": (P, "Usually Jonathan Apphus, brother of Judas Maccabeus, leader and high priest after him. Not the Jonathans of the Bible.", []),
        "Simon": (P, "In 1 Maccabees, Simon Thassi, brother of Judas Maccabeus, high priest and ruler; in 2 and 4 Maccabees also Simon, a Temple officer who turned against Onias; in 3 Maccabees, Simon the high priest. Not the Simons of the New Testament.", []),
        "John": (P, "John Gaddis, brother of Judas Maccabeus; also John Hyrcanus, son of Simon. Not the Johns of the New Testament.", []),
        "Eleazar": (P, "In 1 Maccabees, Eleazar Avaran, brother of Judas; in 2 and 4 Maccabees, Eleazar the aged scribe and martyr; in 3 Maccabees, a priest of Egypt. Not the Eleazars of the Bible.", []),
        "Antiochus": (P, "Kings of the Seleucid empire, above all Antiochus IV Epiphanes, who defiled the Temple. Not in the Bible by name.", []),
        "Demetrius": (P, "Seleucid kings Demetrius I Soter and Demetrius II Nicator. Not the Demetrius of Acts.", []),
        "Alexander": (P, "Alexander the Great (1 Maccabees 1:1), and Alexander Balas, a claimant to the Seleucid throne. Not the Alexanders of the New Testament.", []),
        "Lysias": (P, "A Seleucid regent and general who fought Judas. Not the Claudius Lysias of Acts 23.", []),
        "Nicanor": (P, "A Seleucid general defeated and killed by Judas (Nicanor's Day). Not the deacon of Acts 6.", []),
        "Timotheus": (P, "A commander of the Ammonites and Gentiles who fought Judas. Not Timothy of the New Testament.", []),
        "Philip": (P, "Philip II of Macedon (1 Maccabees 1:1), and Philip, a regent of Antiochus IV. Not the Philips of the New Testament.", []),
        "Jason": (P, "In 2 Maccabees, Jason, a high priest who brought Greek ways into Jerusalem; also Jason of Cyrene, whose history 2 Maccabees abridges. Not the Jason of Acts.", []),
        "Onias": (P, "High priests of Jerusalem, above all Onias III. Not in the Bible.", []),
        "Bacchides": (P, "A Seleucid general and governor who fought Judas and Jonathan. Not in the Bible.", []),
        "Tryphon": (P, "Diodotus Tryphon, a Seleucid general who seized the throne and killed Jonathan. Not in the Bible.", []),
        "Alcimus": (P, "A high priest appointed by Demetrius I, opposed to Judas. Not in the Bible.", []),
        "Gorgias": (P, "A Seleucid general defeated by Judas at Emmaus. Not in the Bible.", []),
        "Apollonius": (P, "Seleucid commanders and governors. Not in the Bible.", []),
        "Menelaus": (P, "A high priest who bought the office from Antiochus IV. Not in the Bible.", []),
        "Heliodorus": (P, "Chancellor of Seleucus IV, sent to seize the Temple treasury. Not in the Bible.", []),
        "Seleucus": (P, "Seleucid kings, above all Seleucus IV Philopator. Not in the Bible.", []),
        "Ptolemee": (P, "Ptolemy: kings of Egypt, and Ptolemy son of Abubus, who murdered Simon. Not in the Bible.", []),
        "Ptolemy": (P, "Ptolemy: kings of Egypt, and other men of that name. Not in the Bible.", []),
        "Ptolemeus": (P, "Ptolemy: kings of Egypt, and other men of that name. Not in the Bible.", []),
        "Cendebeus": (P, "A Seleucid general sent against Judea under Antiochus VII. Not in the Bible.", []),
        "Lysimachus": (P, "A brother of Menelaus, who robbed the Temple. Not in the Bible.", []),
        "Andronicus": (P, "A deputy of Antiochus IV who murdered Onias. Not in the Bible.", []),
        "Abraham": (P, None, ["H0085"]), "Isaac": (P, None, ["H3327"]), "Jacob": (P, None, ["H3478"]),
        "Joseph": (P, "Joseph, son of Jacob (Genesis 30:24).", ["H3130G"]), "Moses": (P, None, ["H4872"]),
        "Aaron": (P, None, ["H0175"]), "David": (P, None, ["H1732"]), "Solomon": (P, None, ["H8010"]),
        "Daniel": (P, "Daniel the prophet.", ["H1840G"]), "Elias": (P, "Elijah the prophet.", ["H0452G"]),
        "Phinees": (P, "Phinehas, son of Eleazar, zealous for the LORD (Numbers 25).", ["H6372G"]),
        "Ananias": (P, "Hananiah, Daniel's companion in Babylon (Daniel 1:6).", ["H2608T"]),
        "Azarias": (P, "Azariah, Daniel's companion in Babylon (Daniel 1:6).", ["H5838Z"]),
        "Misael": (P, "Mishael, Daniel's companion in Babylon (Daniel 1:6).", ["H4332I"]),
        "Jeremy": (P, "Jeremiah the prophet.", ["H3414L"]), "Neemias": (P, "Nehemiah the governor.", ["H5166H"]),
        "Simeon": (P, "Simeon, son of Jacob.", ["H8095G"]), "Levi": (P, "Levi, son of Jacob.", ["H3878"]),
        "Sion": ("place", "Zion: the Temple mount in Jerusalem.", ["H3389"]),
        "Juda": ("place", "Judah or Judea.", ["H3063G"]),
        "Absalom": (P, "Father of Mattathias and of Jonathan, captains under Simon. Not David's son.", []),
        "Darius": (P, "Darius III, king of Persia, defeated by Alexander the Great. Not the Dariuses of Ezra and Daniel.", []),
        "Antioch": ("place", "Antioch in Syria, capital of the Seleucid kings.", ["G0490G"]),
        "Emmaus": ("place", "Emmaus in the lowlands west of Jerusalem, where Judas defeated Gorgias. Perhaps not the village of Luke 24:13.", []),
        "Modin": ("place", "Modein, home of Mattathias and his sons, north-west of Jerusalem, where they were buried. Not in the Bible.", []),
        "Joppe": ("place", "Joppa, the port of Jerusalem.", ["H3305"]),
        "Galaad": ("place", "Gilead, east of the Jordan.", ["H1568G"]),
        "Gazara": ("place", "Gezer.", ["H1507"]), "Gazera": ("place", "Gezer.", ["H1507"]),
        "Azotus": ("place", "Ashdod, a Philistine city.", ["H0795"]),
        "Accaron": ("place", "Ekron, a Philistine city.", ["H6138"]),
        "Bethsura": ("place", "Beth-zur, a fortress south of Jerusalem.", ["H1049"]),
        "Bethsan": ("place", "Beth-shean.", ["H1052"]),
        "Maspha": ("place", "Mizpah, where Israel gathered to pray.", ["H4709G"]),
        "Chanaan": ("place", "Canaan.", ["H3667A"]),
        "Cedron": ("place", "Kidron.", ["H6939"]),
        "Jamnia": ("place", "Jamnia (Jabneh), a city on the coast. Not under this name in the Bible.", []),
        "Abel": (P, None, ["H1893"]), "Cain": (P, None, ["H7014B"]), "Noah": (P, None, ["H5146"]),
        "Phinehas": (P, "Phinehas, son of Eleazar, zealous for the LORD (Numbers 25).", ["H6372G"]),
        "Esaias": (P, "Isaiah the prophet.", ["H3470A"]), "Ezekiel": (P, "Ezekiel the prophet.", ["H3168H"]),
        "Ezekias": (P, "Hezekiah, king of Judah.", ["H2396G"]), "Sennacherib": (P, None, ["H5576"]),
        "Dathan": (P, None, ["H1885"]), "Abiram": (P, "Abiram, who rebelled with Dathan (Numbers 16).", ["H0048G"]),
        "Jeremias": (P, "Jeremiah the prophet.", ["H3414L"]),
        "Lydia": ("place", "Lydia, a land in Asia Minor.", []),
    },
}


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


# --------------------------------------------------------------------------- STEPBible's TIPNR
def read_tipnr(path):
    recs, cur, cat = {}, None, None
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("$=========="):
            cat, cur = line.replace("$==========", "").split("\t")[0].strip(), None
            continue
        if cat is None:
            continue
        f = line.split("\t")
        if cur is None and "@" in f[0] and "=" in f[0] and not line.startswith(("–", "@", " ")):
            uname, uid = f[0].rsplit("=", 1)
            label, ref = uname.split("@", 1)
            cur = dict(id=uid.strip(), cat=cat, label=label.replace("_", " "), first=ref.split("-")[0],
                       forms=set(), groups=set(), grefs=[], refs=set(), brief="")
            recs[cur["id"]] = cur
            continue
        if cur is None:
            continue
        if line.startswith("@Brief="):
            cur["brief"] = line[7:].split("\t")[0].strip()
        elif line.startswith("– ") and len(f) >= 5 and not f[0].startswith("– Total"):
            kind = f[0][2:].strip()
            if "combined" in kind:
                continue
            refs = [r.strip() for r in f[4].split(";") if r.strip()]
            for part in f[3].split(";"):
                name = re.sub(r"\(.*?\)", "", part.partition("=")[0]).replace("/", "").strip()
                if name and name[0].isupper() and " " not in name:
                    (cur["groups"] if kind.startswith("Group") else cur["forms"]).add(name)
            if kind.startswith("Group"):
                cur["grefs"] += refs
            else:
                cur["refs"].update(re.sub(r"[a-z]$", "", r) for r in refs)
    return recs


GENTILIC = {"Jews", "Gentiles", "Hebrews", "Greeks", "Romans", "Jew", "Hebrew", "Medes", "Grecians", "Chaldees",
            "Greek", "Gentile", "Roman"}
GEN_TO_JDG = {"Gen", "Exo", "Lev", "Num", "Deu", "Jos", "Jdg"}
KIND_OF_CAT = {"PERSON(s)": "person", "PLACE": "place", "PLACE+PERSON": "place", "OTHER": "other", "EXCLUDED OTHER": "other"}


def main():
    if not os.path.exists(TIPNR):
        sys.exit(f"{TIPNR} is missing: see the instructions at the top of this script")
    recs = read_tipnr(TIPNR)
    by_label, by_form, by_key, groups = (collections.defaultdict(list), collections.defaultdict(list),
                                         collections.defaultdict(list), {})
    key = lambda n: re.sub(r"[^a-z]", "", fold(n).lower())          # Beth-horon = Bethhoron
    for r in recs.values():
        by_label[r["label"]].append(r)
        for n in r["forms"]:
            by_form[n].append(r)
            by_key[key(n)].append(r)
        for g in r["groups"]:
            groups.setdefault(g, r)

    def lookup(name):
        """Bible people and places called `name`: by their main name first, then other names, then spelling."""
        for n in (name, fold(name)):
            if by_label.get(n):
                return by_label[n]
        for n in (name, fold(name)):
            if by_form.get(n):
                return by_form[n]
        return by_key.get(key(name), [])

    idx = json.load(open(os.path.join(EXTRA, "index.json"), encoding="utf-8"))
    tok = re.compile(r"[A-Z][^\W\d_]+(?:[-'’][^\W\d_]+)*")
    out_books, used = {}, set()
    for b in idx["books"]:
        bid = b["id"]
        texts = []                                   # (chapter, verse, text) for every English text
        for c in b["chapters"]:
            ch = json.load(open(os.path.join(EXTRA, f"{bid}.{c}.json"), encoding="utf-8"))
            for v in ch["verses"]:
                for t in v["tr"].values():
                    if t:
                        texts.append((c, v["v"], t))
        lower = collections.Counter(w.lower() for _, _, t in texts for w in re.findall(r"\b[a-z][a-z'’]+\b", t))
        mid, occ, ctx = collections.Counter(), collections.defaultdict(set), collections.defaultdict(list)
        for c, v, t in texts:
            for m in tok.finditer(t):
                name = re.sub(r"['’]s$", "", m.group())
                pre = t[:m.start()].rstrip()
                if pre and pre[-1] not in ".!?:;“\"‘'(":
                    mid[name] += 1
                occ[name].add((c, v))
                if len(ctx[name]) < 400:
                    ctx[name].append((t[max(0, m.start() - 22):m.start()], t[m.end():m.end() + 22]))

        cur0 = {**CURATED["*"], **(CURATED["retell"] if bid in RETELLINGS else {}),
                **(CURATED["macc"] if bid in MACCABEES else {}), **CURATED.get(bid, {})}
        cur = {fold(k): v for k, v in cur0.items()}
        entries = {}
        for name, refs in occ.items():
            if name in STOP or fold(name) in STOP or len(name) < 3 or name.isupper():
                continue
            in_bible = bool(lookup(name))
            curated = cur.get(fold(name))
            if not curated:
                if mid[name] == 0:                       # only ever starts a sentence: an ordinary word
                    continue
                if lower[name.lower()] > max(2, mid[name]):   # mostly an ordinary word in this book
                    continue
                if not in_bible and fold(name) == name and mid[name] < 2 and len(refs) < 2:
                    continue
            kind, note, ids, same = None, None, None, False
            if curated:
                kind, note, ids = curated
                same = bool(ids)                         # chosen by hand: the same person or place
            # people and nations: Egyptians, Philistines, Jews, Gentiles ... (no Bible link)
            stem = re.sub(r"(s|es)$", "", name)
            if kind is None and bid == "1En" and re.search(r"(e|ê)l$|jal$", fold(name).replace("'", "") + "") and fold(name) != name:
                kind, note, ids = "angel", "An angel named in 1 Enoch. Not named in the Bible.", []
            if kind is None and (re.search(r"(ites|ite|ians|eans|ines|ans|ims|ian)$", name) or name in GENTILIC or
                                 (not in_bible and (name in groups or stem in groups))):
                kind, ids = "people", []
            if ids is None:
                cands = sorted({r["id"]: r for r in lookup(name)}.values(), key=lambda r: (-len(r["refs"]), r["id"]))
                ids = [r["id"] for r in cands]
                if kind is None and cands:
                    weight = collections.Counter()
                    for r in cands:
                        weight[KIND_OF_CAT[r["cat"]]] += len(r["refs"]) or 1
                    top, n = weight.most_common(1)[0]
                    kind = top if n >= 0.8 * sum(weight.values()) else "person+place"
                # one Bible person or place of this name: the same one, except people in Maccabees (another
                # age) and in Jasher/Jubilees people first named after Judges, who are only namesakes.
                # A place among namesakes of other kinds (Egypt, a man and a land) is taken as that place.
                if kind in ("place", "other") and len(cands) > 1:
                    same_kind = [r for r in cands if KIND_OF_CAT[r["cat"]] == kind]
                    if len(same_kind) == 1:
                        cands, ids = same_kind, [same_kind[0]["id"]]
                if len(cands) == 1:
                    r = cands[0]
                    if KIND_OF_CAT[r["cat"]] != "person":
                        same = True
                    elif bid in RETELLINGS or bid == "1En":
                        same = r["first"].split(".")[0] in GEN_TO_JDG
            if kind is None:                             # not in the Bible: read the context
                place = person = 0
                for before, after in ctx[name]:
                    bl, al = before.lower(), after.lower()
                    if re.search(r"(city|cities|land|country|mount|mountain|river|wilderness|valley|plain|king|kings|kingdom|prince|governor|borders|coasts|gate|province|men|inhabitants) of\s*$", bl) or re.search(r"\b(mount|river)\s*$", bl):
                        place += 2
                    if re.search(r"\b(in|at|toward|towards|near|unto the city)\s*$", bl):
                        place += 1
                    if re.match(r",?\s*(a|the|that)\s+(city|land|country|place|mountain|river)\b", al):
                        place += 1
                    if re.match(r",?\s*(the\s+)?(son|sons|daughter|wife|brother|father|king|captain|servant|chief)\b", al) or \
                       re.match(r"\s*(said|answered|spake|begat|died|his|her|himself)\b", al) or \
                       re.search(r"\b(son|sons|daughter|wife|brother|servant|servants) of\s*$", bl):
                        person += 2
                kind = "place" if place >= 1 and place >= 3 * person else "person" if person >= 1 and person >= 3 * place else "other"
            ids = ids[:12]
            used.update(ids)
            refs = sorted(refs)
            entries[name] = [kind, " ".join(f"{c}:{v}" for c, v in refs)] + ([note or "", ids, 1 if same else 0] if (note or ids) else [])
        out_books[bid] = dict(sorted(entries.items(), key=lambda kv: fold(kv[0]).lower()))

    bible = {}
    for i in sorted(used):
        r = recs[i]
        refs = r["refs"] or set(r["grefs"])
        bible[i] = [r["label"], KIND_OF_CAT[r["cat"]], r["brief"], r["first"], len(refs)]
    data = {"about": "People and places of the extra-biblical books, built by scripts/build_xnames.py. Bible "
                     "people and places from STEPBible's TIPNR (CC BY 4.0).",
            "kinds": {**KINDS, "person+place": "Person and place"}, "bible": bible, "books": out_books}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    for bid, e in out_books.items():
        k = collections.Counter(x[0] for x in e.values())
        print(f"{bid}: {len(e)} names  " + "  ".join(f"{n} {kk}" for kk, n in k.most_common()))
    print(f"xnames.json: {os.path.getsize(OUT) / 1e3:.0f} KB, {len(bible)} Bible people and places")


if __name__ == "__main__":
    main()
