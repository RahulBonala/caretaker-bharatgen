// Writes workflow/going-home-check.json, the file to import in the BharatGen Playground.
// Document -> Split (which papers are here) -> one Extract per paper -> 12 checks in code -> a person decides.
const f = (key, kind, hint = '') => ({ key, kind, hint });
const KINDS = ['Old prescription', 'Discharge summary', 'Pharmacy bill', 'Other paper'];
const ONLY = { rx: 'Read only the old prescription, written before the hospital stay.', sum: 'Read only the hospital discharge summary.', bill: "Read only the pharmacy's bill." };
const NO = f('no', 'num', 'the row number, counting from 1; give it even when the rest of the row cannot be read');
const BRAND = f('drug', 'str', "the medicine's full brand name exactly as printed, without Tab., Cap., strength or form: 'Tab. Telma H 40 mg' is Telma H");
const SALT = f('salt', 'str', 'the generic or salt name printed with this medicine, often in brackets; null if none is printed');
const DOSE = [
  f('strength', 'str', 'as printed, e.g. 40 mg; if a value is struck out, the new one'),
  f('timing', 'str', 'exactly as printed, e.g. 1-0-1 or SOS; null if it cannot be read'),
  f('per_day', 'num', 'tablets a day from the timing: 1-0-1 is 2, 1-1-1 is 3, 1-0-0 or 0-0-1 is 1; null if the timing is SOS'),
  f('days', 'num', 'for how many days'),
];
const person = [f('patient_name', 'str', 'the patient, not the doctor'), f('age', 'num', 'in years'), f('sex', 'str', 'M or F')];
const extract = (id, title, kind, fields, tables) => ({
  id, title, after: ['sp'], type: 'extract', doc: 'd1', pages: { mode: 'all', list: '' }, fields, tables,
  when: { block: 'sp', field: 'items[*].type', op: 'contains', value: kind },
});

function workflow(rules) {
  return {
    id: 'goinghome1', name: 'Going Home Check', version: 2,
    real: ["Match brands to salts with the hospital's drug master", "Read the hospital's own admission and allergy records", 'Send the passed list to a reminder service such as Care Taker'],
    blocks: [
      { id: 'd1', title: 'Patient pack', after: [], type: 'document', expected: 'one scanned file holding an old prescription, a discharge summary and a pharmacy bill', verify: false, onMismatch: 'stop', sample: null, fileName: null, batch: true },
      { id: 'sp', title: 'Which papers are here', after: ['d1'], type: 'split', doc: 'd1', method: 'types', types: KINDS },
      extract('e1', 'Old prescription', KINDS[0], [...person, f('rx_date', 'date', 'the date of the old prescription')].map((x) => ({ ...x, hint: x.hint + '. ' + ONLY.rx })),
        [{ key: 'rx', columns: [NO, BRAND, SALT, ...DOSE], hint: 'every medicine line on the old prescription, in the order printed. ' + ONLY.rx }]),
      extract('e2', 'Discharge summary', KINDS[1], [...person, f('admission_date', 'date', 'date of admission'), f('discharge_date', 'date', 'date of discharge'), f('allergies', 'str', 'the allergies line as printed, e.g. None known'), f('meds_rows', 'num', 'how many numbered rows the table of medicines to take at home has, counting rows that cannot be read')].map((x) => ({ ...x, hint: x.hint + '. ' + ONLY.sum })),
        [{ key: 'meds', columns: [NO, BRAND, SALT, ...DOSE, f('status', 'str', 'the status or remark for this medicine as printed, e.g. Continue, New, Dose increased; null if none')], hint: 'every medicine to take at home after discharge; not the stopped ones and not those given only in hospital. ' + ONLY.sum },
          { key: 'stopped', columns: [BRAND, SALT], hint: 'every medicine the summary says is stopped; empty if none. ' + ONLY.sum }]),
      extract('e3', 'Pharmacy bill', KINDS[2], [person[0], f('bill_date', 'date', 'the date of the bill')].map((x) => ({ ...x, hint: x.hint + '. ' + ONLY.bill })),
        [{ key: 'lines', columns: [NO, BRAND, SALT, f('pack', 'num', "tablets in one strip: 1x15 or 15's is 15"), f('qty', 'num', 'strips sold')], hint: 'every medicine line on the bill, in the order printed; not the tax summary. ' + ONLY.bill }]),
      { id: 'c1', title: '12 medicine checks', after: ['e1', 'e2', 'e3'], type: 'check', rules, when: null },
      { id: 'r1', title: 'Pharmacist or nurse', after: ['c1'], type: 'review', instruction: 'Look at each flagged line beside the paper it came from. Correct a misread line, approve the list, or stop and call the doctor.', editable: true, ports: true, when: null },
    ],
  };
}
if (typeof module !== 'undefined') {
  module.exports = { workflow };
  if (require.main === module) {
    const { rules } = require('./rules.js');
    const out = JSON.stringify(workflow(rules));
    require('fs').writeFileSync(__dirname + '/going-home-check.json', out + '\n');
    console.log(rules.length + ' rules, ' + Math.round(out.length / 1024) + ' KB, longest formula ' + Math.max(...rules.map((r) => (r.calc || '').length)) + ' characters');
  }
}
