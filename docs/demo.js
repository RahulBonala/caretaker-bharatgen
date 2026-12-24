/* The "Test it here" part of the page. The papers and readings come from demo-data.js, the rules from checks.js. */
(() => {
  'use strict';
  const G = window.GHC, PACKS = window.GHC_PACKS, root = document.getElementById('try');
  if (!G || !PACKS || !root) return;
  const $ = (id) => document.getElementById(id);
  const el = (tag, props = {}, ...kids) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) if (k in node && k !== 'list') node[k] = v; else node.setAttribute(k, v);
    node.append(...kids.flat().filter((x) => x !== null && x !== undefined));
    return node;
  };
  const chip = (word) => el('b', { className: `chip ${word === 'OK' ? 'pass' : word.toLowerCase()}` }, word);
  const NUMBERS = ['age', 'days', 'qty', 'pack'];
  const PAPERS = [
    { paper: 'prescription', kind: 'prescription', title: 'Old prescription', top: [['patient_name', 'Name'], ['age', 'Age'], ['sex', 'Sex'], ['date', 'Date']], cols: [['drug', 'Medicine', 30], ['strength', 'Strength', 26], ['timing', 'Timing', 22], ['days', 'Days', 14]] },
    { paper: 'home', kind: 'discharge', title: 'Discharge summary', top: [['patient_name', 'Name'], ['age', 'Age'], ['sex', 'Sex'], ['admission_date', 'Admitted'], ['discharge_date', 'Discharged'], ['allergies', 'Allergies']], cols: [['drug', 'Medicine', 18], ['salt', 'Salt', 27], ['strength', 'Strength', 16], ['timing', 'Timing', 12], ['days', 'Days', 8], ['status', 'Remark', 15]] },
    { paper: 'bill', kind: 'bill', title: 'Pharmacy bill', top: [['patient_name', 'Name'], ['date', 'Date']], cols: [['drug', 'Medicine', 32], ['strength', 'Strength', 26], ['qty', 'Strips', 16], ['pack', 'Tablets in a strip', 20]] },
  ];
  let pack, facts, edits;

  const field = (obj, key, label) => {
    const shown = G.read(obj[key]) ? String(obj[key]) : '';
    const box = el('input', { type: 'text', value: shown, placeholder: 'not read', autocomplete: 'off', spellcheck: false, 'aria-label': label });
    box.addEventListener('input', () => {
      const v = box.value.trim();
      obj[key] = v === '' ? null : NUMBERS.includes(key) && !isNaN(Number(v)) ? Number(v) : v;
      box.classList.add('changed'); edits += 1; showResult();
    });
    return box;
  };

  function showReadings() {
    const out = [];
    for (const p of PAPERS) {
      const top = G.papers(facts, p.kind)[0];
      const box = el('section', { className: 'paper' }, el('h4', {}, p.title));
      if (!top) { box.append(el('p', { className: 'none' }, 'Not in this pack.')); out.push(box); continue; }
      box.append(el('div', { className: 'facts' }, p.top.map(([k, label]) => el('label', { className: `f-${k}` }, label, field(top, k, `${p.title}, ${label}`)))));
      const rows = G.on(facts, p.paper);
      box.append(el('div', { className: 'scroll' }, el('table', { className: `meds m-${p.paper}` },
        el('thead', {}, el('tr', {}, p.cols.map(([, label, w]) => el('th', { scope: 'col', style: `width:${w}%` }, label)), el('th', {}, el('span', { className: 'sr' }, 'Remove')))),
        el('tbody', {}, rows.map((r, i) => el('tr', {}, p.cols.map(([k, label]) => el('td', {}, field(r, k, `${p.title}, medicine ${i + 1}, ${label}`))),
          el('td', {}, el('button', { type: 'button', className: 'x', 'aria-label': `Remove ${r.drug || 'this medicine'} from the ${p.title.toLowerCase()}`, onclick: () => { facts.med.rows = facts.med.rows.filter((x) => x !== r); G.renumber(facts); edits += 1; showReadings(); showResult(); } }, '\u00d7'))))))));
      if (p.paper === 'home') {
        const stopped = el('input', { type: 'text', className: 'quiet', value: facts.med.stopped.map((s) => s.drug).filter(Boolean).join(', '), placeholder: 'none', autocomplete: 'off', spellcheck: false });
        stopped.addEventListener('input', () => {
          const before = facts.med.stopped;
          facts.med.stopped = stopped.value.split(',').map((s) => s.trim()).filter(Boolean).map((drug, i) => ({ no: i + 1, salt: null, ...before.find((b) => b.drug === drug), drug }));
          stopped.classList.add('changed'); edits += 1; showResult();
        });
        box.append(el('div', { className: 'facts' }, el('label', { className: 'f-allergies' }, 'Medicines stopped', stopped)));
      }
      out.push(box);
    }
    $('readings').replaceChildren(...out);
  }

  function showResult() {
    const r = G.check(facts), worst = r.found.filter((x) => (r.outcome === 'Stop' ? x.kind === 'fail' : true));
    const more = r.checks.filter((c) => c.out !== 'OK').length - 1;
    $('verdict').className = `verdict v-${r.outcome.toLowerCase()}`;
    $('outcome').textContent = r.outcome;
    $('why').textContent = r.outcome === 'Pass' ? 'All 12 checks passed.' : worst[0].why + (more > 0 ? ` ${more} more ${more > 1 ? 'checks' : 'check'} below.` : '');
    $('then').textContent = r.outcome === 'Stop' ? 'The pharmacist calls the doctor before the patient goes home.' : r.outcome === 'Review' ? 'A pharmacist looks at this before the patient goes home.' : r.confirmName ? 'A person still confirms the name, because it is not written the same way on all three papers.' : 'The patient can go home with this list.';
    $('source').textContent = edits ? 'This is live, with your changes.' : `The workflow in the Playground gave the same answer in our run on 24 December 2026: ${pack.workflow}.`;
    $('undo').hidden = !edits;
    $('checks').replaceChildren(...r.checks.map((c) => el('li', { className: c.out === 'OK' ? 'ok' : 'hit' }, el('span', { className: 'n' }, String(c.n)), el('span', { className: 'what' }, c.label, c.why ? el('em', {}, c.why) : null), chip(c.out))));

    const plan = $('plan');
    if (r.outcome !== 'Pass') { plan.replaceChildren(el('p', {}, 'No reminder calls yet. They start only from a list that passed, or that the pharmacist approved.')); return; }
    const slots = G.reminders(facts);
    if (!slots.length) { plan.replaceChildren(el('p', {}, 'This list has no medicine at a fixed time, so there is nothing to remind about.')); return; }
    const names = G.list(slots[0].meds.map((m) => m.drug)), many = slots[0].meds.length > 1;
    plan.replaceChildren(
      el('ul', { className: 'times' }, slots.map((s) => el('li', {}, el('b', {}, s.time), el('span', {}, `${s.slot}: `, G.list(s.meds.map((m) => [m.drug, m.strength].filter(Boolean).join(' '))))))),
      el('blockquote', {}, `\u201cHello. This is Care Taker, an automated assistant from the hospital\u2019s after-care. I am calling about your ${slots[0].slot} ${names} ${many ? 'tablets' : 'tablet'}. Have you taken ${many ? 'them' : 'it'}?\u201d`));
  }

  function showPage(n) {
    const src = `img/packs/${pack.id}-${n}.webp`;
    $('sheet').href = src;
    const img = $('sheet').firstElementChild;
    img.src = src; img.alt = `Page ${n} of ${pack.pages} in pack ${pack.id}. Made up papers.`;
    [...$('pages').children].forEach((b, i) => b.setAttribute('aria-pressed', String(i + 1 === n)));
  }

  function reset() { facts = structuredClone(pack.facts); edits = 0; showReadings(); showResult(); }

  function open(id) {
    pack = PACKS.find((p) => p.id === id) || PACKS[0];
    $('pack').value = pack.id;
    $('planted').textContent = pack.planted ? `The mistake we planted: ${pack.planted}.` : 'Nothing is wrong in this pack. It should pass.';
    $('pages').replaceChildren(...Array.from({ length: pack.pages }, (_, i) => el('button', { type: 'button', onclick: () => showPage(i + 1) }, `Page ${i + 1}`)));
    showPage(1); reset();
    [...$('mistakes').children].forEach((b, i) => { b.disabled = !G.MISTAKES[i].apply(structuredClone(pack.facts)); });
  }

  const group = (label, some) => el('optgroup', { label }, some.map((p) => el('option', { value: p.id }, `${p.id}. ${p.title}`)));
  $('pack').append(group('25 packs with a planted mistake', PACKS.filter((p) => p.planted)), group('15 clean packs', PACKS.filter((p) => !p.planted)));
  $('pack').addEventListener('change', () => open($('pack').value));
  $('mistakes').append(...G.MISTAKES.map((m) => el('button', { type: 'button', onclick: () => { if (m.apply(facts)) { edits += 1; showReadings(); showResult(); $('verdict').scrollIntoView({ block: 'nearest' }); } } }, m.label)));
  $('undo').addEventListener('click', reset);
  root.hidden = false;
  open('P10');
})();
