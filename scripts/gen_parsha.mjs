// Writes raw parsha data (Hebrew verse numbering) for the Python build to convert.
import {HebrewCalendar, HDate, parshiot} from '@hebcal/core';
import {getLeyningForParsha} from '@hebcal/leyning';
import {writeFileSync} from 'node:fs';
const out = {portions: {}, schedule: {diaspora: [], israel: []}};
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
    out.schedule[il ? "israel" : "diaspora"].push([e.getDate().greg().toISOString().slice(0, 10), name]);
  }
}
writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
console.log(Object.keys(out.portions).length, "portions;", out.schedule.diaspora.length, "diaspora weeks;", out.schedule.israel.length, "israel weeks");
