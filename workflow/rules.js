// Going Home Check: the 12 checks as formulas for the Check block of the BharatGen Playground.
// Check numbers match docs/SPEC.md. Run `node workflow/build.js` to write the workflow file.
const P = 'e1'; // read from the old prescription
const S = 'e2'; // read from the discharge summary
const B = 'e3'; // read from the pharmacy bill
const TYPES = 'sp.items[*].type'; // the kind of each paper the Split found

// Lists cannot be joined directly, so the other list is spelled out slot by slot.
const sl = (d, t, c, n) => Array.from({ length: n }, (_, i) => `${d}.${t}[${i}].${c}`).join(', ');
// has(in(...), "true") turns "not read" into "no match", so a gap is flagged and never passes silently.
const isin = (a, b) => `has(in(${a}, ${b}), "true")`;
const both = (d, t, d2, t2, n) => `(${isin(`${d}.${t}[*].drug`, sl(d2, t2, 'drug', n))} || ${isin(`${d}.${t}[*].salt`, sl(d2, t2, 'salt', n))})`;
const none = (list, cond) => `if(count(pick(${list}, ${cond})) == 0, "none", first(pick(${list}, ${cond})))`;
const chain = (n, f) => { let s = '"none"'; for (let i = n - 1; i >= 0; i--) { const [c, v] = f(i); s = `if(howmany(${c}) > 0, ${v}, ${s})`; } return s; };
const m = (d, t, x) => `(${isin(`${d}.${t}[*].drug`, `${x}.drug`)} || ${isin(`${d}.${t}[*].salt`, `${x}.salt`)})`;

const A = `${S}.allergies`, sa = `${S}.meds[*].salt`, dr = `${S}.meds[*].drug`;
const clash = `((has(${A},"penicillin","amoxicillin") && (has(${sa},"cillin") || has(${dr},"augmentin","moxikind"))) || (has(${A},"sulfa","sulpha") && has(${sa},"sulfa","sulpha")) || (has(${A},"nsaid","aspirin","ibuprofen","diclofenac") && has(${sa},"aspirin","ibuprofen","diclofenac","aceclofenac","naproxen")))`;

const F = (id, label, calc, op, value, severity, value2) => ({ id, label, calc, op, value, value2: value2 || '', field: '', other: '', severity });
const N = (id, label, from, to) => ({ id, label, field: `${from}.patient_name`, op: 'name_match', other: `${to}.patient_name`, value: '', value2: '', severity: 'fail' });

const rules = [
  F('1', 'All three papers are in the file', `howmany(has(${TYPES},"old prescription")) > 0 && howmany(has(${TYPES},"discharge summary")) > 0 && howmany(has(${TYPES},"pharmacy bill")) > 0`, 'equals', 'true', 'flag'),
  N('2a', 'Old prescription is this patient', P, S),
  N('2b', 'Bill is this patient', B, S),
  // Same person: age may differ by up to 2 years between an old prescription and the summary.
  F('2c', 'Old prescription shows the same age', `abs(${P}.age - ${S}.age)`, 'at_most', '2', 'fail'),
  F('2d', 'Old prescription shows the same sex', `upper(mid(${P}.sex, 1, 1)) == upper(mid(${S}.sex, 1, 1))`, 'equals', 'true', 'fail'),
  F('3a', 'Old prescription is dated before admission', `days(${P}.rx_date, ${S}.admission_date)`, 'at_least', '0', 'flag'),
  F('3b', 'Bill is dated 0 to 3 days after discharge', `days(${S}.discharge_date, ${B}.bill_date)`, 'between', '0', 'flag', '3'),
  // meds_rows is the number of rows Patram counts in the table, so a row it skips is flagged too.
  F('4', 'Medicine names or timings that could not be read', `count(${P}.rx[*].no) - count(${P}.rx[*].drug) + max(count(${S}.meds[*].no), ${S}.meds_rows) - count(${S}.meds[*].drug) + count(${S}.meds[*].no) - count(${S}.meds[*].timing) + count(${B}.lines[*].no) - count(${B}.lines[*].drug)`, 'at_most', '0', 'flag'),
  F('5', 'Old medicine nobody continued or stopped', none(`${P}.rx[*].drug`, `not(${both(P, 'rx', S, 'meds', 12)} || ${both(P, 'rx', S, 'stopped', 8)})`), 'equals', 'none', 'flag'),
  F('6', 'Stopped medicine that came back', none(`${S}.stopped[*].drug`, `(${both(S, 'stopped', S, 'meds', 12)} || ${both(S, 'stopped', B, 'lines', 12)})`), 'equals', 'none', 'fail'),
  F('7', 'Same salt listed twice', chain(12, i => [`howmany(has(${sa}, ${S}.meds[${i}].salt)) > 1`, `${S}.meds[${i}].salt`]), 'equals', 'none', 'flag'),
  F('8', 'Dose changed with no remark', chain(12, i => { const x = `${P}.rx[${i}]`, k = m(S, 'meds', x), g = c => `first(pick(${S}.meds[*].${c}, ${k}))`; return [`(${g('per_day')} != ${x}.per_day || ${g('strength')} != ${x}.strength) && not(has(${g('status')},"chang","increas","reduc"))`, `${x}.drug`]; }), 'equals', 'none', 'flag'),
  F('9', 'Medicine that clashes with a written allergy', `if(howmany(${clash}) > 0, first(pick(${dr}, ${clash})), "none")`, 'equals', 'none', 'fail'),
  F('10', 'New medicine missing from the bill', none(dr, `(not(${both(S, 'meds', B, 'lines', 12)}) && not(has(${S}.meds[*].status,"continue")))`), 'equals', 'none', 'flag'),
  F('11', 'Billed medicine the doctor did not list', none(`${B}.lines[*].drug`, `not(${both(B, 'lines', S, 'meds', 12)})`), 'equals', 'none', 'flag'),
  F('12', 'Not enough tablets for the days written', chain(12, i => { const x = `${S}.meds[${i}]`, got = `sum(pick(${B}.lines[*].qty * ${B}.lines[*].pack, ${m(B, 'lines', x)}))`; return [`${got} > 0 && ${got} < ${x}.per_day * ${x}.days`, `${x}.drug`]; }), 'equals', 'none', 'flag'),
];

module.exports = { rules, P, S, B };
if (require.main === module) console.log(rules.length + ' rules, longest formula ' + Math.max(...rules.map(r => (r.calc || '').length)) + ' characters');
