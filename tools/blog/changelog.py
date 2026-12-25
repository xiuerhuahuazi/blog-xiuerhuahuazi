"""Reader-facing release notes; separate from developer CHANGELOG.md."""
from collections import defaultdict
from datetime import date
import json
import re
from urllib.parse import urlsplit

from .config import CONTENT, SITE
from .utils import esc, txt, rel

KINDS = {
    "feature":"新增", "improvement":"优化", "fix":"修复",
    "content":"内容", "notice":"公告", "retired":"下线",
}
PATH = CONTENT / "changelog.json"

def load_entries(path=PATH):
    raw=json.loads(path.read_text(encoding="utf-8"))
    entries=raw.get("entries")
    if not isinstance(entries,list) or not entries:
        raise ValueError("公开更新日志 entries 必须为非空数组")
    ids=set()
    prior="9999-99-99"
    for e in entries:
        if not isinstance(e,dict):raise ValueError("更新条目不是对象")
        uid=e.get("id")
        if not isinstance(uid,str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*",uid) or uid in ids:
            raise ValueError(f"更新条目 ID 非法或重复：{uid!r}")
        ids.add(uid)
        try:
            d=date.fromisoformat(e["date"])
            assert d.isoformat()==e["date"]
        except (KeyError,ValueError,TypeError,AssertionError):
            raise ValueError(f"{uid}: 日期必须为 YYYY-MM-DD")
        if d>date.today():raise ValueError(f"{uid}: 日期不能是未来日期")
        if e["date"]>prior:raise ValueError(f"{uid}: 公共日志必须按日期倒序维护")
        prior=e["date"]
        if e.get("kind") not in KINDS:raise ValueError(f"{uid}: 未知更新类型")
        for key in ("title","summary"):
            if not isinstance(e.get(key),str) or not e[key].strip():raise ValueError(f"{uid}: 缺少 {key}")
        links=e.get("links",[])
        prs=e.get("prs",[])
        if not isinstance(links,list) or not isinstance(prs,list) or not (links or prs):
            raise ValueError(f"{uid}: 至少需要一个可核验的相关链接或 PR")
        for link in links:
            if not isinstance(link,dict) or not isinstance(link.get("label"),str) or not link["label"].strip() or not isinstance(link.get("path"),str):
                raise ValueError(f"{uid}: 无效相关链接")
            path=link["path"]
            parsed=urlsplit(path)
            if parsed.scheme or parsed.netloc or path.startswith("/") or "\\" in path or ".." in parsed.path.split("/"):
                raise ValueError(f"{uid}: 相关内容必须是站内相对路径")
        if any(type(num) is not int or num<1 for num in prs) or len(set(prs))!=len(prs):
            raise ValueError(f"{uid}: PR 编号无效")
    return entries

def render(entries):
    counts=defaultdict(int)
    months=defaultdict(list)
    for e in entries:
        counts[e["kind"]]+=1
        months[e["date"][:7]].append(e)
    filters=['<button type="button" class="ui-choice" data-change-kind="" aria-pressed="true">全部 <span>'+str(len(entries))+'</span></button>']
    filters.extend(f'<button type="button" class="ui-choice" data-change-kind="{k}" aria-pressed="false">{label} <span>{counts[k]}</span></button>'
                   for k,label in KINDS.items() if counts[k])
    anchors=[];sections=[]
    for month,group in months.items():
        anchors.append(f'<a class="change-month-link" href="#month-{month}" data-month-link="{month}">{month.replace("-"," 年 ")} 月 <span>{len(group)}</span></a>')
        sections.append(f'<section class="change-month" id="month-{month}" data-month="{month}"><h2>{month.replace("-"," 年 ")} 月</h2><ol class="change-list">')
        for e in group:
            kind=e["kind"]
            links=[f'<a href="../{esc(l["path"])}">{txt(l["label"])} <span aria-hidden="true">→</span></a>' for l in e.get("links",[])]
            links += [f'<a href="{esc(SITE["repo"])}/pull/{num}" target="_blank" rel="noopener">#{num} <span aria-hidden="true">↗</span></a>' for num in e.get("prs",[])]
            sections.append(f'<li class="change-entry" id="{esc(e["id"])}" data-kind="{kind}">'
              f'<article><div class="change-meta"><time datetime="{e["date"]}">{e["date"].replace("-",".")}</time>'
              f'<span class="change-kind kind-{kind}">{KINDS[kind]}</span></div>'
              f'<h3><a class="change-permalink" href="#{esc(e["id"])}">{txt(e["title"])}</a></h3>'
              f'<p>{txt(e["summary"])}</p><div class="change-links">{"".join(links)}</div>'
              '</article></li>')
        sections.append('</ol></section>')
    return {"count":str(len(entries)),"latest":entries[0]["date"],"filters":"".join(filters),
            "months":"".join(anchors),"entries":"".join(sections)}
