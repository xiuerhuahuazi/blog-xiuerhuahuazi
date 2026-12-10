"""外链数据：src/content/links.json。

外链是主内容，不是可选项：文件缺失直接终止。每条校验 slug / title /
url / why；tags 与 added 可缺省，但出现时必须合法。排序按 added 倒序，
同日期保持文件顺序。
"""
import json
import re
from datetime import date
from urllib.parse import urlparse

from .config import CONTENT, ROOT

LINKS_PATH = CONTENT / "links.json"
REQUIRED = ("slug", "title", "url", "why")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def load_links():
    """读取并校验外链；出错时指出是哪条（slug）与哪个字段。"""
    path = LINKS_PATH
    if not path.is_file():
        raise SystemExit(f"找不到 {path.relative_to(ROOT)}：外链是主内容，先补上")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("links"), list):
        raise SystemExit(f'{path.relative_to(ROOT)}：结构必须是 {{"links": [...]}}')

    links, seen = [], set()
    for i, item in enumerate(data["links"], 1):
        if not isinstance(item, dict):
            raise SystemExit(f"{path.relative_to(ROOT)}：第 {i} 条外链不是对象")
        slug = item.get("slug")
        if not slug:
            raise SystemExit(f"{path.relative_to(ROOT)}：第 {i} 条外链缺少字段 slug")
        for key in REQUIRED[1:]:
            if not item.get(key):
                raise SystemExit(f"{path.relative_to(ROOT)}：外链 {slug!r} 缺少字段 {key}")
        if slug in seen:
            raise SystemExit(f"{path.relative_to(ROOT)}：外链 slug {slug!r} 重复")
        seen.add(slug)

        url = item["url"]
        parts = urlparse(url) if isinstance(url, str) else None
        if parts is None or parts.scheme not in ("http", "https") or not parts.netloc:
            raise SystemExit(
                f"{path.relative_to(ROOT)}：外链 {slug!r} 的字段 url "
                f"不是 http(s) 绝对地址：{url!r}")

        tags = item.get("tags")
        if tags is not None and not (isinstance(tags, list)
                                     and all(isinstance(t, str) for t in tags)):
            raise SystemExit(
                f"{path.relative_to(ROOT)}：外链 {slug!r} 的字段 tags 必须是字符串列表")

        added = item.get("added")
        if added is not None:
            ok = isinstance(added, str) and DATE_RE.fullmatch(added)
            if ok:
                try:
                    date.fromisoformat(added)
                except ValueError:
                    ok = False
            if not ok:
                raise SystemExit(
                    f"{path.relative_to(ROOT)}：外链 {slug!r} 的字段 added "
                    f"必须是合法日期 YYYY-MM-DD：{added!r}")

        links.append(item)

    # 缺失 added 的排最后；sorted 稳定，同日期保持文件顺序
    links.sort(key=lambda l: l.get("added") or "", reverse=True)
    return links


def domain(url):
    """从 url 取域名，去掉 www.；非法输入返回空串。"""
    host = urlparse(url).hostname or ""
    return host[4:] if host.startswith("www.") else host
