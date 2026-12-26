/* The 12 checks of Caretaker BharatGen in plain JavaScript, for the demo page.
   In the Playground the same checks run as formulas (workflow/rules.js).
   tests/test_demo.py proves that both flag the same rules on all 40 final packs. */
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make(); else root.GHC = make();
})(this, function () {
  'use strict';
  const text = (v) => (v === null || v === undefined ? '' : String(v));
  const flat = (v) => text(v).toLowerCase().replace(/\s+/g, '');
  const clean = (v) => text(v).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const has = (v, ...words) => words.some((w) => clean(v).includes(clean(w)));
  // Patram marks text it is not sure of, such as <heavy_blur></heavy_blur>. That counts as not read.
  const unsure = (v) => /blur|illegible|idk|extra_id/i.test(text(v));
  const read = (v) => text(v).trim() !== '' && !unsure(v);
  const eq = (a, b) => read(a) && read(b) && flat(a) === flat(b);
  const list = (a) => (a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a[a.length - 1]}`);

  const papers = (f, kind) => f.each.items.filter((x) => has(x.kind, kind));
  const who = (f, field, kind) => { const x = papers(f, kind).find((p) => read(p[field])); return x ? x[field] : null; };
  const on = (f, paper) => f.med.rows.filter((r) => has(r.paper, paper));

  // Same medicine: the brand matches, or the salt does. A word such as "Tab" is not a salt.
  const real = (salt) => text(salt).trim().length > 4 && !has(salt, 'tablet', 'capsule', 'syrup');
  const same = (a, b) => eq(a.drug, b.drug) || (eq(a.salt, b.salt) && real(b.salt));
  const perDay = (timing) => text(timing).replace(/\D/g, '').slice(0, 4).split('').reduce((n, d) => n + Number(d), 0);

  const day = (v) => {
    const m = /^\s*(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\s*$/.exec(text(v));
    return m && +m[2] >= 1 && +m[2] <= 12 && +m[1] >= 1 && +m[1] <= 31 ? Date.UTC(+m[3], m[2] - 1, +m[1]) / 864e5 : null;
  };
  const between = (a, b) => (day(a) === null || day(b) === null ? null : day(b) - day(a));

  // Names match in any order, with or without Smt. or Sri, and with a letter or two different.
  const TITLE = /^(smt|sri|shri|mr|mrs|ms|miss|dr|kum|kumari|master|baby)$/;
  const parts = (n) => clean(n).split(' ').filter((w) => w && !TITLE.test(w));
  const distance = (a, b) => {
    let row = [...Array(b.length + 1).keys()];
    for (let i = 1; i <= a.length; i++) {
      const next = [i];
      for (let j = 1; j <= b.length; j++) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      row = next;
    }
    return row[b.length];
  };
  const near = (a, b) => a === b || (Math.min(a.length, b.length) > 3 && distance(a, b) <= (Math.max(a.length, b.length) > 6 ? 2 : 1));
  const sameName = (a, b) => {
    let x = parts(a), y = parts(b);
    if (x.length > y.length) [x, y] = [y, x];
    const left = [...y];
    return x.length >= Math.min(2, y.length) && x.length > 0 && x.every((w) => {
      const i = left.findIndex((v) => near(w, v) || (w.length === 1 && v[0] === w));
      if (i >= 0) left.splice(i, 1);
      return i >= 0;
    });
  };

  const ALLERGY = [
    { words: ['penicillin', 'amoxicillin'], hit: (r) => has(r.salt, 'cillin') || has(r.drug, 'augmentin', 'moxikind') },
    { words: ['sulfa', 'sulpha'], hit: (r) => has(r.salt, 'sulfa', 'sulpha') },
    { words: ['nsaid', 'aspirin', 'ibuprofen', 'diclofenac'], hit: (r) => has(r.salt, 'aspirin', 'ibuprofen', 'diclofenac', 'aceclofenac', 'naproxen') },
  ];

  const NAMES = {
    1: 'All three papers are in the pack', 2: 'All papers are for the same patient', 3: 'The dates make sense',
    4: 'Every medicine name and timing could be read', 5: 'Every old medicine was continued or stopped', 6: 'No stopped medicine came back',
    7: 'No salt is on the new list twice', 8: 'No dose changed without a remark', 9: 'Nothing clashes with a written allergy',
    10: 'Every new medicine is on the bill', 11: 'Every billed medicine is on the new list', 12: 'Enough tablets were bought',
  };

  function check(f) {
    const found = [];
    const bad = (id, kind, why) => found.push({ id, kind, why });
    const old = on(f, 'prescription'), home = on(f, 'home'), bill = on(f, 'bill'), back = on(f, 'stopped');
    const off = [...f.med.stopped, ...back];

    const gone = [['prescription', 'old prescription'], ['discharge', 'discharge summary'], ['bill', 'pharmacy bill']].filter(([k]) => !papers(f, k).length);
    if (gone.length) bad('1', 'flag', `The pack has no ${gone.map(([, n]) => n).join(' and no ')}.`);

    const name = who(f, 'patient_name', 'discharge');
    if (!name) bad('2', 'flag', 'The name on the discharge summary could not be read.');
    [['2a', 'prescription', 'old prescription'], ['2b', 'bill', 'bill']].forEach(([id, kind, label]) => {
      const other = who(f, 'patient_name', kind);
      if (!name || !other) bad(id, 'flag', `The name on the ${label} could not be compared.`);
      else if (!sameName(other, name)) bad(id, 'fail', `The ${label} is for ${other}, not for ${name}.`);
    });
    const age = [who(f, 'age', 'prescription'), who(f, 'age', 'discharge')].map((v) => (read(v) && !isNaN(Number(v)) ? Number(v) : null));
    if (age.includes(null)) bad('2c', 'flag', 'The age could not be compared.');
    else if (Math.abs(age[0] - age[1]) > 2) bad('2c', 'fail', `The old prescription is for someone aged ${age[0]}. This patient is ${age[1]}.`);
    const sex = [who(f, 'sex', 'prescription'), who(f, 'sex', 'discharge')].map((v) => (read(v) ? text(v).trim()[0].toUpperCase() : null));
    if (sex.includes(null)) bad('2d', 'flag', 'The sex could not be compared.');
    else if (sex[0] !== sex[1]) bad('2d', 'fail', 'The old prescription shows a different sex.');

    const before = between(who(f, 'date', 'prescription'), who(f, 'admission_date', 'discharge'));
    if (before === null) bad('3a', 'flag', 'The date of the old prescription or of the admission is missing.');
    else if (before < 0) bad('3a', 'flag', `The old prescription is dated ${-before} ${before === -1 ? 'day' : 'days'} after the admission.`);
    const after = between(who(f, 'discharge_date', 'discharge'), who(f, 'date', 'bill'));
    if (after === null) bad('3b', 'flag', 'The date of the discharge or of the bill is missing.');
    else if (after < 0 || after > 3) bad('3b', 'flag', after < 0 ? 'The bill is dated before the discharge.' : `The bill is dated ${after} days after the discharge.`);

    const gaps = [];
    const of = (r) => (read(r.drug) ? r.drug : 'one medicine');
    [[old, 'old prescription'], [home, 'new list'], [back, 'stopped list'], [bill, 'bill']].forEach(([rows, label]) => rows.forEach((r) => { if (!read(r.drug)) gaps.push(`a medicine name on the ${label}`); }));
    home.forEach((r) => { if (!read(r.timing)) gaps.push(`the timing of ${of(r)}`); });
    bill.forEach((r) => { if (!read(r.qty)) gaps.push(`the number of strips of ${of(r)}`); if (!read(r.pack)) gaps.push(`the strip size of ${of(r)}`); });
    old.forEach((r) => ['timing', 'strength'].forEach((k) => { if (unsure(r[k])) gaps.push(`the ${k} of ${of(r)}`); }));
    home.forEach((r) => ['strength', 'salt'].forEach((k) => { if (unsure(r[k])) gaps.push(`the ${k} of ${of(r)}`); }));
    f.med.stopped.forEach((r) => { if (unsure(r.drug)) gaps.push('a stopped medicine'); });
    [[old, 'prescription', 'old prescription'], [home, 'discharge', 'new list'], [bill, 'bill', 'bill']].forEach(([rows, kind, label]) => {
      const last = Math.max(0, ...rows.map((r) => Number(r.no) || 0)), told = Number(who(f, 'rows', kind)) || 0;
      if (papers(f, kind).length && !rows.length) gaps.push(`every medicine on the ${label}`);
      else if (Math.max(last, told) > rows.length) gaps.push(`a line on the ${label}`);
    });
    if (gaps.length) bad('4', 'flag', `Not readable: ${list([...new Set(gaps)].slice(0, 3))}${new Set(gaps).size > 3 ? ', and more' : ''}.`);

    const named = (r) => read(r.drug);
    const left = old.filter((r) => named(r) && ![...home, ...off].some((x) => same(x, r)));
    if (left.length) bad('5', 'flag', `${list(left.map((r) => r.drug))} ${left.length > 1 ? 'are' : 'is'} on the old prescription. ${left.length > 1 ? 'They are' : 'It is'} not on the new list, and nobody wrote that ${left.length > 1 ? 'they were' : 'it was'} stopped.`);

    const came = off.find((r) => [...home, ...bill].some((x) => same(x, r)));
    if (came) bad('6', 'fail', `${came.drug} was stopped, but it is still on the ${home.some((x) => same(x, came)) ? 'new list' : 'bill'}.`);

    const twice = home.find((r) => real(r.salt) && home.filter((x) => has(x.salt, r.salt)).length > 1);
    if (twice) bad('7', 'flag', `${twice.salt} is on the new list twice: ${list(home.filter((x) => has(x.salt, twice.salt)).map((x) => text(x.drug)))}.`);

    const differ = (k, a, b) => read(a[k]) && read(b[k]) && flat(a[k]) !== flat(b[k]);
    for (const r of old) {
      const now = home.find((x) => same(x, r) && (differ('timing', x, r) || differ('strength', x, r)) && !has(x.status, 'chang', 'increas', 'decreas', 'reduc'));
      if (now) { const k = differ('strength', now, r) ? 'strength' : 'timing'; bad('8', 'flag', `${r.drug} went from ${r[k]} to ${now[k]}, and nobody wrote why.`); break; }
    }

    const said = f.each.items.filter((x) => read(x.allergies)).map((x) => x.allergies);
    const clash = home.map((r) => [r, ALLERGY.find((a) => said.some((s) => has(s, ...a.words)) && a.hit(r))]).find(([, a]) => a);
    const written = said.some((s) => flat(s) !== '-' && !has(s, 'none', 'nil', 'no known', 'not known', 'nkda'));
    if (clash) bad('9', 'fail', `Allergy: ${said.find((s) => has(s, ...clash[1].words))}. ${clash[0].drug}${read(clash[0].salt) ? ` contains ${clash[0].salt}` : ''}, which clashes with it.`);
    else if (!read(who(f, 'allergies', 'discharge'))) bad('9', 'flag', 'The summary has no readable allergy line.');
    else if (written && home.some((r) => !read(r.salt))) bad('9', 'flag', 'The patient has an allergy, and one medicine has no salt to compare it with.');

    const unbilled = home.filter((r) => named(r) && !has(r.status, 'continue') && !bill.some((x) => same(x, r)));
    if (unbilled.length) bad('10', 'flag', `${list(unbilled.map((r) => r.drug))} ${unbilled.length > 1 ? 'are' : 'is'} new, but not on the bill.`);
    const extra = bill.filter((r) => named(r) && !home.some((x) => same(x, r)));
    if (extra.length) bad('11', 'flag', `${list(extra.map((r) => r.drug))} ${extra.length > 1 ? 'are' : 'is'} on the bill, but not on the new list.`);
    for (const r of home) {
      const got = bill.filter((x) => same(x, r)).reduce((n, x) => n + (Number(x.qty) || 0) * (Number(x.pack) || 0), 0), need = perDay(r.timing) * (Number(r.days) || 0);
      if (got > 0 && got < need) { bad('12', 'flag', `${r.drug} needs ${need} tablets. The bill has ${got}.`); break; }
    }

    const names = [who(f, 'patient_name', 'prescription'), name, who(f, 'patient_name', 'bill')];
    return {
      found,
      outcome: found.some((x) => x.kind === 'fail') ? 'Stop' : found.length ? 'Review' : 'Pass',
      confirmName: !found.length && !(eq(names[0], names[1]) && eq(names[1], names[2])),
      checks: Object.entries(NAMES).map(([n, label]) => {
        const mine = found.filter((x) => x.id.replace(/\D/g, '') === n);
        return { n: Number(n), label, out: mine.some((x) => x.kind === 'fail') ? 'Stop' : mine.length ? 'Review' : 'OK', why: (mine.find((x) => x.kind === 'fail') || mine[0] || {}).why || '' };
      }),
    };
  }

  // Row numbers and row counts follow the rows, so that adding or removing one is not taken for a line Patram missed.
  function renumber(f) {
    [['prescription', 'prescription'], ['home', 'discharge'], ['bill', 'bill']].forEach(([paper, kind]) => {
      const rows = on(f, paper);
      rows.forEach((r, i) => { r.no = i + 1; });
      papers(f, kind).forEach((p) => { p.rows = rows.length; });
    });
    return f;
  }

  const keeps = (f) => on(f, 'home').find((r) => read(r.drug) && on(f, 'prescription').some((p) => same(p, r)));
  const remove = (f, r) => { f.med.rows = f.med.rows.filter((x) => x !== r); };
  const row = (paper, more) => ({ paper, no: 0, drug: null, salt: null, strength: null, timing: null, days: null, status: null, pack: null, qty: null, ...more });
  // One tap mistakes for the page. Each returns false when the pack has nothing to change.
  const MISTAKES = [
    { id: 'drop', label: 'Drop a medicine from the new list', out: 'Review', check: 5, apply(f) { const r = keeps(f); if (!r) return false; remove(f, r); on(f, 'bill').filter((x) => same(x, r)).forEach((x) => remove(f, x)); } },
    { id: 'allergy', label: 'Give a penicillin to an allergic patient', out: 'Stop', check: 9, apply(f) {
      const s = papers(f, 'discharge')[0]; if (!s) return false;
      s.allergies = 'Penicillin (rash)';
      f.med.rows.push(row('home', { drug: 'Augmentin', salt: 'Amoxicillin + Clavulanic acid', strength: '625 mg', timing: '1-0-1', days: 5, status: 'New' }), row('bill', { drug: 'Augmentin', strength: '625 mg', qty: 1, pack: 10 }));
    } },
    { id: 'dose', label: 'Change a dose without a remark', out: 'Review', check: 8, apply(f) { const r = keeps(f); if (!r) return false; r.timing = ['1-0-1', '1-1-1'].find((t) => flat(t) !== flat(r.timing)); r.status = 'Continue'; } },
    { id: 'stopped', label: 'Keep billing a stopped medicine', out: 'Stop', check: 6, apply(f) {
      const r = keeps(f); if (!r || !papers(f, 'bill').length) return false;
      f.med.stopped.push({ no: f.med.stopped.length + 1, drug: r.drug, salt: r.salt }); remove(f, r);
      if (!on(f, 'bill').some((x) => same(x, r))) f.med.rows.push(row('bill', { drug: r.drug, strength: r.strength, qty: 1, pack: 15 }));
    } },
    { id: 'bill', label: "Swap in another patient's bill", out: 'Stop', check: 2, apply(f) { const b = papers(f, 'bill')[0]; if (!b) return false; b.patient_name = 'Rajeshwari Bhavani Sunkara'; } },
    { id: 'blur', label: 'Blur a timing', out: 'Review', check: 4, apply(f) { const r = on(f, 'home').find((x) => read(x.timing)); if (!r) return false; r.timing = null; } },
  ];
  MISTAKES.forEach((m) => { const go = m.apply; m.apply = (f) => (go(f) === false ? false : (renumber(f), true)); });

  // The calls Care Taker would make for this list. Times are the ones in the Care Taker code.
  const SLOTS = [['after-breakfast', '9:00 AM'], ['after-lunch', '1:30 PM'], ['after-dinner', '8:30 PM'], ['bedtime', '10:00 PM']];
  const reminders = (f) => SLOTS.map(([slot, time], i) => ({ slot, time, meds: on(f, 'home').filter((r) => Number(text(r.timing).replace(/\D/g, '')[i]) > 0) })).filter((s) => s.meds.length);

  return { check, reminders, renumber, MISTAKES, on, papers, read, list };
});
