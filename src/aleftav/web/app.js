import { spellHebrew, spellGreek, syllables, escapeHtml as esc, stripCantillation, stripPoints, fold, greekTranslit } from "./spell.js";

/* ------------------------------------------------------------------ */
/* State                                                               */
/* ------------------------------------------------------------------ */
const store = {
  get(k, d) { try { const v = localStorage.getItem("ss." + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem("ss." + k, JSON.stringify(v)); } catch (e) { /* storage unavailable */ } },
  del(k) { try { localStorage.removeItem("ss." + k); } catch (e) {} },
  keys(prefix) { try { return Object.keys(localStorage).filter(k => k.startsWith("ss." + prefix)).map(k => k.slice(3)); } catch (e) { return []; } },
};

const S = {
  index: null, lex: {}, morph: {}, conc: {},
  lexB: new Set(), concB: new Set(),   // which lexicon / concordance files are loaded
  lemmas: null, forms: null, text: {}, textFold: {},
  mode: "home",                    // "home" | "bible" | "parsha" | "extra"
  parsha: null, portion: null,     // parsha data; the portion being read (banner + dimming)
  sched: store.get("sched", "diaspora"),
  cycle: store.get("cycle", "annual"),   // "annual" | "triennial"
  xIndex: null, xChapters: new Map(), xcur: null, xtrs: store.get("xtrs", null),
  xText: null, xFold: null,
  xIdx: {}, xWord: null, xKind: "en", xFilter: "",   // extra-reading word index; the word being studied
  xNames: null, xName: null, xList: "words",          // people and places index; the name being studied
  chapters: new Map(),
  cur: null,                       // "Jhn.1"
  view: store.get("view", "parallel"),
  trs: store.get("trs", ["BSB", "KJV"]).filter(t => ["BSB", "KJV", "YLT"].includes(t)),
  sel: null,                       // { v, i }
  noteVerse: null,                 // verse number for the Notes tab
  tab: "word",
  opts: Object.assign({ points: true, cant: false, translit: true, orig: true, size: 19 }, store.get("opts", {})),
  lastSearch: "",
};

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

const EDITIONS = [
  ["NA28", "Nestle-Aland 28th ed. (2012), the standard critical text"],
  ["NA27", "Nestle-Aland 27th ed."],
  ["SBL", "SBL Greek New Testament (2010)"],
  ["Tyn", "Tyndale House Greek New Testament (2017)"],
  ["WH", "Westcott & Hort (1881)"],
  ["Treg", "Tregelles (1857–79)"],
  ["TR", "Textus Receptus, the Greek text behind the KJV"],
  ["Byz", "Byzantine majority text"],
];
const HEB_TYPES = {
  L: "Leningrad Codex reading (the base manuscript)",
  Q: "Qere: the reading the scribes said to read aloud",
  K: "Ketiv: the written consonants the Qere replaces",
  R: "Restored: missing from the Leningrad Codex, restored from a parallel passage",
  X: "Extra: words found in the Greek Septuagint, put back into Hebrew by BHS/BHK editors",
  A: "the Aleppo Codex reads differently",
  B: "the BHS printed edition reads differently",
  H: "the Ben Chaim (Second Rabbinic) Bible reads differently",
  P: "manuscripts punctuate this differently",
};
const ALL_EDITIONS = "NA28+NA27+Tyn+SBL+WH+Treg+TR+Byz";
let BOOK_ALIASES = {};
const EXTRA_ALIASES = {
  gn: "Gen", ge: "Gen", ex: "Exo", exod: "Exo", lv: "Lev", nm: "Num", dt: "Deu", deut: "Deu", josh: "Jos",
  judg: "Jdg", jg: "Jdg", ru: "Rut", ps: "Psa", psalm: "Psa", pss: "Psa", pr: "Pro", prov: "Pro", eccl: "Ecc",
  qoh: "Ecc", song: "Sng", sos: "Sng", songofsolomon: "Sng", canticles: "Sng", is: "Isa", ezek: "Ezk", eze: "Ezk",
  ez: "Ezk", dn: "Dan", joel: "Jol", am: "Amo", ob: "Oba", obad: "Oba", jnh: "Jon", nah: "Nam", zeph: "Zep",
  zech: "Zec", mt: "Mat", matt: "Mat", mk: "Mrk", mar: "Mrk", lk: "Luk", jn: "Jhn", joh: "Jhn", ac: "Act",
  ro: "Rom", phil: "Php", phlm: "Phm", philem: "Phm", jude: "Jud", apoc: "Rev", revelations: "Rev",
  "1jn": "1Jn", "2jn": "2Jn", "3jn": "3Jn", "1sam": "1Sa", "2sam": "2Sa", "1kgs": "1Ki", "2kgs": "2Ki",
  "1chr": "1Ch", "2chr": "2Ch", "1cor": "1Co", "2cor": "2Co", "1thess": "1Th", "2thess": "2Th",
  "1tim": "1Ti", "2tim": "2Ti", "1pet": "1Pe", "2pet": "2Pe",
};

/* ------------------------------------------------------------------ */
/* Data loading                                                        */
/* ------------------------------------------------------------------ */
/* The Name in English gloss and dictionary text (not in the translations, which are shown exactly as
   published): "Yahweh"/"Jehovah" as LORD, like English Bibles; the Name in transliteration as YHWH.
   Same rules as respect_text() in bible.py. */
const NAME_TEXT = [[/YHWH\|Yahweh/g, "LORD"], [/<i>ye\.ho\.v[ai]h<\/i>/g, "<i>YHWH</i>"], [/\b(?:Yahweh|Jehovah|JEHOVAH|YAHWEH)\b/g, "LORD"]];
function respectText(s) {
  if (!s || !/ahweh|ehovah|EHOVAH|ye\.ho\.v|AHWEH/.test(s)) return s;
  for (const [re, rep] of NAME_TEXT) s = s.replace(re, rep);
  return s;
}
async function getJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
async function loadChapter(id) {
  if (!S.chapters.has(id)) {
    const ch = await getJSON(`data/chapters/${id}.json`);
    const heb = ch.lang === "hbo";
    // The data files leave out empty fields to stay small; fill the defaults back in.
    for (const v of ch.verses) for (const w of v.words) {
      w.text ||= "[ ]";   // a few Qere/Ketiv places have no written word, only a note
      w.gloss = respectText(w.gloss ?? ""); w.translit ??= ""; w.grammar ??= ""; w.strong ??= "";
      if (w.sense) w.sense = respectText(w.sense);
      w.lang ||= heb ? "Hebrew" : "Greek";
      (w.parts || []).forEach(p => { p.text ??= ""; p.gloss = respectText(p.gloss ?? ""); p.grammar ??= ""; p.main ??= false; });
      if (heb) {
        w.type ||= "L";
        if (!w.sense) { const m = (w.parts || []).find(p => p.main) || (w.parts || [])[0]; w.sense = (m && m.gloss) || ""; }
      } else if (w.editions == null) w.editions = ALL_EDITIONS;
    }
    S.chapters.set(id, ch);
    for (const k of S.chapters.keys()) {            // keep at most ~30 chapters in memory
      if (S.chapters.size <= 30) break;
      if (k !== id && k !== S.cur) S.chapters.delete(k);
    }
  }
  return S.chapters.get(id);
}
// Lexicon and concordance files are split by the first three characters of the Strong's number (H0430G -> H04).
async function ensureBuckets(ids, dir, loaded, into) {
  const need = [...new Set(ids.filter(Boolean).map(id => id.slice(0, 3)))].filter(b => !loaded.has(b));
  await Promise.all(need.map(async b => {
    try {
      const got = await getJSON(`data/${dir}/${b}.json`);
      for (const k in got) {
        const e = got[k];
        if (dir === "conc") e.forEach(r => { r[2] = respectText(r[2]); });
        else { e.gloss = respectText(e.gloss); e.def = respectText(e.def); (e.senses || []).forEach(x => { x.gloss = respectText(x.gloss); }); }
      }
      Object.assign(into, got);
    } catch (e) { /* no entries in that range */ }
    loaded.add(b);
  }));
}
const ensureLex = ids => ensureBuckets(ids, "lex", S.lexB, S.lex);
const ensureConc = ids => ensureBuckets(ids, "conc", S.concB, S.conc);

/* ------------------------------------------------------------------ */
/* Helpers                                                             */
/* ------------------------------------------------------------------ */
const isHeb = ch => ch.lang === "hbo";
function showText(w, heb) {
  if (!heb) return w.text.replace(/¶/g, "");
  let t = w.text.replace(/\\/g, "").replace(/\s+[פס]$/, "");
  if (!S.opts.cant) t = stripCantillation(t);
  if (!S.opts.points) t = stripPoints(t);
  return t;
}
function isVariant(w) {
  if (w.lang === "Greek") return !!w.editions && !/\bNA28\b/.test(w.editions);
  return (w.type || "L") !== "L";
}
// Per-chapter summary of each Strong's number: [lemma group (eStrong), loan language].
function lxOf(strong) { const ch = S.chapters.get(S.cur); return (ch && ch.lx && ch.lx[strong]) || []; }
function isLoan(w) { return w.lang === "Aramaic" || lxOf(w.strong)[1] === "Aramaic"; }
function bookName(code) { return (S.index.books.find(b => b.id === code) || {}).name || code; }
function refLabel(ref) {
  const [b, c, v] = ref.split(".");
  if (b.startsWith("X-")) {
    const xb = S.xIndex && S.xIndex.books.find(x => x.id === b.slice(2));
    return `${xb ? xb.name : b.slice(2)} ${c}${v !== undefined ? ":" + v : ""}`;
  }
  if (v === undefined) return `${bookName(b)} ${c}`;
  return v === "0" ? `${bookName(b)} ${c}, title` : `${bookName(b)} ${c}:${v}`;
}
// "Genesis 1–6 & John 1–6", worked out from whatever chapters are built.
function coverage() {
  if (S.index.coverage) return S.index.coverage;
  const byBook = [];
  S.index.chapters.forEach(c => {
    const last = byBook[byBook.length - 1];
    if (last && last.name === c.bookName) last.chs.push(c.chapter); else byBook.push({ name: c.bookName, chs: [c.chapter] });
  });
  return byBook.map(b => `${b.name} ${b.chs.length > 1 ? `${b.chs[0]}–${b.chs[b.chs.length - 1]}` : b.chs[0]}`).join(" & ");
}
function normGloss(g) {
  return (g || "").toLowerCase().replace(/[.,;:!?·“”"‘’()—–\-]/g, " ").replace(/\[|\]/g, "").replace(/\s+/g, " ").trim() || "—";
}
function parseSense(s) {
  // Hebrew  ": beginning»first:1_beginning"   Greek ": speak»to speak|1_speak/ask"   Names "Simon»Simon|Peter@Mat.4.18"
  if (!s) return null;
  const [left, right] = s.split("»");
  const here = left.replace(/^:\s*/, "").trim();
  if (!right) return { here };
  const m = right.match(/^(.*?)[:|](\d+)_(.*)$/) || right.match(/^(.*?)[:|](.*)$/);
  const out = { here, lemmaGloss: m ? m[1] : right };
  if (m && m.length === 4) { out.num = m[2]; out.label = m[3].replace(/_/g, " "); }
  else if (m) {
    const at = (m[2] || "").match(/^(.*?)@(.*)$/);
    if (at) { out.person = at[1]; out.personRef = at[2].replace(/-.*$/, ""); }
  }
  return out;
}
function parseMorph(code) {
  const txt = S.morph[code];
  if (!txt) return [];
  return txt.split(";").map(p => p.trim()).filter(Boolean).map(p => {
    const [k, ...v] = p.split("=");
    return [k.trim(), v.join("=").replace(/\(hence.*?\)/, "").trim()];
  });
}
function grammarCodes(w) {
  if (w.lang === "Greek") return [w.grammar];
  return (w.parts || []).map(p => p.grammar).filter(Boolean);
}

/* ------------------------------------------------------------------ */
/* Top bar                                                             */
/* ------------------------------------------------------------------ */
function buildTopbar() {
  const bsel = $("#book");
  bsel.innerHTML = [["OT", "Old Testament"], ["NT", "New Testament"]].map(([t, label]) => {
    const bs = S.index.books.filter(b => b.testament === t);
    return bs.length ? `<optgroup label="${label}">${bs.map(b => `<option value="${b.id}">${esc(b.name)}</option>`).join("")}</optgroup>` : "";
  }).join("");
  bsel.addEventListener("change", () => {
    if (S.mode === "extra") { const b = S.xIndex.books.find(x => x.id === bsel.value); go(`X-${b.id}.${b.chapters[0]}`); return; }
    const b = S.index.books.find(x => x.id === bsel.value); go(`${b.id}.${b.chapters[0]}`);
  });
  $("#chap").addEventListener("change", () => go(`${S.mode === "extra" ? "X-" : ""}${bsel.value}.${$("#chap").value}`));
  $$("[data-mode]").forEach(b => b.addEventListener("click", () => {
    if (b.dataset.mode === "bible") go(store.get("last", S.index.chapters[0].id));
    else if (b.dataset.mode === "parsha") showParsha();
    else go(store.get("xlast", "X-1En.1"));
  }));

  $("#trChips").innerHTML = bibleChips();
  $("#trChips").addEventListener("click", e => {
    if (e.target.closest("[data-orig]")) { setOrig(!S.opts.orig); return; }
    const b = e.target.closest("[data-tr]"); if (!b) return;
    const id = b.dataset.tr;
    if (S.mode === "extra") {
      const xb = xBook(), all = xSources(xb).map(t => t.id), on = xOn(xb);
      S.xtrs = on.includes(id) ? on.filter(x => x !== id) : all.filter(x => x === id || on.includes(x));
      store.set("xtrs", S.xtrs); syncTopbar(); renderExtra(); return;
    }
    S.trs = S.trs.includes(id) ? S.trs.filter(x => x !== id) : S.index.translations.map(t => t.id).filter(x => x === id || S.trs.includes(x));
    store.set("trs", S.trs); syncTopbar(); renderReader();
  });

  $$("[data-view]").forEach(b => b.addEventListener("click", () => {
    S.view = b.dataset.view; store.set("view", S.view); syncTopbar(); renderReader();
  }));

  const btn = $("#settingsBtn"), pop = $("#settings");
  btn.addEventListener("click", () => { const o = pop.classList.toggle("open"); btn.setAttribute("aria-expanded", o); });
  document.addEventListener("click", e => { if (!e.target.closest(".menu")) { pop.classList.remove("open"); btn.setAttribute("aria-expanded", "false"); } });
  $$("[data-theme]", pop).forEach(b => {
    b.addEventListener("click", () => {
      document.documentElement.dataset.theme = b.dataset.theme;
      try { localStorage.setItem("ss.theme", b.dataset.theme); } catch (e) {}
      syncTopbar();
    });
    // pointing at (or tabbing to) a theme shows its verse; leaving shows the chosen theme's again
    b.addEventListener("mouseenter", () => themeVerse(b.dataset.theme));
    b.addEventListener("focus", () => themeVerse(b.dataset.theme));
    b.addEventListener("mouseleave", () => themeVerse());
    b.addEventListener("blur", () => themeVerse());
  });
  $("#themeVerse").addEventListener("click", e => {
    const a = e.target.closest("[data-go]");
    if (!a) return;
    pop.classList.remove("open"); btn.setAttribute("aria-expanded", "false");
    go(a.dataset.go, +a.dataset.goverse);
  });
  const bind = (id, key, num) => {
    const el = $(id);
    if (num) el.value = S.opts[key]; else el.checked = S.opts[key];
    el.addEventListener("input", () => {
      S.opts[key] = num ? +el.value : el.checked; store.set("opts", S.opts); applySize(); renderReader(); renderPanel();
    });
  };
  bind("#optPoints", "points"); bind("#optCant", "cant"); bind("#optTranslit", "translit"); bind("#optSize", "size", true);
  $("#tlToggle").setAttribute("aria-pressed", String(S.opts.translit));
  $("#tlToggle").addEventListener("click", () => setTranslit(!S.opts.translit));
  $("#optTranslit").addEventListener("input", () => $("#tlToggle").setAttribute("aria-pressed", String(S.opts.translit)));

  $("#searchForm").addEventListener("submit", e => {
    e.preventDefault();
    const pick = SUG.items[SUG.at];
    if (pick && SUG.at >= 0) { choose(pick); return; }
    // a whole book name on its own ("Genesis", "Psalms") opens the book
    const whole = BOOK_ALIASES[normRef($("#q").value).replace(/\s/g, "")];
    closeSuggest();
    if (whole && !/\d/.test($("#q").value)) { go(`${whole}.1`); $("#q").blur(); return; }
    runSearch($("#q").value);
  });
  const SUG = { items: [], at: -1 };
  const box = $("#qSuggest");
  const closeSuggest = () => { SUG.items = []; SUG.at = -1; box.hidden = true; $("#q").setAttribute("aria-expanded", "false"); };
  const choose = it => {
    closeSuggest();
    if (it.search) { runSearch($("#q").value); return; }
    if (!it.ref) return;
    $("#q").value = it.label; $("#q").blur();
    jumpTo(it.ref);
  };
  const paint = () => {
    box.innerHTML = SUG.items.map((it, n) => `<li role="option" id="sug${n}" aria-selected="${n === SUG.at}" class="${it.ref || it.search ? "" : "off"}" data-n="${n}">
      <span class="sg-ico" aria-hidden="true">${it.search
        ? `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>`
        : `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5zM4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5"/></svg>`}</span>
      <span class="sg-l">${esc(it.label)}</span><span class="sg-s">${esc(it.sub || "")}</span></li>`).join("");
    box.hidden = !SUG.items.length;
    $("#q").setAttribute("aria-expanded", String(!box.hidden));
    $("#q").setAttribute("aria-activedescendant", SUG.at >= 0 ? `sug${SUG.at}` : "");
  };
  $("#q").addEventListener("input", () => {
    const v = $("#q").value.trim();
    const refs = v ? refSuggestions(v) : [];
    SUG.items = refs.length ? [...refs, { search: true, label: `Search the text for “${v}”`, sub: "" }] : [];
    SUG.at = refs.length && refs[0].ref && /\d/.test(v) ? 0 : -1;   // with a chapter number, Enter goes there
    paint();
  });
  $("#q").addEventListener("keydown", e => {
    if (box.hidden) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const d = e.key === "ArrowDown" ? 1 : -1, n = SUG.items.length;
      SUG.at = SUG.at < 0 ? (d > 0 ? 0 : n - 1) : (SUG.at + d + n) % n;
      paint();
    } else if (e.key === "Escape") { closeSuggest(); }
  });
  box.addEventListener("mousedown", e => e.preventDefault());           // keep focus in the box
  box.addEventListener("click", e => { const li = e.target.closest("li[data-n]"); if (li) choose(SUG.items[+li.dataset.n]); });
  $("#q").addEventListener("blur", () => setTimeout(closeSuggest, 120));
  document.addEventListener("keydown", e => {
    if (e.key.toLowerCase() === "t" && !e.metaKey && !e.ctrlKey && !e.altKey && !/input|textarea|select/i.test(document.activeElement.tagName)) { setTranslit(!S.opts.translit); return; }
    if (e.key.toLowerCase() === "o" && !e.metaKey && !e.ctrlKey && !e.altKey && S.mode !== "extra" && S.mode !== "parsha" && !/input|textarea|select/i.test(document.activeElement.tagName)) { setOrig(!S.opts.orig); return; }
    if (e.key === "/" && !/input|textarea|select/i.test(document.activeElement.tagName)) { e.preventDefault(); $("#q").focus(); }
    if (e.key === "Escape") $("#settings").classList.remove("open");
  });

  $$(".tabs [role=tab]").forEach(t => t.addEventListener("click", () => { S.tab = t.id.replace("tab-", ""); renderPanel(); }));
  $("#closePanel").addEventListener("click", () => { $("#panel").hidden = true; });
}
let pickerMode = "bible";
/* The translation chips, led by a chip for the original-language column (Hebrew / Greek), which can be
   turned off to read in English only. */
function bibleChips() {
  return `<button type="button" class="chip origchip" data-orig title="Show or hide the Hebrew / Greek column (O)">Hebrew</button>` +
    S.index.translations.map(t =>
      `<button type="button" class="chip" data-tr="${t.id}" title="${esc(t.name)} · ${esc(t.license)}">${esc(t.id)}</button>`).join("");
}
function syncOrigChip() {
  const c = $("#trChips [data-orig]"); if (!c) return;
  const ch = S.index.chapters.find(x => x.id === S.cur);
  const heb = !ch || ch.lang === "hbo";
  const aram = S.chapters.get(S.cur) && heb && S.chapters.get(S.cur).verses.some(v => v.words.some(w => w.lang === "Aramaic"));
  c.textContent = heb ? (aram ? "Hebrew & Aramaic" : "Hebrew") : "Greek";
  c.setAttribute("aria-pressed", String(S.opts.orig));
}
function setOrig(on) {
  S.opts.orig = on; store.set("opts", S.opts); syncOrigChip(); if (S.mode === "home") renderHome(); else renderReader();
}
function syncTopbar() {
  $$("[data-mode]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.mode === S.mode)));
  document.body.dataset.mode = S.mode;
  const extra = S.mode === "extra";
  if (pickerMode !== (extra ? "extra" : "bible")) {        // the book list follows the mode
    pickerMode = extra ? "extra" : "bible";
    $("#book").innerHTML = extra
      ? `<optgroup label="Extra-Biblical Reading">${S.xIndex.books.map(b => `<option value="${b.id}">${esc(b.name)}</option>`).join("")}</optgroup>`
      : [["OT", "Old Testament"], ["NT", "New Testament"]].map(([t, label]) =>
          `<optgroup label="${label}">${S.index.books.filter(b => b.testament === t).map(b => `<option value="${b.id}">${esc(b.name)}</option>`).join("")}</optgroup>`).join("");
    $("#chap").dataset.book = "";
    $("#trChips").innerHTML = extra ? "" : bibleChips();
  }
  const cur = extra ? S.xcur : S.cur;
  if (cur) {
    const [bk, cn] = cur.replace(/^X-/, "").split(".");
    $("#book").value = bk;
    const b = (extra ? S.xIndex.books : S.index.books).find(x => x.id === bk);
    if ($("#chap").dataset.book !== bk) {
      $("#chap").innerHTML = b.chapters.map(c => `<option value="${c}">${c}</option>`).join("");
      $("#chap").dataset.book = bk;
      if (extra) $("#trChips").innerHTML = xSources(b).map(t =>
        `<button type="button" class="chip" data-tr="${t.id}" title="${esc(t.name)} · ${esc(t.license)}">${esc(t.short)}</button>`).join("");
    }
    $("#chap").value = cn;
    if (extra) { const on = xOn(b); $$("#trChips [data-tr]").forEach(x => x.setAttribute("aria-pressed", String(on.includes(x.dataset.tr)))); }
  }
  $$("[data-view]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.view === S.view)));
  if (!extra) { $$("#trChips [data-tr]").forEach(b => b.setAttribute("aria-pressed", String(S.trs.includes(b.dataset.tr)))); syncOrigChip(); }
  const theme = document.documentElement.dataset.theme || "light";
  $$("#settings [data-theme]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.theme === theme)));
  themeVerse();
}
/* Each theme carries the verse behind its name (KJV). */
const THEME_VERSES = {
  light: ["Gen.1", 5, "And God called the light Day", "Genesis 1:5"],
  sepia: ["2Ti.4", 13, "the books, but especially the parchments", "2 Timothy 4:13"],
  dark: ["Psa.1", 2, "in his law doth he meditate day and night", "Psalm 1:2"],
  tekhelet: ["Num.15", 38, "put upon the fringe of the borders a ribband of blue", "Numbers 15:38"],
  onyx: ["Exo.28", 9, "take two onyx stones, and grave on them the names of the children of Israel", "Exodus 28:9"],
};
function themeVerse(theme) {
  const t = theme || document.documentElement.dataset.theme || "light", tv = THEME_VERSES[t], el = $("#themeVerse");
  if (!el || !tv || el.dataset.t === t) return;          // unchanged: don't redraw (a click may be landing on it)
  el.dataset.t = t;
  el.innerHTML = `<q>${esc(tv[2])}</q> <button type="button" class="tv-ref" data-go="${tv[0]}" data-goverse="${tv[1]}" title="Open ${esc(tv[3])}">${esc(tv[3])}</button>`;
}
function applySize() { document.documentElement.style.setProperty("--read-size", S.opts.size + "px"); }

/* ------------------------------------------------------------------ */
/* Reader                                                              */
/* ------------------------------------------------------------------ */
/* Previous / next chapter at the end of a chapter, so a reader doesn't have to scroll back up. */
function pagerHtml(attr, prevId, prevLabel, nextId, nextLabel) {
  const arrowL = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg>`;
  const arrowR = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M9 18l6-6-6-6"/></svg>`;
  return `<nav class="pager-end" aria-label="Chapters">
      ${prevId ? `<button class="pg prev" data-${attr}="${esc(prevId)}">${arrowL}<span><small>Previous</small>${esc(prevLabel)}</span></button>` : "<span></span>"}
      ${nextId ? `<button class="pg next" data-${attr}="${esc(nextId)}"><span><small>Next</small>${esc(nextLabel)}</span>${arrowR}</button>` : "<span></span>"}
    </nav>`;
}
function renderReader() {
  const ch = S.chapters.get(S.cur);
  if (!ch) return;
  const heb = isHeb(ch);
  const pos = S.index.chapters.findIndex(c => c.id === S.cur);
  const prev = S.index.chapters[pos - 1], next = S.index.chapters[pos + 1];
  const trs = S.index.translations.filter(t => S.trs.includes(t.id));
  const aram = heb && ch.verses.some(v => v.words.some(w => w.lang === "Aramaic"));
  const origName = heb ? `${aram ? "Aramaic & Hebrew" : "Hebrew"} · Leningrad Codex` : "Greek · amalgamated NT";

  let html = `
    <div class="chapter-head">
      <h1>${esc(ch.bookName)} ${ch.chapter}</h1>
      <div class="nav-btns">
        <button class="round" data-go="${prev ? prev.id : ""}" ${prev ? "" : "disabled"} aria-label="Previous chapter"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg></button>
        <button class="round" data-go="${next ? next.id : ""}" ${next ? "" : "disabled"} aria-label="Next chapter"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M9 18l6-6-6-6"/></svg></button>
      </div>
    </div>
    <div class="ornament" aria-hidden="true"><span></span><img src="favicon.svg" alt=""><span></span></div>
    ${portionBanner()}
    <p class="chapter-sub">Tap any ${heb ? "Hebrew" : "Greek"} word to spell it out, see what it means in this verse, and see its other possible meanings.</p>
    <div class="legend">
      <span><i></i> Word not in every manuscript edition</span>
      <span><i class="l"></i> Aramaic word or Aramaic loanword</span>
    </div>
    ${trs.filter(t => (ch.trNotes || {})[t.id]).map(t => `<p class="trnote"><strong>${esc(t.id)}:</strong> ${esc(ch.trNotes[t.id])}</p>`).join("")}`;

  if (S.view === "parallel") {
    // the original column: the Hebrew/Greek (with the transliteration under it), the transliteration
    // alone when the original is turned off, or nothing when both are off
    const origCol = S.opts.orig ? "orig" : S.opts.translit ? "tl" : "";
    if (!origCol && !trs.length) {
      html += `<p class="empty">Turn on the ${heb ? "Hebrew" : "Greek"}, the transliteration or a translation above to read.</p>`;
    }
    const cols = `40px ${origCol === "orig" ? `minmax(0, ${heb ? 1.25 : 1.1}fr) ` : origCol === "tl" ? "minmax(0, 1fr) " : ""}${trs.map(() => "minmax(0, 1fr)").join(" ")}`;
    html += `<div class="par" style="grid-template-columns:${cols}">
      <div class="colhead"></div>${origCol === "orig" ? `<div class="colhead">${origName}</div>` : origCol === "tl" ? `<div class="colhead">Transliteration</div>` : ""}
      ${trs.map(t => `<div class="colhead" title="${esc(t.name)}">${esc(t.name.replace(/\s*\(.*\)/, ""))}</div>`).join("")}`;
    for (const v of ch.verses) {
      const key = `${S.cur}.${v.v}`;
      html += `<div class="row ${store.get("hl." + key) ? "hl-yellow" : ""} ${outside(v.v)}" id="v${v.v}">
        <button class="vnum ${store.get("note." + key) ? "has-note" : ""}" data-verse="${v.v}" aria-label="${v.v ? `Verse ${v.v}` : "Title"}: notes and highlight" ${hebTitle(v)}>${v.v || "title"}</button>
        ${origCol === "orig" ? `<div class="cell orig ${ch.lang}" lang="${ch.lang}">${joinWords(v.words.map(w => [w, wordBtn(w, v.v, heb)]))}${S.opts.translit ? verseTranslit(v) : ""}</div>`
          : origCol === "tl" ? `<div class="cell tlcell" data-label="Transliteration">${verseTranslit(v)}</div>` : ""}
        ${trs.map(t => `<div class="cell" data-label="${esc(t.id)}" lang="${t.lang}">${v.tr[t.id] ? `<span class="t">${esc(v.tr[t.id])}</span>` : missingText(v)}</div>`).join("")}
      </div>`;
    }
    html += `</div>`;
  } else {
    for (const v of ch.verses) {
      const key = `${S.cur}.${v.v}`;
      html += `<section class="ilv ${store.get("hl." + key) ? "hl-yellow" : ""} ${outside(v.v)}" id="v${v.v}" aria-label="Verse ${v.v}">
        <div class="ilv-head"><button class="vnum ${store.get("note." + key) ? "has-note" : ""}" style="padding:0;border:0" data-verse="${v.v}" aria-label="${v.v ? `Verse ${v.v}` : "Title"}: notes and highlight" ${hebTitle(v)}>${v.v ? `VERSE ${v.v}` : "TITLE"}${v.heb ? ` <span class="hebnum">· Hebrew ${esc(v.heb.replace(".", ":"))}</span>` : ""}</button></div>
        <div class="ilv-words ${ch.lang} ${S.opts.orig ? "" : "no-orig"}">${v.words.map(w => wordCard(w, v.v, heb)).join("")}</div>
        ${trs.map(t => `<div class="tr-line"><span class="lab">${esc(t.id)}</span><span lang="${t.lang}">${v.tr[t.id] ? `<span class="t">${esc(v.tr[t.id])}</span>` : missingText(v)}</span></div>`).join("")}
      </section>`;
    }
  }
  html += pagerHtml("go", prev && prev.id, prev && `${prev.bookName} ${prev.chapter}`, next && next.id, next && `${next.bookName} ${next.chapter}`);
  html += `<div class="closing"><img src="favicon.svg" alt="" aria-hidden="true">
    <q>Thy word is a lamp unto my feet, and a light unto my path.</q><cite>Psalm 119:105</cite></div>`;
  html += `<div class="footer-attr">${S.index.attribution.map(a =>
    `${esc(a.name)}: ${esc(a.by)}, <a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.license)}</a>.`).join("<br>")}</div>`;

  const inner = $("#readerInner");
  inner.innerHTML = html;
  markSelected();
}
// The whole verse read aloud in English letters, word by word (STEP marks syllables with dots
// and the stressed Hebrew syllable with a capital; both are dropped here for easy reading).
/* Names of God in the transliteration (same rules as respectful_reading() in bible.py):
   the Name as YHWH and Yah as YAH, all capitals like LORD in English Bibles; other names capitalised
   only where the word refers to God (STEPBible's gloss says "God", "Lord", "Spirit"... with a capital);
   bene ha-'elohim ("sons of God") stays lower case; prefixes joined with a hyphen: la-YHWH, ha-'Elohim. */
const NAME_STRONGS = ["H3068", "H3069"], YAH_STRONGS = ["H3050"], TZEVAOT = "H6635";
const HEB_NAMES = { H0430: "el", H0433: "el", H0426: "el", H0410: "el", H5945: "elyon", H0136: "adon", H0113: "adon", H7706: "shaddai" };
const GRK_NAMES = ["G2316", "G2962", "G4151", "G3962", "G5547", "G2424"];
const DIVINE_GLOSS = /\b(God|Lord|LORD|Almighty|Most High|Yahweh|Spirit|Father|Christ|Messiah|Jesus)\b/;
const SONS_OF = ["H1121", "H1247"];
const capFirst = s => s.replace(/[A-Za-zĀ-ſ]/, c => c.toUpperCase());
const joinPre = (pre, stem) => pre ? `${pre}-${stem}` : stem;
function respectfulReading(w, prevStrong = "") {
  if (!w.translit) return null;
  const base = (w.strong || "").slice(0, 5), gloss = w.gloss || "";
  const plain = w.translit.replace(/\./g, "");
  if (base.startsWith("G")) return GRK_NAMES.includes(base) && DIVINE_GLOSS.test(gloss) ? capFirst(plain) : null;
  const low = plain.toLowerCase();
  let m;
  if (base === TZEVAOT && [...NAME_STRONGS, "H0430"].includes(prevStrong.slice(0, 5))) return capFirst(low);
  if (NAME_STRONGS.includes(base)) {
    if ((m = low.match(/yahweh|yehovah|yehovih|yehowah|yahveh/))) {   // however the vowels are written
      const rest = low.slice(m.index + m[0].length).replace(/(\s+)(\S)/g, (x, sp, c) => sp + c.toUpperCase());
      return joinPre(low.slice(0, m.index), "YHWH") + rest;
    }
    return (m = low.match(/^(ha)(shem.*)$/)) ? joinPre(m[1], capFirst(m[2])) : low.toUpperCase();
  }
  if (YAH_STRONGS.includes(base)) {
    return (m = low.match(/yah/)) ? joinPre(low.slice(0, m.index), "YAH") + low.slice(m.index + 3) : low.toUpperCase();
  }
  const kind = HEB_NAMES[base];
  if (!kind || !DIVINE_GLOSS.test(gloss) || SONS_OF.some(p => prevStrong.startsWith(p))) return null;
  if (kind === "shaddai") return (m = low.match(/shad/)) ? joinPre(low.slice(0, m.index), capFirst(low.slice(m.index))) : capFirst(low);
  if (kind === "elyon") return (m = low.match(/'?el(?=yon)/)) ? joinPre(low.slice(0, m.index), capFirst(low.slice(m.index))) : capFirst(low);
  const first = kind === "el" ? "e" : "a", nxt = kind === "el" ? "l" : "d";
  if ((m = low.match(new RegExp(`'${first}(?=${nxt})`)))) return joinPre(low.slice(0, m.index), capFirst(low.slice(m.index)));
  if ((m = low.match(new RegExp(`^(.+?)${first}(${nxt}.*)$`)))) return `${m[1]}'${first.toUpperCase()}${m[2]}`;
  return capFirst(low);
}
/** A word read aloud: no syllable dots; Hebrew lower case (STEP's capitals mark stress); Greek keeps proper-name capitals. */
function readingOf(w, prevStrong = "") {
  const r = respectfulReading(w, prevStrong);
  if (r !== null) return r;
  const plain = (w.translit || "").replace(/\./g, "");
  return w.lang === "Greek" ? plain : plain.toLowerCase();
}
/** A dictionary form (lemma) read aloud, with the same capitals for names of God. */
function lemmaReading(strong, translit, gloss) {
  const r = respectfulReading({ strong: strong || "", translit: translit || "", gloss: gloss || "" });
  return r !== null ? r : (translit || "");
}
/* "Hear it": the Name (יהוה) is never pronounced; it is read as Adonai (or Elohim where Adonai comes
   just before it, H3069), as tradition does and as its vowel points signal. Prefixes are kept: la- + Adonai. */
const isTheName = w => (w.parts && w.parts.length ? w.parts : [w]).some(p => NAME_STRONGS.includes((p.strong || "").slice(0, 5)));
function speakText(w) {
  const clean = t => stripCantillation((t || "").replace(/[\\/׃־]/g, " "));
  if (!isTheName(w)) return clean(w.text);
  const parts = w.parts && w.parts.length ? w.parts : [w];
  const at = parts.findIndex(p => NAME_STRONGS.includes((p.strong || "").slice(0, 5)));
  const read = (parts[at].strong || "").startsWith("H3069") ? "אֱלֹהִים" : "אֲדֹנָי";
  return parts.slice(0, at).map(p => clean(p.text)).join("") + read;
}
function prevStrongOf(vnum, i) {
  const ch = S.chapters.get(S.cur), v = ch && ch.verses.find(x => x.v === vnum);
  const p = v && v.words.find(x => x.i === i - 1);
  return (p && p.strong) || "";
}
function verseTranslit(v) {
  const words = v.words.filter(w => w.translit && w.text !== "[ ]");
  // words joined by a maqaf (־) are read as one: 'al-penei, not 'al- penei
  // (a hyphen keeps them apart where the first word's transliteration doesn't already end in one)
  let line = "";
  words.forEach((w, n) => {
    if (n) line += !/־$/.test(words[n - 1].text) ? " " : /-$/.test(line) ? "" : "-";
    line += readingOf(w, (v.words[v.words.indexOf(w) - 1] || {}).strong || "");
  });
  return line ? `<div class="tlline" lang="en-fonipa" dir="ltr">${esc(line)}</div>` : "";
}
function setTranslit(on) {
  S.opts.translit = on; store.set("opts", S.opts);
  const box = $("#optTranslit"); if (box) box.checked = on;
  const b = $("#tlToggle"); if (b) b.setAttribute("aria-pressed", String(on));
  if (S.mode === "extra") renderExtra(); else if (S.mode === "home" || S.mode === "names") renderHome(); else renderReader();
}
function hebTitle(v) {
  return v.heb ? `title="Hebrew Bibles number this verse ${esc(v.heb.replace(".", ":"))}"` : "";
}
function missingText(v) {
  if (v.v === 0) return `<span class="missing">This translation includes the title at the start of verse 1</span>`;
  return `<span class="missing">No verse with this number here (left out, or numbered differently)</span>`;
}
// Hebrew words linked by a maqaf (־) are written without a space between them.
function joinWords(pairs) {
  return pairs.map(([w, html], n) => (n === 0 || /־$/.test(pairs[n - 1][0].text) ? "" : " ") + html).join("");
}
function wordBtn(w, v, heb) {
  const cls = ["w", isVariant(w) ? "var" : "", isLoan(w) ? "loan" : ""].join(" ").trim();
  const pm = heb && (w.text.match(/\s+([פס])$/) || [])[1];
  return `<button class="${cls}" data-v="${v}" data-i="${w.i}" lang="${heb ? "hbo" : "grc"}">${esc(showText(w, heb))}</button>${pm
    ? ` <span class="pmark" title="${pm === "פ" ? "Petuchah: an open paragraph break marked by the scribes" : "Setumah: a closed paragraph break marked by the scribes"}">${pm}</span>` : ""}`;
}
function wordCard(w, v, heb) {
  const cls = ["card", isVariant(w) ? "var" : "", isLoan(w) ? "loan" : ""].join(" ").trim();
  const g = w.gloss.replace(/[<>]/g, "") || "—";
  return `<button class="${cls}" data-v="${v}" data-i="${w.i}">
    <span class="o ${heb ? "hbo" : "grc"}" lang="${heb ? "hbo" : "grc"}">${esc(showText(w, heb))}</span>
    ${S.opts.translit ? `<span class="tl">${(r => r !== null ? esc(r) : syllables(w.translit))(respectfulReading(w, prevStrongOf(v, w.i)))}</span>` : ""}
    <span class="gl">${esc(g)}</span>
    <span class="sn">${esc(w.strong)}</span>
  </button>`;
}
function markSelected() {
  $$(".w.sel, .card.sel, .w.same").forEach(el => el.classList.remove("sel", "same"));
  if (!S.sel) return;
  const ch = S.chapters.get(S.cur);
  const v = ch && ch.verses.find(x => x.v === S.sel.v);
  const w = v && v.words.find(x => x.i === S.sel.i);
  $$(`[data-v="${S.sel.v}"][data-i="${S.sel.i}"]`).forEach(el => el.classList.add("sel"));
  if (w && S.view === "parallel") {
    // softly mark the same lemma elsewhere in the chapter
    const est = lxOf(w.strong)[0];
    ch.verses.forEach(vv => vv.words.forEach(x => {
      if (x === w) return;
      if (est && lxOf(x.strong)[0] === est && !/^[HG]9\d{3}/.test(x.strong)) {
        const el = $(`.w[data-v="${vv.v}"][data-i="${x.i}"]`); if (el) el.classList.add("same");
      }
    }));
  }
}

$("#readerInner").addEventListener("click", async e => {
  const pj = e.target.closest("[data-pjump]");
  if (pj) { await jumpTo(pj.dataset.pjump); return; }
  if (e.target.closest("[data-endportion]")) { S.portion = null; renderReader(); return; }
  if (e.target.closest("[data-backparsha]")) { showParsha(S.portion && S.portion.name); return; }
  const pn = e.target.closest("[data-portion]");
  if (pn) { showParsha(pn.dataset.portion); return; }
  const sc = e.target.closest("[data-sched]");
  if (sc) { S.sched = sc.dataset.sched; store.set("sched", S.sched); showParsha(S.parshaView); return; }
  const cy = e.target.closest("[data-cycle]");
  if (cy) { S.cycle = cy.dataset.cycle; store.set("cycle", S.cycle); showParsha(S.parshaView); return; }
  const rp = e.target.closest("[data-readportion]");
  if (rp) { startPortion(rp.dataset.readportion, rp.dataset.part, rp.dataset.date); return; }
  const xo = e.target.closest("[data-xlistopen]");
  if (xo) { S.xList = xo.dataset.xlistopen; S.xName = null; S.xWord = null; S.xFilter = ""; S.tab = "word"; openPanel(); markXWord(); renderPanel(); return; }
  const gn = e.target.closest("[data-gn]");
  if (gn) { e.preventDefault(); const t = document.getElementById("gng-" + gn.dataset.gn); if (t) t.scrollIntoView({ behavior: "smooth", block: "start" }); return; }
  const xg = e.target.closest("[data-xgo]");
  if (xg) { if (xg.dataset.xgo) go(xg.dataset.xgo); return; }
  const go_ = e.target.closest("[data-go]");
  if (go_ && go_.dataset.go) { go(go_.dataset.go, go_.dataset.goverse ? +go_.dataset.goverse : null); return; }
  const wEl = e.target.closest("[data-i]");
  if (wEl && S.mode === "bible") { selectWord(+wEl.dataset.v, +wEl.dataset.i); return; }
  const xw = e.target.closest(".xw");
  if (xw && S.mode === "extra") {
    S.xWord = { kind: xw.dataset.k, key: xw.dataset.w }; S.xKind = xw.dataset.k;
    S.tab = "word"; openPanel(); markXWord(); renderPanel(); return;
  }
  const vEl = e.target.closest("[data-verse]");
  if (vEl) { S.noteVerse = +vEl.dataset.verse; S.tab = "notes"; openPanel(); renderPanel(); }
});

function selectWord(v, i, scroll) {
  S.sel = { v, i }; S.tab = "word";
  history.replaceState(null, "", `#${S.cur}:${v}/${i}`);
  markSelected(); openPanel(); renderPanel();
  if (scroll) { const el = $(`[data-v="${v}"][data-i="${i}"]`); if (el) el.scrollIntoView({ block: "center" }); }
}
function openPanel() { $("#panel").hidden = false; }

/* ------------------------------------------------------------------ */
/* Study panel                                                         */
/* ------------------------------------------------------------------ */
let panelToken = 0;
async function renderPanel() {
  const tok = ++panelToken;
  $$(".tabs [role=tab]").forEach(t => t.setAttribute("aria-selected", String(t.id === "tab-" + S.tab)));
  const body = $("#panelBody");
  let html;
  if (S.tab === "word" && S.mode === "extra") {
    html = await xWordPanel();
    if (tok !== panelToken) return;
  } else if (S.tab === "word") {
    await prepWord();
    if (tok !== panelToken) return;               // a newer click has already taken over
    html = wordPanel();
  } else if (S.tab === "search") {
    html = S.searchHtml || `<p class="empty">Search the whole Bible: English words; Hebrew or Greek words (with or without accents); transliterations like <strong>ruach</strong> or <strong>logos</strong>; Strong's numbers like <strong>G3056</strong>; or references like <strong>Jn 3:16</strong>, <strong>Ps 23</strong>, <strong>1 Cor 13</strong>.</p>`;
  } else html = notesPanel();
  body.innerHTML = html;
  body.scrollTop = 0;
}
function selectedWord() {
  const ch = S.chapters.get(S.cur);
  if (!S.sel || !ch) return null;
  const v = ch.verses.find(x => x.v === S.sel.v);
  return (v && v.words.find(x => x.i === S.sel.i)) || null;
}
async function prepWord() {
  const w = selectedWord();
  if (!w) return;
  await ensureLex([w.strong, ...(w.parts || []).map(p => p.strong)]);
  const sib = ((S.lex[w.strong] || {}).senses || []).map(s => s.id);
  await Promise.all([ensureLex(sib), ensureConc(sib.length ? sib : [w.strong])]);
}

function wordPanel() {
  if (S.mode !== "bible") {
    return `<p class="empty">${S.mode === "extra"
      ? "Tap-a-word study covers the Bible's Hebrew, Aramaic and Greek. The extra-biblical books are reading texts; tap a <strong>verse number</strong> to add a note or highlight."
      : "Open a portion to read it with the Hebrew word-study tools."}</p>`;
  }
  const ch = S.chapters.get(S.cur);
  if (!S.sel || !ch) {
    return `<p class="empty"><strong>Tap any Hebrew or Greek word</strong> in the text.<br><br>
      You'll see it spelled out letter by letter, how to say it, what it means in that verse, the other meanings it can have, and how it is translated everywhere else in the Bible.</p>`;
  }
  const v = ch.verses.find(x => x.v === S.sel.v);
  const w = v && v.words.find(x => x.i === S.sel.i);
  if (!w) return `<p class="empty">Word not found.</p>`;
  const heb = isHeb(ch);
  const e = S.lex[w.strong] || {};
  const lang = w.lang === "Aramaic" ? "Aramaic" : (heb ? "Hebrew" : "Greek");
  const sense = parseSense(w.sense);
  const ref = `${S.cur}.${w ? S.sel.v : ""}`;
  const hebRef = v.heb ? ` · Hebrew Bible ${esc(v.heb.replace(".", ":"))}` : "";

  // ---- head
  let h = `<div class="wp-head">
    <div class="big ${heb ? "hbo" : "grc"}" lang="${heb ? "hbo" : "grc"}">${esc(stripCantillation(w.text.replace(/\\/g, "")).replace(/[^\p{L}\p{M}־]/gu, ""))}</div>
    <div class="meta">
      <span class="syl">${(r => r !== null ? esc(r) : syllables(w.translit))(respectfulReading(w, prevStrongOf(S.sel.v, w.i)))}</span>
      <span class="badge lang-${lang}">${lang}</span>
      ${e.loan ? `<span class="badge loan">from ${esc(e.loan)}</span>` : ""}
      ${isVariant(w) ? `<span class="badge var">variant</span>` : ""}
      <span class="badge">${esc(w.strong)}</span>
    </div>
    <div class="meta">Dictionary form: <span lang="${heb ? "hbo" : "grc"}" class="${heb ? "heb" : "grk"}" style="font-size:20px">${esc(e.lemma || w.lemma || "")}</span> <span class="syl">${esc(lemmaReading(e.id || w.strong, e.translit, e.gloss))}</span> · ${refLabel(ref)}${hebRef}</div>
  </div>`;

  // ---- meaning here
  h += `<div class="sec"><h2>Meaning in this verse</h2><div class="here">
    <div class="g">${esc(w.gloss.replace(/[<>]/g, "") || "(not translated)")}</div>
    ${sense && sense.here && normGloss(sense.here) !== normGloss(w.gloss) ? `<div class="s">Sense: <strong>${esc(sense.here)}</strong></div>` : ""}
    ${sense && sense.num ? `<div class="s">Lexicon sense ${esc(sense.num)}: ${esc(sense.label)}</div>` : ""}
    ${sense && sense.person ? `<div class="s">Refers to: <strong>${esc(sense.person)}</strong>${sense.personRef ? ` (first named at ${esc(sense.personRef.replace(/\./g, " ").replace(/ (\d+) (\d+)$/, " $1:$2"))})` : ""}</div>` : ""}
    ${w.gloss.startsWith("<") ? `<div class="s">Angle brackets mean the word is grammatically present but usually not translated into English.</div>` : ""}
  </div></div>`;

  // ---- word parts (Hebrew prefixes and suffixes)
  const parts = (w.parts || []).filter(p => p.strong && p.strong !== "H9016");
  if (heb && parts.length > 1) {
    h += `<div class="sec"><h2>Word parts <span class="hint">read right to left</span></h2><div class="parts">
      ${parts.map(p => {
        const pe = S.lex[p.strong] || {};
        const fn = (parseMorph(p.grammar).find(x => x[0] === "Function") || [])[1] || "";
        const g = (parseSense(p.gloss) || {}).here || pe.gloss || "";
        return `<div class="part ${p.main ? "main" : ""}"><div class="pt" lang="hbo">${esc(stripCantillation(p.text))}</div>
          <div class="pd"><strong>${esc(g)}</strong> ${p.main ? "(main word)" : ""}<small>${esc(fn)} · ${esc(p.strong)}</small></div></div>`;
      }).join("")}</div></div>`;
  }

  // ---- spell it out
  const tiles = heb ? spellHebrew(w.text.replace(/[\\/]/g, "")) : spellGreek(w.text.replace(/[^\p{L}\p{M}]/gu, ""));
  h += `<div class="sec"><h2>Spell it out <span class="hint">${heb ? "right to left" : "left to right"}</span></h2>
    <div class="spell ${heb ? "hbo" : ""}">${tiles.map(t => `<div class="letter">
      <span class="lg ${heb ? "hbo" : "grc"}" lang="${heb ? "hbo" : "grc"}">${esc(heb ? stripCantillation(t.glyph) : t.glyph)}</span>
      <span class="ln">${esc(t.name)}</span><span class="ls">${esc(t.sound)}</span>
      ${t.notes.map(n => `<span class="lm">${esc(n)}</span>`).join("")}</div>`).join("")}</div>
    ${"speechSynthesis" in window ? `<button class="btn ghost speak" id="speakBtn" data-text="${esc(speakText(w))}" data-lang="${heb ? "he-IL" : "el-GR"}">Hear it</button>${isTheName(w) ? `<span class="saved">The Name is read aloud as <em>Adonai</em>, as is traditional.</span>` : ""}
      <span class="saved">Uses your device's ${heb ? "Hebrew" : "Greek"} voice (modern pronunciation), if one is installed.</span>` : ""}
  </div>`;

  // ---- grammar
  const codes = grammarCodes(w);
  const mainCode = heb ? ((w.parts || []).find(p => p.main) || {}).grammar : w.grammar;
  const kv = parseMorph(mainCode);
  if (kv.length) {
    h += `<div class="sec"><h2>Grammar <span class="hint">${esc(codes.join(" + "))}</span></h2><div class="kv">
      ${kv.map(([k, val]) => `<div><span>${esc(k)}</span>${esc(val)}</div>`).join("")}</div>
      ${(w.parts || []).filter(p => !heb && p.strong).length > 1 ? `<p class="saved" style="margin:8px 0 0">This is one written word made of ${w.parts.length} words joined together (${w.parts.map(p => esc(p.strong)).join(" + ")}).</p>` : ""}
    </div>`;
  }

  // ---- possible meanings
  const senses = e.senses || [];
  h += `<div class="sec"><h2>Possible meanings <span class="hint">${senses.length > 1 ? `${senses.length} senses in the lexicon` : "lexicon"}</span></h2>`;
  if (senses.length > 1) {
    h += `<div class="senses">${senses.map(s => `<div class="sense ${s.id === w.strong ? "on" : ""}">
      <span>${esc(s.gloss)}</span><small>${s.id === w.strong ? "used here" : esc(s.id)}</small></div>`).join("")}</div>`;
  } else if (e.gloss) {
    h += `<div class="senses"><div class="sense on"><span>${esc(e.gloss)}</span><small>main sense</small></div></div>`;
  }
  if (e.def) {
    h += `<details class="def" ${heb ? "open" : ""}><summary>${heb ? "Full range of meanings (BDB outline)" : "Full lexicon entry (Abbott-Smith)"}</summary>
      <div class="defbody">${markSenseLines(e.def, sense)}</div></details>`;
  }
  h += `</div>`;

  // ---- concordance: how this word is rendered elsewhere
  h += concordanceSection(w, e, ref);

  // ---- manuscripts
  h += manuscriptSection(w, heb);

  h += `<p class="attr">Tagging, glosses and lexicon: STEP Bible (Tyndale House Cambridge), CC BY 4.0.</p>`;
  return h;
}

function markSenseLines(def, sense) {
  if (!sense || !sense.label) return def;
  const label = sense.label.toLowerCase();
  return def.split("<br>").map(line => {
    const m = line.match(/^(\d+[a-z0-9]*)\)\s*(.*)$/);
    if (m && m[2].toLowerCase().includes(label) && m[1].startsWith(sense.num || "")) {
      return `<mark style="background:var(--accent-soft);color:inherit">${line}</mark>`;
    }
    return line;
  }).join("<br>");
}

function concordanceSection(w, e, curRef) {
  const ids = (e.senses && e.senses.length ? e.senses.map(s => s.id) : [w.strong]);
  const rows = [];
  ids.forEach(id => (S.conc[id] || []).forEach(r => rows.push({ id, ref: r[0], i: r[1], gloss: r[2], text: r[3] })));
  if (!rows.length) return "";
  const groups = new Map();
  rows.forEach(r => {
    const senseGloss = (S.lex[r.id] || {}).gloss || "";
    const k = normGloss(r.gloss) + (ids.length > 1 ? "|" + r.id : "");
    if (!groups.has(k)) groups.set(k, { gloss: normGloss(r.gloss), sense: ids.length > 1 ? senseGloss : "", items: [] });
    groups.get(k).items.push(r);
  });
  const sorted = [...groups.values()].sort((a, b) => b.items.length - a.items.length);
  const total = rows.length;
  return `<div class="sec"><h2>Across ${esc(coverage())} <span class="hint">${total} time${total === 1 ? "" : "s"}, ${sorted.length} rendering${sorted.length === 1 ? "" : "s"}</span></h2>
    <div class="conc">${sorted.slice(0, 14).map(g => `<div class="cgroup">
      <div class="ch"><span>“${esc(g.gloss)}”${g.sense ? ` <small>· sense: ${esc(g.sense)}</small>` : ""}</span><small>${g.items.length}×</small></div>
      <div class="refs">${g.items.slice(0, 40).map(it => {
        const cur = it.ref === curRef && it.i === S.sel.i;
        return `<a data-jump="${it.ref}/${it.i}" class="${cur ? "cur" : ""}" title="${esc(it.text)}">${esc(refLabel(it.ref).replace(/^(\w+) /, (m, b) => b.slice(0, 3) + " "))}</a>`;
      }).join("")}${g.items.length > 40 ? `<span class="saved">+${g.items.length - 40} more</span>` : ""}</div></div>`).join("")}
    </div></div>`;
}

function manuscriptSection(w, heb) {
  let h = `<div class="sec"><h2>Manuscripts &amp; variants</h2><div class="mss">`;
  if (!heb) {
    const eds = w.editions || "";
    h += `<div>Found in these printed Greek editions:</div><div class="eds">${EDITIONS.map(([k, d]) =>
      `<span class="ed ${new RegExp("\\b" + k + "\\b").test(eds) ? "on" : "off"}" title="${esc(d)}">${k}</span>`).join("")}</div>`;
    if (!/\bNA28\b/.test(eds)) h += `<div class="note">This word is not in the modern critical editions (NA28, SBL). It comes from the later manuscript tradition (Textus Receptus / Byzantine) that the KJV translated, which is why some translations leave it out.</div>`;
  } else {
    const t = (w.type || "").replace(/[^A-Z]/g, "");
    h += `<div>Reading type: <strong>${esc(w.type)}</strong> ${t.split("").map(c => HEB_TYPES[c] ? `· ${esc(HEB_TYPES[c])}` : "").join(" ")}</div>`;
  }
  if (w.meaningVariants) h += `<div class="note"><strong>Other editions read differently:</strong> ${esc(w.meaningVariants)}</div>`;
  if (w.spellingVariants) h += `<div class="note"><strong>Spelling differs in:</strong> ${esc(w.spellingVariants)}</div>`;
  if (!w.meaningVariants && !w.spellingVariants && (heb || /\bNA28\b/.test(w.editions || ""))) h += `<div class="saved" style="margin:8px 0 0">No variant readings recorded for this word.</div>`;
  return h + `</div></div>`;
}

$("#panelBody").addEventListener("click", async e => {
  const xj = e.target.closest("[data-xjump]");
  if (xj) { e.preventDefault(); const [id, v] = xj.dataset.xjump.split(":"); await goExtra(id, +v); return; }
  const xwd = e.target.closest("[data-xword]");
  if (xwd) { const [k, w] = xwd.dataset.xword.split("|"); S.xWord = { kind: k, key: w }; markXWord(); renderPanel(); return; }
  if (e.target.closest("[data-xback]")) { S.xWord = null; S.xName = null; markXWord(); renderPanel(); return; }
  const xnm = e.target.closest("[data-xname]");
  if (xnm) { S.xName = xnm.dataset.xname; S.xWord = null; S.xList = "names"; S.tab = "word"; openPanel(); markXWord(); renderPanel(); return; }
  const xl = e.target.closest("[data-xlist]");
  if (xl) { S.xList = xl.dataset.xlist; S.xFilter = ""; S.xName = null; S.xWord = null; renderPanel(); return; }
  const bg = e.target.closest("[data-go]");
  if (bg && bg.dataset.go) { go(bg.dataset.go, bg.dataset.goverse ? +bg.dataset.goverse : null); return; }
  const xk = e.target.closest("[data-xkind]");
  if (xk) { S.xKind = xk.dataset.xkind; S.xFilter = ""; renderPanel(); return; }
  const xb = e.target.closest("[data-xbible]");
  if (xb) { runSearch(xb.dataset.xbible); return; }
  const j = e.target.closest("[data-jump]");
  if (j) { e.preventDefault(); const [ref, i] = j.dataset.jump.split("/"); await jumpTo(ref, i ? +i : null); return; }
  const x = e.target.closest("a.xref");
  if (x) {
    e.preventDefault();
    const m = (x.dataset.ref || "").match(/^(\w{3})\.(\d+)\.(\d+)/);
    if (m && S.index.chapters.some(c => c.id === `${m[1]}.${m[2]}`)) await jumpTo(`${m[1]}.${m[2]}.${m[3]}`);
    else x.title = "That passage is not in this build";
    return;
  }
  const sp = e.target.closest("#speakBtn");
  if (sp) {
    const u = new SpeechSynthesisUtterance(sp.dataset.text); u.lang = sp.dataset.lang; u.rate = 0.7;
    speechSynthesis.cancel(); speechSynthesis.speak(u); return;
  }
  const hl = e.target.closest("[data-hl]");
  if (hl) { const k = "hl." + hl.dataset.hl; store.get(k) ? store.del(k) : store.set(k, 1); S.mode === "extra" ? renderExtra() : renderReader(); renderPanel(); return; }
  if (e.target.closest("#exportNotes")) exportNotes();
});

/* ------------------------------------------------------------------ */
/* Notes                                                               */
/* ------------------------------------------------------------------ */
function notesPanel() {
  const all = store.keys("note.").map(k => ({ ref: k.slice(5), text: store.get(k, "") })).filter(n => n.text);
  let h = "";
  if (S.noteVerse) {
    const key = `${curId()}.${S.noteVerse}`;
    const on = !!store.get("hl." + key);
    h += `<h2 style="margin:0 0 12px;font:600 20px var(--font-read)">${esc(refLabel(key))}</h2>
      <label class="sr-only" for="noteBox">Note</label>
      <textarea class="notebox" id="noteBox" placeholder="Write a note on this verse…">${esc(store.get("note." + key, ""))}</textarea>
      <div style="margin-top:10px;display:flex;align-items:center;gap:8px;flex-wrap:wrap">
        <button class="btn ghost" data-hl="${key}">${on ? "Remove highlight" : "Highlight verse"}</button>
        <span class="saved" id="savedMsg">Saved automatically in this browser</span>
      </div>`;
  } else {
    h += `<p class="empty">Tap a <strong>verse number</strong> to add a note or highlight. Notes are saved in this browser only.</p>`;
  }
  h += `<div class="sec"><h2>All notes <span class="hint">${all.length}</span></h2><div class="note-list">
    ${all.map(n => `<button class="hit" data-jump="${n.ref}"><span class="r">${esc(refLabel(n.ref))}</span><span class="x">${esc(n.text.slice(0, 160))}</span></button>`).join("") || `<p class="saved">No notes yet.</p>`}
    </div>${all.length ? `<button class="btn ghost" id="exportNotes" style="margin-top:8px">Export notes (JSON)</button>` : ""}</div>`;
  return h;
}
$("#panelBody").addEventListener("change", e => {
  if (e.target.id !== "xsearch") return;
  S.opts.xsearch = e.target.checked; store.set("opts", S.opts);
  if (S.lastSearch) runSearch(S.lastSearch);
});
$("#panelBody").addEventListener("input", e => {
  if (e.target.id === "xfilter") { S.xFilter = e.target.value; const l = $("#xlist"); if (l) l.innerHTML = S.xList === "names" ? xNamesListHtml() : xListHtml(); return; }
  if (e.target.id !== "noteBox" || !S.noteVerse) return;
  const box = e.target, key = `note.${curId()}.${S.noteVerse}`;
  box.value.trim() ? store.set(key, box.value) : store.del(key);
  const vb = $(`.vnum[data-verse="${S.noteVerse}"]`); if (vb) vb.classList.toggle("has-note", !!box.value.trim());
});
function exportNotes() {
  const data = {};
  store.keys("note.").forEach(k => { data[k.slice(5)] = store.get(k); });
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "scripture-study-notes.json" });
  a.click(); URL.revokeObjectURL(a.href);
}

/* ------------------------------------------------------------------ */
/* Search                                                              */
/* ------------------------------------------------------------------ */
function buildAliases() {
  BOOK_ALIASES = {};
  S.index.books.forEach(b => {
    BOOK_ALIASES[b.id.toLowerCase()] = b.id;
    BOOK_ALIASES[b.name.toLowerCase().replace(/\s/g, "")] = b.id;
  });
  Object.assign(BOOK_ALIASES, EXTRA_ALIASES);
}
// Leading numbers as people write them: "1st John", "First John", "II Kings", "iii jn" -> "1 john" ...
function normRef(q) {
  return q.toLowerCase().replace(/[.,]/g, " ").replace(/\s+/g, " ").trim()
    .replace(/^(1st|first|i)\s+(?=[a-z])/, "1 ").replace(/^(2nd|second|ii)\s+(?=[a-z])/, "2 ")
    .replace(/^(3rd|third|iii)\s+(?=[a-z])/, "3 ");
}
// Books whose name, id or a common short form starts with what was typed: "ge" -> Genesis, "1 co" -> 1 Corinthians.
function booksLike(tok) {
  if (!tok) return [];
  const exact = BOOK_ALIASES[tok], seen = new Set(), out = [];
  const add = id => { if (id && !seen.has(id)) { seen.add(id); out.push(S.index.books.find(b => b.id === id)); } };
  add(exact);
  if (tok.replace(/^\d/, "").length >= 1) {
    S.index.books.forEach(b => { if (b.name.toLowerCase().replace(/\s/g, "").startsWith(tok)) add(b.id); });
    Object.entries(BOOK_ALIASES).forEach(([k, id]) => { if (k.startsWith(tok) && k.length > tok.length) add(id); });
  }
  const order = b => (b.id === exact ? -1 : S.index.books.indexOf(b));       // an exact match first, then in Bible order
  return out.filter(Boolean).sort((a, b) => order(a) - order(b));
}
/* Suggestions for the search box as you type: books, "John 3", "John 3:16". Bible only. */
function refSuggestions(raw) {
  const q = normRef(raw);
  const m = q.match(/^([1-3]?\s*[a-z]+(?:\s+[a-z]+)*)\s*(?:(\d+)(?:\s*[:\s]\s*(\d+)?)?)?$/);
  if (!m) return [];
  const tok = m[1].replace(/\s/g, ""), ch = m[2] ? +m[2] : null, v = m[3] ? +m[3] : null;
  const books = booksLike(tok).slice(0, ch ? 3 : 6);
  const out = [], nm = b => (b.id === "Psa" && ch != null ? "Psalm" : b.name);
  for (const b of books) {
    const n = b.chapters.length;
    if (ch == null) { out.push({ ref: `${b.id}.1`, label: b.name, sub: `${n} chapter${n === 1 ? "" : "s"}` }); continue; }
    let c = ch, vv = v;
    if (n === 1 && v == null && ch > 1) { c = 1; vv = ch; }           // "Jude 5" is verse 5
    const info = S.index.chapters.find(x => x.id === `${b.id}.${c}`);
    if (!info) { out.push({ ref: null, label: b.name, sub: `has ${n} chapter${n === 1 ? "" : "s"}` }); continue; }
    if (vv == null) out.push({ ref: `${b.id}.${c}`, label: `${nm(b)} ${c}`, sub: `${info.verses} verses` });
    else if (vv >= 1 && vv <= info.verses) out.push({ ref: `${b.id}.${c}.${vv}`, label: `${nm(b)} ${c}:${vv}`, sub: "" });
    else out.push({ ref: null, label: `${nm(b)} ${c}`, sub: `has ${info.verses} verses` });
  }
  // where a reference works, don't also offer other books where it doesn't
  return out.some(o => o.ref) ? out.filter(o => o.ref) : out;
}
// "Jn 3:16", "John 3", "ps 23", "1 cor 13 4", "Song of Songs 2", "Jude 5", "1st John 4" -> "Jhn.3.16" etc.
function parseRef(q) {
  const m = normRef(q)
    .match(/^([1-3]?\s*[a-z]+(?:\s+[a-z]+)*)\s*(\d+)(?:\s*[:\s]\s*(\d+))?$/);
  if (!m) return null;
  const tok = m[1].replace(/\s/g, "");
  let id = BOOK_ALIASES[tok];
  if (!id && tok.replace(/^\d/, "").length >= 2) {
    const b = S.index.books.find(b => b.name.toLowerCase().replace(/\s/g, "").startsWith(tok));
    id = b && b.id;
  }
  const book = id && S.index.books.find(b => b.id === id);
  if (!book) return null;
  let ch = +m[2], v = m[3] ? +m[3] : null;
  if (book.chapters.length === 1 && !v && ch > 1) { v = ch; ch = 1; }   // "Jude 5" means verse 5
  if (!book.chapters.includes(ch)) return null;
  return v != null ? `${id}.${ch}.${v}` : `${id}.${ch}`;
}
const fkey = s => fold(s).replace(/[\s.'’ʼ\-־/\\׃,;:·]/g, "");

async function runSearch(raw) {
  const q = raw.trim();
  if (!q) return;
  S.lastSearch = q;
  const ref = parseRef(q);
  if (ref) { await jumpTo(ref); return; }
  S.searchHtml = `<p class="empty">Searching the whole Bible…</p>`; S.tab = "search"; openPanel(); renderPanel();

  if (!S.lemmas) {
    [S.lemmas, S.forms] = await Promise.all([getJSON("data/lemmas.json"), getJSON("data/forms.json")]);
    for (const k in S.lemmas) S.lemmas[k][2] = respectText(S.lemmas[k][2]);
  }
  const strongQ = q.match(/^([GH])0*(\d{1,4})([A-Z]?)$/i);
  const fq = fkey(q);

  // Hebrew / Greek words: by Strong's number, or by any spelling / transliteration that occurs.
  const ids = new Set();
  if (strongQ) {
    const want = strongQ[1].toUpperCase() + strongQ[2].padStart(4, "0") + (strongQ[3] || "").toUpperCase();
    for (const id in S.lemmas) if (id === want || S.lemmas[id][3] === want || (!strongQ[3] && id.startsWith(want))) ids.add(id);
  } else if (fq.length >= 2) {
    (S.forms[fq] || []).forEach(id => ids.add(id));
    if (fq.length >= 3 && ids.size < 30) {
      for (const k in S.forms) if (k.startsWith(fq)) { S.forms[k].forEach(id => ids.add(id)); if (ids.size > 60) break; }
    }
  }
  const groups = new Map();
  for (const id of ids) {
    const L = S.lemmas[id];
    if (!L || /^[HG]9\d{3}/.test(id)) continue;
    const k = L[3] || id;
    if (!groups.has(k)) groups.set(k, { key: k, L, count: 0, first: [L[5], L[6]] });
    groups.get(k).count += L[4];
  }
  const lemmaHits = [...groups.values()].sort((a, b) => b.count - a.count).slice(0, 25);

  // Translation text: the translations currently shown.
  const trs = S.index.translations.filter(t => S.trs.includes(t.id));
  const verseHits = {};
  if (!strongQ && fold(q).length >= 2) {
    await Promise.all(trs.map(async t => {
      if (!S.text[t.id]) {
        S.text[t.id] = await getJSON(`data/text/${t.id}.json`);
        S.textFold[t.id] = S.text[t.id].map(r => fold(r[1]));
      }
    }));
    const fqq = fold(q);
    for (const t of trs) {
      const hits = [];
      S.textFold[t.id].forEach((f, n) => { if (f.includes(fqq)) hits.push(S.text[t.id][n]); });
      if (hits.length) verseHits[t.id] = { t, hits };
    }
  }

  const reEsc = q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const mark = s => esc(s).replace(new RegExp(`(${esc(reEsc)})`, "gi"), "<mark>$1</mark>");
  let h = `<h2 style="margin:0;font:600 20px var(--font-read)">“${esc(q)}”</h2>`;
  if (lemmaHits.length) {
    h += `<div class="sr-group"><h3>Hebrew, Aramaic &amp; Greek words</h3>${lemmaHits.map(g => `
      <button class="hit" data-jump="${g.first[0]}/${g.first[1]}">
        <span class="r">${esc(g.key)} · ${g.count.toLocaleString()} time${g.count === 1 ? "" : "s"} · first at ${esc(refLabel(g.first[0]))}</span>
        <span class="x"><span class="${g.key.startsWith("G") ? "grk" : "heb"}" style="font-size:20px">${esc(g.L[0])}</span> <em>${(r => r !== null ? esc(r) : syllables(g.L[1]))(respectfulReading({ strong: g.key, translit: g.L[1], gloss: g.L[2] }))}</em> · ${esc(g.L[2])}</span>
      </button>`).join("")}</div>`;
  }
  for (const { t, hits } of Object.values(verseHits)) {
    h += `<div class="sr-group"><h3>${esc(t.id)} · ${hits.length.toLocaleString()} verse${hits.length === 1 ? "" : "s"}</h3>
      ${hits.slice(0, 80).map(([ref, txt]) => `<button class="hit" data-jump="${ref}"><span class="r">${esc(refLabel(ref))}</span><span class="x" lang="${t.lang}">${mark(txt)}</span></button>`).join("")}
      ${hits.length > 80 ? `<p class="saved">Showing the first 80. Add more words to narrow the search.</p>` : ""}</div>`;
  }
  let xHits = [];
  if (S.opts.xsearch && !strongQ && fold(q).length >= 2 && S.xIndex) {
    xHits = await searchExtra(q);
    if (xHits.length) {
      h += `<div class="sr-group xgroup"><h3>Extra-biblical reading (not Scripture) · ${xHits.length.toLocaleString()} verse${xHits.length === 1 ? "" : "s"}</h3>
        ${xHits.slice(0, 60).map(([ref, tid, txt]) => `<button class="hit" data-jump="X-${ref}"><span class="r">${esc(refLabel("X-" + ref))} · ${esc(X_SHORT[tid] || tid)}</span><span class="x">${mark(txt)}</span></button>`).join("")}
        ${xHits.length > 60 ? `<p class="saved">Showing the first 60.</p>` : ""}</div>`;
    }
  }
  h += `<label class="xtoggle"><input type="checkbox" id="xsearch" ${S.opts.xsearch ? "checked" : ""}> Include extra-biblical reading</label>`;
  if (!lemmaHits.length && !Object.keys(verseHits).length && !xHits.length) {
    h += `<p class="empty" style="margin-top:12px">No matches in ${esc(coverage())}${trs.length < S.index.translations.length ? " (text search covers the translations currently shown)" : ""}.</p>`;
  } else if (trs.length < S.index.translations.length && !strongQ) {
    h += `<p class="saved">Text search covers the translations currently shown (${trs.map(t => esc(t.id)).join(", ")}).</p>`;
  }
  S.searchHtml = h; S.tab = "search"; openPanel(); renderPanel();
}

/* ------------------------------------------------------------------ */
/* Parsha (weekly Torah portion)                                       */
/* ------------------------------------------------------------------ */
const ORD = ["", "1st", "2nd", "3rd", "4th", "5th", "6th", "7th"];
function curId() { return S.mode === "extra" ? S.xcur : S.cur; }
async function loadParsha() { if (!S.parsha) S.parsha = await getJSON("data/parsha.json"); return S.parsha; }
function todayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
function fmtDate(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short", year: "numeric" });
}
// r = [book, startCh, startV, endCh, endV] in the English numbering the reader uses
function fmtRange(r) {
  if (!r) return "";
  return `${bookName(r[0])} ${r[1]}:${r[2]}–${r[3] === r[1] ? r[4] : `${r[3]}:${r[4]}`}`;
}
const inRange = (r, b, c, v) => r[0] === b && (c > r[1] || (c === r[1] && v >= r[2])) && (c < r[3] || (c === r[3] && v <= r[4]));
const touchesChapter = (r, b, c) => r[0] === b && c >= r[1] && c <= r[3];
/* Triennial cycle: the week's third of the portion, from Hebcal (Rabbinical Assembly system). */
function triWeek(P, date) {
  const list = P.triennial && P.triennial[S.sched];
  return list ? list.find(w => w.d === date) || null : null;
}
function specialOn(P, date) { return (date && P.special && P.special[S.sched] && P.special[S.sched][date]) || null; }
function triRanges(week, por) {
  const out = week.a.map(a => ({ key: `a${a.n}`, label: String(a.n), title: `${ORD[a.n]} aliyah${a.why ? ` (${a.why})` : ""}`, r: a.r }));
  if (week.m) out.push({ key: "m", label: "Maftir", title: `Maftir${week.mwhy ? ` (${week.mwhy})` : ""}`, r: week.m });
  const haft = week.h || por.haft;
  haft.forEach((r, i) => out.push({ key: `h${i}`, label: haft.length > 1 ? `Haftarah ${i + 1}` : "Haftarah", title: `Haftarah${week.hwhy ? ` (${week.hwhy})` : ""}`, r }));
  return out;
}
function portionRanges(por, sp) {
  // sp: a special Sabbath on this date (Rosh Chodesh, Shekalim, ...) replaces the maftir and/or haftarah
  const out = por.aliyot.map(a => ({ key: `a${a.n}`, label: String(a.n), title: `${ORD[a.n]} aliyah`, r: a.r }));
  if (sp && sp.m) out.push({ key: "m", label: "Maftir", title: `Maftir (${sp.mwhy})`, r: sp.m });
  else if (por.maftir) out.push({ key: "m", label: "Maftir", title: "Maftir", r: por.maftir });
  if (sp && sp.h) {
    sp.h.forEach((r, i) => out.push({ key: `h${i}`, label: sp.h.length > 1 ? `Haftarah ${i + 1}` : "Haftarah", title: `Haftarah (${sp.why})`, r }));
    return out;
  }
  por.haft.forEach((r, i) => out.push({ key: `h${i}`, label: por.haft.length > 1 ? `Haftarah ${i + 1}` : "Haftarah", title: "Haftarah (Ashkenazi)", r }));
  if (por.sephardic && por.sephardic !== por.haftara) {
    por.seph.forEach((r, i) => out.push({ key: `s${i}`, label: "Sephardi", title: "Haftarah (Sephardi)", r }));
  }
  return out;
}

async function showParsha(name) {
  const P = await loadParsha();
  S.mode = "parsha";
  const t = todayISO();
  const sched = P.schedule[S.sched];
  const nowIdx = sched.findIndex(([d]) => d >= t);
  const pname = name && P.portions[name] ? name : (nowIdx >= 0 ? sched[nowIdx][1] : "Bereshit");
  S.parshaView = name && P.portions[name] ? name : null;
  const por = P.portions[pname];
  // this year's cycle: from the last Bereshit up to the next one
  let start = nowIdx;
  while (start > 0 && !sched[start][1].startsWith("Bereshit")) start--;
  let end = start + 1;
  while (end < sched.length && !sched[end][1].startsWith("Bereshit")) end++;
  const cycle = sched.slice(start, end);
  const when = cycle.find(([, n]) => n === pname);
  const hasTri = !!(P.triennial && P.triennial[S.sched]);
  const tri = hasTri && S.cycle === "triennial";
  const week = tri && when ? triWeek(P, when[0]) : null;
  const ranges = week ? triRanges(week, por) : portionRanges(por, specialOn(P, when && when[0]));
  const al = week ? week.a : por.aliyot;
  const torah = [al[0].r[0], al[0].r[1], al[0].r[2], al.at(-1).r[3], al.at(-1).r[4]];
  const engSummary = fmtRange(torah);
  const hebNote = !week && por.summary.replace(/-/g, "–") !== engSummary ? `<span class="saved">Hebrew Bible numbering: ${esc(por.summary.replace(/-/g, "–"))}</span>` : "";
  const triNote = week ? `<span class="saved">Triennial year ${week.y} of 3 · the whole portion: ${esc(fmtRange([por.aliyot[0].r[0], por.aliyot[0].r[1], por.aliyot[0].r[2], por.aliyot.at(-1).r[3], por.aliyot.at(-1).r[4]]))}${week.h ? "" : " · haftarah as in the annual cycle"}</span>` : "";

  let h = `<div class="chapter-head"><h1>Parsha</h1>
      <div class="seg" role="group" aria-label="Schedule">
        <button type="button" data-sched="diaspora" aria-pressed="${S.sched === "diaspora"}">Diaspora</button>
        <button type="button" data-sched="israel" aria-pressed="${S.sched === "israel"}">Israel</button>
      </div>${hasTri ? `
      <div class="seg" role="group" aria-label="Cycle">
        <button type="button" data-cycle="annual" aria-pressed="${!tri}">Annual</button>
        <button type="button" data-cycle="triennial" aria-pressed="${tri}">Triennial</button>
      </div>` : ""}</div>
    <p class="chapter-sub">The weekly Torah portion, read on Shabbat${tri ? ": the triennial cycle, which reads one third of each portion a year and the whole Torah over three years" : " in the annual cycle"}.</p>
    <section class="pcard">
      <div class="pcard-head">
        <div><div class="plabel">${when && when === sched[nowIdx] ? `This week · ${esc(fmtDate(when[0]))}` : when ? esc(fmtDate(when[0])) : "Torah portion"}${(() => { const sp = specialOn(P, when && when[0]); return sp ? ` · ${esc(sp.why || sp.mwhy)}` : ""; })()}</div>
          <h2>Parashat ${esc(por.en)}</h2></div>
        <div class="phe" lang="he" dir="rtl">${esc(por.he)}</div>
      </div>
      <p class="prange"><strong>${esc(engSummary)}</strong> ${hebNote}${triNote}</p>
      ${tri && !week ? `<p class="saved">Pick a week in the list below to see its triennial reading.</p>` : ""}
      <button class="btn" data-readportion="${esc(pname)}" data-date="${when ? esc(when[0]) : ""}">Read the portion</button>
      <ol class="aliyot">${ranges.map(x => `<li><button class="aliyah" data-readportion="${esc(pname)}" data-date="${when ? esc(when[0]) : ""}" data-part="${x.key}">
        <span class="al-n">${esc(x.title)}</span><span class="al-r">${esc(fmtRange(x.r))}</span></button></li>`).join("")}</ol>
    </section>
    <h2 class="ph2">This year's readings <span class="saved">${S.sched === "israel" ? "Israel" : "Diaspora"} schedule${tri && cycle.length ? ` · triennial year ${(triWeek(P, cycle[0][0]) || {}).y || "?"} of 3` : ""}</span></h2>
    <div class="ptable" role="list">${cycle.map(([d, n]) => {
      const q = P.portions[n];
      return `<button role="listitem" class="prow ${n === pname ? "on" : ""} ${d === (sched[nowIdx] || [])[0] ? "now" : ""}" data-portion="${esc(n)}">
        <span class="pd">${esc(fmtDate(d))}</span><span class="pn">${esc(q.en)}</span><span class="ph" lang="he" dir="rtl">${esc(q.he)}</span></button>`;
    }).join("")}</div>
    <p class="footer-attr">Torah reading schedule and aliyot: <a href="${esc(P.attribution.url)}" target="_blank" rel="noopener">Hebcal.com</a>, ${esc(P.attribution.license)}${hasTri ? "; triennial readings follow the Rabbinical Assembly's system, as published by Hebcal" : ""}. Verse numbers follow English Bibles, so a few portions start one verse earlier than in Hebrew Bibles.</p>`;
  $("#readerInner").innerHTML = h;
  $("#reader").scrollTop = 0;
  setHash(S.parshaView ? `#parsha/${encodeURIComponent(pname)}` : "#parsha");
  syncTopbar(); renderPanel();
}

async function startPortion(name, part, date) {
  const P = await loadParsha();
  const por = P.portions[name];
  const week = S.cycle === "triennial" && date ? triWeek(P, date) : null;
  const ranges = week ? triRanges(week, por) : portionRanges(por, specialOn(P, date));
  S.portion = { name, en: por.en, he: por.he, ranges, year: week ? week.y : null };
  const target = (part && ranges.find(x => x.key === part)) || ranges[0];
  const r = target.r;
  await go(`${r[0]}.${r[1]}`, r[2]);
}

function portionBanner() {
  if (!S.portion) return "";
  const [b, c] = S.cur.split(".");
  const ch = +c;
  const here = S.portion.ranges.filter(x => touchesChapter(x.r, b, ch));
  return `<div class="pbanner">
    <div class="pb-top"><span><strong>Parashat ${esc(S.portion.en)}</strong> <span lang="he" dir="rtl">${esc(S.portion.he)}</span>${S.portion.year ? ` <span class="saved">· triennial year ${S.portion.year}</span>` : ""}</span>
      <span class="pb-actions"><button type="button" class="chip" data-backparsha>Portion overview</button>
      <button type="button" class="round" data-endportion aria-label="Stop following this portion" title="Stop following this portion">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></span></div>
    <div class="pb-chips">${S.portion.ranges.map(x => `<button type="button" class="pchip ${here.includes(x) ? "on" : ""}" data-pjump="${x.r[0]}.${x.r[1]}.${x.r[2]}" title="${esc(x.title)}: ${esc(fmtRange(x.r))}">${esc(x.label)}</button>`).join("")}</div>
    ${here.length ? "" : `<p class="saved" style="margin:6px 0 0">This chapter is outside the portion.</p>`}
  </div>`;
}
function outside(v) {
  if (!S.portion) return "";
  const [b, c] = S.cur.split(".");
  if (!S.portion.ranges.some(x => touchesChapter(x.r, b, +c))) return "";
  return S.portion.ranges.some(x => inRange(x.r, b, +c, Math.max(v, 1))) ? "" : "outside";
}

/* ------------------------------------------------------------------ */
/* Extra-Biblical Reading                                              */
/* ------------------------------------------------------------------ */
const X_SHORT = { CHA: "Charles", JSH: "1840", KJV: "KJV", BRE: "Brenton", GRC: "Greek" };
function xBook() { return S.xcur && S.xIndex.books.find(b => b.id === S.xcur.slice(2).split(".")[0]); }
function xSources(b) {
  const out = (b.greek ? [{ id: "GRC", name: "Septuagint Greek, Swete's edition", license: "CC BY-SA 4.0" }] : []).concat(b.translations);
  return out.map(t => ({ ...t, short: X_SHORT[t.id] || t.id }));
}
function xOn(b) {
  const ids = xSources(b).map(t => t.id);
  const chosen = (S.xtrs || []).filter(id => ids.includes(id));
  if (chosen.length) return chosen;
  // default: everything, but Brenton's 1–2 Maccabees largely repeats the KJV, so leave it off there
  return ids.filter(id => !(id === "BRE" && ids.includes("KJV")));
}
async function goExtra(id, verse) {
  if (!S.xIndex) return;
  const [bk, cn] = id.slice(2).split(".");
  const b = S.xIndex.books.find(x => x.id === bk) || S.xIndex.books[0];
  const chap = b.chapters.includes(+cn) ? +cn : b.chapters[0];
  id = `X-${b.id}.${chap}`;
  if (!S.xChapters.has(id)) S.xChapters.set(id, await getJSON(`data/extra/${b.id}.${chap}.json`));
  if (S.xrefs === undefined) S.xrefs = await getJSON("xrefs.json").catch(() => null);
  if (!S.xcur || S.xcur.slice(2).split(".")[0] !== b.id) { S.xWord = null; S.xFilter = ""; if (!b.greek) S.xKind = "en"; }
  S.mode = "extra"; S.xcur = id; S.sel = null;
  store.set("xlast", id);
  syncTopbar(); renderExtra(); markXWord();
  setHash(`#${id}${verse ? ":" + verse : ""}`);
  if (verse) {
    const el = $(`#v${verse}`);
    if (el) { el.scrollIntoView({ block: "center" }); el.classList.add("flash"); setTimeout(() => el.classList.remove("flash"), 1700); }
  } else $("#reader").scrollTop = 0;
  renderPanel();
}
/* Connections from the extra reading to the Bible (xrefs.json, built by scripts/build_xrefs.py).
   One way only: shown on extra-reading pages, never on Bible pages. */
function xLinksFor(bookId, chap) {
  if (!S.xrefs) return [];
  return S.xrefs.links.filter(l => l.x[0] === bookId && chap >= l.x[1] && chap <= l.x[3])
    .sort((a, b) => a.x[1] - b.x[1] || (a.x[2] || 0) - (b.x[2] || 0));
}
function bibleRefLabel(r) {
  const [b, c1, v1, c2, v2] = r, name = bookName(b);
  if (v1 == null) return c1 === c2 ? `${name} ${c1}` : `${name} ${c1}–${c2}`;
  if (c1 === c2) return v1 === v2 ? `${name} ${c1}:${v1}` : `${name} ${c1}:${v1}–${v2}`;
  return `${name} ${c1}:${v1}–${c2}:${v2}`;
}
function xSpanLabel(l, chap) {
  const [, c1, v1, c2, v2] = l.x;
  if (v1 == null) return c1 === c2 ? "This chapter" : `Chapters ${c1}–${c2}`;
  if (c1 === c2) return v1 === v2 ? `Verse ${v1}` : `Verses ${v1}–${v2}`;
  return chap === c1 ? `From verse ${v1}` : `To verse ${v2}`;
}
function bibleBtn(r) {
  return `<button type="button" class="xb" data-go="${r[0]}.${r[1]}" data-goverse="${r[2] || ""}" title="Open ${esc(bibleRefLabel(r))} in the Bible">${esc(bibleRefLabel(r))}</button>`;
}
function xLinksBox(bookId, chap) {
  const links = xLinksFor(bookId, chap);
  if (!links.length) return "";
  const K = S.xrefs.kinds;
  return `<section class="xlinks" aria-label="Connections to the Bible">
    <h2>Connections to the Bible <span class="saved">${links.length}</span></h2>
    <ul>${links.map(l => `<li><span class="xs">${esc(xSpanLabel(l, chap))}</span> · <span class="xk">${esc(K[l.k] || l.k)}</span>
      ${l.b.map(bibleBtn).join(" ")}
      <div class="xn">${esc(l.n)}</div></li>`).join("")}</ul></section>`;
}
function xVerseChips(bookId, chap, v) {
  const links = xLinksFor(bookId, chap).filter(l => l.x[2] != null && l.x[1] === chap && l.x[2] === v);
  if (!links.length) return "";
  return `<div class="xchips">${links.map(l => `<span class="xk">${esc(S.xrefs.kinds[l.k] || l.k)}</span> ${l.b.map(bibleBtn).join(" ")}`).join(" ")}</div>`;
}
function renderExtra() {
  const ch = S.xChapters.get(S.xcur);
  if (!ch) return;
  const b = xBook(), on = xOn(b);
  const cols = xSources(b).filter(t => on.includes(t.id));
  const i = b.chapters.indexOf(ch.chapter);
  const prev = b.chapters[i - 1], next = b.chapters[i + 1];
  let h = `<div class="chapter-head"><h1>${esc(b.name)} ${ch.chapter}</h1>
      <div class="nav-btns">
        <button class="round" data-xgo="${prev ? `X-${b.id}.${prev}` : ""}" ${prev ? "" : "disabled"} aria-label="Previous chapter"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg></button>
        <button class="round" data-xgo="${next ? `X-${b.id}.${next}` : ""}" ${next ? "" : "disabled"} aria-label="Next chapter"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M9 18l6-6-6-6"/></svg></button>
      </div></div>
    <div class="xbanner"><strong>Extra-biblical reading.</strong> Not part of the Bible; included as historical and background reading, kept separate from Scripture.
      <span class="xabout">${esc(b.about)}</span>
      <span class="xtools"><button type="button" class="chip" data-xlistopen="names">People and places</button><button type="button" class="chip" data-xlistopen="words">Word index</button></span></div>${xLinksBox(b.id, ch.chapter)}`;
  if (!cols.length) h += `<p class="empty">Choose a text above to read.</p>`;
  else {
    h += `<div class="par" style="grid-template-columns:40px ${cols.map(t => t.id === "GRC" ? "minmax(0,1.1fr)" : "minmax(0,1fr)").join(" ")}">
      <div class="colhead"></div>${cols.map(t => `<div class="colhead" title="${esc(t.license)}">${esc(t.name)}</div>`).join("")}`;
    for (const v of ch.verses) {
      const key = `${S.xcur}.${v.v}`;
      h += `<div class="row ${store.get("hl." + key) ? "hl-yellow" : ""}" id="v${v.v}">
        <button class="vnum ${store.get("note." + key) ? "has-note" : ""}" data-verse="${v.v}" aria-label="Verse ${v.v}: notes and highlight">${v.v}</button>
        ${cols.map((t, ci) => {
          const txt = t.id === "GRC" ? v.grc : v.tr[t.id];
          const chips = ci === cols.length - 1 ? xVerseChips(b.id, ch.chapter, v.v) : "";
          const cls = t.id === "GRC" ? "cell orig grc" : "cell";
          return `<div class="${cls}" data-label="${esc(t.short)}" lang="${t.id === "GRC" ? "grc" : "en"}">${txt ? `<span class="t">${xWordsHtml(txt, t.id === "GRC")}</span>${t.id === "GRC" && S.opts.translit ? `<div class="tlline" lang="en-fonipa">${esc(greekTranslit(txt))}</div>` : ""}${chips}` : `<span class="missing">No verse with this number in this text</span>${chips}`}</div>`;
        }).join("")}
      </div>`;
    }
    h += `</div>`;
  }
  h += pagerHtml("xgo", prev && `X-${b.id}.${prev}`, prev && `${b.name} ${prev}`, next && `X-${b.id}.${next}`, next && `${b.name} ${next}`);
  h += `<div class="footer-attr">${S.xIndex.attribution.map(a =>
    `${esc(a.name)}: ${esc(a.by)}, <a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.license)}</a>.`).join("<br>")}</div>`;
  $("#readerInner").innerHTML = h;
}

/* Word index for the extra-reading books (built by scripts/build_xindex.py) */
const XW_EN = /[A-Za-z]+(?:['’][A-Za-z]+)*/g;
const XW_GRC = /[\p{L}]+(?:[ʼ’'][\p{L}]*)?/gu;
function xKeyEn(tok) { let t = tok.replace(/’/g, "'").toLowerCase(); if (t.endsWith("'s")) t = t.slice(0, -2); return t.replace(/^'+|'+$/g, ""); }
function xKeyGrc(tok) { let k = fold(tok.normalize("NFC").replace(/ϲ/g, "σ").replace(/Ϲ/g, "Σ")); if (k.endsWith("σ")) k = k.slice(0, -1) + "ς"; return k; }
function xWordsHtml(txt, grc) {
  const re = grc ? XW_GRC : XW_EN;
  let out = "", last = 0;
  for (const m of txt.matchAll(re)) {
    const key = grc ? xKeyGrc(m[0]) : xKeyEn(m[0]);
    out += esc(txt.slice(last, m.index)) + `<span class="xw" data-k="${grc ? "grc" : "en"}" data-w="${esc(key)}">${esc(m[0])}</span>`;
    last = m.index + m[0].length;
  }
  return out + esc(txt.slice(last));
}
function markXWord() {
  $$(".xw.sel").forEach(el => el.classList.remove("sel"));
  if (S.mode !== "extra" || !S.xWord) return;
  $$(`.xw[data-k="${S.xWord.kind}"]`).forEach(el => { if (el.dataset.w === S.xWord.key) el.classList.add("sel"); });
}
async function ensureXIdx(ids) {
  await Promise.all(ids.filter(id => !S.xIdx[id]).map(async id => { S.xIdx[id] = await getJSON(`data/extra/idx/${id}.json`); }));
}
async function ensureXText() {
  if (!S.xText) { S.xText = await getJSON("data/extra/text.json"); S.xFold = S.xText.map(r => fold(r[2])); }
  if (!S.xTextBy) { S.xTextBy = new Map(); S.xText.forEach(r => { if (!S.xTextBy.has(r[0])) S.xTextBy.set(r[0], r[2]); }); }
}
const xRefs = s => (s ? s.split(" ") : []);
function xListHtml() {
  const b = xBook(), idx = S.xIdx[b.id], kind = S.xKind;
  const all = Object.entries(idx[kind] || {});
  const f = kind === "grc" ? xKeyGrc(S.xFilter.trim()) : xKeyEn(S.xFilter.trim());
  let rows = all.map(([k, [disp, refs]]) => [k, disp, xRefs(refs).length]);
  if (f) rows = rows.filter(r => r[0].startsWith(f)).sort((a, c) => a[0].localeCompare(c[0]));
  else rows.sort((a, c) => c[2] - a[2]);
  const shown = rows.slice(0, 300);
  if (!shown.length) return `<p class="saved">No words begin with “${esc(S.xFilter)}” in ${esc(b.name)}.</p>`;
  return shown.map(([k, disp, n]) => `<button class="chip xchip" data-xword="${kind}|${esc(k)}" ${kind === "grc" ? 'lang="grc"' : ""}>${esc(disp)} <small>${n}</small></button>`).join("")
    + (rows.length > shown.length ? `<p class="saved">Showing ${shown.length} of ${rows.length.toLocaleString()}. Type to narrow the list.</p>` : "");
}
function xRefLinks(bookId, refs, cur) {
  const groups = new Map();
  refs.forEach(r => { const [c] = r.split(":"); if (!groups.has(c)) groups.set(c, []); groups.get(c).push(r); });
  return [...groups.entries()].map(([c, rs]) => `<div class="xrefrow"><span class="xc">${c}</span><div class="refs">${rs.map(r => {
    const [, v] = r.split(":"), id = `X-${bookId}.${c}`;
    const txt = S.xTextBy.get(`${bookId}.${c}.${v}`) || "";
    return `<a data-xjump="${id}:${v}" class="${id === S.xcur && cur === v ? "cur" : ""}" title="${esc(txt)}">${c}:${v}</a>`;
  }).join("")}</div></div>`).join("");
}
/* People and places of the extra-biblical books (built by scripts/build_xnames.py). Each name: [kind, refs,
   note, Bible ids, same]; `same` is 1 when the Bible person or place is the same one, 0 when the Bible ids are
   only namesakes. The links go one way: from these books to the Bible. */
async function ensureXNames() {
  if (!S.xNames) S.xNames = await getJSON("xnames.json").catch(() => ({ books: {}, bible: {}, kinds: {} }));
  return S.xNames;
}
const XN_GROUPS = [["person", "People"], ["person+place", "People and places"], ["place", "Places"],
  ["people", "Peoples and nations"], ["angel", "Angels and spirits"], ["other", "Other names"]];
function xNameOf(bookId, word) {
  const names = (S.xNames && S.xNames.books[bookId]) || {};
  if (names[word]) return word;
  const f = fold(word);
  return Object.keys(names).find(n => fold(n) === f) || null;
}
function xNamesListHtml() {
  const b = xBook(), names = (S.xNames.books[b.id]) || {};
  const f = fold(S.xFilter.trim());
  const all = Object.entries(names).filter(([n]) => !f || fold(n).startsWith(f));
  if (!all.length) return `<p class="saved">No names begin with “${esc(S.xFilter)}” in ${esc(b.name)}.</p>`;
  return XN_GROUPS.map(([k, label]) => {
    const rows = all.filter(([, e]) => e[0] === k);
    return rows.length ? `<div class="sec"><h2>${label} <span class="hint">${rows.length}</span></h2><div class="xlist">${rows.map(([n, e]) =>
      `<button class="chip xchip" data-xname="${esc(n)}">${esc(n)} <small>${xRefs(e[1]).length}</small></button>`).join("")}</div></div>` : "";
  }).join("");
}
function xBibleCards(e, name) {
  const [kind, , note, ids, same] = e;
  if (!ids || !ids.length || kind === "people") return "";
  const B = S.xNames.bible;
  const card = id => {
    const r = B[id]; if (!r) return "";
    const [lb, kd, brief, first] = r, [bk, c, v] = first.split(".");
    const known = S.index.books.some(x => x.id === bk);
    return `<div class="xbible"><div>${same && name && lb !== name ? `<strong>${esc(name)}</strong> <span class="saved">(${esc(lb)})</span>` : `<strong>${esc(lb)}</strong>`}${same ? "" : ` <span class="saved">${esc(S.xNames.kinds[kd] || kd)}</span>`}</div>
      ${brief ? `<div class="xbrief">${esc(brief)}</div>` : ""}
      ${known ? `<button class="xb" data-go="${bk}.${c}" data-goverse="${v}" title="Open ${esc(bookName(bk))} ${c}:${v} in the Bible">${esc(bookName(bk))} ${c}:${v}</button>` : ""}</div>`;
  };
  if (same) return `<div class="sec"><h2>In the Bible</h2>${ids.map(card).join("")}</div>`;
  return `<div class="sec"><h2>Bible namesakes <span class="hint">${ids.length}${ids.length >= 12 ? "+" : ""}</span></h2>
    <p class="saved" style="margin:0 0 8px">Bible ${kind === "place" ? "places" : "people"} with the same name. They are not necessarily the same ${kind === "place" ? "place" : "person"}.</p>
    ${ids.slice(0, 6).map(card).join("")}${ids.length > 6 ? `<details class="xalso"><summary>${ids.length - 6} more</summary>${ids.slice(6).map(card).join("")}</details>` : ""}</div>`;
}
function xNameView(b, name) {
  const e = S.xNames.books[b.id][name];
  const refs = xRefs(e[1]);
  const curV = (location.hash.match(/:(\d+)/) || [])[1];
  let h = `<button class="btn ghost xback" data-xback>← People and places</button>
    <div class="xword"><div class="xbig">${esc(name)}</div>
      <div class="saved">${esc(S.xNames.kinds[e[0]] || e[0])} · in ${refs.length} verse${refs.length === 1 ? "" : "s"} of ${esc(b.name)}</div></div>`;
  if (e[2]) h += `<p class="xnote-name">${esc(e[2])}</p>`;
  h += xBibleCards(e, name);
  h += `<div class="sec"><h2>In ${esc(b.name)} <span class="hint">${refs.length}</span></h2><div class="xrefs">${xRefLinks(b.id, refs, curV)}</div></div>`;
  const also = S.xIndex.books.filter(x => x.id !== b.id && S.xNames.books[x.id] && S.xNames.books[x.id][name]);
  if (also.length) h += `<div class="sec"><h2>Also in</h2>${also.map(x => {
    const r = xRefs(S.xNames.books[x.id][name][1]);
    return `<details class="xalso"><summary>${esc(x.name)} <small class="saved">${r.length}</small></summary>${xRefLinks(x.id, r, null)}</details>`;
  }).join("")}</div>`;
  return h;
}
async function xWordPanel() {
  const b = xBook();
  if (!b) return `<p class="empty">Open a book to use its word index.</p>`;
  await ensureXNames();
  const listSeg = `<div class="seg xlistseg" role="group" aria-label="Index">
      <button class="chip" data-xlist="words" aria-pressed="${S.xList !== "names"}">Words</button>
      <button class="chip" data-xlist="names" aria-pressed="${S.xList === "names"}">People and places</button></div>`;
  if (S.xName && S.xNames.books[b.id] && S.xNames.books[b.id][S.xName]) {
    await ensureXText();
    return xNameView(b, S.xName) + `<p class="saved xnote">${esc(b.name)} is extra-biblical reading, not Scripture.</p>`;
  }
  if (S.xList === "names" && !S.xWord) {
    return `<div class="xhead"><h2 style="margin:0;font:600 20px var(--font-read)">People and places · ${esc(b.name)}</h2>
      <p class="empty" style="margin:6px 0 10px">Every name in this book and every verse it is in, with the Bible's people and places of the same name.</p>
      ${listSeg}
      <label class="sr-only" for="xfilter">Find a name</label>
      <input id="xfilter" class="xfilter" type="search" autocomplete="off" placeholder="Find a name, e.g. ${b.id === "1En" ? "Uriel" : b.greek ? "Judas" : "Jacob"}" value="${esc(S.xFilter)}"></div>
      <div class="xlist-names" id="xlist">${xNamesListHtml()}</div>
      <p class="saved xnote">Bible people and places: STEPBible's TIPNR, CC BY 4.0. ${esc(b.name)} is extra-biblical reading, not Scripture.</p>`;
  }
  const greekBooks = S.xIndex.books.filter(x => x.greek).map(x => x.id);
  await Promise.all([ensureXIdx(S.xIndex.books.map(x => x.id)), ensureXText()]);
  if (!S.lemmas) {
    [S.lemmas, S.forms] = await Promise.all([getJSON("data/lemmas.json"), getJSON("data/forms.json")]);
    for (const k in S.lemmas) S.lemmas[k][2] = respectText(S.lemmas[k][2]);
  }
  const note = `<p class="saved xnote">${esc(b.name)} is extra-biblical reading, not Scripture.</p>`;
  if (!S.xWord) {
    return `<div class="xhead"><h2 style="margin:0;font:600 20px var(--font-read)">Word index · ${esc(b.name)}</h2>
      <p class="empty" style="margin:6px 0 10px">Every word in this book and every verse it is in. Tap a word here or in the text.</p>
      ${listSeg}
      ${b.greek ? `<div class="seg" role="group" aria-label="Index language">
        <button class="chip" data-xkind="en" aria-pressed="${S.xKind === "en"}">English</button>
        <button class="chip" data-xkind="grc" aria-pressed="${S.xKind === "grc"}">Greek</button></div>` : ""}
      <label class="sr-only" for="xfilter">Find a word</label>
      <input id="xfilter" class="xfilter" type="search" autocomplete="off" placeholder="${S.xKind === "grc" ? "Type Greek letters, e.g. νομ" : "Find a word, e.g. temple"}" value="${esc(S.xFilter)}"></div>
      <div class="xlist" id="xlist">${xListHtml()}</div>${note}`;
  }
  const { kind, key } = S.xWord;
  const entry = (S.xIdx[b.id][kind] || {})[key];
  const curV = (location.hash.match(/:(\d+)/) || [])[1];
  let h = `<button class="btn ghost xback" data-xback>← Word index</button>`;
  if (!entry) return h + `<p class="empty">“${esc(key)}” does not occur in ${esc(b.name)}.</p>`;
  const [disp, refStr] = entry, refs = xRefs(refStr);
  const nm = kind === "en" && xNameOf(b.id, disp.replace(/['’]s$/, ""));
  if (nm) {
    const ne = S.xNames.books[b.id][nm];
    h += `<button type="button" class="xnamebox" data-xname="${esc(nm)}"><span class="saved">${esc(S.xNames.kinds[ne[0]] || ne[0])}</span>
      <strong>${esc(nm)}</strong>${ne[2] ? `<span>${esc(ne[2])}</span>` : ""}<em>People and places →</em></button>`;
  }
  h += `<div class="xword"><div class="xbig" ${kind === "grc" ? 'lang="grc"' : ""}>${esc(disp)}</div>
    <div class="saved">${kind === "grc" ? "Greek word form" : "English word"} · in ${refs.length} verse${refs.length === 1 ? "" : "s"} of ${esc(b.name)}</div></div>`;
  if (kind === "grc") {
    const ids = entry[2] || [];
    const tiles = spellGreek(disp);
    h += `<div class="sec"><h2>Letters</h2><div class="xspell" lang="grc">${tiles.map(t => `<span title="${esc(t.name)}: ${esc(t.sound)}"><b>${esc(t.glyph)}</b><small>${esc(t.name)}</small></span>`).join("")}</div></div>`;
    // one card per Strong's number; a name like Ἰούδας has several people under one number
    const byStrong = new Map();
    ids.forEach(id => { const l = S.lemmas[id]; if (!l) return;
      if (!byStrong.has(l[3])) byStrong.set(l[3], [id, [...l]]);
      else { const g = byStrong.get(l[3])[1]; if (!g[2].split(" / ").includes(l[2])) g[2] += " / " + l[2]; } });
    const L = [...byStrong.values()];
    if (L.length) {
      h += `<div class="sec"><h2>Dictionary word <span class="hint">matched by spelling</span></h2>${L.slice(0, 4).map(([id, l]) => `
        <div class="xlemma"><span lang="grc" class="xl">${esc(l[0])}</span> <span class="saved">${esc((l[1] || "").replace(/\./g, ""))}</span>
        <div>${esc(l[2])} <small class="saved">${esc(l[3])}</small></div>
        <button class="btn ghost" data-xbible="${esc(l[3])}">Find ${esc(l[3])} in the Bible</button></div>`).join("")}
        <p class="saved">This form is spelled the same as a word in the tagged Greek New Testament. Meanings can differ in Maccabees, so read it in context.</p></div>`;
      // other forms of the same dictionary word, across 1–4 Maccabees
      const bases = new Set(L.map(([, l]) => l[3]));
      const others = [];
      greekBooks.forEach(bk => Object.entries(S.xIdx[bk].grc || {}).forEach(([k2, e2]) => {
        if (bk === b.id && k2 === key) return;
        if ((e2[2] || []).some(id => S.lemmas[id] && bases.has(S.lemmas[id][3]))) others.push([bk, k2, e2]);
      }));
      if (others.length) {
        const byForm = new Map();
        others.forEach(([bk, k2, e2]) => { if (!byForm.has(k2)) byForm.set(k2, { disp: e2[0], n: 0, books: [] }); const o = byForm.get(k2); o.n += xRefs(e2[1]).length; o.books.push(bk); });
        h += `<div class="sec"><h2>Other forms in 1–4 Maccabees <span class="hint">${byForm.size}</span></h2><div class="xlist">${[...byForm.entries()].sort((a, c) => c[1].n - a[1].n).slice(0, 40).map(([k2, o]) =>
          `<button class="chip xchip" lang="grc" ${o.books.includes(b.id) ? `data-xword="grc|${esc(k2)}"` : `data-xjump="X-${o.books[0]}.${xRefs(S.xIdx[o.books[0]].grc[k2][1])[0]}"`} title="${esc(o.books.join(", "))}">${esc(o.disp)} <small>${o.n}</small></button>`).join("")}</div></div>`;
      }
    } else {
      h += `<p class="saved">No dictionary match for this spelling. It is still listed in every verse below.</p>`;
    }
  } else {
    h += `<button class="btn ghost" data-xbible="${esc(disp)}" style="margin:4px 0 2px">Search the Bible for “${esc(disp)}”</button>`;
  }
  h += `<div class="sec"><h2>In ${esc(b.name)} <span class="hint">${refs.length}</span></h2><div class="xrefs">${xRefLinks(b.id, refs, curV)}</div></div>`;
  const also = S.xIndex.books.filter(x => x.id !== b.id && (S.xIdx[x.id][kind] || {})[key]);
  if (also.length) {
    h += `<div class="sec"><h2>Also in</h2>${also.map(x => {
      const r = xRefs(S.xIdx[x.id][kind][key][1]);
      return `<details class="xalso"><summary>${esc(x.name)} <small class="saved">${r.length}</small></summary>${xRefLinks(x.id, r, null)}</details>`;
    }).join("")}</div>`;
  }
  return h + note;
}
async function searchExtra(q) {
  if (!S.xText) {
    S.xText = await getJSON("data/extra/text.json");
    S.xFold = S.xText.map(r => fold(r[2]));
  }
  const fq = fold(q), hits = [];
  S.xFold.forEach((f, n) => { if (f.includes(fq)) hits.push(S.xText[n]); });
  return hits;
}

/* ------------------------------------------------------------------ */
/* Navigation                                                          */
/* ------------------------------------------------------------------ */
/* ------------------------------------------------------------------ */
/* Home: the menorah, a verse for today, this week's Torah portion     */
/* ------------------------------------------------------------------ */
// A verse for today: each day of the week reads one aliyah of the coming Shabbat's portion (Sunday the
// first ... Shabbat the seventh); scripts/build_daily.py chose one verse in every aliyah of the annual cycle.
const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Shabbat"];
const inRng = (r, k) => k[0] === r[0] && (k[1] > r[1] || (k[1] === r[1] && k[2] >= r[2])) && (k[1] < r[3] || (k[1] === r[3] && k[3] <= r[4]));
function dailyPick(keys, rng, n, weekRng) {
  let hits = keys.filter(k => inRng(rng, k));
  if (hits.length) return hits[0];
  hits = keys.filter(k => inRng(weekRng, k));
  if (hits.length) return hits[(n - 1) % hits.length];
  return [rng[0], rng[1], rng[2], rng[2]];
}
let MENORAH = null;
async function menorahSvg() {
  if (MENORAH === null) MENORAH = await fetch("menorah.svg").then(r => (r.ok ? r.text() : "")).catch(() => "");
  return MENORAH;
}
function thisWeek(P) {
  const t = todayISO(), sched = P.schedule[S.sched];
  const now = sched.find(([d]) => d >= t);
  if (!now) return null;
  const [date, name] = now, por = P.portions[name];
  const week = S.cycle === "triennial" ? triWeek(P, date) : null;
  const al = week ? week.a : por.aliyot;
  return { date, name, por, week, special: specialOn(P, date),
    range: [al[0].r[0], al[0].r[1], al[0].r[2], al.at(-1).r[3], al.at(-1).r[4]] };
}
async function dailyHtml() {
  const keys = S.daily || (S.daily = await getJSON("daily.json").then(j => j.verses).catch(() => null));
  let P;
  try { P = await loadParsha(); } catch (e) { return ""; }
  const w = keys && thisWeek(P);
  if (!w) return "";
  const n = new Date().getDay() + 1;                        // Sunday 1 ... Shabbat 7
  const al = (w.week ? w.week.a : w.por.aliyot).map(a => a.r);
  const rng = al[n - 1], own = al.filter(r => r[0] === al[0][0]);
  const [b, c, v1, v2] = dailyPick(keys, rng, n, [al[0][0], al[0][1], al[0][2], own.at(-1)[3], own.at(-1)[4]]);
  const id = `${b}.${c}`;
  await loadChapter(id);
  const ch = S.chapters.get(id), heb = isHeb(ch);
  const vs = ch.verses.filter(v => v.v >= v1 && v.v <= v2);
  const trs = S.index.translations.filter(t => (S.trs.length ? S.trs : ["BSB", "KJV"]).includes(t.id));
  const ref = `${ch.bookName} ${c}:${v1}${v2 > v1 ? `–${v2}` : ""}`;
  const orig = S.opts.orig ? `<div class="vd-orig ${ch.lang}" lang="${ch.lang}" dir="${heb ? "rtl" : "ltr"}">${vs.map(v =>
    joinWords(v.words.filter(x => x.text !== "[ ]").map(x => [x, esc(showText(x, heb))]))).join(" ")}</div>` : "";
  const tl = S.opts.translit ? vs.map(v => verseTranslit(v)).join("") : "";
  const day = WEEKDAYS[n - 1];
  return `<section class="hcard vd" aria-labelledby="vdRef">
      <div class="hlabel">A verse for today · ${esc(day)}</div>
      <h2 id="vdRef">${esc(ref)}</h2>
      ${orig}${tl ? `<div class="vd-tl">${tl}</div>` : ""}
      ${trs.map(t => `<p class="vd-tr"><span class="lab" title="${esc(t.name)}">${esc(t.id)}</span><span lang="${t.lang}">${esc(vs.map(v => v.tr[t.id] || "").join(" ").trim())}</span></p>`).join("")}
      <p class="vd-from">From ${esc(day)}'s reading of Parashat ${esc(w.por.en)}: the ${ORD[n]} aliyah${w.week ? `, triennial year ${w.week.y}` : ""}, ${esc(fmtRange(rng))}.</p>
      <div class="hactions"><button class="btn" data-readportion="${esc(w.name)}" data-date="${esc(w.date)}" data-part="a${n}">Read ${esc(day === "Shabbat" ? "today's" : `${day}'s`)} reading</button>
        <button class="chip" data-go="${id}" data-goverse="${v1}">${esc(ch.bookName)} ${c}</button></div>
    </section>`;
}
/* The Psalms for today: the whole book is read each Hebrew month, a portion a day (the traditional division;
   in a 29-day month the 29th reads the portions of the 29th and 30th). The Hebrew date is the browser's own
   Hebrew calendar, changing at midnight. Same table as aleftav/tehillim.py. */
const TEHILLIM = [null, [1, 9], [10, 17], [18, 22], [23, 28], [29, 34], [35, 38], [39, 43], [44, 48], [49, 54], [55, 59],
  [60, 65], [66, 68], [69, 71], [72, 76], [77, 78], [79, 82], [83, 87], [88, 89], [90, 96], [97, 103], [104, 105],
  [106, 107], [108, 112], [113, 118], [119, 119, 1, 96], [119, 119, 97, 176], [120, 134], [135, 139], [140, 144], [145, 150]];
const HEB_MONTHS = { Tishri: "Tishrei", Heshvan: "Cheshvan" };
function hebrewDay(d) {
  try {
    const f = new Intl.DateTimeFormat("en-u-ca-hebrew", { day: "numeric", month: "long", year: "numeric" });
    const p = Object.fromEntries(f.formatToParts(d).map(x => [x.type, x.value]));
    return { day: +p.day, month: HEB_MONTHS[p.month] || p.month, year: +p.year };
  } catch (e) { return null; }
}
function psalmsHtml() {
  const now = new Date(), h = hebrewDay(now);
  if (!h || !h.day || !TEHILLIM[h.day]) return "";
  const tomorrow = hebrewDay(new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1));
  const days = h.day === 29 && tomorrow && tomorrow.day === 1 ? [29, 30] : [h.day];   // a 29-day month
  const first = TEHILLIM[days[0]], last = TEHILLIM[days.at(-1)];
  const ord = n => n + (n % 10 === 1 && n !== 11 ? "st" : n % 10 === 2 && n !== 12 ? "nd" : n % 10 === 3 && n !== 13 ? "rd" : "th");
  let title, btns;
  if (first[0] === 119) {
    title = `Psalm 119:${first[2]}–${first[3]}`;
    btns = `<button class="btn" data-go="Psa.119" data-goverse="${first[2]}">Read Psalm 119:${first[2]}–${first[3]}</button>`;
  } else {
    const a = first[0], b = last[1];
    title = a === b ? `Psalm ${a}` : `Psalms ${a}–${b}`;
    const ns = Array.from({ length: b - a + 1 }, (_, i) => a + i);
    btns = `<button class="btn" data-go="Psa.${a}">Read Psalm ${a}</button>` +
      ns.slice(1).map(n => `<button class="chip" data-go="Psa.${n}">${n}</button>`).join("");
  }
  return `<section class="hcard hps" aria-labelledby="hpsTitle">
      <div class="hlabel">Psalms for today · ${esc(`${h.day} ${h.month} ${h.year}`)}</div>
      <h2 id="hpsTitle">${esc(title)}</h2>
      <p class="vd-from">The Psalms are read through every Hebrew month, a portion each day. Today is the ${ord(h.day)} of ${esc(h.month)}${days.length > 1 ? ", the last day of a 29-day month, so the portions of the 29th and 30th are read together" : ""}.</p>
      <div class="hactions">${btns}</div>
    </section>`;
}
async function parshaHtml() {
  let P;
  try { P = await loadParsha(); } catch (e) { return ""; }
  const w = thisWeek(P);
  if (!w) return "";
  const tri = w.week ? ` · triennial year ${w.week.y} of 3` : "";
  return `<section class="hcard hp" aria-labelledby="hpName">
      <div class="hp-head">
        <div><div class="hlabel">This week's Torah portion · Shabbat ${esc((([y, m, d]) => new Date(y, m - 1, d).toLocaleDateString(undefined, { day: "numeric", month: "long" }))(w.date.split("-").map(Number)))}</div>
          <h2 id="hpName">Parashat ${esc(w.por.en)}</h2></div>
        <div class="phe" lang="he" dir="rtl">${esc(w.por.he)}</div>
      </div>
      <p class="prange"><strong>${esc(fmtRange(w.range))}</strong> <span class="saved">${S.sched === "israel" ? "Israel" : "Diaspora"}${tri}${w.special ? ` · ${esc(w.special.why || w.special.mwhy)}` : ""}</span></p>
      <div class="hactions"><button class="btn" data-readportion="${esc(w.name)}" data-date="${esc(w.date)}">Read the portion</button>
        <button class="chip" data-portion="${esc(w.name)}">Aliyot and haftarah</button></div>
    </section>`;
}
function continueHtml() {
  const last = store.get("last", null), xlast = store.get("xlast", null);
  const label = id => { const [b, c] = id.split("."); return `${bookName(b)} ${c}`; };
  const xlabel = id => { const [b, c] = id.slice(2).split("."); const xb = S.xIndex && S.xIndex.books.find(x => x.id === b); return xb ? `${xb.name} ${c}` : ""; };
  const btns = [last && S.index.chapters.some(c => c.id === last)
      ? `<button class="btn" data-go="${last}">Continue reading · ${esc(label(last))}</button>`
      : `<button class="btn" data-go="${S.index.chapters[0].id}">Start reading · ${esc(label(S.index.chapters[0].id))}</button>`,
    xlast && xlabel(xlast) ? `<button class="chip" data-xgo="${esc(xlast)}">Extra reading · ${esc(xlabel(xlast))}</button>` : ""];
  return `<section class="hcard hc"><div class="hlabel">${last ? "Pick up where you left off" : "Begin"}</div>
      <div class="hactions">${btns.join("")}</div></section>`;
}
async function showHome() {
  S.mode = "home"; S.portion = null;
  syncTopbar();
  $("#readerInner").innerHTML = `<p class="empty">Loading…</p>`;
  const [mark, vd, hp] = await Promise.all([menorahSvg(), dailyHtml(), parshaHtml()]);
  if (S.mode !== "home") return;
  $("#readerInner").innerHTML = `<div class="home">
      <header class="home-head">${mark}
        <h1>Aleftav <span lang="he" dir="rtl">אֵת</span></h1>
        <p class="home-tag">The whole Bible in Hebrew, Aramaic and Greek, word by word, beside the English.</p>
      </header>
      ${vd}${psalmsHtml()}${hp}${continueHtml()}
      <section class="hcard habout"><div class="hlabel">About Aleftav</div>
        <p>Aleftav (אֵת) is named for <em>alef</em> and <em>tav</em>, the first and last letters of the Hebrew alphabet.
        Read Genesis to Revelation in the original languages beside the BSB, KJV and YLT, with the transliteration and every word's meaning;
        follow the weekly Torah portion; and study the extra-biblical books, kept apart from Scripture.
        Free and open, with no tracking, made to honor God Almighty.</p>
        <p class="hactions"><a class="chip" href="bible/">Every chapter, page by page</a><a class="chip" href="parsha/">The weekly portions</a><a class="chip" href="#names">The names of God</a><a class="chip" href="docs/">Documentation</a><a class="chip" href="https://github.com/EthicSyber/aleftav" target="_blank" rel="noopener">Source on GitHub</a><a class="chip" href="https://pypi.org/project/aleftav/" target="_blank" rel="noopener">Python package</a></p>
      </section>
      <div class="closing"><img src="favicon.svg" alt="" aria-hidden="true">
        <q>Thy word is a lamp unto my feet, and a light unto my path.</q><cite>Psalm 119:105</cite></div>
    </div>`;
  $("#reader").scrollTop = 0;
  if (location.hash) setHash("");
}
function renderHome() { if (S.mode === "home") showHome(); else if (S.mode === "names") showNames(); }

/* The names and titles of God (scripts/build_godnames.py): the original and its transliteration come from the
   verse itself, so they follow the text and the rules for the Name. */
async function showNames() {
  S.mode = "names"; S.portion = null;
  syncTopbar();
  if (location.hash !== "#names") setHash("#names");
  const data = S.godnames || (S.godnames = await getJSON("godnames.json").catch(() => null));
  if (S.mode !== "names") return;
  if (!data) { $("#readerInner").innerHTML = `<p class="empty">The names could not be loaded.</p>`; return; }
  const refBtn = (r, main) => {
    const [b, c, v] = r;
    return `<button class="${main ? "btn" : "chip"}" data-go="${b}.${c}" data-goverse="${v}">${esc(bookName(b))} ${c}:${v}</button>`;
  };
  const card = n => `<article class="gn-card" id="gn-${esc(n.name.toLowerCase().replace(/[^a-z]+/g, "-"))}">
      <header><h3>${esc(n.name)}</h3><p class="gn-means">${esc(n.means)}</p></header>
      <div class="gn-orig ${n.lang}" lang="${n.lang}" dir="${n.lang === "hbo" ? "rtl" : "ltr"}">${esc(n.orig)}</div>
      ${S.opts.translit ? `<div class="gn-tl">${esc(n.tl)}</div>` : ""}
      ${n.note ? `<p class="gn-note">${esc(n.note)}</p>` : ""}
      ${n.count ? `<p class="gn-count">${esc(n.count[0])} appears ${n.count[1].toLocaleString()} time${n.count[1] === 1 ? "" : "s"} in the Bible.</p>` : ""}
      <div class="gn-refs">${refBtn(n.ref, true)}${n.more.map(r => refBtn(r)).join("")}</div>
    </article>`;
  $("#readerInner").innerHTML = `<div class="home names">
      <header class="home-head names-head">
        <img src="favicon.svg" alt="" class="names-mark">
        <h1>The names of God</h1>
        <p class="home-tag">“O LORD our Lord, how excellent is thy name in all the earth!” <span class="gn-cite">Psalm 8:1</span></p>
      </header>
      <nav class="gn-toc" aria-label="Sections">${data.groups.map(g => `<a href="#names" data-gn="${g.id}">${esc(g.title)}</a>`).join("")}</nav>
      ${data.groups.map(g => `<section class="gn-group" id="gng-${g.id}">
          <h2>${esc(g.title)}</h2><p class="gn-about">${esc(g.about)}</p>
          <div class="gn-grid">${data.names.filter(n => n.g === g.id).map(card).join("")}</div>
        </section>`).join("")}
      <p class="saved gn-foot">The Hebrew, Aramaic and Greek, and their transliteration, are taken from each verse. The Name is written
        YHWH and read as Adonai, as everywhere in Aleftav (<a href="docs/names-of-god/">how Aleftav writes the names of God</a>).
        Tap a verse to read it.</p>
    </div>`;
  $("#reader").scrollTop = 0;
}

async function go(id, verse, word) {
  if (id.startsWith("X-")) return goExtra(id, verse);
  S.mode = "bible";
  if (!S.index.chapters.some(c => c.id === id)) id = S.index.chapters[0].id;
  await loadChapter(id);
  if (S.cur !== id) { S.cur = id; S.sel = null; }
  store.set("last", id);
  syncTopbar(); renderReader();
  if (word) { selectWord(verse, word, true); }
  else {
    setHash(`#${id}${verse ? ":" + verse : ""}`);
    if (verse) {
      const el = $(`#v${verse}`);
      if (el) { el.scrollIntoView({ block: "center" }); el.classList.add("flash"); setTimeout(() => el.classList.remove("flash"), 1700); }
    } else $("#reader").scrollTop = 0;
    renderPanel();
  }
}
/* Moving to another page (a chapter, a portion, the names, home) adds a history entry, so the browser's Back
   button returns to where you were; choosing a verse or a word on the same page only updates the address. */
const pageOf = h => (h || "").replace(/^#/, "").replace(/:\d+.*$/, "").replace(/^((?:X-)?\w{3}\.\d+)\/.*$/, "$1");
function setHash(h) {
  const url = h ? h : location.pathname + location.search;
  if (pageOf(h) === pageOf(location.hash)) history.replaceState(null, "", url);
  else history.pushState(null, "", url);
}
async function jumpTo(ref, i) {
  const [b, c, v] = ref.split(".");
  await go(`${b}.${c}`, v ? +v : null, i || null);
}
function fromHash() {
  if (!location.hash || location.hash === "#" || location.hash === "#home") return showHome();
  if (location.hash === "#names") return showNames();
  const pm = location.hash.match(/^#parsha(?:\/(.+))?$/);
  if (pm) return showParsha(pm[1] ? decodeURIComponent(pm[1]) : null);
  const m = location.hash.match(/^#((?:X-)?\w{3}\.\d+)(?::(\d+))?(?:\/(\d+))?$/);
  if (m) return go(m[1], m[2] ? +m[2] : null, m[3] ? +m[3] : null);
  return showHome();
}

/* ------------------------------------------------------------------ */
async function main() {
  try {
    const [index, morph, xIndex] = await Promise.all([getJSON("data/index.json"), getJSON("data/morph.json"),
      getJSON("data/extra/index.json").catch(() => null)]);
    Object.assign(S, { index, morph, xIndex });
    // sections whose data package isn't installed are hidden
    if (!xIndex) $$('[data-mode="extra"]').forEach(b => { b.hidden = true; });
    // the documentation website sits beside the Bible site on GitHub Pages; when running locally
    // (aleftav serve) it isn't there, so the Docs link goes to the online docs instead
    fetch("docs/index.html", { method: "HEAD" }).then(r => { if (!r.ok) throw 0; })
      .catch(() => { const d = $("#docsLink"); if (d) { d.href = "https://ethicsyber.github.io/aleftav/docs/"; d.target = "_blank"; d.rel = "noopener"; } });
    fetch("data/parsha.json", { method: "HEAD" }).then(r => { if (!r.ok) throw 0; })
      .catch(() => $$('[data-mode="parsha"]').forEach(b => { b.hidden = true; }));
  } catch (err) {
    $("#readerInner").innerHTML = `<p class="empty"><strong>Couldn't load the Bible data.</strong><br>
      Start the app with <code>aleftav serve</code> (or <code>./start.sh</code> in a source checkout) and open
      <a href="http://localhost:8000">http://localhost:8000</a>. Opening index.html directly as a file won't work, because browsers block file loading there.<br><br><small>${esc(err.message)}</small></p>`;
    return;
  }
  S.trs = S.trs.filter(t => S.index.translations.some(x => x.id === t));
  if (window.matchMedia("(max-width: 860px)").matches) $("#panel").hidden = true; // phones: open on first tap
  document.title = `Aleftav — ${coverage()}`;
  buildAliases(); applySize(); buildTopbar(); renderPanel();
  window.addEventListener("hashchange", fromHash);
  await fromHash();
}
main();
