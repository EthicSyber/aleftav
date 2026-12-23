// Writes raw parsha data (Hebrew verse numbering) for the Python build to convert.
import {HebrewCalendar, HDate, parshiot} from '@hebcal/core';
import {getLeyningForParsha, getLeyningOnDate} from '@hebcal/leyning';
import {getTriennialForParshaHaShavua} from '@hebcal/triennial';
import {writeFileSync} from 'node:fs';
const out = {portions: {}, schedule: {diaspora: [], israel: []}, triennial: {diaspora: [], israel: []},
  special: {diaspora: {}, israel: {}}};
const add = name => {
  if (out.portions[name]) return;
  const r = getLeyningForParsha(name);
  const arr = x => !x ? [] : Array.isArray(x) ? x : [x];
  out.portions[name] = {
    en: r.name.en, he: r.name.he, num: r.parshaNum, parts: r.parsha, summary: r.summary,
    aliyot: Object.entries(r.fullkriyah || {}).filter(([k]) => /^\d$/.test(k)).map(([k, a]) => ({n: +k, k: a.k, b: a.b, e: a.e})),
    maftir: r.fullkriyah && r.fullkriyah.M ? {k: r.fullkriyah.M.k, b: r.fullkriyah.M.b, e: r.fullkriyah.M.e} : null,
    haft: arr(r.haft).map(h => ({k: h.k, b: h.b, e: h.e})), haftara: r.haftara || "",
    seph: arr(r.seph).map(h => ({k: h.k, b: h.b, e: h.e})), sephardic: r.sephardic || "",
  };
};
parshiot.forEach(add);
for (const il of [false, true]) {
  const ev = HebrewCalendar.calendar({sedrot: true, noHolidays: true, il,
    start: new Date(2025, 8, 1), end: new Date(2036, 11, 31)});
  for (const e of ev) {
    const name = e.parsha.join("-");
    add(name);
    const date = e.getDate().greg().toISOString().slice(0, 10);
    out.schedule[il ? "israel" : "diaspora"].push([date, name]);
    // Special Sabbaths (Rosh Chodesh, Shekalim, Chanukah, ...) replace the haftarah and/or maftir
    const day = getLeyningOnDate(e.getDate(), il);
    const why = (day && day.reason) || {};
    const arr = x => !x ? [] : Array.isArray(x) ? x : [x];
    const R = a => ({k: a.k, b: a.b, e: a.e});
    if (why.haftara || why.M) {
      out.special[il ? "israel" : "diaspora"][date] = {
        ...(why.haftara ? {why: why.haftara, haft: arr(day.haft).map(R), haftara: day.haftara || ""} : {}),
        ...(why.M && day.fullkriyah && day.fullkriyah.M ? {mwhy: why.M, maftir: R(day.fullkriyah.M)} : {}),
      };
    }
    // Triennial cycle (Rabbinical Assembly / CJLS, via @hebcal/triennial): this week's third of the portion
    const t = getTriennialForParshaHaShavua(e, il);
    const rng = a => ({k: a.k, b: a.b, e: a.e, ...(a.reason ? {reason: a.reason} : {})});
    const al = t.aliyot || {};
    // when a special haftarah applies, the triennial reading has none: use the day's haftarah
    const sp = out.special[il ? "israel" : "diaspora"][date];
    const haft = t.haft ? arr(t.haft) : sp && sp.haft ? sp.haft : [];
    out.triennial[il ? "israel" : "diaspora"].push({
      date, name, year: (t.yearNum ?? 0) + 1,
      aliyot: Object.entries(al).filter(([k]) => /^\d$/.test(k)).map(([k, a]) => ({n: +k, ...rng(a)})),
      maftir: al.M ? rng(al.M) : null,
      haft: haft.map(rng), haftara: t.haftara || (sp && sp.haftara) || "",
      ...(!t.haft && sp && sp.why ? {hwhy: sp.why} : {}),
    });
  }
}
writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
console.log(Object.keys(out.portions).length, "portions;", out.schedule.diaspora.length, "diaspora weeks;", out.schedule.israel.length, "israel weeks;",
  out.triennial.diaspora.length, "+", out.triennial.israel.length, "triennial weeks");
