(() => {
  const root = document.querySelector('[data-site-search]');
  if (!root) return;
  const form = root.querySelector('form');
  const query = root.querySelector('input');
  const clear = root.querySelector('[data-site-search-clear]');
  const choices = [...root.querySelectorAll('[data-search-kind]')];
  if (!form || !query || !clear || !choices.length) return;
  const status = root.querySelector('.search-status');
  const results = root.querySelector('.search-results');
  const more = root.querySelector('.search-more');
  const retry = root.querySelector('.search-retry');
  const labels = {reader: '双语精读', note: '技术手记', term: '词表'};
  const take = 10;
  const normalize = value => value.normalize('NFKC').toLowerCase()
    .replace(/[\u2010-\u2015]/g, '-')
    .trim().replace(/\s+/g, ' ');
  // Compact only inside a metadata field; keep the original token matching.
  const compactMixed = value => value
    .replace(/([a-z0-9]) (?=\p{Script=Han})/gu, '$1')
    .replace(/(\p{Script=Han}) (?=[a-z0-9])/gu, '$1');
  let index = null, loading = false, failed = false, visible = take, composing = false;
  let kind = '';

  function selectKind(value) {
    kind = Object.hasOwn(labels, value) ? value : '';
    choices.forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.searchKind === kind));
    });
  }

  function urlState() {
    const p = new URL(location.href).searchParams;
    query.value = (p.get('q') || '').slice(0, 120);
    selectKind(p.get('kind'));
  }
  function save() {
    const url = new URL(location.href);
    if (query.value.trim()) url.searchParams.set('q', query.value.trim());
    else url.searchParams.delete('q');
    if (kind) url.searchParams.set('kind', kind);
    else url.searchParams.delete('kind');
    history.replaceState(null, '', url);
  }
  async function load() {
    if (loading || index || failed) return;
    loading = true;
    status.textContent = '正在加载搜索目录…';
    try {
      const response = await fetch(root.dataset.index, {mode: 'same-origin'});
      if (!response.ok) throw Error('Could not load catalog');
      const data = await response.json();
      const paths = new Set();
      if (data.version !== 1 || !Array.isArray(data.rows) || data.rows.length !== Number(root.dataset.count)) {
        throw Error('Invalid catalog');
      }
      index = data.rows.map(row => {
        if (!row || !Object.hasOwn(labels, row.kind) || !['path','title','detail','summary','keywords']
          .every(k => typeof row[k] === 'string') || !/^(?:readers\/|terms\/|\d{4}\/\d{2}\/\d{2}\/)[\w%./()-]+\/$/.test(row.path)
          || row.path.includes('..') || paths.has(row.path)) throw Error('Invalid row');
        paths.add(row.path);
        const fields = [row.title, row.detail, row.summary, row.keywords].map(normalize);
        const compactFields = fields.map(compactMixed);
        return {...row, matchTitle: fields.slice(0, 2).join(' '),
          matchCompactTitle: compactFields.slice(0, 2).join(' '),
          matchAll: fields.join(' '), matchCompact: compactFields.join(' ')};
      });
    } catch (_) {
      failed = true;
    } finally {
      loading = false;
      draw();
    }
  }
  function renderRow(row) {
    const item = document.createElement('li');
    const link = document.createElement('a');
    const badge = document.createElement('small');
    const title = document.createElement('strong');
    const text = document.createElement('p');
    badge.textContent = labels[row.kind] + (row.detail ? ' · ' + row.detail : '');
    title.textContent = row.title;
    text.textContent = row.summary;
    link.href = new URL('../' + row.path, document.baseURI).href;
    link.append(badge, title, text);
    item.append(link);
    return item;
  }
  function draw({append = false} = {}) {
    const q = normalize(query.value);
    clear.hidden = !query.value;
    const parts = q.split(' ').filter(Boolean);
    if (!append) results.replaceChildren();
    more.hidden = true;
    retry.hidden = true;
    if (!q && !kind) {
      status.textContent = '输入关键词，或先选一种内容。';
      return;
    }
    if (failed) {
      status.textContent = '搜索目录没有载入。可重试，或直接浏览下方目录。';
      retry.hidden = false;
      return;
    }
    if (!index) {
      void load();
      return;
    }
    const matches = index.filter(row => (!kind || row.kind === kind)
      && parts.every(part => row.matchAll.includes(part) || row.matchCompact.includes(part)));
    if (q) {
      const compactQuery = compactMixed(q);
      const titleMatch = row => Number(row.matchTitle.includes(q) || row.matchCompactTitle.includes(compactQuery));
      matches.sort((a, b) => titleMatch(b) - titleMatch(a));
    }
    const displayed = Math.min(matches.length, visible);
    status.textContent = matches.length
      ? '找到 ' + matches.length + ' 项，显示 ' + displayed + ' 项。'
      : '没找到匹配。可换一个词，或试试英文名称。';
    const next = matches.slice(append ? results.children.length : 0, displayed).map(renderRow);
    results.append(...next);
    if (append && next.length) next[0].querySelector('a').focus();
    more.hidden = displayed >= matches.length;
  }
  function refresh() { visible = take; save(); draw(); }
  form.addEventListener('submit', event => { event.preventDefault(); refresh(); });
  clear.addEventListener('click', () => {
    query.value = '';
    query.focus();
    refresh();
  });
  query.addEventListener('compositionstart', () => { composing = true; });
  query.addEventListener('compositionend', () => { composing = false; refresh(); });
  query.addEventListener('input', event => { if (!composing && !event.isComposing) refresh(); });
  choices.forEach(button => button.addEventListener('click', () => {
    if (kind === button.dataset.searchKind) return;
    selectKind(button.dataset.searchKind);
    refresh();
  }));
  more.addEventListener('click', () => { visible += take; draw({append: true}); });
  retry.addEventListener('click', () => { failed = false; draw(); });
  window.addEventListener('popstate', () => { visible = take; urlState(); draw(); });
  urlState();
  draw();
  form.hidden = false;
})();
