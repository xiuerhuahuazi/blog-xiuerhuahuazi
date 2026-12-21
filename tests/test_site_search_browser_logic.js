/* Executes the production script against a small DOM and a generated index. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const rootDir = process.argv[2];
const source = fs.readFileSync(rootDir + '/src/static/assets/site-search.js', 'utf8');
const catalog = JSON.parse(fs.readFileSync(0, 'utf8'));
class Element {
  constructor() { this.value = ''; this.children = []; this.handlers = {}; this.attrs = {}; this.hidden = true; }
  addEventListener(type, fn) { this.handlers[type] = fn; }
  replaceChildren() { this.children = []; }
  append(...children) { this.children.push(...children); }
  querySelector(name) { return this.children.find(node => node.tag === name); }
  setAttribute(key,val) { this.attrs[key]=val; }
  focus() {}
}
const selectors = ['form', 'input', '[data-site-search-clear]', '.search-status', '.search-results', '.search-more', '.search-retry'];
const nodes = Object.fromEntries(selectors.map(key => [key, new Element()]));
const url = 'https://example.test/blog-xiuerhuahuazi/search/';
const choices = ['', 'reader', 'note', 'term'].map(searchKind => Object.assign(new Element(), {dataset: {searchKind}}));
const expectSelection = kind => assert.deepEqual(choices.filter(b => b.attrs['aria-pressed'] === 'true').map(b => b.dataset.searchKind), [kind]);
let savedUrl;
let pop;
const init = (data, response, initial = url) => {
  const root = {dataset: {count: String(data.rows.length), index: '../assets/site-search-index.json'}, querySelector: s => nodes[s], querySelectorAll: () => choices};
  vm.runInNewContext(source, {
    document: {baseURI: url, querySelector: () => root, createElement: tag => Object.assign(new Element(), {tag})},
    history: {replaceState(_,__,href) { savedUrl=new URL(href); }}, location: {href: initial}, window: { addEventListener(_, fn) { pop=fn; } },
    URL, fetch: async () => response()
  });
};
const set = async (q, kind = 'term') => {
  nodes.input.value = q;
  choices.find(b => b.dataset.searchKind === kind).handlers.click();
  expectSelection(kind);
  nodes.input.handlers.input({});
  await new Promise(resolve => setImmediate(resolve));
  return nodes['.search-results'].children.map(li => li.querySelector('a').querySelector('strong').textContent);
};
(async () => {
  init(catalog, () => ({ok: true, json: async () => catalog}));
  for (const [typed, canonical, expected] of [
    ['Human-AI Co-Design', 'Human–AI Co-Design', /人机协同设计/],
    ['AI辅助设计', 'AI 辅助设计', /辅助设计/],
    ['TLA＋', 'TLA+', /TLA\+/],
    ['KPI', 'kpi', /关键绩效指标/]
  ]) {
    const found = await set(typed);
    assert.ok(found.some(title => expected.test(title)), typed);
    assert.deepEqual(found, await set(canonical));
  }
  assert.equal((await set('definitely_not_a_glossary_term')).length, 0);
  assert.equal((await set('Claude Code', 'reader')).length > 0, true);
  assert.equal(savedUrl.searchParams.get('kind'), 'reader');
  assert.equal(savedUrl.searchParams.get('q'), 'Claude Code');
  init(catalog, () => ({ok: true, json: async () => catalog}), url+'?kind=term&q=KPI');
  await new Promise(resolve => setImmediate(resolve));
  expectSelection('term');
  assert.equal(nodes.input.value, 'KPI');
  assert.equal(nodes['[data-site-search-clear]'].hidden, false);
  choices[1].handlers.click();
  pop();
  expectSelection('term');
  nodes['[data-site-search-clear]'].handlers.click();
  assert.equal(nodes.input.value, '');
  assert.equal(nodes['[data-site-search-clear]'].hidden, true);
  expectSelection('term');
  const synthetic = {version: 1, rows: [
    {kind: 'term', path: 'terms/a/', title: '协作', detail: 'Human AI', summary: '反馈', keywords: '演示'},
    {kind: 'term', path: 'terms/b/', title: 'AI 辅助反馈', detail: '', summary: '', keywords: ''}
  ]};
  init(synthetic, () => ({ok: true, json: async () => synthetic}));
  assert.deepEqual(await set('反馈 AI'), ['协作', 'AI 辅助反馈']);
  assert.deepEqual(await set('AI辅助反馈'), ['AI 辅助反馈']);
  assert.deepEqual(await set('HumanAI'), []);
  assert.deepEqual(await set('协作Human'), []);
  let attempts = 0;
  init(synthetic, () => (++attempts === 1 ? {ok: false} : {ok: true, json: async () => synthetic}));
  assert.deepEqual(await set('反馈'), []);
  assert.equal(nodes['.search-retry'].hidden, false);
  nodes['.search-retry'].handlers.click();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(nodes['.search-retry'].hidden, true);
  assert.equal(nodes['.search-results'].children.length, 2);
})().catch(error => { console.error(error); process.exitCode = 1; });
