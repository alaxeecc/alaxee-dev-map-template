# alaxee-dev-map-template · 开发树（可独立成仓的模板目录）

> 出处：远黛仓库 `docs/DEV_MAP.md` 长出来的可复用形态（2026-12-09）。**本目录就是模板仓的完整内容**——想开成 GitHub 上的模板仓，原样复制 + `git init + push` 即可（步骤见下）。
> 适用：任何用 git 的仓库，想要一份长期有效的「开发进度主干」：一层一层看什么做完了、什么卡在等决定、什么废弃了。

## 目录内容

| 路径 | 干嘛 |
|---|---|
| `docs/DEV_MAP.md` | 开发树骨架（图例 ✅🔄⬜⏸🌱🪓 + mermaid 主干 + 表格 + 更新契约） |
| `docs/DEV_MAP.html` | 单文件查看器（滚轮缩放、拖拽平移、双击复位、搜索过滤、锚点目录；mermaid 走 CDN，断网时图不显示但表格完整） |
| `scripts/build_dev_map_html.py` | md→html 生成器（仅标准库）：改 md 后 `python scripts/build_dev_map_html.py` 重生成 |
| `AGENTS.snippet.md` | 贴进目标仓库 `AGENTS.md` 的「开发树纪律」（同提交更新 + 废弃必须写三样） |
| `README.md` | 本文件 |

## 在其他项目里用（15 分钟）

1. **新项目（有 Template 仓了之后）**：GitHub 上点 “Use this template”，树和纪律直接带过来。
2. **老项目套用**：
   - 拷 `docs/DEV_MAP.md` 到你的 `docs/`；想要单文件查看器，连 `docs/DEV_MAP.html` + `scripts/build_dev_map_html.py` 一起拷；
   - 把 `AGENTS.snippet.md` 的内容粘进你的 `AGENTS.md`；
   - **回填一次**：`git log --format='%h %ad %s' --date=short | tac`，认一遍主线，每个重要里程碑挂一个节点（证据写 commit hash / PR 号）；
   - 之后每条改动**同提交更新树**。
3. 只要 markdown：只拷 `docs/DEV_MAP.md` 就够了，GitHub 直接渲染 mermaid。

## 现在就靠它开模板仓（你本地操作，不需要任何授权给我）

模板仓还没建在 GitHub 上；你想建就这样（全在你本地，约 2 分钟）：

```bash
# 1) 从远黛仓库复制模板目录到一个新位置（别在原仓库里 git init）
cp -r 你的远黛仓库/templates/dev-map ~/alaxee-dev-map-template && cd ~/alaxee-dev-map-template

# 2) 初始化并推送到你建好的空仓（alaxeecc/alaxee-dev-map-template，公开或私有都行）
git init -b main && git add -A && git commit -m "init: dev-map template"
git remote add origin https://github.com/alaxeecc/alaxee-dev-map-template.git
git push -u origin main

# 3) 浏览器打开该仓库 → Settings → General → 勾上「Template repository」
```

之后任何新项目开仓都能 “Use this template”。模板仓和远黛仓库互不影响；远黛这边要改进模板时，改这里（或一并推到模板仓）。

## 纪律（和远黛一致）

- 同提交更新树；废弃写日期+原因+复活方式；图例只有六种；
- 树只放主干（节点 ≤ ~60），多了收「已完成·历史」或移 archive；
- 别手改 `docs/DEV_MAP.html`（生成物）。
