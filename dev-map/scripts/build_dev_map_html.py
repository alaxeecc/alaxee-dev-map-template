#!/usr/bin/env python3
"""把 docs/DEV_MAP.md 编译成单文件查看器 docs/DEV_MAP.html。

为什么要有这个文件：GitHub 网页里的 mermaid 树没法平滑平移/缩放，看着难受。
生成的 HTML 自己打包了页面样式和平移/缩放/搜索/目录侧栏（Mermaid 本身走 CDN，
断网时图不显示，但下方的进度表是完整的）。

用法：从仓库根目录跑  python scripts/build_dev_map_html.py
（不要手改 docs/DEV_MAP.html，改 docs/DEV_MAP.md 再重跑）
"""
import datetime, html, pathlib, re

SRC = pathlib.Path("docs/DEV_MAP.md")
DST = pathlib.Path("docs/DEV_MAP.html")

STATUS = {"✅": "ok", "🔄": "doing", "⬜": "todo", "⏸": "hold", "🌱": "seed", "🪓": "cut"}

def inline(s: str) -> str:
    s = html.escape(s.strip())
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s

def badge(cell: str) -> str:
    for k, cls in STATUS.items():
        if cell.strip().startswith(k):
            return f'<span class="badge {cls}">{html.escape(cell.strip())}</span>'
    return inline(cell)

def render_table(rows):
    head = rows[0]; body = [r for r in rows[1:] if set("".join(r)) - set("|-: ")]
    out = ['<div class="tbl-wrap"><table>', "<thead><tr>"]
    for c in head:
        out.append(f"<th>{inline(c)}</th>")
    out.append("</tr></thead><tbody>")
    for r in body:
        if len(r) != len(head):
            continue
        cells = []
        for j, c in enumerate(r):
            if j == 1:
                cells.append(f"<td>{badge(c)}</td>")
            else:
                cells.append(f"<td>{inline(c)}</td>")
        out.append("<tr>" + "".join(cells) + "</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out)

def split_table(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]

def build(md_text: str) -> str:
    lines = md_text.splitlines()
    body, mermaid, table_buf, in_code = [], [], [], False
    i = 0
    while i < len(lines):
        line = lines[i]
        # ```mermaid 代码块
        if line.strip().startswith("```"):
            if line.strip().startswith("```mermaid"):
                mermaid = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    mermaid.append(lines[i]); i += 1
                body.append('<div class="canvas" id="canvas"><div class="mermaid" id="mermaid-root">' + "\n".join(mermaid) + "</div></div>")
                i += 1; continue
            i += 1; continue
        # 表格
        if line.strip().startswith("|"):
            table_buf.append(split_table(line)); i += 1; continue
        if table_buf:
            body.append(render_table(table_buf)); table_buf = []
        if line.startswith("# "):
            body.append(f'<h1>{inline(line[2:])}</h1>')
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
            body.append(f'<li>{inline(line[2:])}</li>' if False else f"<ul><li>{inline(line[2:])}</li></ul>")
        elif line.strip():
            body.append(f"<p>{inline(line)}</p>")
        i += 1
    if table_buf:
        body.append(render_table(table_buf))
    content = "\n".join(body)
    content = re.sub(r"(<ul><li>.*?</li></ul>\n)+", lambda m: "<ul>" + m.group(0).replace("<ul>", "").replace("</ul>", "") + "</ul>", content)
    legend = "<div class='legend'>" + "".join(
        f'<span class="badge {cls}">{k} {l}</span>' for k, (cls, l) in {
            "✅": ("ok", "已完成"), "🔄": ("doing", "进行中"), "⬜": ("todo", "未开始"),
            "⏸": ("hold", "等你决定"), "🌱": ("seed", "暂缓"), "🪓": ("cut", "废弃")}.items()) + "</div>"
    return TEMPLATE.replace("__CONTENT__", content).replace("__LEGEND__", legend).replace(
        "__GEN__", datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>远黛开发树</title>
<style>
:root { --bg:#16101a; --panel:#201726; --ink:#efe3ec; --muted:#a89aa6; --line:#3a2c3e; --accent:#e8a0c4; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.65 "Noto Serif SC","Songti SC",serif; }
header { position:sticky; top:0; z-index:10; display:flex; gap:12px; align-items:center; padding:10px 22px; background:#1a1320cc; backdrop-filter:blur(10px); border-bottom:1px solid var(--line); }
header h1 { font-size:17px; margin:0; color:var(--accent); white-space:nowrap; }
header input[type=search] { flex:0 1 280px; margin-left:auto; background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:999px; padding:6px 14px; font-size:13px; outline:none; }
header input[type=search]:focus { border-color:var(--accent); }
.btn { background:var(--panel); border:1px solid var(--line); color:var(--ink); border-radius:8px; padding:5px 10px; font-size:13px; cursor:pointer; }
.btn:hover { border-color:var(--accent); color:var(--accent); }
main { padding:18px 22px 90px; max-width:1280px; margin:0 auto; }
h1 { color:var(--accent); } h2 { border-bottom:1px solid var(--line); padding-bottom:6px; margin-top:34px; }
blockquote { border-left:3px solid var(--accent); margin:0; padding:2px 14px; color:var(--muted); }
code { background:#2a1f30; border:1px solid var(--line); border-radius:6px; padding:0 6px; font-size:13px; }
hr { border:none; border-top:1px solid var(--line); margin:22px 0; }
.canvas { overflow:hidden; position:relative; height:520px; background:var(--panel); border:1px solid var(--line); border-radius:14px; margin:14px 0; touch-action:none; cursor:grab; }
.canvas.drag { cursor:grabbing; }
.canvas .mermaid { transform-origin: 0 0; position:absolute; top:0; left:0; padding:20px; }
.canvas .mermaid svg { max-width:none !important; }
.legend { display:flex; gap:8px; flex-wrap:wrap; margin:8px 0 0; }
.badge { display:inline-block; border-radius:999px; padding:1px 10px; font-size:12.5px; white-space:nowrap; border:1px solid transparent; }
.badge.ok { color:#8ee0a8; border-color:#2f6b46; background:#12251a; }
.badge.doing { color:#8ecbff; border-color:#2c4f73; background:#101f2d; }
.badge.todo { color:#cfc3cf; border-color:#4a3f4e; background:#221a26; }
.badge.hold { color:#ffd79a; border-color:#6b5632; background:#261c10; }
.badge.seed { color:#b7e08e; border-color:#4a5c2c; background:#161f10; }
.badge.cut { color:#ff9aa8; border-color:#6e303c; background:#251016; }
.tbl-wrap { overflow-x:auto; margin:10px 0; border:1px solid var(--line); border-radius:12px; }
table { border-collapse:collapse; width:100%; font-size:13.5px; }
th,td { padding:7px 12px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }
thead th { background:#241b2c; color:var(--accent); font-weight:600; white-space:nowrap; }
tbody tr:hover { background:#221a28; }
.hit { outline:1px solid var(--accent); } tr.miss { display:none; }
footer { color:var(--muted); font-size:12.5px; padding:0 22px 26px; max-width:1280px; margin:0 auto; }
</style>
</head>
<body>
<header>
  <h1>远黛开发树</h1>
  <div class="legend">__LEGEND__</div>
  <input type="search" id="q" placeholder="搜索节点 / 证据（如：D-6、DEV_MAP、#403）…">
  <button class="btn" id="z-in" title="放大">+</button>
  <button class="btn" id="z-out" title="缩小">−</button>
  <button class="btn" id="z-reset" title="复位（双击画布也行）">复位</button>
  <button class="btn" id="z-fit" title="适应窗口">适应</button>
</header>
<main>
__CONTENT__
</main>
<footer>本页由 scripts/build_dev_map_html.py 于 __GEN__ 从 docs/DEV_MAP.md 生成，请改 md 后重跑脚本；mermaid 走 CDN，断网时图不显示但表格完整。</footer>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
<script>
mermaid.initialize({ startOnLoad: true, theme: "dark", securityLevel: "loose", flowchart: { htmlLabels: true } });
const q = document.getElementById("q");
q.addEventListener("input", () => {
  const kw = q.value.trim().toLowerCase();
  document.querySelectorAll(".tbl-wrap tbody tr").forEach(tr => {
    const hit = !kw || tr.textContent.toLowerCase().includes(kw);
    tr.classList.toggle("miss", !hit);
    tr.classList.toggle("hit", !!kw && hit);
  });
});
const canvas = document.getElementById("canvas");
if (canvas) {
  const inner = canvas.querySelector(".mermaid");
  let s = 1, x = 20, y = 20, dragging = false, sx = 0, sy = 0;
  const apply = () => { inner.style.transform = `translate(${x}px,${y}px) scale(${s})`; };
  const zoomAt = (cx, cy, f) => { const ns = Math.min(3, Math.max(.25, s * f)); x = cx - (cx - x) * (ns / s); y = cy - (cy - y) * (ns / s); s = ns; apply(); };
  canvas.addEventListener("wheel", e => { e.preventDefault(); const r = canvas.getBoundingClientRect(); zoomAt(e.clientX - r.left, e.clientY - r.top, Math.pow(1.0015, -e.deltaY)); }, { passive: false });
  canvas.addEventListener("pointerdown", e => { dragging = true; canvas.classList.add("drag"); sx = e.clientX - x; sy = e.clientY - y; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", e => { if (!dragging) return; x = e.clientX - sx; y = e.clientY - sy; apply(); });
  const stop = () => { dragging = false; canvas.classList.remove("drag"); };
  canvas.addEventListener("pointerup", stop); canvas.addEventListener("pointercancel", stop);
  canvas.addEventListener("dblclick", () => { s = 1; x = 20; y = 20; apply(); });
  document.getElementById("z-in").onclick = () => zoomAt(canvas.clientWidth / 2, canvas.clientHeight / 2, 1.25);
  document.getElementById("z-out").onclick = () => zoomAt(canvas.clientWidth / 2, canvas.clientHeight / 2, 1 / 1.25);
  document.getElementById("z-reset").onclick = () => { s = 1; x = 20; y = 20; apply(); };
  document.getElementById("z-fit").onclick = () => {
    const svg = inner.querySelector("svg"); if (!svg) return;
    const w = svg.viewBox.baseVal.width || svg.getBoundingClientRect().width, h = svg.viewBox.baseVal.height || svg.getBoundingClientRect().height;
    s = Math.min(canvas.clientWidth / (w + 80), canvas.clientHeight / (h + 80), 1.5); x = 30; y = 20; apply();
  };
}
</script>
</body>
</html>
"""

md = SRC.read_text(encoding="utf-8")
DST.write_text(build(md), encoding="utf-8")
print(f"generated {DST} ({DST.stat().st_size} bytes)")
