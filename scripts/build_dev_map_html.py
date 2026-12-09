#!/usr/bin/env python3
"""把 docs/DEV_MAP.md 编译成单文件查看器 docs/DEV_MAP.html。

为什么要有这个文件：GitHub 网页里的 mermaid 树没法平滑平移/缩放，看着难受。
生成的 HTML 自己打包了页面样式和脚本（不需要网络）：状态分栏、待你处理提示、
开发线折叠图、搜索/筛选、完整证据表。

用法：从仓库根目录跑  python scripts/build_dev_map_html.py
（不要手改 docs/DEV_MAP.html，改 docs/DEV_MAP.md 再重跑）
"""
import datetime, html, itertools, pathlib, re

SRC = pathlib.Path("docs/DEV_MAP.md")
DST = pathlib.Path("docs/DEV_MAP.html")

STATUS_META = [
    ("✅", "ok", "已完成", "#8ee0a8"),
    ("🔄", "doing", "进行中", "#8ecbff"),
    ("⬜", "todo", "还没开始", "#cfc3cf"),
    ("⏸", "hold", "等你决定", "#ffd79a"),
    ("🌱", "seed", "暂缓 / 等数据", "#b7e08e"),
    ("🪓", "cut", "已否决 / 废弃", "#ff9aa8"),
]
STATUS_BY_EMOJI = {emoji: cls for emoji, cls, _, _ in STATUS_META}
LABEL_BY_CLASS = {cls: label for _, cls, label, _ in STATUS_META}
COLOR_BY_CLASS = {cls: color for _, cls, _, color in STATUS_META}
EMOJI_BY_CLASS = {cls: emoji for emoji, cls, _, _ in STATUS_META}

def inline(s: str) -> str:
    s = html.escape(s.strip())
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s

def plain_cell(s: str) -> str:
    s = re.sub(r"[*`\[\]()]", "", s)
    s = re.sub(r"\s+", " ", s)
    return html.escape(s.strip(), quote=True)

def badge(cell: str) -> str:
    for k, cls, _, _ in STATUS_META:
        if cell.strip().startswith(k):
            return f'<span class="badge {cls}">{html.escape(cell.strip())}</span>'
    return inline(cell)

def status_class(cell: str) -> str:
    for k, cls in STATUS_BY_EMOJI.items():
        if cell.strip().startswith(k):
            return cls
    return "todo"

def weak_evidence(ev: str) -> bool:
    """证据里没看到 PR / commit / 文档路径这类硬锚点时，只提示“信息偏少”，不判错。"""
    return not bool(re.search(r"#\d+|`[0-9a-f]{7,}|docs/|REPO_MAP|PROJECT_STATE|UI_UNITY|本提交|git|收据", ev, re.I))

def row_meta(r):
    status = r[1] if len(r) > 1 else ""
    node = r[0] if r else ""
    ev = r[2] if len(r) > 2 else ""
    cls = status_class(status)
    search = plain_cell(" ".join([node, status, ev]))
    state_group = "open" if cls not in ("ok", "cut") else "closed"
    wait_owner = "1" if cls == "hold" else "0"
    weak = "1" if weak_evidence(ev) else "0"
    return node, status, ev, cls, search, state_group, wait_owner, weak

def split_table(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]

def table_body(rows):
    if not rows:
        return []
    head = rows[0]
    body = [r for r in rows[1:] if set("".join(r)) - set("|-: ")]
    return [r for r in body if len(r) == len(head)]

def parse_model(md_text: str):
    """第一遍：只收各 A–H 分节下的节点行，生成状态看板和折叠脑图的数据。"""
    sections, cur, table_buf, row_id = [], None, [], 0

    def flush():
        nonlocal table_buf, row_id
        for r in table_body(table_buf):
            row_id += 1
            if cur:
                node, status, ev, cls, search, state_group, wait_owner, weak = row_meta(r)
                cur["items"].append({
                    "id": row_id, "node": node, "status": status, "evidence": ev,
                    "cls": cls, "search": search, "state_group": state_group,
                    "wait_owner": wait_owner, "weak": weak,
                })
        table_buf = []

    for line in md_text.splitlines():
        if line.strip().startswith("|"):
            table_buf.append(split_table(line))
            continue
        flush()
        sec = re.match(r"^## ([A-H]) · (.+)$", line)
        if sec:
            cur = {"key": sec.group(1), "heading": line[3:].strip(), "name": sec.group(2).strip(), "items": []}
            sections.append(cur)
        elif line.startswith("## "):
            cur = None
    flush()
    return sections

def render_table(rows, row_iter):
    head = rows[0]; body = table_body(rows)
    out = ['<div class="tbl-wrap"><table>', "<thead><tr>"]
    for c in head:
        out.append(f"<th>{inline(c)}</th>")
    out.append("</tr></thead><tbody>")
    for r in body:
        row_id = next(row_iter)
        _, _, _, cls, search, state_group, wait_owner, weak = row_meta(r)
        cells = []
        for j, c in enumerate(r):
            if j == 1:
                cells.append(f"<td>{badge(c)}</td>")
            else:
                cells.append(f"<td>{inline(c)}</td>")
        out.append(f'<tr id="row-{row_id}" data-search="{search}" data-state-group="{state_group}" data-wait-owner="{wait_owner}" data-weak="{weak}">' + "".join(cells) + "</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out)

def audit_list(items, limit=5):
    if not items:
        return '<li class="audit-none">没有</li>'
    rows = []
    for item in items[:limit]:
        rows.append(f'<li><a href="#row-{item["id"]}"><b>{html.escape(item["section"])}</b> {inline(item["node"])}</a></li>')
    if len(items) > limit:
        rows.append(f'<li class="audit-more">另外 {len(items) - limit} 件，见下方证据表</li>')
    return "\n".join(rows)

def render_visual(sections, content: str) -> str:
    flat = []
    for sec in sections:
        for item in sec["items"]:
            flat.append({**item, "section": sec["key"], "section_name": sec["name"]})
    total = len(flat)
    cut = sum(1 for i in flat if i["cls"] == "cut")
    active = total - cut
    done = sum(1 for i in flat if i["cls"] == "ok")
    pct = round(done / active * 100) if active else 100
    counts = {cls: sum(1 for i in flat if i["cls"] == cls) for _, cls, _, _ in STATUS_META}
    open_items = [i for i in flat if i["cls"] not in ("ok", "cut")]
    owner_items = [i for i in flat if i["cls"] == "hold"]
    todo_items = [i for i in flat if i["cls"] == "todo"]
    doing_items = [i for i in flat if i["cls"] == "doing"]
    weak_items = [i for i in flat if i["weak"] == "1" and i["cls"] not in ("ok", "cut")]

    summary_chips = "".join(
        f'<span class="sum-chip {cls}"><b>{counts[cls]}</b>{EMOJI_BY_CLASS[cls]} {label}</span>'
        for _, cls, label, _ in STATUS_META
    )

    lanes = []
    for emoji, cls, label, _ in STATUS_META:
        items = [i for i in flat if i["cls"] == cls]
        cards = []
        for item in items:
            cards.append(f'''<a class="item-card {cls}" href="#row-{item["id"]}" data-search="{html.escape((item["section"] + ' ' + item["search"]), quote=True)}" data-state-group="{item["state_group"]}" data-wait-owner="{item["wait_owner"]}" data-weak="{item["weak"]}">
  <span class="card-meta"><em>{item["section"]}</em>{badge(item["status"])}</span>
  <b>{inline(item["node"])}</b>
  <span class="card-ev">{inline(item["evidence"])}</span>
</a>''')
        empty = '<div class="lane-empty">这一栏是空的</div>' if not cards else "".join(cards)
        lanes.append(f'''<section class="lane lane-{cls}" data-status="{cls}">
  <header><span class="badge {cls}">{emoji} {label}</span><b>{len(items)}</b></header>
  <div class="lane-items">{empty}</div>
</section>''')

    branches = []
    for sec in sections:
        sec_counts = {cls: sum(1 for i in sec["items"] if i["cls"] == cls) for _, cls, _, _ in STATUS_META}
        count_text = " · ".join(f"{EMOJI_BY_CLASS[cls]} {n}" for _, cls, _, _ in STATUS_META for n in [sec_counts[cls]] if n)
        children = []
        for item in sec["items"]:
            children.append(f'''<a class="tree-node {item["cls"]}" href="#row-{item["id"]}" data-search="{html.escape((sec["key"] + ' ' + sec["name"] + ' ' + item["search"]), quote=True)}" data-state-group="{item["state_group"]}" data-wait-owner="{item["wait_owner"]}" data-weak="{item["weak"]}">
  <span class="tree-emoji">{EMOJI_BY_CLASS[item["cls"]]}</span>
  <span class="tree-main"><b>{inline(item["node"])}</b><small>{inline(item["evidence"])}</small></span>
</a>''')
        branches.append(f'''<details class="section-node" open>
  <summary><span class="section-key">{sec["key"]}</span><span class="section-name">{inline(sec["name"])}</span><span class="section-counts">{count_text or "空"}</span></summary>
  <div class="tree-children">{"".join(children) or '<div class="lane-empty">这一线还没有节点</div>'}</div>
</details>''')

    audit_cards = f'''<div class="audit-grid">
  <div class="audit-card open"><h3>未收口 <b>{len(open_items)}</b></h3><p>不是 AI 否定它们，只是没到 ✅ / 🪓。先别把它们当“做完了”。</p><ul>{audit_list(open_items, 5)}</ul></div>
  <div class="audit-card owner"><h3>等你定 <b>{len(owner_items)}</b></h3><p>这些不会自己推进；不露出来就会被默认搁着。</p><ul>{audit_list(owner_items, 5)}</ul></div>
  <div class="audit-card todo"><h3>还没动 <b>{len(todo_items)}</b></h3><p>在计划里，但还没开始。</p><ul>{audit_list(todo_items, 5)}</ul></div>
  <div class="audit-card doing"><h3>正在做 <b>{len(doing_items)}</b></h3><p>需要收口证据 / 复验，别一直挂着。</p><ul>{audit_list(doing_items, 5)}</ul></div>
  <div class="audit-card weak"><h3>证据偏少 <b>{len(weak_items)}</b></h3><p>自动检查：没看到 PR / commit / 文档路径等硬锚点；只是提示补一条，不代表错。</p><ul>{audit_list(weak_items, 5)}</ul></div>
</div>'''

    lanes_html = "\n    ".join(lanes)
    branches_html = "\n      ".join(branches)
    return f'''<section class="hero">
  <div class="ring" style="--p:{pct}"><div><b>{pct}%</b><small>完成率</small></div></div>
  <div class="hero-copy">
    <h1>开发树总览</h1>
    <p>有效计划 <b>{active}</b> 件（🪓 废案 {cut} 件单独留在树里，防止重复提）；已完成 <b>{done}</b> 件。这个页面只能暴露 <code>DEV_MAP.md</code> 里记录过的进度；没写进树里的遗漏，需要补树。</p>
    <div class="summary-chips">{summary_chips}</div>
  </div>
</section>
<section class="audit-panel">
  <h2>一眼看漏掉</h2>
  {audit_cards}
</section>
<div class="view-tabs" role="tablist" aria-label="开发树查看方式">
  <button class="view-tab active" data-view="board" role="tab" aria-selected="true">状态分栏</button>
  <button class="view-tab" data-view="tree" role="tab" aria-selected="false">开发线折叠图</button>
  <button class="view-tab" data-view="table" role="tab" aria-selected="false">证据总表</button>
</div>
<section id="view-board" class="view view-board" role="tabpanel">
  <div class="board">
    {lanes_html}
  </div>
</section>
<section id="view-tree" class="view view-tree" role="tabpanel" hidden>
  <div class="mind-wrap">
    <div class="mind-root"><span>根</span><b>远黛开发树</b><small>状态没有混在一起：先看状态，再看线</small></div>
    <div class="mind-branches">
      {branches_html}
    </div>
  </div>
</section>
<section id="view-table" class="view view-table" role="tabpanel" hidden>
  <div class="detail-content">
{content}
  </div>
</section>'''

def render_content(md_text: str, row_iter) -> str:
    lines = md_text.splitlines()
    body, table_buf, in_code = [], [], False
    i = 0
    while i < len(lines):
        line = lines[i]
        # mermaid 主干只给 GitHub 看；网页查看器用自己的状态分栏/折叠图，不再依赖 CDN
        if line.strip().startswith("```"):
            if line.strip().startswith("```mermaid"):
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    i += 1
                i += 1
                continue
            i += 1
            continue
        if line.strip().startswith("|"):
            table_buf.append(split_table(line)); i += 1; continue
        if table_buf:
            body.append(render_table(table_buf, row_iter)); table_buf = []
        if line.startswith("# "):
            i += 1; continue  # 顶部大标题由总览 hero 代替
        elif line.startswith("## "):
            slug = re.sub(r"[^a-z0-9]+", "-", line[3:].strip().lower()) or f"sec-{i}"
            body.append(f'<h2 id="{slug}">{inline(line[3:])}</h2>')
        elif line.startswith("### "):
            body.append(f'<h3>{inline(line[4:])}</h3>')
        elif line.startswith("> "):
            body.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif line.strip() == "---":
            body.append("<hr>")
        elif line.startswith("- "):
            body.append(f"<ul><li>{inline(line[2:])}</li></ul>")
        elif line.strip():
            body.append(f"<p>{inline(line)}</p>")
        i += 1
    if table_buf:
        body.append(render_table(table_buf, row_iter))
    content = "\n".join(body)
    content = re.sub(r"(<ul><li>.*?</li></ul>\n)+", lambda m: "<ul>" + m.group(0).replace("<ul>", "").replace("</ul>", "") + "</ul>", content)
    return content

def build(md_text: str) -> str:
    sections = parse_model(md_text)
    content = render_content(md_text, itertools.count(1))
    visual = render_visual(sections, content)
    legend = "<div class='legend'>" + "".join(
        f'<span class="badge {cls}">{k} {l}</span>' for k, (cls, l) in {
            "✅": ("ok", "已完成"), "🔄": ("doing", "进行中"), "⬜": ("todo", "还没开始"),
            "⏸": ("hold", "等你决定"), "🌱": ("seed", "暂缓"), "🪓": ("cut", "废弃")}.items()) + "</div>"
    return TEMPLATE.replace("__VISUAL__", visual).replace("__LEGEND__", legend).replace(
        "__GEN__", datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>远黛开发树 · 状态看板</title>
<style>
:root { --bg:#16101a; --panel:#201726; --panel-2:#241a2a; --ink:#efe3ec; --muted:#a89aa6; --line:#3a2c3e; --accent:#e8a0c4; --ok:#8ee0a8; --doing:#8ecbff; --todo:#cfc3cf; --hold:#ffd79a; --seed:#b7e08e; --cut:#ff9aa8; }
* { box-sizing: border-box; }
body { margin:0; background: radial-gradient(1200px 600px at 15% -10%, #2a1c2a 0, transparent 60%), var(--bg); color:var(--ink); font:15px/1.65 "Noto Serif SC","Songti SC",serif; }
header { position:sticky; top:0; z-index:10; display:flex; gap:12px; align-items:center; padding:10px 22px; background:#1a1320e6; backdrop-filter:blur(12px); border-bottom:1px solid var(--line); }
header h1 { font-size:17px; margin:0; color:var(--accent); white-space:nowrap; }
header input[type=search] { flex:0 1 340px; margin-left:auto; background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:999px; padding:7px 15px; font-size:13px; outline:none; }
header input[type=search]:focus { border-color:var(--accent); }
.filterbar { position:sticky; top:57px; z-index:9; display:flex; gap:10px; flex-wrap:wrap; align-items:center; padding:8px 22px; background:#1a1320cc; backdrop-filter:blur(10px); border-bottom:1px solid var(--line); font-size:12.5px; color:var(--muted); }
.filterbar label { display:inline-flex; gap:6px; align-items:center; padding:4px 10px; border:1px solid var(--line); border-radius:999px; cursor:pointer; background:#201726aa; }
.filterbar input { accent-color: var(--accent); }
.btn { background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:8px; padding:5px 10px; font-size:13px; cursor:pointer; }
.btn:hover { border-color:var(--accent); color:var(--accent); }
main { padding:18px 22px 90px; max-width:1560px; margin:0 auto; }
h1,h2 { color:var(--accent); } h2 { border-bottom:1px solid var(--line); padding-bottom:6px; margin-top:28px; }
blockquote { border-left:3px solid var(--accent); margin:0 0 8px; padding:2px 14px; color:var(--muted); }
code { background:#2a1f30; border:1px solid var(--line); border-radius:6px; padding:0 6px; font-size:13px; }
hr { border:none; border-top:1px solid var(--line); margin:22px 0; }
.legend { display:flex; gap:8px; flex-wrap:wrap; margin:8px 0 0; }
.badge { display:inline-flex; align-items:center; gap:4px; border-radius:999px; padding:1px 10px; font-size:12.5px; white-space:nowrap; border:1px solid transparent; }
.badge.ok { color:var(--ok); border-color:#2f6b46; background:#12251a; }
.badge.doing { color:var(--doing); border-color:#2c4f73; background:#101f2d; }
.badge.todo { color:var(--todo); border-color:#4a3f4e; background:#221a26; }
.badge.hold { color:var(--hold); border-color:#6b5632; background:#261c10; }
.badge.seed { color:var(--seed); border-color:#4a5c2c; background:#161f10; }
.badge.cut { color:var(--cut); border-color:#6e303c; background:#251016; }
.hero { display:flex; gap:24px; align-items:center; padding:20px 22px; border:1px solid var(--line); border-radius:20px; background:linear-gradient(135deg, #241928 0, #1d1623 55%, #1a1420 100%); box-shadow:0 18px 50px #0006; }
.ring { --p:0; width:124px; height:124px; flex:0 0 auto; border-radius:50%; display:grid; place-items:center; background: conic-gradient(var(--ok) calc(var(--p) * 1%), #332735 0); }
.ring::before { content:""; grid-area:1/1; width:88px; height:88px; border-radius:50%; background:var(--panel); box-shadow:inset 0 0 0 1px var(--line); }
.ring > div { grid-area:1/1; text-align:center; line-height:1.15; }
.ring b { display:block; font-size:26px; color:var(--ok); }
.ring small { color:var(--muted); font-size:12px; }
.hero-copy h1 { margin:0 0 6px; font-size:26px; }
.hero-copy p { margin:0 0 12px; color:var(--muted); max-width:920px; }
.summary-chips { display:flex; gap:8px; flex-wrap:wrap; }
.sum-chip { display:inline-flex; align-items:center; gap:6px; padding:5px 11px; border-radius:999px; background:#2b2030; border:1px solid var(--line); font-size:12.5px; color:var(--muted); }
.sum-chip b { color:var(--ink); font-size:14px; }
.sum-chip.doing { border-color:#2c4f73; } .sum-chip.todo { border-color:#4a3f4e; } .sum-chip.hold { border-color:#6b5632; } .sum-chip.seed { border-color:#4a5c2c; } .sum-chip.cut { border-color:#6e303c; opacity:.85; }
.audit-panel h2 { margin-top:18px; }
.audit-grid { display:grid; grid-template-columns:repeat(5, minmax(180px, 1fr)); gap:12px; }
.audit-card { background:var(--panel); border:1px solid var(--line); border-left:4px solid var(--todo); border-radius:16px; padding:12px 14px; min-height:178px; }
.audit-card.owner { border-left-color:var(--hold); } .audit-card.doing { border-left-color:var(--doing); } .audit-card.todo { border-left-color:var(--todo); } .audit-card.weak { border-left-color:var(--accent); } .audit-card.open { border-left-color:var(--accent); }
.audit-card h3 { margin:0; font-size:15px; display:flex; justify-content:space-between; align-items:baseline; gap:8px; }
.audit-card h3 b { font-size:24px; color:var(--accent); }
.audit-card p { margin:6px 0 8px; color:var(--muted); font-size:12px; line-height:1.5; }
.audit-card ul { margin:0; padding-left:18px; font-size:12.5px; }
.audit-card li { margin:3px 0; }
.audit-card a { color:var(--ink); text-decoration:none; }
.audit-card a:hover { color:var(--accent); }
.audit-none { color:var(--muted); list-style:none; margin-left:-18px; }
.audit-more { color:var(--muted); }
.view-tabs { display:flex; gap:8px; flex-wrap:wrap; margin:18px 0 12px; position:sticky; top:103px; z-index:8; padding:8px; background:#1a1320d9; backdrop-filter:blur(10px); border:1px solid var(--line); border-radius:14px; }
.view-tab { background:transparent; border:1px solid transparent; color:var(--muted); border-radius:10px; padding:8px 14px; font:inherit; cursor:pointer; }
.view-tab:hover { color:var(--ink); background:#241a2a; }
.view-tab.active { color:#160f18; background:var(--accent); font-weight:700; }
.view[hidden] { display:none; }
.board { display:grid; grid-template-columns:repeat(6, minmax(230px, 1fr)); gap:12px; align-items:start; overflow-x:auto; padding-bottom:10px; scroll-snap-type:x proximity; }
.lane { scroll-snap-align:start; min-width:230px; background:#1e1723; border:1px solid var(--line); border-radius:16px; padding:10px; }
.lane header { display:flex; align-items:center; justify-content:space-between; margin-bottom:10px; padding:2px 2px 8px; border-bottom:1px solid var(--line); }
.lane header b { font-size:24px; color:var(--muted); }
.lane-items { display:flex; flex-direction:column; gap:9px; max-height:72vh; overflow:auto; padding-right:2px; }
.item-card { display:block; color:var(--ink); text-decoration:none; background:var(--panel-2); border:1px solid var(--line); border-left:4px solid var(--todo); border-radius:12px; padding:10px 11px; transition:transform .12s ease, border-color .12s ease, box-shadow .12s ease; }
.item-card.ok { border-left-color:var(--ok); } .item-card.doing { border-left-color:var(--doing); } .item-card.todo { border-left-color:var(--todo); } .item-card.hold { border-left-color:var(--hold); } .item-card.seed { border-left-color:var(--seed); } .item-card.cut { border-left-color:var(--cut); opacity:.78; }
.item-card:hover { transform:translateY(-2px); border-color:var(--accent); box-shadow:0 10px 24px #0007; }
.item-card b { display:block; font-size:13px; line-height:1.5; }
.card-meta { display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:6px; }
.card-meta em { font-style:normal; color:var(--muted); font-size:12px; border:1px solid var(--line); border-radius:6px; padding:0 6px; }
.card-ev { display:block; color:var(--muted); font-size:11.5px; line-height:1.5; margin-top:6px; max-height:4.5em; overflow:hidden; }
.lane-empty { color:var(--muted); text-align:center; padding:22px 8px; font-size:12.5px; border:1px dashed var(--line); border-radius:12px; }
.mind-wrap { display:grid; grid-template-columns:220px minmax(0, 1fr); gap:16px; align-items:start; }
.mind-root { position:sticky; top:170px; min-height:220px; display:flex; flex-direction:column; justify-content:center; gap:6px; padding:22px; border-radius:22px; border:1px solid var(--accent); background:radial-gradient(circle at 30% 20%, #3a2234, #211825 70%); box-shadow:0 0 40px #e8a0c42a; }
.mind-root span { color:var(--muted); font-size:12px; letter-spacing:.25em; }
.mind-root b { font-size:30px; line-height:1.2; color:var(--accent); }
.mind-root small { color:var(--muted); line-height:1.5; }
.mind-branches { display:flex; flex-direction:column; gap:10px; }
.section-node { border:1px solid var(--line); border-radius:16px; background:var(--panel); overflow:hidden; }
.section-node summary { display:grid; grid-template-columns:44px minmax(0, 1fr) auto; gap:12px; align-items:center; cursor:pointer; padding:11px 14px; list-style:none; }
.section-node summary::-webkit-details-marker { display:none; }
.section-key { width:34px; height:34px; display:grid; place-items:center; border-radius:10px; background:#2a1f30; color:var(--accent); font-weight:800; border:1px solid var(--line); }
.section-name { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.section-counts { color:var(--muted); font-size:12px; white-space:nowrap; }
.tree-children { display:flex; flex-direction:column; gap:8px; padding:10px 12px 12px 56px; border-top:1px solid var(--line); background:#1a1420; }
.tree-node { display:grid; grid-template-columns:28px minmax(0, 1fr); gap:10px; align-items:start; text-decoration:none; color:var(--ink); border:1px solid var(--line); border-left:4px solid var(--todo); background:#211a26; border-radius:12px; padding:8px 10px; }
.tree-node.ok { border-left-color:var(--ok); } .tree-node.doing { border-left-color:var(--doing); } .tree-node.hold { border-left-color:var(--hold); } .tree-node.seed { border-left-color:var(--seed); } .tree-node.cut { border-left-color:var(--cut); opacity:.78; }
.tree-node:hover { border-color:var(--accent); }
.tree-emoji { width:24px; height:24px; display:grid; place-items:center; border-radius:50%; background:#2b2030; }
.tree-main b { display:block; font-size:12.5px; line-height:1.5; }
.tree-main small { display:block; color:var(--muted); margin-top:3px; line-height:1.45; }
.detail-content { max-width:1280px; }
.tbl-wrap { overflow-x:auto; margin:10px 0; border:1px solid var(--line); border-radius:12px; }
table { border-collapse:collapse; width:100%; font-size:13.5px; }
th,td { padding:7px 12px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }
thead th { background:#241b2c; color:var(--accent); font-weight:600; white-space:nowrap; }
tbody tr:hover { background:#221a28; }
.hit { outline:1px solid var(--accent); } .miss { display:none !important; }
footer { color:var(--muted); font-size:12.5px; padding:0 22px 26px; max-width:1560px; margin:0 auto; }
@media (max-width: 1200px) { .audit-grid { grid-template-columns:repeat(2, minmax(220px, 1fr)); } .mind-wrap { grid-template-columns:1fr; } .mind-root { position:static; min-height:auto; } }
@media (max-width: 760px) { header { flex-wrap:wrap; } header input[type=search] { flex:1 1 100%; margin-left:0; } .filterbar { top:96px; } .view-tabs { top:134px; } .hero { flex-direction:column; text-align:center; } .hero-copy p { margin-left:auto; margin-right:auto; } .summary-chips { justify-content:center; } .audit-grid { grid-template-columns:1fr; } .board { grid-template-columns:repeat(6, minmax(82vw, 1fr)); } .tree-children { padding-left:12px; } .section-node summary { grid-template-columns:36px minmax(0,1fr); } .section-counts { grid-column:2; } }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
</style>
</head>
<body>
<header>
  <h1>远黛开发树</h1>
  <div class="legend">__LEGEND__</div>
  <input type="search" id="q" placeholder="搜索节点 / 证据（如：D-6、DEV_MAP、#403）…">
</header>
<div class="filterbar">
  <span>快速筛选</span>
  <label><input type="checkbox" id="onlyOpen"> 只看未收口（不含 ✅/🪓）</label>
  <label><input type="checkbox" id="onlyOwner"> 只看等你定（⏸）</label>
  <label><input type="checkbox" id="onlyWeak"> 只看证据偏少</label>
</div>
<main>
__VISUAL__
</main>
<footer>本页由 scripts/build_dev_map_html.py 于 __GEN__ 从 docs/DEV_MAP.md 生成，请改 md 后重跑脚本；本页不依赖网络、框架或外部图片。</footer>
<script>
const q = document.getElementById("q");
const onlyOpen = document.getElementById("onlyOpen");
const onlyOwner = document.getElementById("onlyOwner");
const onlyWeak = document.getElementById("onlyWeak");
const viewButtons = document.querySelectorAll(".view-tab");
const applyView = (name) => {
  document.querySelectorAll(".view").forEach(s => { s.hidden = s.id !== "view-" + name; });
  viewButtons.forEach(b => { const active = b.dataset.view === name; b.classList.toggle("active", active); b.setAttribute("aria-selected", String(active)); });
};
viewButtons.forEach(btn => btn.addEventListener("click", () => applyView(btn.dataset.view)));
const applyFilters = () => {
  const kw = q.value.trim().toLowerCase();
  const items = document.querySelectorAll("[data-search]");
  items.forEach(el => {
    let hit = !kw || (el.dataset.search || "").toLowerCase().includes(kw);
    if (hit && onlyOpen.checked && el.dataset.stateGroup !== "open") hit = false;
    if (hit && onlyOwner.checked && el.dataset.waitOwner !== "1") hit = false;
    if (hit && onlyWeak.checked && el.dataset.weak !== "1") hit = false;
    el.classList.toggle("miss", !hit);
    el.classList.toggle("hit", !!kw && hit);
  });
  document.querySelectorAll(".lane").forEach(lane => {
    const visible = [...lane.querySelectorAll(".item-card")].some(c => !c.classList.contains("miss"));
    lane.classList.toggle("lane-filtered-empty", !visible);
  });
};
[q, onlyOpen, onlyOwner, onlyWeak].forEach(el => el.addEventListener("input", applyFilters));
[onlyOpen, onlyOwner, onlyWeak].forEach(el => el.addEventListener("change", applyFilters));
</script>
</body>
</html>
"""

def main() -> None:
    md = SRC.read_text(encoding="utf-8")
    DST.write_text(build(md), encoding="utf-8")
    print(f"generated {DST} ({DST.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
