// Setting an old case aside. The letters and the best prices are read from the page, so there is one
// copy of them, and check.py compares that copy with the Lean source.
const rows = [...document.querySelectorAll('#cases tbody tr')];
const cited = [...document.querySelectorAll('#letters .fact')];
const [counts, best] = [...document.querySelectorAll('#prices tr')].map(row => [...row.querySelectorAll('td')]);
const byId = id => document.getElementById(id);
const asides = new Set();

// The diagram and the detailed table share one selection and one calculation.
const scene = document.querySelector('.scene');
const restart = byId('restart');
const pair = byId('pair');
const controls = rows.map(row => {
  const id = row.querySelector('th').textContent;
  const sheet = scene.querySelector(`[data-sheet="${id}"]`);
  const marks = scene.querySelector(`[data-facts="${id}"]`);
  const [x, y] = sheet.getAttribute('transform').match(/\d+/g).map(Number);
  const button = document.createElement('button');
  button.className = 'select-case';
  button.textContent = id;
  button.type = 'button';
  button.style.left = x / 960 * 100 + '%';
  button.style.top = (y - 224) / 620 * 100 + '%';
  button.addEventListener('pointerenter', () => sheet.classList.add('inspected'));
  button.addEventListener('pointerleave', () => sheet.classList.remove('inspected'));
  button.addEventListener('click', () => row.querySelector('button').click());
  scene.append(button);
  return { row, id, sheet, marks, button };
});
const answer = document.querySelector('.answer');
const tiles = [...cited].sort((a,b) => a.textContent.localeCompare(b.textContent)).map(cell => {
  const tile = document.createElement('span');
  tile.textContent = cell.textContent;
  answer.querySelector('.citations').append(tile);
  return tile;
});
pair.hidden = false;
restart.closest('.verdict').hidden = false;
scene.classList.add('interactive');

function showSelection(count, letters) {
  for (const {row, id, sheet, marks, button} of controls) {
    const out = asides.has(row);
    sheet.classList.toggle('removed', out);
    marks.classList.toggle('removed', out);
    button.setAttribute('aria-label', (out ? 'Restore ' : 'Set aside ') + id);
    button.classList.toggle('removed', out);
  }
  const chosenPair = asides.size === 2 && rows.slice(0, 2).every(row => asides.has(row));
  pair.textContent = chosenPair ? 'Restore K1 and K2' : asides.size ? 'Try K1 and K2' : 'Set aside K1 and K2';
  restart.disabled = !asides.size;
  answer.querySelector('.measure').textContent = count + (count === 1 ? ' fact' : ' facts') + ' required';
  for (const tile of tiles) tile.hidden = !letters.includes(tile.textContent);
  byId('hint').textContent = !asides.size ? 'Select a case in the diagram to set it aside.' :
      !letters.length ? 'All cases are set aside. Cite any one fact.' :
      chosenPair ? 'A distinguishes all three remaining cases.' :
      rows.filter(row => asides.has(row)).map(row => row.querySelector('th').textContent).join(', ') + ' set aside';
}

function resetCases() {
  asides.clear();
  update();
}
restart.addEventListener('click', resetCases);
pair.addEventListener('click', () => {
  const restore = asides.size === 2 && rows.slice(0, 2).every(row => asides.has(row));
  asides.clear();
  if (!restore) for (const row of rows.slice(0, 2)) asides.add(row);
  update();
});
byId('reset').hidden = false;
byId('reset').addEventListener('click', resetCases);

function note(count, letters) {
  const out = asides.size;
  if (out === 0) return 'K1 requires B and C. K2 requires D and E. A covers the other three cases.';
  if (letters.length === 0) return 'All five cases are set aside. The model still requires one fact. Any of the five will do.';
  const cite = `Cite ${letters.join(', ').replace(/, (?=\w$)/, ' and ')}.`;
  const target = Number(best[Math.min(out, best.length - 1)].textContent);
  if (count > target) return `${cite} Another choice needs only ${target} ${target === 1 ? 'fact' : 'facts'}.`;
  return `${cite} This is the minimum with ${out === 1 ? 'one case' : `${out} cases`} set aside.`;
}

function update() {
  const left = rows.filter(row => !asides.has(row));
  const letters = [...new Set(left.flatMap(row => [...row.querySelectorAll('.fact')].map(cell => cell.textContent)))].sort();
  const count = Math.max(1, letters.length);
  showSelection(count, letters);
  byId('count').textContent = count;
  byId('unit').textContent = count === 1 ? 'fact' : 'facts';
  byId('note').textContent = note(count, letters);
  for (const square of cited) square.classList.toggle('cited', letters.includes(square.textContent));
  for (const list of [counts, best]) list.forEach((cell, i) => cell.classList.toggle('now', i === asides.size));
  for (const row of rows) {
    const out = asides.has(row), button = row.querySelector('button');
    row.classList.toggle('aside', out);
    for (const lines of document.querySelectorAll(`[data-case="${button.name}"]`)) lines.classList.toggle('aside', out);
    button.textContent = out ? 'Put back' : 'Set aside';
    button.setAttribute('aria-label', `${button.textContent} ${button.name}`);
  }
}

function add(row, tag, role) {
  const cell = document.createElement(tag);
  cell.setAttribute('role', role);
  row.append(cell);
  return cell;
}

const heading = add(document.querySelector('#cases thead tr'), 'th', 'columnheader');
heading.scope = 'col';
heading.textContent = 'Set aside';
for (const row of rows) {
  const button = document.createElement('button');
  button.type = 'button';
  button.name = row.querySelector('th').textContent;
  button.addEventListener('click', () => {
    if (!asides.delete(row)) asides.add(row);
    update();
  });
  add(row, 'td', 'cell').append(button);
}
update();
