/* Local, progressively enhanced search for the glossary. */
(function () {
  'use strict';

  var root = document.querySelector('[data-glossary]');
  if (!root) return;
  var tools = root.querySelector('[data-glossary-tools]');
  var input = root.querySelector('#glossary-query');
  var browse = root.querySelector('[data-glossary-browse]');
  var results = root.querySelector('[data-glossary-matches]');
  var rowTemplate = root.querySelector('[data-glossary-row]');
  var familyTemplate = root.querySelector('[data-glossary-family]');
  var failure = root.querySelector('[data-glossary-error]');
  var retry = root.querySelector('[data-glossary-retry]');
  var indexUrl = root.dataset.index;
  var staticPager = root.querySelector('[data-glossary-static]');
  var topicToggle = root.querySelector('[data-glossary-toggle]');
  var topicCurrent = root.querySelector('[data-glossary-current]');
  var topicChoices = root.querySelector('#glossary-topic-choices');
  if (!indexUrl || !rowTemplate || !familyTemplate || !staticPager ||
      !topicToggle || !topicCurrent || !topicChoices || !window.fetch) return;
  var compactTopics = window.matchMedia('(max-width: 550px)');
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
  var records = null;
  var families = null;
  var loading = false;
  var loadFailed = false;
  var initialBrowse = Array.from(browse.childNodes);
  var enhancedBrowse = false;
  var initialRange = status.textContent;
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

  function buildRecord(term, family) {
    var en = normalize(term.term);
    return {term: term, family: family, en: compact(en), zh: compact(normalize(term.zh)),
      words: en.split(' '), brief: compact(normalize(term.one_line))};
  }

  function loadIndex() {
    if (loading || records || loadFailed) return;
    loading = true;
    fetch(indexUrl, {mode: 'same-origin', credentials: 'same-origin'})
      .then(function (response) {
        if (!response.ok) throw new Error('Glossary index is unavailable');
        return response.json();
      })
      .then(function (data) {
        if (data.version !== 1 || !Array.isArray(data.families)) throw new Error('Invalid glossary index');
        var next = data.families.flatMap(function (family) {
          return family.terms.map(function (term) { return buildRecord(term, family); });
        });
        records = next;
        families = data.families;
      })
      .catch(function () { loadFailed = true; })
      .finally(function () { loading = false; draw(); });
  }

  function makeCard(record) {
    var term = record.term;
    var card = rowTemplate.content.firstElementChild.cloneNode(true);
    card.href = new URL('../terms/' + encodeURIComponent(term.slug) + '/',
      new URL(indexUrl, document.baseURI)).href;
    card.querySelector('.glossary-card-family').textContent = record.family.name;
    card.querySelector('.term-zh').textContent = term.zh;
    card.querySelector('.term-en').textContent = term.term;
    card.querySelector('.term-line').textContent = term.one_line;
    return card;
  }

  function saveState() {
    try {
      history.replaceState(Object.assign({}, history.state, {
        glossary: {family: active, page: page, query: input.value}
      }), '');
    } catch (_) { /* The controls still work if the browser disallows history writes. */ }
  }

  function showStatic(message) {
    if (enhancedBrowse) {
      browse.replaceChildren.apply(browse, initialBrowse);
      enhancedBrowse = false;
    }
    browse.hidden = false;
    results.hidden = true;
    empty.hidden = true;
    pager.hidden = true;
    staticPager.hidden = false;
    heading.textContent = '按主题浏览';
    status.textContent = message;
  }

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
      var selected = button.dataset.termFilter === active;
      button.setAttribute('aria-pressed', String(selected));
      if (selected) topicCurrent.textContent = button.firstElementChild.textContent;
    });

    failure.hidden = true;
    if (!active && !query) {
      showStatic(initialRange);
      page = Number(root.dataset.initialPage);
      saveState();
      return;
    }
    if (!records) {
      showStatic(loadFailed ? '搜索暂不可用，可继续浏览' : '正在加载搜索索引');
      failure.hidden = !loadFailed;
      saveState();
      loadIndex();
      return;
    }
    staticPager.hidden = true;
    var found = records.filter(function (record) { return !active || active === record.family.id; });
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
        fragment.appendChild(makeCard(record));
      });
      results.appendChild(fragment);
    } else {
      var visibleGroups = new Map();
      visible.forEach(function (record) {
        var id = record.family.id;
        if (!visibleGroups.has(id)) visibleGroups.set(id, []);
        visibleGroups.get(id).push(record);
      });
      var fragment = document.createDocumentFragment();
      families.forEach(function (family) {
        var cards = visibleGroups.get(family.id);
        if (!cards) return;
        var section = familyTemplate.content.firstElementChild.cloneNode(true);
        section.dataset.family = family.id;
        section.querySelector('h3').textContent = family.name;
        section.querySelector('.term-blurb').textContent = family.blurb;
        section.querySelector('.term-list').append.apply(section.querySelector('.term-list'), cards.map(makeCard));
        var fullCount = family.terms.length;
        section.querySelector('.glossary-family-count').textContent =
          cards.length + (cards.length < fullCount ? ' / ' + fullCount : '') + ' 个词';
        fragment.appendChild(section);
      });
      enhancedBrowse = true;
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
    saveState();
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
  function setTopics(open) { topicToggle.setAttribute('aria-expanded', String(open)); }
  function closeTopics() {
    setTopics(false);
    topicToggle.focus({preventScroll: true});
  }
  topicToggle.addEventListener('click', function () {
    setTopics(topicToggle.getAttribute('aria-expanded') !== 'true');
  });
  topicChoices.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && compactTopics.matches) {
      event.preventDefault();
      closeTopics();
    }
  });
  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      active = button.dataset.termFilter;
      resetPage();
      if (compactTopics.matches) closeTopics();
    });
  });
  function turnPage(delta) {
    page += delta;
    draw();
    heading.focus({preventScroll: true});
    heading.scrollIntoView({block: 'start', behavior: 'instant'});
  }
  previous.addEventListener('click', function () { turnPage(-1); });
  next.addEventListener('click', function () { turnPage(1); });
  retry.addEventListener('click', function () {
    loadFailed = false;
    draw();
    input.focus();
  });
  draw();
  tools.hidden = false;
})();
