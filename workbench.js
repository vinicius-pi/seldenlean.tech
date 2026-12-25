// Setting an old case aside. The letters and the best prices are read from the page, so there is one
// copy of them, and check.py compares that copy with the Lean source.
const rows = [...document.querySelectorAll('#cases tbody tr')];
const cited = [...document.querySelectorAll('#letters .fact')];
const [counts, best] = [...document.querySelectorAll('#prices tr')].map(row => [...row.querySelectorAll('td')]);
const byId = id => document.getElementById(id);
const asides = new Set();

function note(count, letters) {
  const out = asides.size;
  if (out === 0) return 'Nothing is set aside, so it has to cite all five.';
  if (letters.length === 0) return 'Nothing is in the way. An opinion still has to cite something, and any one fact will do.';
  const cite = `It has to cite ${letters.join(', ').replace(/, (?=\w$)/, ' and ')}.`;
  const target = Number(best[Math.min(out, best.length - 1)].textContent);
  if (count > target) return `${cite} A different choice would bring it down to ${target}.`;
  return `${cite} Nobody can do better with ${out === 1 ? 'one case' : `${out} cases`} set aside.`;
}

function update() {
  const left = rows.filter(row => !asides.has(row));
  const letters = [...new Set(left.flatMap(row => [...row.querySelectorAll('.fact')].map(cell => cell.textContent)))].sort();
  const count = Math.max(1, letters.length);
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
