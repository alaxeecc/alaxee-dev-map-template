# alaxee-dev-map-template · 开发树（可独立成仓的模板目录）

> 出处：远黛仓库 `docs/DEV_MAP.md` 长出来的可复用形态（2026-12-09）。**模板仓已上线：[alaxeecc/alaxee-dev-map-template](https://github.com/alaxeecc/alaxee-dev-map-template)**（开了 Template 开关）——新项目开仓选 “Use this template” 即可；本目录是同一份内容在本仓库的副本，老项目也可以只拷需要的文件。
> **固定跳转链接：<https://alaxeecc.github.io/alaxee-dev-map-template/>** —— 会自动跳到 `tools/dev-map-viewer.html`，适合加入收藏夹；页面本体随模板仓更新，仓库最新版自动生效。
> 适用：任何用 git 的仓库，想要一份长期有效的「开发进度主干」：一层一层看什么做完了、什么卡在等决定、什么废弃了。

## 目录内容

| 路径 | 干嘛 |
|---|---|
| `docs/DEV_MAP.md` | 开发树骨架（图例 ✅🔄⬜⏸🌱🪓 + mermaid 主干 + 表格 + 更新契约） |
| `docs/DEV_MAP.html` | 单文件查看器（状态分栏、待你处理提示、开发线折叠图、搜索/筛选；无需网络） |
| `scripts/build_dev_map_html.py` | md→html 生成器（仅标准库）：改 md 后 `python scripts/build_dev_map_html.py` 重生成 |
| `tools/dev-map-viewer.html` | 独立单文件查看器：双击即开；拖入仅临时预览不会自动更新；记住仓库里的 `docs/DEV_MAP.md` 后下次打开自动读最新；有“脑图（可缩放）”视图；可编辑“✎ 主人备注”并写回/下载为带备注的 `docs/DEV_MAP.md`；私有仓可“一键打开预填只读 token 表单”+“读取仓库列表” |
| `index.html` / `.nojekyll` | GitHub Pages 跳转入口：固定链接打开后自动跳到查看器 |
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

## 模板仓怎么维护

线上模板仓：[alaxeecc/alaxee-dev-map-template](https://github.com/alaxeecc/alaxee-dev-map-template)（Template 开关已开）。以后模板改进：先改本目录、再整包同步线上；固定链接已启用 GitHub Pages（2026-12-09 API 确认：source `main` / `/`，status `built`）：<https://alaxeecc.github.io/alaxee-dev-map-template/>。

## 纪律（和远黛一致）

- 同提交更新树；废弃写日期+原因+复活方式；图例只有六种；
- 树只放主干（节点 ≤ ~60），多了收「已完成·历史」或移 archive；
- 别手改 `docs/DEV_MAP.html`（生成物）。
