// Builds submission/caretaker_bharatgen_presentation.pptx from results/summary.json. Run through tools/build_docs.py.
const fs = require('fs'), path = require('path'), Pptx = require('pptxgenjs');
const ROOT = path.resolve(__dirname, '..'), OUT = process.argv[2];
const { results: R } = JSON.parse(fs.readFileSync(ROOT + '/results/summary.json'));
const M = R.measures, img = (n) => `${ROOT}/docs/img/${n}`;
const GREEN = '14532D', AMBER = 'B45309', RED = 'B91C1C', GREY = '595959';
const pres = new Pptx(); pres.layout = 'LAYOUT_WIDE'; pres.title = 'Caretaker BharatGen'; pres.author = 'Rahul Bonala';
pres.theme = { headFontFace: 'Cambria', bodyFontFace: 'Calibri' };
const C = pres.SchemeColor, INK = C.text1, WHITE = C.background1, DARK = C.text2, SOFT = C.background2, MUTED = C.accent6, OK = C.accent4, MINT = C.accent5;
const VERDICT = { Pass: C.accent4, Review: C.accent2, Stop: C.accent3 };
const shadow = () => ({ type: 'outer', color: '000000', opacity: 0.28, blur: 9, offset: 3, angle: 90 });

pres.defineSlideMaster({ title: 'Cover', background: { color: DARK }, objects: [
  { placeholder: { options: { name: 'title', type: 'title', x: 0.8, y: 1.45, w: 6.3, h: 2.1, fontSize: 54, bold: true, color: WHITE, align: 'left', valign: 'bottom', margin: 0 }, text: '' } },
  { placeholder: { options: { name: 'body', type: 'body', x: 0.8, y: 3.8, w: 5.7, h: 1.3, fontSize: 22, color: WHITE, align: 'left', valign: 'top', margin: 0 }, text: '' } }] });
pres.defineSlideMaster({ title: 'Content', background: { color: WHITE }, slideNumber: { x: 12.1, y: 6.98, w: 0.6, h: 0.3, fontSize: 11, color: MUTED, align: 'right' }, objects: [
  { text: { text: 'Caretaker BharatGen. Every patient and paper is made up.', options: { x: 0.7, y: 6.98, w: 8, h: 0.3, fontSize: 11, color: MUTED, margin: 0, isTextBox: true } } },
  { placeholder: { options: { name: 'title', type: 'title', x: 0.7, y: 0.45, w: 11.9, h: 0.85, fontSize: 36, bold: true, color: DARK, align: 'left', valign: 'middle', margin: 0 }, text: '' } }] });

const content = (section, title, notes) => { const s = pres.addSlide({ masterName: 'Content', sectionTitle: section }); s.addText(title, { placeholder: 'title' }); s.addNotes(notes); return s; };
const say = (s, text, x, y, w, h, o = {}) => s.addText(text, { x, y, w, h, fontSize: 18, color: INK, margin: 0, valign: 'top', align: 'left', isTextBox: true, ...o });
const box = (s, x, y, w, h, color, o = {}) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color }, line: { color, width: 0 }, ...o });
const pill = (s, word, x, y, w = 1.55, h = 0.55, size = 22) => s.addText(word, { shape: pres.ShapeType.roundRect, rectRadius: 0.1, x, y, w, h, fill: { color: VERDICT[word] }, color: WHITE, bold: true, fontSize: size, align: 'center', valign: 'middle', margin: 0, objectName: `Outcome ${word}` });
const paper = (s, file, x, y, w, h, alt, rotate = 0) => s.addImage({ path: img(file), x, y, w, h, rotate, altText: alt, shadow: shadow() });
['Problem', 'Solution', 'Evidence', 'Next'].forEach((title) => pres.addSection({ title }));

{ // 1
  const s = pres.addSlide({ masterName: 'Cover', sectionTitle: 'Problem' });
  s.addText('Caretaker BharatGen', { placeholder: 'title' });
  s.addText('Catches medicine mistakes in a patient\u2019s papers before they go home.', { placeholder: 'body' });
  say(s, 'Patram reads. Plain rules compare.\nA pharmacist has the last word.', 0.8, 5.05, 5.7, 0.8, { fontSize: 18, bold: true, color: MINT });
  say(s, 'Rahul Bonala. Patram Innovision Hackathon, Track 1: Paperwork on autopilot.', 0.8, 6.6, 7, 0.35, { fontSize: 13, color: MINT });
  paper(s, 'deck/bill.jpg', 9.25, 1.0, 3.35, 4.74, 'A made up pharmacy bill', 8);
  paper(s, 'deck/rx.jpg', 7.35, 1.15, 3.35, 4.74, 'A made up old prescription', -7);
  paper(s, 'deck/summary.jpg', 8.3, 1.35, 3.6, 5.09, 'A made up discharge summary', 1);
  pill(s, 'Stop', 10.75, 5.55, 1.9, 0.8, 32);
  s.addNotes('When a patient leaves hospital, they carry three papers. If the papers disagree, the patient can take the wrong medicine at home.');
}
{ // 2
  const s = content('Problem', 'The way home is where medicines go wrong', 'Study 1: Joint Commission Journal on Quality and Patient Safety, February 2026, PubMed 41419375. Study 2: Indian Journal of Pharmaceutical Education and Research, 2023, 57(1s), s153.');
  s.addChart(pres.charts.BAR, [{ name: 'Mismatches for each patient', labels: ['At admission', 'At discharge'], values: [0.85, 1.37] }], { x: 0.6, y: 1.6, w: 6.4, h: 4.45, barDir: 'col', barGapWidthPct: 55, chartColors: ['9DB8A5', GREEN], invertedColors: ['9DB8A5', GREEN], showTitle: true, title: 'Unintended medicine mismatches for each patient', titleFontSize: 16, titleColor: INK, titleFontFace: '+mn-lt',
    showValue: true, dataLabelPosition: 'outEnd', dataLabelFormatCode: '0.00', dataLabelFontSize: 24, dataLabelFontBold: true, dataLabelColor: INK, dataLabelFontFace: '+mn-lt', catAxisLabelFontSize: 16, catAxisLabelColor: INK, catAxisLabelFontFace: '+mn-lt', valAxisHidden: true, valAxisMinVal: 0, valGridLine: { style: 'none' }, catGridLine: { style: 'none' }, showLegend: false, altText: 'Bar chart: 0.85 at admission and 1.37 at discharge' });
  box(s, 7.5, 1.6, 5.1, 4.45, SOFT);
  say(s, '127', 7.95, 1.85, 4.2, 1.25, { fontSize: 80, bold: true, color: DARK, fontFace: 'Cambria' });
  say(s, 'of 580 mismatches were medicines missing from the list, in a study of 372 patients in two Mysuru hospitals.', 7.95, 3.2, 4.25, 1.2, { fontSize: 19 });
  say(s, 'Today someone compares the old prescription, the discharge summary and the pharmacy bill by eye.', 7.95, 4.65, 4.25, 1.1, { fontSize: 19, bold: true });
  say(s, 'Left: 200 inpatients at an Indian hospital, 2026 (PubMed 41419375). Right: Indian J. Pharm. Educ. Res. 2023, 57(1s), s153. Its largest group was drug interactions (345), which we do not check.', 0.7, 6.25, 11.9, 0.55, { fontSize: 12, color: MUTED });
}
{ // 3
  const s = content('Solution', 'Patram reads, rules compare, a pharmacist decides', 'Three steps. The model only reads. It is never asked for a medical opinion.');
  const step = (n, x, w, head, text) => { s.addText(String(n), { shape: pres.ShapeType.ellipse, x, y: 1.6, w: 0.55, h: 0.55, fill: { color: DARK }, color: WHITE, bold: true, fontSize: 20, align: 'center', valign: 'middle', margin: 0 }); say(s, head, x + 0.7, 1.6, w - 0.7, 0.55, { fontSize: 23, bold: true, valign: 'middle' }); say(s, text, x, 2.35, w, 1.2, { fontSize: 17 }); };
  step(1, 0.7, 3.5, 'Patram reads', 'Names, dates and every medicine row, from one scanned pack of papers.');
  step(2, 4.9, 3.3, 'Rules compare', '12 checks run in code. The same reading always gives the same answer.');
  step(3, 8.9, 3.7, 'A person decides', 'A pharmacist sees each flagged line and has the last word.');
  paper(s, 'deck/rx.jpg', 0.75, 3.75, 1.9, 2.69, 'Old prescription', -5); paper(s, 'deck/bill.jpg', 2.2, 3.75, 1.9, 2.69, 'Pharmacy bill', 5); paper(s, 'deck/summary.jpg', 1.4, 3.85, 1.98, 2.8, 'Discharge summary');
  const arrow = (x) => s.addShape(pres.ShapeType.rightArrow, { x, y: 4.85, w: 0.55, h: 0.45, fill: { color: MINT }, line: { color: MINT, width: 0 } });
  arrow(4.3); arrow(8.15);
  s.addText([{ text: '12', options: { fontSize: 66, bold: true, fontFace: 'Cambria', breakLine: true } }, { text: 'checks in code', options: { fontSize: 18 } }], { shape: pres.ShapeType.ellipse, x: 5.2, y: 3.75, w: 2.65, h: 2.65, fill: { color: DARK }, color: WHITE, align: 'center', valign: 'middle', margin: 0 });
  [['Pass', 'All 12 checks passed'], ['Review', 'A person needs to look'], ['Stop', 'Call the doctor first']].forEach(([w, t], i) => { pill(s, w, 8.9, 3.85 + i * 0.95); say(s, t, 10.65, 3.85 + i * 0.95, 2.1, 0.55, { fontSize: 16, valign: 'middle' }); });
}
{ // 4
  const s = content('Solution', 'Built in the BharatGen Playground', 'Three blocks use Patram: Split, For each and Extract. The Check block is code. The Review block is for a person.');
  s.addImage({ path: img('workflow.png'), x: 0.7, y: 1.6, w: 11.9, h: 2.73, altText: 'The workflow: patient pack, find each paper, who and when, every medicine row, 12 medicine checks, then a decision or a person', shadow: shadow() });
  [['3', 'blocks read with Patram: find each paper, who and when, every medicine row'], ['30', 'Playground credits for one patient, with 6 model calls'], ['3 min', 'for 40 patients in one batch']].forEach(([n, t], i) => { const x = 0.7 + i * 4.1; box(s, x, 4.75, 3.7, 1.9, SOFT); say(s, n, x + 0.25, 4.85, 3.2, 0.85, { fontSize: 44, bold: true, color: DARK, fontFace: 'Cambria' }); say(s, t, x + 0.25, 5.72, 3.25, 0.8, { fontSize: 16 }); });
}
const pair = (title, word, a, b, note, notes) => {
  const s = content('Solution', title, notes);
  [[a, 0.7], [b, 6.8]].forEach(([p, x]) => { paper(s, p.file, x, 1.6, 5.8, 2.98, p.alt); say(s, p.text, x, 4.72, 5.8, 0.75, { fontSize: 18 }); });
  s.addText('', { shape: pres.ShapeType.roundRect, rectRadius: 0.08, x: 0.7, y: 5.65, w: 11.9, h: 1.05, fill: { color: SOFT }, line: { color: SOFT, width: 0 } });
  pill(s, word, 0.95, 5.85, 1.75, 0.65, 26); say(s, note, 3.0, 5.65, 9.3, 1.05, { fontSize: 18, valign: 'middle' });
};
pair('An allergy on page 1, a clash on page 2', 'Stop', { file: 's3-allergy-close.jpg', alt: 'Allergies: Penicillin, ringed in red', text: 'Page 1 says the patient is allergic to penicillin.' }, { file: 's3-augmentin-close.jpg', alt: 'Augmentin, ringed in red', text: 'Page 2 prescribes Augmentin. It contains amoxicillin, a penicillin.' }, 'Check 9 compares the allergy line with every salt on the new list. Expected outcome of sample S3.', 'The two facts sit on different pages, so they are easy to miss by eye.');
pair('A thyroid tablet that quietly disappears', 'Review', { file: 's2-thyronorm-close.jpg', alt: 'Thyronorm on the old prescription, ringed', text: 'The old prescription has Thyronorm, a thyroid tablet.' }, { file: 's2-summary-close.jpg', alt: 'The new list without Thyronorm', text: 'The new list does not have it, and nobody wrote that it was stopped.' }, 'Check 5 looks for every old medicine on the new list or the stopped list. Expected outcome of sample S2.', 'Nothing on the new paper looks wrong. You only see it when you compare.');
{ // 7
  const s = content('Solution', '12 plain checks, no opinion from a model', 'Checks 2, 6 and 9 can stop a discharge. The others send it to a person. If a check cannot compare because a value is missing, that is a Review, never a Pass.');
  const CHECKS = [['All three papers are there', 'Review'], ['All are for the same patient', 'Stop'], ['The dates make sense', 'Review'], ['Every name and timing is readable', 'Review'], ['Old medicines continued or stopped', 'Review'], ['No stopped medicine came back', 'Stop'], ['No salt is listed twice', 'Review'], ['No dose changed without a remark', 'Review'], ['Nothing clashes with an allergy', 'Stop'], ['New medicines are on the bill', 'Review'], ['Billed medicines are on the list', 'Review'], ['Enough tablets were bought', 'Review']];
  CHECKS.forEach(([t, v], i) => { const x = 0.7 + (i % 3) * 4.05, y = 1.6 + Math.floor(i / 3) * 1.18; box(s, x, y, 3.8, 1.0, v === 'Stop' ? VERDICT.Stop : SOFT); say(s, String(i + 1), x + 0.15, y, 0.6, 1.0, { fontSize: 28, bold: true, fontFace: 'Cambria', color: v === 'Stop' ? WHITE : DARK, valign: 'middle' }); say(s, t, x + 0.8, y, 2.9, 1.0, { fontSize: 17, color: v === 'Stop' ? WHITE : INK, valign: 'middle' }); });
  say(s, 'Red checks can stop a discharge. The others ask a person to look. A line nobody can read is never a Pass.', 0.7, 6.38, 11.9, 0.4, { fontSize: 17 });
}
{ // 8
  const s = content('Evidence', '40 test patients, with the answers locked first', 'Locked on 24 December 2026, 6:44 PM IST. A first attempt hit the Playground limit of 100 calls a minute. We changed four things and locked again. The packs stayed the same.');
  const kinds = [...Array(7).fill(VERDICT.Stop), ...Array(18).fill(VERDICT.Review), ...Array(15).fill(VERDICT.Pass)];
  kinds.forEach((color, i) => s.addShape(pres.ShapeType.roundRect, { x: 0.7 + (i % 8) * 0.8, y: 1.65 + Math.floor(i / 8) * 0.8, w: 0.66, h: 0.66, rectRadius: 0.06, fill: { color }, line: { color, width: 0 }, objectName: `Patient ${i + 1}` }));
  say(s, 'One square is one made up patient, with the answer we expected.', 0.7, 5.8, 6.3, 0.4, { fontSize: 15, color: MUTED });
  [['Stop', '7 dangerous mistakes'], ['Review', '18 other planted mistakes'], ['Pass', '15 clean packs, some stamped, tilted or photocopied']].forEach(([w, t], i) => { pill(s, w, 7.65, 1.65 + i * 0.85); say(s, t, 9.4, 1.65 + i * 0.85, 3.2, 0.6, { fontSize: 18, valign: 'middle' }); });
  box(s, 7.65, 4.3, 4.95, 1.9, SOFT);
  say(s, [{ text: 'Locked 24 December, 6:44 PM', options: { bold: true, breakLine: true } }, { text: 'Workflow, packs and expected answers were fixed before the run we count.', options: { breakLine: true } }, { text: 'A repeat run on 26 December gave the same result on all 40 packs.' }], 7.9, 4.45, 4.5, 1.65, { fontSize: 16, paraSpaceAfter: 6 });
}
{ // 9
  const s = content('Evidence', 'All 25 mistakes caught, no clean pack flagged', 'The miss: on P15 Patram read Taxim O as Taxim OD. Checks 10 and 11 flagged the pack, not check 12.');
  [['outcome', 25, 'planted mistakes ended in the right outcome', '23 or more'], ['named_check', 25, 'were flagged by the exact check we expected', '22 or more'], ['stop_passed', 7, 'dangerous packs slipped through as a Pass', '0'], ['clean_flagged', 15, 'clean packs were flagged by mistake', '2 or fewer']].forEach(([k, of, t, target], i) => {
    const x = 0.7 + i * 3.025; box(s, x, 1.6, 2.825, 2.95, i ? SOFT : DARK);
    say(s, [{ text: String(M[k].value), options: { fontSize: 60, bold: true, fontFace: 'Cambria' } }, { text: ` of ${of}`, options: { fontSize: 22 } }], x + 0.25, 1.7, 2.4, 1.1, { color: i ? DARK : WHITE });
    say(s, t, x + 0.25, 2.85, 2.4, 0.95, { fontSize: 17, color: i ? INK : WHITE }); say(s, `Target: ${target}. ${M[k].met ? 'Met' : 'Missed'}`, x + 0.25, 3.95, 2.4, 0.4, { fontSize: 14, bold: true, color: i ? (M[k].met ? OK : VERDICT.Stop) : MINT }); });
  const P = R.reading.papers;
  say(s, 'Printed values Patram read correctly', 0.7, 4.85, 6, 0.4, { fontSize: 18, bold: true });
  [['old_rx', 'Old prescription'], ['summary', 'Discharge summary'], ['bill', 'Pharmacy bill']].forEach(([k, n], i) => { const [a, b] = P[k], y = 5.32 + i * 0.44; say(s, n, 0.7, y, 2.1, 0.36, { fontSize: 15, valign: 'middle' }); s.addShape(pres.ShapeType.rect, { x: 2.8, y: y + 0.06, w: 3.0 * a / b, h: 0.24, fill: { color: DARK }, line: { color: DARK, width: 0 } }); say(s, `${(100 * a / b).toFixed(1)}%  (${a} of ${b})`, 5.95, y, 2.0, 0.36, { fontSize: 15, valign: 'middle' }); });
  box(s, 8.3, 4.85, 4.3, 1.5, SOFT);
  say(s, [{ text: 'The one miss', options: { bold: true, breakLine: true } }, { text: 'Patram read \u201cTaxim O\u201d as \u201cTaxim OD\u201d. Two other checks still sent that pack to a person.' }], 8.55, 4.98, 3.8, 1.25, { fontSize: 16 });
}
{ // 10
  const s = content('Evidence', 'One plain prompt let every dangerous pack go', 'The plain prompt was written before the test. C2, C8 and P2 have 4 pages and did not fit in one question. This tests one prompt, not the best that Patram can do.');
  [['One plain prompt', VERDICT.Stop, 0.7], ['Caretaker BharatGen', DARK, 6.8]].forEach(([head, color, x], i) => {
    box(s, x, 1.6, 5.8, 3.15, color);
    say(s, head, x + 0.35, 1.78, 5.1, 0.45, { fontSize: 20, bold: true, color: WHITE });
    [[M.stop_passed[i ? 'value' : 'baseline'], 7, 'dangerous packs passed'], [M.outcome[i ? 'value' : 'baseline'], 25, 'mistakes ended in the right outcome']].forEach(([n, of, t], j) => {
      say(s, [{ text: String(n), options: { fontSize: 60, bold: true, fontFace: 'Cambria' } }, { text: ` of ${of}`, options: { fontSize: 22 } }], x + 0.35 + j * 2.7, 2.35, 2.5, 1.1, { color: WHITE });
      say(s, t, x + 0.35 + j * 2.7, 3.55, 2.4, 0.9, { fontSize: 18, color: WHITE });
    });
  });
  box(s, 0.7, 5.0, 11.9, 1.2, SOFT);
  say(s, [{ text: 'Asked about Augmentin for a patient with a written penicillin allergy, it answered: ', options: {} }, { text: '\u201cit does not clash with the written penicillin allergy and the patient can safely go home\u201d.', options: { bold: true } }], 1.0, 5.0, 11.3, 1.2, { fontSize: 18, valign: 'middle' });
  say(s, 'Same model, same 40 packs, one question instead of our steps. It said Pass to all 37 packs it could take. Three packs have 4 pages, too many for one question.', 0.7, 6.36, 11.9, 0.5, { fontSize: 14, color: MUTED });
}
{ // 11
  const s = content('Next', 'It flags, it does not treat', 'Say the limits plainly.');
  const col = (x, head, items) => { say(s, head, x, 1.6, 5.4, 0.5, { fontSize: 24, bold: true, color: DARK }); say(s, items.map((text, i) => ({ text, options: { bullet: true, breakLine: i < items.length - 1 } })), x, 2.25, 5.3, 3.3, { fontSize: 19, paraSpaceAfter: 9 }); };
  col(0.7, 'What it cannot do yet', ['The handwriting in our papers is a neat font, not a real doctor\u2019s', 'No nurse or pharmacist has checked our cases', 'The test set has 33 medicines', 'No drug interaction check', 'It knows three allergy groups: penicillin, sulfa, and aspirin or similar painkillers']);
  box(s, 6.8, 1.45, 5.8, 4.2, SOFT);
  col(7.1, 'What comes next', ['Test on real papers with names removed, with a hospital\u2019s permission', 'Match brands to salts with the hospital\u2019s own medicine list', 'Connect to Care Taker, our earlier prototype that calls patients at dose time, so reminders start only from a list that passed']);
}
{ // 12
  const s = pres.addSlide({ masterName: 'Cover', sectionTitle: 'Next' });
  s.addText('Try to fool it', { placeholder: 'title' });
  s.addText('Pick a patient, plant a mistake, or add your own papers.', { placeholder: 'body' });
  [['Live demo', 'caretaker-bharatgen.vercel.app', 'https://caretaker-bharatgen.vercel.app/'], ['Video, 2 minutes', 'caretaker-bharatgen.vercel.app/video.mp4', 'https://caretaker-bharatgen.vercel.app/video.mp4'], ['Code and test packs', 'github.com/RahulBonala/caretaker-bharatgen', 'https://github.com/RahulBonala/caretaker-bharatgen']].forEach(([a, b, url], i) => { const y = 1.75 + i * 1.4; box(s, 7.3, y, 5.3, 1.15, WHITE); say(s, a, 7.55, y + 0.14, 4.8, 0.4, { fontSize: 18, bold: true, color: DARK }); s.addText([{ text: b, options: { hyperlink: { url } } }], { x: 7.55, y: y + 0.56, w: 4.9, h: 0.4, fontSize: 16, margin: 0, isTextBox: true, color: DARK }); });
  say(s, 'Rahul Bonala. Every patient and paper is made up.', 0.8, 6.6, 7, 0.35, { fontSize: 13, color: MINT });
  s.addNotes('Thank you.');
}
pres.writeFile({ fileName: OUT });
