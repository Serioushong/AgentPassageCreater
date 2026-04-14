# DailyHotArticle — Agent 说明

- 产品需求 Markdown：[tasks/prd-ai-article-collaboration.md](tasks/prd-ai-article-collaboration.md)
- Ralph 任务 JSON（**唯一执行清单**）：[scripts/ralph/prd.json](scripts/ralph/prd.json)。根目录 [prd.json](prd.json) 仅为副本/IDE 方便时可与前者同步，**以 `scripts/ralph/prd.json` 为准**。
- 后端：FastAPI、Python 3.11+、uv；默认决策见 PRD 中「已采纳默认决策」表。
- 运行 Ralph：在仓库根目录使用 **Git Bash**（或 WSL）执行 `bash scripts/ralph/ralph.sh`（需已安装 `jq` 与 Amp 或 Claude Code）。
