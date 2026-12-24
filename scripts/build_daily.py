"""Build the verse for today: src/aleftav/web/daily.json.

Each day of the week reads one aliyah of the coming Shabbat's portion: the first on Sunday, the second on
Monday ... the seventh on Shabbat. This is the traditional daily division of the weekly portion. For each
aliyah of the annual cycle, one verse is chosen here by hand. The website, `aleftav today` and
parsha.verse_for_today() show the verse from today's aliyah, a verse shared by everyone reading the same
portion that day.

Every verse is checked against the parsha data: it must exist and fall inside its aliyah (English verse
numbering). Ranges of up to three verses are allowed.

  python3 scripts/build_daily.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "aleftav", "web", "daily.json")

# portion: the verse for each of its seven aliyot (Sunday ... Shabbat)
PICKS = """
Bereshit: Gen 1:1 | Gen 2:7 | Gen 3:9 | Gen 4:7 | Gen 4:21 | Gen 5:24 | Gen 6:8
Noach: Gen 6:9 | Gen 7:1 | Gen 8:1 | Gen 8:22 | Gen 9:13 | Gen 9:26 | Gen 11:9
Lech-Lecha: Gen 12:2 | Gen 13:4 | Gen 13:8 | Gen 14:19 | Gen 15:6 | Gen 17:1 | Gen 17:7
Vayera: Gen 18:14 | Gen 18:25 | Gen 19:16 | Gen 21:1 | Gen 21:17 | Gen 21:33 | Gen 22:8
Chayei Sara: Gen 23:4 | Gen 24:1 | Gen 24:12 | Gen 24:27 | Gen 24:67 | Gen 25:8 | Gen 25:17
Toldot: Gen 26:4 | Gen 26:12 | Gen 26:22 | Gen 26:24 | Gen 27:27 | Gen 28:3 | Gen 28:5
Vayetzei: Gen 28:16 | Gen 29:11 | Gen 29:20 | Gen 30:22 | Gen 31:3 | Gen 31:42 | Gen 31:49
Vayishlach: Gen 32:10 | Gen 32:28 | Gen 32:30 | Gen 33:11 | Gen 35:11 | Gen 35:12 | Gen 36:31
Vayeshev: Gen 37:3 | Gen 37:22 | Gen 37:35 | Gen 38:26 | Gen 39:2 | Gen 39:9 | Gen 40:8
Miketz: Gen 41:14 | Gen 41:16 | Gen 41:52 | Gen 42:18 | Gen 43:14 | Gen 43:29 | Gen 43:30
Vayigash: Gen 44:18 | Gen 45:5 | Gen 45:8 | Gen 45:27 | Gen 46:3 | Gen 46:30 | Gen 47:27
Vayechi: Gen 48:3 | Gen 48:16 | Gen 48:20 | Gen 49:18 | Gen 49:25 | Gen 50:20 | Gen 50:24
Shemot: Exo 1:17 | Exo 1:21 | Exo 2:24 | Exo 3:14 | Exo 4:12 | Exo 4:31 | Exo 5:1
Vaera: Exo 6:7 | Exo 6:26 | Exo 7:5 | Exo 8:10 | Exo 8:22 | Exo 9:16 | Exo 9:29
Bo: Exo 10:2 | Exo 10:23 | Exo 11:3 | Exo 12:13 | Exo 12:27 | Exo 12:42 | Exo 13:14
Beshalach: Exo 13:21 | Exo 14:14 | Exo 14:15 | Exo 15:2 | Exo 16:10 | Exo 16:15 | Exo 17:12
Yitro: Exo 18:11 | Exo 18:21 | Exo 18:24 | Exo 19:5 | Exo 19:8 | Exo 20:2 | Exo 20:20
Mishpatim: Exo 21:1 | Exo 21:24 | Exo 22:21 | Exo 23:4 | Exo 23:9 | Exo 23:20 | Exo 24:7
Terumah: Exo 25:8 | Exo 25:22 | Exo 26:6 | Exo 26:30 | Exo 26:33 | Exo 27:8 | Exo 27:9
Tetzaveh: Exo 27:20 | Exo 28:29 | Exo 28:36 | Exo 29:18 | Exo 29:37 | Exo 29:45 | Exo 30:8
Ki Tisa: Exo 31:13 | Exo 33:11 | Exo 33:14 | Exo 33:19 | Exo 34:6 | Exo 34:10 | Exo 34:29
Vayakhel: Exo 35:5 | Exo 35:21 | Exo 35:31 | Exo 36:13 | Exo 37:9 | Exo 37:17 | Exo 38:8
Pekudei: Exo 38:21 | Exo 39:7 | Exo 39:30 | Exo 39:43 | Exo 40:15 | Exo 40:25 | Exo 40:34
Vayikra: Lev 1:1 | Lev 2:1 | Lev 2:13 | Lev 3:1 | Lev 4:2 | Lev 4:31 | Lev 6:7
Tzav: Lev 6:13 | Lev 7:1 | Lev 7:12 | Lev 8:12 | Lev 8:21 | Lev 8:22 | Lev 8:35
Shmini: Lev 9:6 | Lev 9:23 | Lev 10:3 | Lev 10:12 | Lev 10:20 | Lev 11:2 | Lev 11:44
Tazria: Lev 12:3 | Lev 13:17 | Lev 13:23 | Lev 13:28 | Lev 13:39 | Lev 13:46 | Lev 13:58
Metzora: Lev 14:2 | Lev 14:20 | Lev 14:21 | Lev 14:34 | Lev 14:57 | Lev 15:28 | Lev 15:31
Achrei Mot: Lev 16:2 | Lev 16:21 | Lev 16:30 | Lev 17:5 | Lev 18:5 | Lev 18:21 | Lev 18:30
Kedoshim: Lev 19:2 | Lev 19:18 | Lev 19:32 | Lev 19:34 | Lev 20:7 | Lev 20:8 | Lev 20:26
Emor: Lev 21:6 | Lev 22:9 | Lev 22:32 | Lev 23:3 | Lev 23:27 | Lev 23:40 | Lev 24:2
Behar: Lev 25:10 | Lev 25:17 | Lev 25:23 | Lev 25:25 | Lev 25:35 | Lev 25:42 | Lev 26:2
Bechukotai: Lev 26:3 | Lev 26:6 | Lev 26:12 | Lev 27:2 | Lev 27:21 | Lev 27:28 | Lev 27:30
Bamidbar: Num 1:1 | Num 1:54 | Num 2:2 | Num 3:12 | Num 3:38 | Num 3:41 | Num 4:4
Nasso: Num 4:37 | Num 4:49 | Num 5:7 | Num 6:24-26 | Num 7:1 | Num 7:48 | Num 7:89
Beha'alotcha: Num 8:2 | Num 8:15 | Num 9:2 | Num 9:18 | Num 10:29 | Num 10:35 | Num 12:3
Sh'lach: Num 13:20 | Num 14:7 | Num 14:18 | Num 14:31 | Num 15:16 | Num 15:25 | Num 15:40
Korach: Num 16:5 | Num 16:19 | Num 16:22 | Num 16:48 | Num 17:8 | Num 18:20 | Num 18:21
Chukat: Num 19:2 | Num 20:6 | Num 20:8 | Num 20:16 | Num 21:8 | Num 21:17 | Num 21:34
Balak: Num 22:12 | Num 22:18 | Num 22:38 | Num 23:10 | Num 23:19 | Num 24:5 | Num 24:17
Pinchas: Num 25:12 | Num 26:11 | Num 27:4 | Num 27:16-17 | Num 28:2 | Num 29:1 | Num 29:12
Matot: Num 30:2 | Num 31:2 | Num 31:23 | Num 31:28 | Num 31:49 | Num 32:18 | Num 32:23
Masei: Num 33:2 | Num 33:38 | Num 33:53 | Num 34:29 | Num 35:2 | Num 35:34 | Num 36:13
Devarim: Deu 1:6 | Deu 1:11 | Deu 1:31 | Deu 1:39 | Deu 2:7 | Deu 2:36 | Deu 3:22
Vaetchanan: Deu 4:4 | Deu 4:39 | Deu 4:44 | Deu 5:6 | Deu 5:29 | Deu 6:4-5 | Deu 7:9
Eikev: Deu 8:3 | Deu 8:18 | Deu 9:29 | Deu 10:8 | Deu 10:12 | Deu 11:13 | Deu 11:22
Re'eh: Deu 11:26 | Deu 12:28 | Deu 13:4 | Deu 14:2 | Deu 14:29 | Deu 15:11 | Deu 16:15
Shoftim: Deu 16:20 | Deu 17:19 | Deu 18:2 | Deu 18:13 | Deu 18:15 | Deu 20:4 | Deu 20:19
Ki Teitzei: Deu 21:14 | Deu 22:4 | Deu 23:5 | Deu 23:14 | Deu 23:24 | Deu 24:13 | Deu 24:19
Ki Tavo: Deu 26:8 | Deu 26:15 | Deu 26:18 | Deu 27:9 | Deu 28:6 | Deu 28:9 | Deu 29:9
Nitzavim: Deu 29:10 | Deu 29:13 | Deu 29:29 | Deu 30:6 | Deu 30:9 | Deu 30:14 | Deu 30:19
Vayeilech: Deu 31:3 | Deu 31:6 | Deu 31:8 | Deu 31:12 | Deu 31:19 | Deu 31:23 | Deu 31:26
Ha'azinu: Deu 32:4 | Deu 32:10 | Deu 32:13 | Deu 32:20 | Deu 32:39 | Deu 32:43 | Deu 32:47
Vezot Haberakhah: Deu 33:4 | Deu 33:12 | Deu 33:16 | Deu 33:19 | Deu 33:26 | Deu 33:27 | Deu 34:10
""".strip()

ABOUT = ("A verse for today, from today's aliyah of the week's Torah portion (Sunday the first aliyah ... Shabbat "
         "the seventh). One verse per aliyah of the annual cycle, chosen by hand in scripts/build_daily.py.")


def main():
    sys.path.insert(0, os.path.join(ROOT, "src"))
    os.environ.setdefault("ALEFTAV_DATA", os.path.join(ROOT, "data"))
    import aleftav
    from aleftav import _data
    P = _data.load("parsha.json")
    errors, out, seen = [], [], set()
    lines = [l for l in PICKS.splitlines() if l.strip()]
    single = {n for n in P["portions"] if not any(n != m and n.startswith(m + "-") for m in P["portions"])
              and not any(n == f"{a}-{b}" for a in P["portions"] for b in P["portions"])}
    for line in lines:
        name, refs = line.split(":", 1)
        name, refs = name.strip(), [r.strip() for r in refs.split("|")]
        por = P["portions"].get(name)
        if not por:
            errors.append(f"{name}: no such portion")
            continue
        seen.add(name)
        if len(refs) != 7:
            errors.append(f"{name}: {len(refs)} verses, need 7")
        for n, (ref, al) in enumerate(zip(refs, por["aliyot"]), 1):
            m = re.fullmatch(r"(\w{3}) (\d+):(\d+)(?:-(\d+))?", ref)
            if not m:
                errors.append(f"{name} {n}: {ref}: not 'Book C:V' or 'Book C:V-V'")
                continue
            b, c, v1, v2 = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4) or m.group(3))
            rb, c1, s1, c2, s2 = al["r"]
            inside = lambda cc, vv: b == rb and (c1, s1) <= (cc, vv) <= (c2, s2)
            if not (inside(c, v1) and inside(c, v2)):
                errors.append(f"{name} aliyah {n}: {ref} is outside {rb} {c1}:{s1}-{c2}:{s2}")
            if v2 < v1 or v2 - v1 > 2:
                errors.append(f"{name} {n}: {ref}: ranges are 1-3 verses")
            try:
                vs = aleftav.passage(ref)
                if len(vs) != v2 - v1 + 1 or not all(v.text() for v in vs):
                    errors.append(f"{name} {n}: {ref}: missing verses")
            except Exception as e:  # noqa: BLE001
                errors.append(f"{name} {n}: {ref}: {e}")
            out.append([b, c, v1, v2])
    missing = sorted(n for n in single if n not in seen and "-" not in n.replace("Lech-Lecha", ""))
    if missing:
        errors.append("portions with no verses: " + ", ".join(missing))
    if errors:
        print("\n".join(errors))
        sys.exit("daily.json not written")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"about": ABOUT, "verses": out}, f, separators=(",", ":"))
    print(f"daily.json: {len(out)} verses, one for each aliyah of {len(seen)} portions")


if __name__ == "__main__":
    main()
