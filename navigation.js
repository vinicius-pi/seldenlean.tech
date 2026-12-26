// The document and its links work without this enhancement.
(() => {
  const find = selector => document.querySelector(selector);
  const dialog = find('dialog');
  const input = dialog.querySelector('input');
  const list = find('#destinations');
  const links = [...document.querySelectorAll('header nav a')];
  const sections = links.map(link => find(link.hash));
  const menu = find('#menu');

  function filter() {
    const query = input.value.trim().toLowerCase();
    for (const link of list.children) link.hidden = !link.dataset.search.includes(query);
    dialog.querySelector('p').hidden = !!list.querySelector('a:not([hidden])');
  }

  function openMenu() {
    input.value = '';
    filter();
    dialog.showModal();
    input.focus();
  }

  if (dialog.showModal) {
    for (const id of ['top', 'workbench', 'example', 'results', 'readers', 'transfer-audit', 'reproduce', 'contact']) {
      const target = document.getElementById(id);
      const link = document.createElement('a');
      const section = links.find(item => item.hash === '#' + id);
      link.href = '#' + id;
      const heading = target.querySelector('h2')?.textContent;
      link.textContent = section?.textContent || heading || (id === 'top' ? 'SeldenLean' : 'Contact and credits');
      link.dataset.search = [id, link.textContent, heading].join(' ').toLowerCase();
      link.addEventListener('click', () => dialog.close());
      list.append(link);
    }
    input.addEventListener('input', filter);
    input.addEventListener('keydown', event => {
      if (event.key === 'Enter') {
        event.preventDefault();
        list.querySelector('a:not([hidden])')?.click();
      }
    });
    menu.title = /Mac/.test(navigator.platform) ? 'Find a section (⌘ K)' : 'Find a section (Ctrl K)';
    menu.addEventListener('click', openMenu);
    menu.hidden = false;
    document.addEventListener('keydown', event => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        if (dialog.open) dialog.close();
        else openMenu();
      }
    });
    document.documentElement.classList.add('has-menu');
  }

  const copy = find('#copy');
  if (navigator.clipboard?.writeText) {
    copy.hidden = false;
    let timer;
    copy.addEventListener('click', async () => {
      const code = find('pre code');
      try {
        await navigator.clipboard.writeText(code.textContent);
        copy.textContent = 'Copied';
      } catch {
        const selection = window.getSelection();
        selection.selectAllChildren(code);
        copy.textContent = 'Selected · copy manually';
      }
      clearTimeout(timer);
      timer = setTimeout(() => { copy.textContent = 'Copy'; }, 2400);
    });
  }

  // Keep the complete, linkable articles in the document for small screens and print.
  const findings = find('.findings');
  const articles = [...findings.querySelectorAll('article')];
  const index = document.createElement('div');
  index.className = 'result-index';
  const expand = document.createElement('button');
  expand.textContent = 'Show all results';
  expand.className = 'expand';
  const choices = articles.map((article, i) => {
    const choice = document.createElement('button');
    choice.textContent = article.querySelector('h3').textContent;
    article.id = 'finding-' + (i + 1);
    choice.setAttribute('aria-controls', article.id);
    choice.addEventListener('click', () => select(i));
    index.append(choice);
    return choice;
  });
  function select(active) {
    articles.forEach((article, i) => {
      article.classList.toggle('selected', i === active);
      choices[i].setAttribute('aria-pressed', String(i === active));
    });
  }
  select(0);
  function changeView(all) {
    findings.classList.toggle('all', all);
    expand.textContent = all ? 'Browse one at a time' : 'Show all results';
  }
  expand.addEventListener('click', () => changeView(!findings.classList.contains('all')));
  findings.prepend(expand, index);
  findings.classList.add('browse');
  function followFinding() {
    const target = articles.findIndex(article => '#' + article.id === location.hash);
    if (target >= 0) {
      select(target);
      articles[target].scrollIntoView();
    }
  }
  addEventListener('hashchange', followFinding);
  followFinding();

  const example = find('.lawyers');
  const choicesBar = example.querySelector('.reading-choice');
  choicesBar.hidden = false;
  for (const button of choicesBar.querySelectorAll('button')) {
    button.addEventListener('click', () => {
      const reading = button.dataset.reading;
      example.dataset.reading = reading;
      for (const option of choicesBar.children) option.setAttribute('aria-pressed', String(option === button));
      for (const word of example.querySelectorAll('.opinion span')) {
        word.hidden = reading !== 'both' && !word.classList.contains(reading);
      }
    });
  }

  // Both proofs use the same number of readings. Sample the original twelve
  // curves at even intervals, keeping each endpoint paired with its curve.
  const fans = [...document.querySelectorAll('.many')].map(figure => {
    const separate = !!figure.querySelector('[data-draw="ceiling"]');
    const caption = figure.querySelector('figcaption');
    const paths = [...figure.querySelectorAll('path[stroke]:not(.square)')];
    const marks = figure.querySelectorAll('.square');
    const slider = document.createElement('input');
    slider.type = 'range';
    slider.min = '2';
    slider.max = String(paths.length);
    slider.setAttribute('aria-label', separate ? 'Readings of one case' : 'Readings that agree on the plaintiff’s facts');
    slider.addEventListener('input', () => showReadings(slider.valueAsNumber));
    caption.after(slider);
    return { caption, paths, marks, slider, separate };
  });
  function showReadings(n) {
    for (const {caption, paths, marks, slider, separate} of fans) {
      const visible = new Set(Array.from({length: n}, (_, i) => Math.round(i * (paths.length - 1) / (n - 1))));
      paths.forEach((line, i) => {
        const display = visible.has(i) ? '' : 'none';
        line.style.display = display;
        if (separate) marks[i].style.display = display;
      });
      slider.value = String(n);
      caption.firstElementChild.textContent = n + ' readings';
      if (separate) caption.lastElementChild.textContent = n + ' facts';
      slider.setAttribute('aria-valuetext', n + ' readings, ' + caption.lastElementChild.textContent);
    }
  }
  showReadings(fans[0].paths.length);

  const chart = find('.reader-chart');
  if ('IntersectionObserver' in window) {
    const reveal = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) {
        chart.classList.add('revealed');
        reveal.disconnect();
      }
    });
    reveal.observe(chart);
  }

  function track() {
    const headerHeight = find('header').offsetHeight;
    const threshold = headerHeight + (innerHeight - headerHeight) / 4;
    const atEnd = scrollY + innerHeight >= document.documentElement.scrollHeight - 1;
    const current = atEnd ? sections.length - 1 :
      sections.findLastIndex(section => section.getBoundingClientRect().top <= threshold);
    links.forEach((link, i) => {
      if (current === i) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  addEventListener('scroll', track, { passive: true });
  addEventListener('resize', track);
  addEventListener('load', track);
  track();
})();
