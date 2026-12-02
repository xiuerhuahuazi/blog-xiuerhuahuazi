"""站点路径与配置：所有模块共享的唯一目录来源。

  ROOT             仓库根
  SRC              源文件根
  DIST             构建产物（每次构建全量重建）
  CONTENT          src/content
  POSTS            src/content/posts
  STATIC           src/static
  READERS_SRC      src/readers
  TEMPLATES        src/templates
  SITE             src/site.json
  BASE             SITE["url"] 去掉末尾斜杠后的站点绝对前缀
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
DIST = ROOT / "dist"
CONTENT = SRC / "content"
POSTS = CONTENT / "posts"
STATIC = SRC / "static"
READERS_SRC = SRC / "readers"
TEMPLATES = SRC / "templates"

SITE = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
BASE = SITE["url"].rstrip("/")


def load_readers():
    """读取精读索引；缺失时给出可执行的提示，而不是抛裸异常。"""
    path = CONTENT / "readers.json"
    if not path.is_file():
        raise SystemExit(f"找不到 {path.relative_to(ROOT)}：先跑 tools/import_readers.py 导入精读")
    return json.loads(path.read_text(encoding="utf-8"))["readers"]


ANALYTICS = SITE.get("analytics") or {}


def analytics_head():
    """访问统计脚本标签；未配置 code 或 provider 不认识时返回空串（整页零外部请求）。"""
    if ANALYTICS.get("provider") != "goatcounter":
        return ""
    code = str(ANALYTICS.get("code") or "").strip()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", code):
        return ""
    return (
        '<script id="site-analytics" async '
        f'data-goatcounter="https://{code}.goatcounter.com/count" '
        "data-goatcounter-settings='{\"no_events\": true}' "
        'src="https://gc.zgo.at/count.js"></script>'
    )


def analytics_note():
    """页脚的事实描述：开了统计就不再说「无第三方脚本」。"""
    return ("仅一份匿名访问统计（GoatCounter，无 Cookie）"
            if analytics_head() else "无第三方脚本与统计")
