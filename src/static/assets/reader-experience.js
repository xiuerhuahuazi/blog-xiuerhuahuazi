(() => {
  const main = document.querySelector('main#top');
  const feedback = main?.querySelector('[data-reader-feedback]');
  const canonical = document.querySelector('link[rel="canonical"]')?.href;
  if (!main || !feedback || !canonical) return;
  const headings = [...main.querySelectorAll('.sec[id] > .sec-head')];
  if (!headings.length) return;
  const sections = new Map(headings.map(heading => [heading.parentElement.id, heading]));
  const key = 'moonlit:resume:' + new URL(canonical).pathname;
  const sectionTitle = heading => heading.querySelector('.h-zh')?.textContent.trim()
    || heading.querySelector('h2')?.textContent.trim() || '';
  function get() {
    try { return localStorage.getItem(key); } catch (_) { return null; }
  }
  function put(id) {
    try { localStorage.setItem(key, id); } catch (_) { /* reading still works */ }
  }
  function forget() {
    try { localStorage.removeItem(key); } catch (_) { /* reading still works */ }
  }
  function chapterAtViewport() {
    const line = Math.min(innerHeight * .42, 300);
    let active = null;
    for (const [id, heading] of sections) {
      if (heading.getBoundingClientRect().top > line) break;
      active = id;
    }
    return active;
  }

  // Keep the server-rendered article-level draft as the no-JS fallback.
  // Section links contain only a canonical URL and a build-time title.
  function issueFor(id) {
    const issue = new URL(feedback.href);
    const sectionUrl = new URL(canonical);
    sectionUrl.hash = id;
    issue.searchParams.set('body',
      '章节：' + sectionUrl.href + '\n标题：' + sectionTitle(sections.get(id))
      + '\n\n问题（译文 / 链接 / 其他）：\n\n原句或位置：\n\n建议（可选）：\n');
    return issue.href;
  }
  for (const [id, heading] of sections) {
    const link = document.createElement('a');
    link.className = 'reader-chapter-feedback';
    link.href = issueFor(id);
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = '本节纠错';
    link.setAttribute('aria-label', '本节纠错：' + sectionTitle(heading) + '（另开 GitHub）');
    heading.append(link);
  }

  let armedUntil = 0;
  const arm = () => { armedUntil = performance.now() + 1400; };
  let prompt = null;
  const saved = get();
  const hero = main.querySelector('.hero');
  // An explicitly shared fragment or browser-native history position wins.
  if (saved && sections.has(saved) && !location.hash && hero) {
    prompt = document.createElement('aside');
    prompt.className = 'reader-resume';
    prompt.setAttribute('aria-label', '继续阅读');
    const go = document.createElement('a');
    go.href = '#' + saved;
    go.textContent = '继续阅读：' + sectionTitle(sections.get(saved));
    const clear = document.createElement('button');
    clear.type = 'button';
    clear.textContent = '清除记录';
    go.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      put(saved);
      prompt.hidden = true;
      const h = sections.get(saved).querySelector('h2');
      if (h) { h.tabIndex = -1; h.focus({preventScroll: true}); }
    });
    clear.addEventListener('click', () => {
      forget();
      prompt.hidden = true;
      const h = hero.querySelector('h1');
      if (h) { h.tabIndex = -1; h.focus({preventScroll: true}); }
    });
    prompt.append(go, clear);
    const hint = document.createElement('small');
    hint.textContent = '只保存在这个浏览器';
    prompt.append(hint);
    hero.after(prompt);
    addEventListener('hashchange', () => { if (location.hash) prompt.hidden = true; });
  }
  addEventListener('wheel', arm, {passive: true});
  addEventListener('touchmove', arm, {passive: true});
  document.addEventListener('keydown', event => {
    if (!event.defaultPrevented && !event.target.closest?.('button,a,input,select,textarea,[contenteditable]')
        && ['PageUp','PageDown','ArrowUp','ArrowDown','Home','End',' '].includes(event.key)) arm();
  });
  let timer;
  let last = saved;
  addEventListener('scroll', () => {
    if (performance.now() >= armedUntil) return;
    clearTimeout(timer);
    timer = setTimeout(() => {
      const active = chapterAtViewport();
      if (!active || active === last) return;
      last = active;
      put(active);
    }, 120);
  }, {passive: true});

  // A deliberate TOC selection is progress, but opening a shared URL is not.
  document.querySelector('.toc-panel')?.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const id = event.target.closest('a[href^="#"]')?.getAttribute('href')?.slice(1);
    if (sections.has(id)) {
      last = id;
      put(id);
    } else if (id && document.getElementById(id)?.closest('.sec')) {
      const chapter = document.getElementById(id).closest('.sec').id;
      if (sections.has(chapter)) { last = chapter; put(chapter); }
    }
  });
})();
