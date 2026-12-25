// The document and its links work without this enhancement.
(() => {
  const find = selector => document.querySelector(selector);
  const dialog = find('dialog');
  const input = dialog.querySelector('input');
  const list = find('#destinations');
  const links = [...document.querySelectorAll('header nav a')];
  const sections = links.map(link => find(link.hash));
  const jump = find('#jump');
  if (/Mac/.test(navigator.platform)) jump.textContent = '⌘ K';

  function filter() {
    const query = input.value.trim().toLowerCase();
    for (const link of list.children) link.hidden = !link.textContent.toLowerCase().includes(query);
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
      link.textContent = section ? section.textContent.slice(3) + ' · ' : '';
      link.textContent += target.querySelector('h2')?.textContent || (id === 'top' ? 'SeldenLean' : 'Contact and credits');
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
    for (const trigger of [jump, find('#menu')]) {
      trigger.addEventListener('click', openMenu);
      trigger.hidden = false;
    }
    document.addEventListener('keydown', event => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        if (dialog.open) dialog.close();
        else openMenu();
      }
    });
    document.documentElement.classList.add('has-menu');
  }

  const reset = find('#reset');
  if (find('#cases button')) {
    reset.hidden = false;
    reset.addEventListener('click', () => {
      for (const button of document.querySelectorAll('#cases .aside button')) button.click();
    });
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
    const refs = document.createElement('code');
    refs.textContent = [...article.querySelectorAll('code')].filter(el => el.closest('.refs')).map(el => el.textContent).join(' · ');
    choice.textContent = article.querySelector('h3').textContent;
    choice.append(refs);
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

  const progress = find('#progress');
  function track() {
    const range = document.documentElement.scrollHeight - innerHeight;
    const current = sections.findLastIndex(section => section.getBoundingClientRect().top <= 90);
    links.forEach((link, i) => {
      if (current === i) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    progress.style.transform = 'scaleX(' + (range > 0 ? scrollY / range : 0) + ')';
  }
  addEventListener('scroll', track, { passive: true });
  addEventListener('resize', track);
  addEventListener('load', track);
  track();
})();
