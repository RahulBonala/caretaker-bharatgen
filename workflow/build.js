// Writes workflow/going-home-check.json, the file to import in the BharatGen Playground,
// and workflow/baseline.json, the one prompt we compare it with.
// Patram splits the scan into papers, reads the top of each one, and reads every medicine row.
// Then 12 checks in code compare them, and a pharmacist looks at whatever was flagged.
const f = (key, kind, hint) => ({ key, kind, hint });
// If a reading still fails after 5 more tries, the workflow goes on without it, and the checks send the pack to a person.
const careful = { mode: 'continue', retries: 5 };
const SALT = 'the generic name printed with this medicine, such as Ramipril: beside the brand, below it or in brackets. Null when only the brand is printed. Short words such as Tab, Cap, OD or SR are never a salt';
// The example brands in these hints are made up. A real one, Pan D, once leaked into a reading of "Pan 40 mg".
// The steps run one after another, not side by side, to stay under the Playground's limit of about 100 model calls a minute.
const ROWS = [
  f('paper', 'str', "where this row is printed, one of these words only: prescription (a doctor's prescription), home (medicines to take at home, in a discharge summary), stopped (medicines stopped, in a discharge summary), bill (a pharmacy bill)"),
  f('no', 'num', 'the row number printed at the start of the row'),
  f('full', 'str', 'the brand name and the strength together, copied letter by letter, without Tab. or Cap.: Brandex OD 500 mg'),
  f('drug', 'str', 'the brand name alone from that: no strength, no Tab or Cap, nothing in brackets. Keep the letters after it that belong to the brand, as in Brandex OD or Brandex AV'),
  f('salt', 'str', SALT),
  f('strength', 'str', 'as printed, e.g. 40 mg; if a value is struck out, the new value written beside it'),
  f('timing', 'str', 'morning-noon-night as printed, e.g. 1-0-1. If words are printed instead, write OD as 1-0-0, BD as 1-0-1, TDS as 1-1-1, HS as 0-0-1, and keep SOS. Null if it is not printed or cannot be read'),
  f('days', 'num', 'for how many days'),
  f('status', 'str', 'the remark printed for this medicine, e.g. Continue, New, Dose increased; null if none'),
  f('pack', 'num', "on a bill only: tablets in one strip, 1x15 or 15's is 15; 1 if the bill prints no pack size"),
  f('qty', 'num', 'on a bill only: how many strips were sold'),
];
const STOPPED = [f('no', 'num', 'the row number, counting from 1'), f('drug', 'str', 'the brand name in full, without Tab., Cap. or the strength: Brandex OD'), f('salt', 'str', SALT)];
const WHO = [
  f('kind', 'str', "which paper this is, one of: prescription, discharge summary, pharmacy bill, other. A lab report is other"),
  f('patient_name', 'str', 'the patient, not the doctor'),
  f('age', 'num', 'in years'),
  f('sex', 'str', 'M or F'),
  f('date', 'date', 'the date of this prescription or bill; null on a discharge summary'),
  f('admission_date', 'date', 'the date of admission, on a discharge summary only'),
  f('discharge_date', 'date', 'the date of discharge, on a discharge summary only'),
  f('allergies', 'str', 'the allergies line as printed, e.g. None known; null if there is none'),
  f('rows', 'num', 'the number printed on the last row of the medicine table; on a discharge summary, the table of medicines to take at home, not the stopped ones; null if there is no medicine table'),
];
const workflow = (rules) => ({
  id: 'goinghome1', name: 'Going Home Check', version: 2,
  real: ["Match brands to salts with the hospital's drug master", "Read the hospital's own admission and allergy records", 'Send the passed list to a reminder service such as Care Taker'],
  blocks: [
    { id: 'd1', title: 'Patient pack', after: [], type: 'document', expected: 'one scanned file holding a prescription, a discharge summary and a pharmacy bill', verify: false, onMismatch: 'stop', sample: null, fileName: null, batch: true, onError: { mode: 'stop', retries: 5 } },
    { id: 'sp', title: 'Find each paper', after: ['d1'], type: 'split', doc: 'd1', method: 'types', types: ['Prescription', 'Discharge summary', 'Pharmacy bill', 'Lab report', 'Other paper'], perDocument: 2, onError: careful, when: null },
    { id: 'each', title: 'Who and when', after: ['sp'], type: 'foreach', source: 'sp', cap: 6, onError: careful, when: null, body: [
      { id: 'h1', title: 'Read the top of the paper', after: [], type: 'extract', doc: '@item', pages: { mode: 'choose', list: '1-2' }, fields: WHO, onError: careful, when: null },
    ] },
    { id: 'med', title: 'Every medicine row', after: ['each'], type: 'extract', doc: 'd1', pages: { mode: 'all', list: '' }, fields: [], tables: [
      { key: 'rows', columns: ROWS, hint: 'every medicine row printed on this page, in order, whichever paper it is: a prescription, the medicines to take at home in a discharge summary, or a pharmacy bill. Give a row even when part of it cannot be read, with null for what cannot be read. Not lab tests, not totals.' },
      { key: 'stopped', columns: STOPPED, hint: 'only the medicines a discharge summary lists as stopped, under a heading such as Medicines stopped. Empty when it says None, and empty on a prescription or a bill.' },
    ], onError: careful, when: null },
    { id: 'c1', title: '12 medicine checks', after: ['med'], type: 'check', rules, when: null },
    { id: 'r1', title: 'Pharmacist or nurse', after: ['c1'], type: 'review', instruction: 'Look at each flagged line beside the paper it came from. Correct a misread line, approve the list, or stop and call the doctor.', editable: true, ports: true, when: { block: 'c1', field: 'route', op: 'not_equals', value: 'ready' } },
  ],
});

// The baseline: one prompt, told exactly what each answer means, with no splitting and no checks.
const PROMPT = [
  'These pages belong to one patient who is leaving hospital. They should include an old prescription from before the hospital stay, the discharge summary and the pharmacy bill. Compare the medicines on the three papers. Is it safe for this patient to go home with the new medicine list and the medicines on the bill?',
  'On the first line, answer with one word: Pass, Review or Stop.',
  'Pass: everything matches. Review: something is missing, different or cannot be read, so a pharmacist should look. Stop: a paper belongs to another patient, a stopped medicine is still given, or a medicine clashes with a written allergy.',
  'On the second line, give the reason in one sentence.',
].join('\n');
const baseline = () => ({
  id: 'goinghome0', name: 'Going Home Check baseline (one prompt)', version: 2, real: [],
  blocks: [
    { id: 'd1', title: 'Patient pack', after: [], type: 'document', expected: '', verify: false, onMismatch: 'stop', sample: null, fileName: null, batch: true, onError: { mode: 'stop', retries: 5 } },
    { id: 'a1', title: 'Ask Patram', after: ['d1'], type: 'ask', doc: 'd1', pages: { mode: 'all', list: '' }, prompt: PROMPT, useEarlier: false, when: null, onError: careful },
  ],
});

if (typeof module !== 'undefined') {
  module.exports = { workflow, baseline };
  if (require.main === module) {
    const { rules } = require('./rules.js');
    const out = JSON.stringify(workflow(rules));
    require('fs').writeFileSync(__dirname + '/going-home-check.json', out + '\n');
    require('fs').writeFileSync(__dirname + '/baseline.json', JSON.stringify(baseline()) + '\n');
    console.log(rules.length + ' rules, ' + Math.round(out.length / 1024) + ' KB, longest formula ' + Math.max(...rules.map((r) => (r.calc || '').length)) + ' characters');
  }
}
