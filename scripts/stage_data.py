#!/usr/bin/env python3
"""Copy the built data (./data) into the three data packages before building them.

  python3 scripts/stage_data.py      then      python3 -m build packages/aleftav-bible   (etc.)
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
PK = os.path.join(ROOT, "packages")

PLAN = {
    "aleftav-bible/src/aleftav_bible/data": ["index.json", "morph.json", "lemmas.json", "forms.json",
                                             "chapters", "lex", "conc", "text"],
    "aleftav-parsha/src/aleftav_parsha/data": ["parsha.json"],
    "aleftav-extra/src/aleftav_extra/data": ["extra"],
}


def main():
    for dest, items in PLAN.items():
        out = os.path.join(PK, dest)
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        for it in items:
            src = os.path.join(DATA, it)
            (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, os.path.join(out, it))
        n = sum(len(f) for _, _, f in os.walk(out))
        print(f"{dest.split('/')[0]}: {n} files")
    left = set(os.listdir(DATA)) - {i for v in PLAN.values() for i in v}
    if left:
        print("not packaged:", ", ".join(sorted(left)))


if __name__ == "__main__":
    main()
