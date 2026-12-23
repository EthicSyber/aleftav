// "Spell it out": break a Hebrew/Aramaic or Greek word into letters,
// naming each letter and each vowel point, breathing or accent on it.

const HEB_LETTERS = {
  "א": ["Alef", "silent (glottal stop)"], "ב": ["Bet", "b / v"], "ג": ["Gimel", "g"], "ד": ["Dalet", "d"],
  "ה": ["He", "h"], "ו": ["Vav", "v (or vowel)"], "ז": ["Zayin", "z"], "ח": ["Het", "ḥ (throaty h)"],
  "ט": ["Tet", "t"], "י": ["Yod", "y"], "כ": ["Kaf", "k / kh"], "ך": ["Final Kaf", "kh"],
  "ל": ["Lamed", "l"], "מ": ["Mem", "m"], "ם": ["Final Mem", "m"], "נ": ["Nun", "n"], "ן": ["Final Nun", "n"],
  "ס": ["Samekh", "s"], "ע": ["Ayin", "silent (guttural)"], "פ": ["Pe", "p / f"], "ף": ["Final Pe", "f"],
  "צ": ["Tsade", "ts"], "ץ": ["Final Tsade", "ts"], "ק": ["Qof", "q (k)"], "ר": ["Resh", "r"],
  "ש": ["Shin / Sin", "sh / s"], "ת": ["Tav", "t"],
};
const BEGADKEPHAT = { "ב": ["Bet", "b"], "ג": ["Gimel", "g"], "ד": ["Dalet", "d"], "כ": ["Kaf", "k"], "פ": ["Pe", "p"], "ת": ["Tav", "t"] };
const BEGADKEPHAT_SOFT = { "ב": "v", "כ": "kh", "פ": "f" };

const HEB_MARKS = {
  "ְ": ["sheva", "ə or silent"], "ֱ": ["hataf segol", "ĕ"], "ֲ": ["hataf patah", "ă"],
  "ֳ": ["hataf qamats", "ŏ"], "ִ": ["hiriq", "i"], "ֵ": ["tsere", "ē"], "ֶ": ["segol", "e"],
  "ַ": ["patah", "a"], "ָ": ["qamats", "ā"], "ֹ": ["holam", "ō"], "ֺ": ["holam", "ō"],
  "ֻ": ["qubuts", "u"], "ׇ": ["qamats qatan", "o"], "ֽ": ["meteg", "secondary stress"],
  "ֿ": ["rafe", "soft"],
};
const CANTILLATION = /[֑-֯]/;

/** Hebrew / Aramaic: one tile per consonant, with its points listed under it. */
export function spellHebrew(word) {
  const tiles = [];
  let cur = null;
  for (const ch of word) {
    if (HEB_LETTERS[ch]) {
      cur = { glyph: ch, base: ch, name: HEB_LETTERS[ch][0], sound: HEB_LETTERS[ch][1], marks: [] };
      tiles.push(cur);
      continue;
    }
    if (!cur) continue;
    cur.glyph += ch;
    if (ch === "ּ") cur.dagesh = true;
    else if (ch === "ׁ") cur.shin = "shin";
    else if (ch === "ׂ") cur.shin = "sin";
    else if (HEB_MARKS[ch]) cur.marks.push(HEB_MARKS[ch]);
    else if (CANTILLATION.test(ch)) cur.accent = true;
  }
  for (const t of tiles) {
    if (t.shin === "shin") { t.name = "Shin"; t.sound = "sh"; }
    if (t.shin === "sin") { t.name = "Sin"; t.sound = "s"; }
    const hasVowel = t.marks.some(m => m[0] !== "meteg");
    if (t.base === "ו" && t.dagesh && !hasVowel) {
      t.name = "Vav + dot"; t.sound = "ū (shureq vowel)"; t.dagesh = false;
    } else if (t.base === "ו" && t.marks.some(m => m[0] === "holam") && !hasVowelOtherThan(t, "holam")) {
      t.name = "Vav + holam"; t.sound = "ō (holam male)"; t.marks = t.marks.filter(m => m[0] !== "holam");
    } else if (t.dagesh && BEGADKEPHAT[t.base]) {
      t.sound = BEGADKEPHAT[t.base][1] + " (hard: dagesh)";
    } else if (t.dagesh) {
      t.sound += " (doubled: dagesh)";
    } else if (BEGADKEPHAT_SOFT[t.base]) {
      t.sound = BEGADKEPHAT_SOFT[t.base];
    }
    const notes = t.marks.map(m => `${m[0]} · ${m[1]}`);
    if (t.accent) notes.push("accent mark (chanting / stress)");
    t.notes = notes;
  }
  return tiles;
}
function hasVowelOtherThan(t, name) { return t.marks.some(m => m[0] !== name && m[0] !== "meteg"); }

const GRK_LETTERS = {
  "α": ["Alpha", "a"], "β": ["Beta", "b"], "γ": ["Gamma", "g (ng before γ κ χ ξ)"], "δ": ["Delta", "d"],
  "ε": ["Epsilon", "e (short)"], "ζ": ["Zeta", "z / dz"], "η": ["Eta", "ē (long e)"], "θ": ["Theta", "th"],
  "ι": ["Iota", "i"], "κ": ["Kappa", "k"], "λ": ["Lambda", "l"], "μ": ["Mu", "m"], "ν": ["Nu", "n"],
  "ξ": ["Xi", "x (ks)"], "ο": ["Omicron", "o (short)"], "π": ["Pi", "p"], "ρ": ["Rho", "r"],
  "σ": ["Sigma", "s"], "ς": ["Final sigma", "s"], "τ": ["Tau", "t"], "υ": ["Upsilon", "u / y"],
  "φ": ["Phi", "ph (f)"], "χ": ["Chi", "ch (kh)"], "ψ": ["Psi", "ps"], "ω": ["Omega", "ō (long o)"],
};
const GRK_MARKS = {
  "̓": "smooth breathing (no h)", "̔": "rough breathing (adds h)", "́": "acute accent (stress)",
  "̀": "grave accent (stress)", "͂": "circumflex accent (stress)", "ͅ": "iota subscript (silent ι)",
  "̈": "diaeresis (separate vowel)",
};

/** Greek: one tile per letter, with breathings and accents listed. */
export function spellGreek(word) {
  const tiles = [];
  let cur = null;
  for (const ch of word.normalize("NFD")) {
    const low = ch.toLowerCase();
    if (GRK_LETTERS[low]) {
      cur = { glyph: ch, name: (ch !== low ? "Capital " : "") + GRK_LETTERS[low][0], sound: GRK_LETTERS[low][1], notes: [] };
      tiles.push(cur);
    } else if (cur && GRK_MARKS[ch]) {
      cur.glyph += ch;
      cur.notes.push(GRK_MARKS[ch]);
      if (ch === "̔") cur.sound = "h + " + cur.sound;
    }
  }
  // Two vowels written together that make one sound (a diphthong), e.g. ου = "ou".
  const DIPH = { "αι": "ai (as in aisle)", "ει": "ei (as in eight)", "οι": "oi (as in oil)", "υι": "ui (we)",
    "αυ": "au (as in out)", "ευ": "eu (e-oo)", "ηυ": "ēu", "ου": "ou (as in soup)" };
  const base = g => g.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  for (let n = 1; n < tiles.length; n++) {
    const pair = base(tiles[n - 1].glyph) + base(tiles[n].glyph);
    const hasDiaeresis = tiles[n].notes.some(x => x.startsWith("diaeresis"));
    if (DIPH[pair] && !hasDiaeresis) {
      tiles[n - 1].notes.push(`with next letter: ${pair} = ${DIPH[pair]}`);
      tiles[n].notes.push(`with previous letter: ${pair}`);
      if (tiles[n].sound.startsWith("h + ")) {          // breathing sits on the 2nd vowel but sounds before the pair
        tiles[n].sound = tiles[n].sound.slice(4);
        tiles[n - 1].sound = "h + " + tiles[n - 1].sound;
      }
    }
  }
  tiles.forEach(t => { t.glyph = t.glyph.normalize("NFC"); });
  return tiles;
}

/** Transliteration with stressed syllable marked. STEP writes Hebrew as "be.re.Shit" (capital = stress). */
export function syllables(translit) {
  if (!translit) return "";
  if (!translit.includes(".")) return escapeHtml(translit);
  return translit.split(".").map(s => /[A-Z]/.test(s)
    ? `<b title="stressed syllable">${escapeHtml(s.toLowerCase())}</b>`
    : escapeHtml(s.toLowerCase())).join("·");
}

export function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/** Strip vowel points / accents for display options and for search. */
export function stripCantillation(s) { return s.replace(/[֑-ֽ֯׀׃-׆]/g, ""); }
export function stripPoints(s) { return stripCantillation(s).replace(/[ְ-ׇּׁׂ]/g, ""); }
export function fold(s) {
  return String(s || "").normalize("NFD").replace(/\p{M}/gu, "").replace(/[־]/g, " ").toLowerCase();
}

/** Greek text in English letters (the same style as the Bible data: ē, ō, ch, th, h for rough breathing). */
const GRK_TL = { α: "a", β: "b", γ: "g", δ: "d", ε: "e", ζ: "z", η: "ē", θ: "th", ι: "i", κ: "k", λ: "l", μ: "m", ν: "n",
  ξ: "x", ο: "o", π: "p", ρ: "r", σ: "s", ς: "s", ϲ: "s", τ: "t", υ: "y", φ: "ph", χ: "ch", ψ: "ps", ω: "ō" };
const GRK_VOWEL = /[αεηιουω]/;
export function greekTranslit(text) {
  return text.normalize("NFD").split(/(\s+)/).map(word => {
    // letters with their marks: [{ l: "α", rough, diaeresis }]
    const L = [];
    for (const ch of word) {
      const low = ch.toLowerCase();
      if (GRK_TL[low]) L.push({ l: low, upper: ch !== low, rough: false, dia: false });
      else if (ch === "\u0314" && L.length) L[L.length - 1].rough = true;
      else if (ch === "\u0308" && L.length) L[L.length - 1].dia = true;
      else if (/\p{M}/u.test(ch)) { /* accents, smooth breathing, iota subscript: not written */ }
      else L.push({ raw: ch });
    }
    const letters = L.filter(x => x.raw === undefined);
    const allCaps = letters.length > 1 && letters.every(x => x.upper);
    const isDiph = (a, b) => a && b && a.l && b.l && !b.dia &&
      ((/[αεηο]/.test(a.l) && b.l === "υ") || (a.l === "υ" && b.l === "ι") || (/[αεο]/.test(a.l) && b.l === "ι"));
    let out = "", first = true;
    for (let n = 0; n < L.length; n++) {
      const c = L[n], nx = L[n + 1], pv = L[n - 1];
      if (c.raw !== undefined) { out += c.raw; continue; }
      let s = GRK_TL[c.l];
      const withNext = isDiph(c, nx), withPrev = isDiph(pv, c);
      if (c.l === "υ" && (withPrev || withNext)) s = "u";                     // αυ ευ ηυ ου, υι
      if (c.l === "γ" && nx && /[γκξχ]/.test(nx.l || "")) s = "n";            // γγ = ng
      if (c.l === "ρ" && c.rough) s = "rh";
      if (!withPrev && GRK_VOWEL.test(c.l) && (c.rough || (withNext && nx.rough))) s = "h" + s;
      if (allCaps ? first : c.upper) s = s[0].toUpperCase() + s.slice(1);
      first = false;
      out += s;
    }
    return out;
  }).join("");
}
