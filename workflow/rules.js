// Going Home Check: the 12 checks, written as formulas for the Check block of the BharatGen Playground.
// Check numbers match docs/SPEC.md. Run `node workflow/build.js` to write the workflow file.
//
// What the formulas can use:
//   sp.items[*]     each paper the Split found, with its page_count
//   each.items[*]   who and when, read from the top of each paper: kind, patient_name, age, sex, dates, allergies, rows
//   med.rows[*]     every medicine row in the pack, labelled with the paper it is printed on
//   med.stopped[*]  the medicines the discharge summary lists as stopped
//
// The formula language cannot loop, so a check over rows is spelled out row by row, up to N rows.
// A longer pack is never cut short in silence: check 4 sends it to a person.
const N = 40, NS = 10;
const RX = 'prescription', HOME = 'home', STOP = 'stopped', BILL = 'bill';
const q = (words) => words.map((w) => `"${w}"`).join(',');
const col = (c, i) => `med.rows[${i === undefined ? '*' : i}].${c}`;
const off = (c, i) => `med.stopped[${i === undefined ? '*' : i}].${c}`;
const on = (i, ...papers) => `has(${col('paper', i)},${q(papers)})`;

// Patram marks text it is not sure of, such as <partial_blur>5 mg</partial_blur>, <heavy_blur></heavy_blur> or <IDK>.
// Anything it marks counts as not read, so a person looks.
const unsure = (x) => `has(${x},"blur","illegible","idk","extra_id")`;

// Two rows are the same medicine when the brand matches, or the salt does. A word such as "Tab" is not a salt.
const real = (salt) => `len(${salt})>4&&not(has(${salt},"tablet","capsule","syrup"))`;
const same = (i) => `(${col('drug')}==${col('drug', i)}||(${col('salt')}==${col('salt', i)}&&${real(col('salt', i))}))`;
const others = (i, ...papers) => `howmany(${same(i)}&&${on(undefined, ...papers)})`;

// One value from the top of a paper, such as the age on the old prescription.
const who = (field, kind) => `first(pick(each.items[*].${field},has(each.items[*].kind,"${kind}")&&not(${unsure(`each.items[*].${field}`)})))`;

// The first row on a paper that has the problem, or "none".
const firstRow = (paper, cond, value = 'drug', last = '"none"') => {
  let s = last;
  for (let i = N - 1; i >= 0; i--) s = `if(howmany(${on(i, paper)}&&${cond(i)})>0,${col(value, i)},${s})`;
  return s;
};
const firstStopped = (cond) => {
  let s = '"none"';
  for (let i = NS - 1; i >= 0; i--) s = `if(howmany(${cond(i)})>0,${off('drug', i)},${s})`;
  return s;
};
const named = (i) => `count(${col('drug', i)})>0&&not(${unsure(col('drug', i))})`;
const differs = (c, i) => `(${col(c)}!=${col(c, i)}&&not(${unsure(col(c))})&&not(${unsure(col(c, i))}))`;
// Tablets a day, worked out from the timing: 1-0-1 is 2. SOS gives 0, so check 12 skips it.
const perDay = (i) => `sum(${[1, 2, 3, 4].map((k) => `mid(digits(${col('timing', i)}),${k},1)`).join(',')})`;

// Check 4 adds up everything that could not be read.
const gap = (c, ...papers) => `max(0,howmany(${on(undefined, ...papers)})-count(pick(${col(c)},${on(undefined, ...papers)}&&not(${unsure(col(c))}))))`; // a value missing from a row, or marked unsure
const marked = (c, ...papers) => `howmany(${on(undefined, ...papers)}&&${unsure(col(c))})`; // a value marked unsure
const skipped = (paper) => `max(0,max(0,pick(${col('no')},${on(undefined, paper)}))-howmany(${on(undefined, paper)}))`; // a jump in the row numbers
const noRows = (paper, kind) => `if(howmany(has(each.items[*].kind,"${kind}"))>0&&howmany(${on(undefined, paper)})==0,1,0)`; // a paper with no rows at all
const fewer = (paper, kind) => `max(0,${who('rows', kind)}-howmany(${on(undefined, paper)}))`; // fewer rows than the second reading counted

// Check 9. The allergy can be written on any of the papers.
const allergic = (...words) => `howmany(has(each.items[*].allergies,${q(words)}))>0`;
const clash = `((${allergic('penicillin', 'amoxicillin')}&&(has(${col('salt')},"cillin")||has(${col('drug')},"augmentin","moxikind")))||(${allergic('sulfa', 'sulpha')}&&has(${col('salt')},"sulfa","sulpha"))||(${allergic('nsaid', 'aspirin', 'ibuprofen', 'diclofenac')}&&has(${col('salt')},"aspirin","ibuprofen","diclofenac","aceclofenac","naproxen")))&&${on(undefined, HOME)}`;
// A person looks when the summary says nothing readable about allergies, or when an allergy is written
// and a medicine to take at home has no salt to compare it with.
const written = 'howmany(each.items[*].allergies!="-"&&not(has(each.items[*].allergies,"none","nil","no known","not known","nkda")))>0';
const noSalt = `howmany(${on(undefined, HOME)})>count(pick(${col('salt')},${on(undefined, HOME)}))`;

const F = (id, label, calc, op, value, severity, more = {}) => ({ id, label, calc, op, value, value2: '', field: '', other: '', severity, ...more });
const NONE = ['equals', 'none'];
const FOUND = ['left_out', 'still_given', 'salt_twice', 'dose_changed', 'allergy_clash', 'not_billed', 'not_prescribed', 'too_few'];

const rules = [
  F('1', 'All three papers are in the file', [RX, 'discharge', BILL].map((k) => `howmany(has(each.items[*].kind,"${k}"))>0`).join('&&'), 'equals', 'true', 'flag', { key: 'papers' }),
  F('2', 'Patient on the discharge summary', who('patient_name', 'discharge'), 'present', '', 'flag', { key: 'patient' }),
  F('2a', 'Old prescription is this patient', who('patient_name', RX), 'name_match', '', 'fail', { other: 'c1.patient' }),
  F('2b', 'Bill is this patient', who('patient_name', BILL), 'name_match', '', 'fail', { other: 'c1.patient' }),
  F('2c', 'Age gap with the old prescription, in years', `abs(${who('age', RX)}-${who('age', 'discharge')})`, 'at_most', '2', 'fail', { key: 'age_gap' }),
  F('2d', 'Old prescription shows the same sex', `upper(mid(${who('sex', RX)},1,1))==upper(mid(${who('sex', 'discharge')},1,1))`, 'equals', 'true', 'fail', { key: 'same_sex' }),
  F('3a', 'Days from the old prescription to admission', `days(${who('date', RX)},${who('admission_date', 'discharge')})`, 'at_least', '0', 'flag', { key: 'days_before' }),
  F('3b', 'Days from discharge to the bill', `days(${who('discharge_date', 'discharge')},${who('date', BILL)})`, 'between', '0', 'flag', { value2: '3', key: 'days_after' }),
  F('4', 'Medicine lines not read', [gap('drug', RX, HOME, STOP, BILL), gap('timing', HOME), gap('qty', BILL), gap('pack', BILL), marked('timing', RX), marked('strength', RX, HOME), marked('salt', HOME), `howmany(${unsure(off('drug'))})`, skipped(RX), skipped(HOME), skipped(BILL), noRows(RX, RX), noRows(HOME, 'discharge'), noRows(BILL, BILL), fewer(RX, RX), fewer(HOME, 'discharge'), fewer(BILL, BILL), `max(0,count(${col('drug')})-${N})`, `max(0,count(${off('drug')})-${NS})`, 'max(0,sum(sp.items[*].page_count)-8)'].join('+'), 'at_most', '0', 'flag', { key: 'not_read' }),
  F('5', 'Old medicine left out', firstRow(RX, (i) => `${named(i)}&&${others(i, HOME, STOP)}==0&&howmany(${off('drug')}==${col('drug', i)}||(${off('salt')}==${col('salt', i)}&&${real(col('salt', i))}))==0`), ...NONE, 'flag', { key: 'left_out' }),
  F('6', 'Stopped medicine still given', firstRow(STOP, (i) => `${others(i, HOME, BILL)}>0`, 'drug', firstStopped((j) => `(${col('drug')}==${off('drug', j)}||(${col('salt')}==${off('salt', j)}&&${real(off('salt', j))}))&&${on(undefined, HOME, BILL)}`)), ...NONE, 'fail', { key: 'still_given' }),
  F('7', 'Salt listed twice', firstRow(HOME, (i) => `${real(col('salt', i))}&&howmany(has(${col('salt')},${col('salt', i)})&&${on(undefined, HOME)})>1`, 'salt'), ...NONE, 'flag', { key: 'salt_twice' }),
  F('8', 'Dose changed without a remark', firstRow(RX, (i) => `howmany(${same(i)}&&${on(undefined, HOME)}&&(${differs('timing', i)}||${differs('strength', i)})&&not(has(${col('status')},"chang","increas","decreas","reduc")))>0`), ...NONE, 'flag', { key: 'dose_changed' }),
  F('9', 'Allergy clash', `if(howmany(${clash})>0,first(pick(${col('drug')},${clash})),if(count(${who('allergies', 'discharge')})==0||(${written}&&${noSalt}),null,"none"))`, ...NONE, 'fail', { key: 'allergy_clash' }),
  F('10', 'New medicine not on the bill', firstRow(HOME, (i) => `${named(i)}&&not(has(${col('status', i)},"continue"))&&${others(i, BILL)}==0`), ...NONE, 'flag', { key: 'not_billed' }),
  F('11', 'Billed medicine not prescribed', firstRow(BILL, (i) => `${named(i)}&&${others(i, HOME)}==0`), ...NONE, 'flag', { key: 'not_prescribed' }),
  F('12', 'Medicine with too few tablets', firstRow(HOME, (i) => {
    const got = `sum(pick(${col('qty')}*${col('pack')},${same(i)}&&${on(undefined, BILL)}))`;
    return `${got}>0&&${got}<${perDay(i)}*${col('days', i)}`;
  }), ...NONE, 'flag', { key: 'too_few' }),
  // Not a check. It sends a pack straight through only when all 12 passed and the names are written the same way.
  F('route', 'Goes to', `if(howmany(c1.papers&&${who('patient_name', RX)}==c1.patient&&${who('patient_name', BILL)}==c1.patient&&c1.age_gap<=2&&c1.same_sex&&c1.days_before>=0&&c1.days_after>=0&&c1.days_after<=3&&c1.not_read==0&&${FOUND.map((k) => `c1.${k}=="none"`).join('&&')})>0,"ready","pharmacist")`, 'present', '', 'flag', { key: 'route' }),
];

module.exports = { rules };
