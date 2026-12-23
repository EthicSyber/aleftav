#!/usr/bin/env bash
# Downloads the open data this app is built from into ./sources (about 500 MB for STEPBible-Data).
# Only needed if you want to rebuild data or add more passages. The app already ships with data.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p sources
cd sources

if [ ! -d STEPBible-Data ]; then
  echo "Cloning STEPBible-Data (CC BY 4.0)…"
  git clone --depth 1 https://github.com/STEPBible/STEPBible-Data
else
  echo "Updating STEPBible-Data…"
  git -C STEPBible-Data pull --ff-only
fi

if [ ! -d bible_databases ]; then
  echo "Fetching public-domain translations from scrollmapper/bible_databases…"
  git clone --depth 1 --filter=blob:none --sparse https://github.com/scrollmapper/bible_databases
  git -C bible_databases sparse-checkout set --no-cone \
    /formats/json/BSB.json /formats/json/KJV.json /formats/json/YLT.json
fi
git -C bible_databases sparse-checkout add /formats/json/KJVA.json   # KJV Apocrypha (1-2 Maccabees)

# Extra-Biblical Reading
if [ ! -d deuterocanonical ]; then
  echo "Fetching 1 Enoch, Jubilees and Jasher (public domain) from scrollmapper/bible_databases_deuterocanonical…"
  git clone --depth 1 https://github.com/scrollmapper/bible_databases_deuterocanonical deuterocanonical
fi
if [ ! -d brenton ]; then
  echo "Fetching Brenton's English Septuagint (public domain, eBible.org USFM, via the basil/bible mirror)…"
  git clone --depth 1 --filter=blob:none --no-checkout https://github.com/basil/bible basil-bible
  git -C basil-bible checkout HEAD -- sources/eng-Brenton_usfm.zip
  mkdir -p brenton && (cd brenton && unzip -q -o ../basil-bible/sources/eng-Brenton_usfm.zip)
fi
if [ ! -d First1KGreek ]; then
  echo "Fetching Swete's Septuagint Greek for 1-4 Maccabees (CC BY-SA 4.0) from First1KGreek…"
  git clone --depth 1 --filter=blob:none --sparse https://github.com/OpenGreekAndLatin/First1KGreek First1KGreek
  git -C First1KGreek sparse-checkout set data/tlg0527/tlg023 data/tlg0527/tlg024 data/tlg0527/tlg025 data/tlg0527/tlg026
fi

echo "Sources ready. Now run:"
echo "  python3 scripts/build_data.py"
echo "  (cd scripts && npm install) && mkdir -p sources/hebcal && node scripts/gen_parsha.mjs sources/hebcal/parsha_raw.json"
echo "  python3 scripts/build_extra.py"
