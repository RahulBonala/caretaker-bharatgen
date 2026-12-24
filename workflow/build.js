// Writes workflow/going-home-check.json, the file to import in the BharatGen Playground,
// and workflow/baseline.json, the one step workflow we compare against.
const f = (key, kind, hint = '') => ({ key, kind, hint });
const KINDS = ['Old prescription', 'Discharge summary', 'Pharmacy bill', 'Other paper'];
const BRAND = "the medicine's full brand name exactly as printed, without Tab., Cap., strength or form: 'Tab. Telma H 40 mg' is Telma H";
const SALT = 'the generic or salt name printed with this medicine, often in brackets; null if none is printed';
const TIMING = 'exactly as printed, e.g. 1-0-1 or SOS; null if it cannot be read';
const PER_DAY = 'tablets a day from the timing: 1-0-1 is 2, 1-1-1 is 3, 1-0-0 or 0-0-1 is 1; null if the timing is SOS';
const when = (value) => ({ block: 'bc', field: 'label', op: 'equals', value });
const extract = (id, title, kind, fields, tables) => ({ id, title, after: ['bc'], type: 'extract', doc: '@item', pages: { mode: 'all', list: '' }, fields, tables, when: when(kind) });
const person = [f('patient_name', 'str', 'the patient, not the doctor'), f('age', 'num', 'in years'), f('sex', 'str', 'M or F')];

function workflow(rules) {
  return {
    id: 'goinghome1', name: 'Going Home Check', version: 2,
    real: ["Match brands to salts with the hospital's drug master", "Read the hospital's own admission and allergy records", 'Send the passed list to a reminder service such as Care Taker'],
    blocks: [
      { id: 'd1', title: 'Patient pack', after: [], type: 'document', expected: 'one scanned file holding an old prescription, a discharge summary and a pharmacy bill', verify: false, onMismatch: 'stop', sample: null, fileName: null, batch: true },
      { id: 'sp', title: 'Cut the pack into papers', after: ['d1'], type: 'split', doc: 'd1', method: 'types', types: KINDS },
      { id: 'fe', title: 'Each paper', after: ['sp'], type: 'foreach', source: 'sp', cap: 6, body: [
        { id: 'bc', title: 'Kind', after: [], type: 'classify', doc: '@item', labels: KINDS, descriptions: [
          "a doctor's prescription written before the hospital stay, with the patient's name, a date and the medicines taken at home",
          'a hospital discharge summary with admission and discharge dates, a diagnosis, allergies and the medicines to take at home, on one or more pages',
          "a chemist's or pharmacy's bill listing medicines sold, with quantities and amounts",
          'any other paper, such as a lab report or a scan report' ] },
        extract('eo', 'From the old prescription', KINDS[0], [...person, f('rx_date', 'date', 'the date of the prescription')],
          [{ key: 'rx', columns: [f('drug', 'str', BRAND), f('salt', 'str', SALT), f('strength', 'str', 'as printed, e.g. 40 mg; if a value is struck out, the new one'), f('timing', 'str', TIMING), f('per_day', 'num', PER_DAY), f('days', 'num', 'for how many days')], hint: 'every medicine line, in the order printed' }]),
        extract('es', 'From the discharge summary', KINDS[1], [...person, f('admission_date', 'date'), f('discharge_date', 'date'), f('allergies', 'str', 'the allergies line as printed, e.g. None known'), f('meds_rows', 'num', 'how many numbered rows the table of medicines to take at home has, counting rows that cannot be read')],
          [{ key: 'meds', columns: [f('drug', 'str', BRAND), f('salt', 'str', SALT), f('strength', 'str', 'as printed, e.g. 40 mg; if a value is struck out, the new one'), f('timing', 'str', TIMING), f('per_day', 'num', PER_DAY), f('days', 'num', 'for how many days'), f('status', 'str', 'the status or remark for this medicine as printed, e.g. Continue, New, Dose increased; null if none')], hint: 'every medicine to take at home after discharge; not the stopped ones and not those given only in hospital' },
           { key: 'stopped', columns: [f('drug', 'str', BRAND), f('salt', 'str', SALT)], hint: 'every medicine the summary says is stopped; empty if none' }]),
        extract('eb', 'From the bill', KINDS[2], [person[0], f('bill_date', 'date', 'the date of the bill')],
          [{ key: 'lines', columns: [f('drug', 'str', BRAND), f('salt', 'str', SALT), f('pack', 'num', "tablets in one strip: 1x15 or 15's is 15"), f('qty', 'num', 'strips sold')], hint: 'every medicine line, in the order printed; not the tax summary' }]),
      ] },
      { id: 'c1', title: '12 medicine checks', after: ['fe'], type: 'check', rules, when: null },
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
