// The five-case example. The letters and the best prices are read from the tables in index.html,
// so the page holds one copy of them and check.py compares that copy with the Lean source.
//
// Each reader names one missing fact per case. An opinion gets past every case that is left, on both
// readings, exactly when it cites all the letters still in the table. It must cite at least one fact
// even when nothing is in the way, because in the model an opinion always gives a reason.

const rows = [...document.querySelectorAll('#cases tbody tr')];
const best = [...document.querySelectorAll('#prices tr:last-child td')].map(cell => Number(cell.textContent));
const byId = id => document.getElementById(id);
const asides = new Set();

function note(count, letters) {
  const out = asides.size;
  if (out === 0) return 'Nothing is set aside, so it has to cite all five.';
  if (letters.length === 0) return 'Nothing is in the way. An opinion still has to cite something, and any one fact will do.';
  const cite = `It has to cite ${letters.join(', ').replace(/, (?=\w$)/, ' and ')}.`;
  const target = best[Math.min(out, best.length - 1)];
  if (count > target) return `${cite} A different choice would bring it down to ${target}.`;
  return `${cite} Nobody can do better with ${out === 1 ? 'one case' : `${out} cases`} set aside.`;
}

function update() {
  const left = rows.filter(row => !asides.has(row));
  const letters = [...new Set(left.flatMap(row => [...row.querySelectorAll('td.fact')].map(cell => cell.textContent)))].sort();
  const count = Math.max(1, letters.length);
  byId('count').textContent = count;
  byId('unit').textContent = count === 1 ? 'fact' : 'facts';
  byId('note').textContent = note(count, letters);
  for (const letter of byId('letters').children) letter.classList.toggle('off', !letters.includes(letter.textContent));
  for (const row of rows) {
    const button = row.querySelector('button');
    row.classList.toggle('aside', asides.has(row));
    button.setAttribute('aria-pressed', asides.has(row));
  }
  byId('reset').firstChild.disabled = asides.size === 0;
}

const heading = document.createElement('th');
heading.scope = 'col';
heading.textContent = 'Set aside';
document.querySelector('#cases thead tr').append(heading);

for (const row of rows) {
  for (const cell of row.querySelectorAll('td')) cell.classList.add('fact');
  const button = document.createElement('button');
  button.type = 'button';
  button.setAttribute('aria-label', `Set aside ${row.querySelector('th').textContent}`);
  button.addEventListener('click', () => {
    if (!asides.delete(row)) asides.add(row);
    update();
  });
  const cell = document.createElement('td');
  cell.append(button);
  row.append(cell);
}

const reset = document.createElement('button');
reset.type = 'button';
reset.textContent = 'Put them all back';
reset.addEventListener('click', () => {
  asides.clear();
  update();
  rows[0].querySelector('button').focus();
});
byId('reset').append(reset);
update();
