"""Curated reading paths; independent of synchronized source content."""
import json
import re
from datetime import date

from .config import CONTENT, TEMPLATES
from .template import Templates
from .utils import esc, txt

SOURCE = CONTENT / 'reader_journeys.json'
T = Templates(TEMPLATES / 'partials')
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
ISO = re.compile(r'\d{4}-\d{2}-\d{2}')


def load_journeys(slugs):
    def require(condition, where):
        if not condition:
            raise SystemExit(f'{SOURCE.name}: {where}')

    data = json.loads(SOURCE.read_text(encoding='utf-8'))
    require(isinstance(data, dict) and all(isinstance(data.get(k), t) for k, t in
            [('journeys', list), ('related', dict), ('updates', dict)]), '无效的顶层结构')
    seen = set()

    def steps(items, label, *, origin=None):
        require(isinstance(items, list) and 1 <= len(items) <= 3, f'{label}：需要 1–3 个链接')
        used = set()
        for item in items:
            require(isinstance(item, dict), f'{label}：链接必须是对象')
            slug = item.get('reader')
            require(isinstance(slug, str) and slug in slugs and slug not in used and slug != origin,
                    f'{label}：未知、重复或指向本身的篇目 {slug}')
            used.add(slug)
            require(isinstance(item.get('label'), str) and item['label'].strip(),
                    f'{label}：缺少阅读目的')
            anchor = item.get('anchor', '')
            require(isinstance(anchor, str) and (not anchor or SLUG.fullmatch(anchor)),
                    f'{label}：无效章节锚点')
    for item in data['journeys']:
        require(isinstance(item, dict) and all(isinstance(item.get(k), str) and item[k].strip()
                                              for k in ('id', 'title', 'desc')), '无效的阅读路线')
        ident = item['id']
        require(SLUG.fullmatch(ident) and ident not in seen, f'路线 ID 无效或重复：{ident}')
        seen.add(ident)
        steps(item.get('steps'), ident)
    for slug, items in data['related'].items():
        require(slug in slugs, f'未知接读起点：{slug}')
        steps(items, slug, origin=slug)
    for slug, item in data['updates'].items():
        require(slug in slugs and isinstance(item, dict), f'未知或无效的本站更新：{slug}')
        day, label = item.get('date'), item.get('label')
        require(isinstance(day, str) and ISO.fullmatch(day), f'本站更新日期无效：{slug}')
        try:
            date.fromisoformat(day)
        except ValueError:
            require(False, f'本站更新日期无效：{slug}')
        require(isinstance(label, str) and label.strip(), f'本站更新说明缺失：{slug}')
    return data


def reader_href(root, step):
    anchor = step.get('anchor', '')
    return f"{root}readers/{step['reader']}/" + (f'#{anchor}' if anchor else '')


def render_start(data, readers, root):
    cards = []
    for item in data['journeys']:
        steps = ''.join(T.render('journey-step.html', {
            'href': esc(reader_href(root, step)), 'label': txt(step['label']),
            'title': txt(readers[step['reader']]['title_zh']),
            'tracking': (f' data-route-start="{esc(item["id"])}"'
                         f' data-route-next="{esc(reader_href(root, item["steps"][1]))}"')
                        if index == 0 and len(item['steps']) > 1 else '',
        }) for index, step in enumerate(item['steps']))
        cards.append(T.render('journey-card.html', {
            'id': esc(item['id']), 'title': txt(item['title']), 'desc': txt(item['desc']), 'steps': steps,
        }))
    return T.render('journeys.html', {'cards': ''.join(cards), 'search': esc(root + 'search/')})


def render_recent(data, readers, root, notes, limit=3):
    updates = dict(data['updates'])
    for slug, note in notes.items():
        if note.get('updated', '') > updates.get(slug, {}).get('date', ''):
            updates[slug] = {'date': note['updated'], 'label': '更新读后笔记'}
    latest = sorted(updates.items(), key=lambda entry: entry[1]['date'], reverse=True)[:limit]
    rows = ''.join(T.render('journey-recent-row.html', {
        'href': esc(reader_href(root, {'reader': slug})), 'title': txt(readers[slug]['title_zh']),
        'date': esc(item['date']), 'label': txt(item['label']),
    }) for slug, item in latest)
    return T.render('journey-recent.html', {'rows': rows}) if rows else ''


def render_followup(data, slug, titles):
    # An explicit override wins; otherwise use the next step of a curated route.
    steps = data['related'].get(slug)
    if steps is None:
        steps = [b for route in data['journeys'] for a, b in zip(route['steps'], route['steps'][1:])
                 if a['reader'] == slug][:2]
    rows = ''.join(T.render('journey-step.html', {
        'href': esc(reader_href('../../', s)), 'label': txt(s['label']), 'title': txt(titles[s['reader']]),
        'tracking': ' data-route-followup',
    }) for s in steps)
    return T.render('journey-followup.html', {'steps': rows}) if rows else ''


def render_chapter_followups(data, slug, titles):
    """Offer the route's second step immediately after its anchored first chapter."""
    by_anchor = {}
    for route in data['journeys']:
        steps = route['steps']
        first = steps[0]
        anchor = first.get('anchor')
        if len(steps) < 2 or first['reader'] != slug or not anchor:
            continue
        next_step = steps[1]
        href = reader_href('../../', next_step)
        by_anchor.setdefault(anchor, {})[href] = T.render('journey-step.html', {
            'href': esc(href), 'label': txt(next_step['label']),
            'title': txt(titles[next_step['reader']]), 'tracking': ' data-route-followup',
        })
    return {anchor: T.render('journey-chapter-next.html', {'steps': ''.join(rows.values())})
            for anchor, rows in by_anchor.items()}
