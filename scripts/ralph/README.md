# Ralph 在本仓库中的用法

`ralph.sh` 会从**本目录**读取 `prd.json`、`prompt.md`（Amp）或 `CLAUDE.md`（Claude Code）、并写入 `progress.txt`。

## 前置条件

- [jq](https://jqlang.github.io/jq/) 在 PATH 中
- 已安装并登录其一：[Amp CLI](https://ampcode.com) 或 [Claude Code](https://docs.anthropic.com/en/docs/claude-code)
- 本仓库已 `git init` 且存在可切换的分支（Ralph 会按 `prd.json` 的 `branchName` 建分支）

## Windows

本仓库内的 `ralph.sh` 已去掉 `tee /dev/stderr`（部分 Git Bash 环境无该设备文件），输出仍通过 `2>&1` 合并进 Ralph 的完成检测逻辑。

在 **Git Bash** 中从仓库根目录执行：

```bash
# 默认 Amp，最多 10 轮
bash scripts/ralph/ralph.sh

# 使用 Claude Code，最多 5 轮
bash scripts/ralph/ralph.sh --tool claude 5
```

PowerShell 中若已安装 Git，可：

```powershell
& "C:\Program Files\Git\bin\bash.exe" -lc "cd /d/PythonAi/DailyHotArticle && bash scripts/ralph/ralph.sh --tool claude 5"
```

## 与根目录 `prd.json` 的同步

当前 Ralph 使用 `scripts/ralph/prd.json`。若你在根目录维护 `prd.json`，修改后请复制到本目录：

```bash
cp prd.json scripts/ralph/prd.json
```
