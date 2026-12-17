/* Local, progressively enhanced search for the glossary. */
(function () {
  'use strict';

  var root = document.querySelector('[data-glossary]');
  if (!root) return;
  var tools = root.querySelector('[data-glossary-tools]');
  var input = root.querySelector('#glossary-query');
  var browse = root.querySelector('[data-glossary-browse]');
  var results = root.querySelector('[data-glossary-matches]');
  var catalog = root.querySelector('[data-glossary-catalog]');
  var staticPager = root.querySelector('[data-glossary-static]');
  var topicSelect = root.querySelector('[data-glossary-select]');
  if (!catalog || !staticPager || !topicSelect) return;
  var status = root.querySelector('[data-glossary-status]');
  var heading = root.querySelector('[data-glossary-label]');
  var empty = root.querySelector('[data-glossary-empty]');
  var clear = root.querySelector('[data-glossary-clear]');
  var reset = root.querySelector('[data-glossary-reset]');
  var pager = root.querySelector('[data-glossary-pagination]');
  var previous = root.querySelector('[data-glossary-prev]');
  var next = root.querySelector('[data-glossary-next]');
  var pageLabel = root.querySelector('[data-glossary-page]');
  var buttons = Array.from(root.querySelectorAll('[data-term-filter]'));
  var groups = Array.from(catalog.content.cloneNode(true).querySelectorAll('[data-family]'));
  var saved = history.state && history.state.glossary;
  var active = saved && buttons.some(function (b) { return b.dataset.termFilter === saved.family; }) ? saved.family : '';
  var page = saved && Number.isSafeInteger(saved.page) && saved.page > 0 ? saved.page : Number(root.dataset.initialPage);
  var pageSize = Number(root.dataset.pageSize);
  var composing = false;
  if (saved && typeof saved.query === 'string') input.value = saved.query.slice(0, 100);

  function normalize(value) {
    return value.normalize('NFKC').toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
      .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  }

  function compact(value) { return value.replace(/ /g, ''); }

  // Small edit distance on Latin title words only. Adjacent swaps count as one edit.
  function distance(a, b) {
    if (Math.abs(a.length - b.length) > 2) return 3;
    var rows = [Array.from({length: b.length + 1}, function (_, i) { return i; })];
    for (var i = 1; i <= a.length; i++) {
      var row = [i];
      for (var j = 1; j <= b.length; j++) {
        row[j] = Math.min(rows[i - 1][j] + 1, row[j - 1] + 1,
          rows[i - 1][j - 1] + Number(a[i - 1] !== b[j - 1]));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
          row[j] = Math.min(row[j], rows[i - 2][j - 2] + 1);
        }
      }
      rows.push(row);
    }
    return rows[a.length][b.length];
  }

  function chineseNear(query, title) {
    if (!/^\p{Script=Han}{3,}$/u.test(query)) return false;
    var a = Array.from(query);
    var b = Array.from(title);
    for (var i = 0; i <= b.length - a.length; i++) {
      if (a[0] !== b[i]) continue;
      var k = i;
      for (var j = 0; j < a.length && k < b.length; k++) {
        if (a[j] === b[k]) j++;
        if (j === a.length && k - i + 1 <= a.length + 2) return true;
        if (k - i + 1 >= a.length + 2) break;
      }
    }
    return false;
  }

  var records = groups.flatMap(function (group) {
    return Array.from(group.querySelectorAll('.term-row')).map(function (node) {
      var en = normalize(node.querySelector('.term-en').textContent);
      var zh = compact(normalize(node.querySelector('.term-zh').textContent));
      var brief = normalize(node.querySelector('.term-line').textContent);
      return {node: node, family: group.dataset.family, en: compact(en), zh: zh,
        words: en.split(' '), brief: compact(brief)};
    });
  });

  function match(record, token) {
    if (record.en === token || record.zh === token || record.words.includes(token)) return 100;
    if (record.en.startsWith(token) || record.zh.startsWith(token)) return 85;
    if (record.en.includes(token) || record.zh.includes(token)) return 75;
    if (record.brief.includes(token)) return 58;
    if (chineseNear(token, record.zh)) return 49;
    if (/^[a-z0-9]{4,24}$/.test(token)) {
      var nearest = Math.min.apply(null, record.words.map(function (word) { return distance(token, word); }));
      if (nearest <= (token.length >= 8 ? 2 : 1)) return 46 - nearest * 5;
    }
    return 0;
  }

  function rank(record, query) {
    var joined = compact(query);
    var whole = match(record, joined);
    if (record.en === joined || record.zh === joined) return 300;
    var tokens = query.split(' ');
    if (tokens.length === 1) return whole;
    var parts = tokens.map(function (token) { return match(record, token); });
    return Math.max(whole, parts.every(Boolean) ?
      parts.reduce(function (sum, n) { return sum + n; }, 0) / parts.length : 0);
  }

  function draw() {
    var query = normalize(input.value);
    clear.hidden = !input.value;
    buttons.forEach(function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.termFilter === active));
    });

    topicSelect.value = active;

    var found = records.filter(function (record) { return !active || active === record.family; });
    if (query) {
      found = found.map(function (record) { return {record: record, score: rank(record, query)}; })
        .filter(function (item) { return item.score > 0; })
        .sort(function (a, b) { return b.score - a.score; })
        .map(function (item) { return item.record; });
    }

    var total = found.length;
    var pages = Math.max(1, Math.ceil(total / pageSize));
    page = Math.min(page, pages);
    var start = (page - 1) * pageSize;
    var visible = found.slice(start, start + pageSize);
    browse.hidden = Boolean(query);
    results.hidden = !query || !total;
    results.replaceChildren();

    if (query) {
      var fragment = document.createDocumentFragment();
      visible.forEach(function (record) {
        var card = record.node.cloneNode(true);
        card.hidden = false;
        fragment.appendChild(card);
      });
      results.appendChild(fragment);
    } else {
      var visibleGroups = new Map();
      visible.forEach(function (record) {
        if (!visibleGroups.has(record.family)) visibleGroups.set(record.family, []);
        visibleGroups.get(record.family).push(record.node);
      });
      var fragment = document.createDocumentFragment();
      groups.forEach(function (group) {
        var cards = visibleGroups.get(group.dataset.family);
        if (!cards) return;
        var section = group.cloneNode(true);
        var grid = section.querySelector('.term-list');
        var fullCount = grid.childElementCount;
        grid.replaceChildren.apply(grid, cards.map(function (card) { return card.cloneNode(true); }));
        section.querySelector('.glossary-family-count').textContent =
          cards.length + (cards.length < fullCount ? ' / ' + fullCount : '') + ' 个词';
        fragment.appendChild(section);
      });
      browse.replaceChildren(fragment);
    }

    var label = query ? '搜索结果' : (active ? '主题词条' : '按主题浏览');
    var message = pages > 1 ? (start + 1) + '–' + (start + visible.length) + ' / ' + total + ' 个词' :
      (query ? '找到 ' : '') + total + ' 个词';
    if (heading.textContent !== label) heading.textContent = label;
    if (status.textContent !== message) status.textContent = message;
    empty.hidden = !query || total > 0;
    pager.hidden = pages < 2;
    previous.disabled = page === 1;
    next.disabled = page === pages;
    pageLabel.textContent = '第 ' + page + ' / ' + pages + ' 页';
    try {
      history.replaceState(Object.assign({}, history.state, {
        glossary: {family: active, page: page, query: input.value}
      }), '');
    } catch (_) { /* The controls still work if the browser disallows history writes. */ }
  }

  function resetPage() { page = 1; draw(); }

  input.addEventListener('input', function (event) { if (!composing && !event.isComposing) resetPage(); });
  input.addEventListener('compositionstart', function () { composing = true; });
  input.addEventListener('compositionend', function () { composing = false; resetPage(); });
  input.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && !event.isComposing && !composing && input.value) {
      event.preventDefault();
      input.value = '';
      resetPage();
    }
  });
  function clearQuery() { input.value = ''; resetPage(); input.focus(); }
  clear.addEventListener('click', clearQuery);
  reset.addEventListener('click', function () { active = ''; clearQuery(); });
  buttons.forEach(function (button) {
    button.addEventListener('click', function () { active = button.dataset.termFilter; resetPage(); });
  });
  topicSelect.addEventListener('change', function () { active = topicSelect.value; resetPage(); });
  function turnPage(delta) {
    page += delta;
    draw();
    heading.focus({preventScroll: true});
    heading.scrollIntoView({block: 'start', behavior: 'instant'});
  }
  previous.addEventListener('click', function () { turnPage(-1); });
  next.addEventListener('click', function () { turnPage(1); });
  draw();
  staticPager.hidden = true;
  tools.hidden = false;
})();
