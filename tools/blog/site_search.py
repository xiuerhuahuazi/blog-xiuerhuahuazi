"""Small metadata directory for the dedicated search page (not a full-text index)."""
import json
from urllib.parse import quote

PATH = 'assets/site-search-index.json'


def build_index(readers, posts, terms, families):
    rows = []
    def add(kind, path, title, detail, summary, keywords=''):
        rows.append({'kind': kind, 'path': quote(path, safe='/'), 'title': title,
                     'detail': detail, 'summary': summary, 'keywords': keywords})
    for r in readers:
        add('reader', 'readers/' + r['slug'] + '/', r['title_zh'],
            r['title_en'], r['blurb'], r['category'])
    for p in posts:
        add('note', p['path'] + '/', p['title'], ' · '.join(p.get('tags', [])), p['description'])
    for t in terms:
        add('term', 'terms/' + t['slug'] + '/', f"{t['zh']} · {t['term']}",
            families[t['family']], t['one_line'])
    return json.dumps({'version': 1, 'rows': rows}, ensure_ascii=False, separators=(',', ':'))
