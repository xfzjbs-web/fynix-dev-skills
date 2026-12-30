# 【fynix】安装、恢复与验证

原经验库为 `D:/vibe-coding-实操经验整理`。此仓库是独立的私有快照。保留完整目录，检索器需要同级规则、索引、项目提示词及辅助脚本。安装前先验证，遇到已有副本时使用其他空目录。

## 1. 取回固定版本

使用有权读取私有仓库的 GitHub 账号。下面以 Windows PowerShell 为例，恢复到用户目录下的独立新目录。去掉 `--branch backup-2026-12-31` 可以取得主分支最新内容。

```powershell
$dest = Join-Path $HOME 'fynix-dev-skills-restore'
if (Test-Path -LiteralPath $dest) { throw '请选择新的恢复位置，保留已有文件。' }
git clone --branch backup-2026-12-31 --single-branch https://github.com/xfzjbs-web/fynix-dev-skills.git "$dest"
if ($LASTEXITCODE -ne 0) { throw '克隆未完成' }
Set-Location -LiteralPath $dest
git status --short
python -X utf8 -B verify_snapshot.py
```

校验脚本使用标准库，只读取快照文件。它确认清单所列文件保持一致。核实版本来源时，另将 `git rev-parse HEAD` 与 GitHub 所选标签对应的提交对比。

## 2. 验证规则与验收入口

```powershell
python -X utf8 -B scripts/case_counts.py
python -X utf8 -B scripts/replay_starts.py
python -X utf8 -B scripts/task_rules.py 自动剪辑工具 "摄像在传输队列暂停指定文件" --mode 功能 --start --brief
python -X utf8 -B scripts/studio_verify.py plan mix
python -X utf8 -B -m unittest discover -s tests
```

在该快照下，统计应为 339 个独立案例，30 条回放的目标编号和要点均匹配，队列首条为 `7c4151fe`。`plan mix` 只展示计划。检查单测报告末尾的失败、错误和跳过数。测试总数包含浏览器助手用例，缺少项目源码或浏览器时会有未执行项。

| 使用范围 | 需要的环境 |
| --- | --- |
| 开工、案例统计、回放、验收计划 | Python 3.10+，标准库。备份版实测 Python 3.14.3 |
| `run`、`prove` | 工作台本机源码和原有 Node 测试，实测 Node 24.14.0。仅在核准过的项目目录运行。`prove` 需要可写的临时副本空间 |
| `probe` | 现有 Python Playwright、Edge、Chromium、Node 与项目对应源码。Windows 本机可用 `py -3.14 -X utf8 -B scripts/studio_verify.py probe all` |
| 真实业务验收 | 另行确认隔离测试站、账号、版本、样本与操作权限。本仓库不分发或启动站点 |

## 3. 接入技能

若只需要使用开工检查，可把下方文字发给需要的开发会话，把路径换成实际恢复位置。首次用复制出来的快照时，说明所有经验库引用均以该恢复位置为准。

> 请读取恢复目录下 skills/fynix-dev-start/SKILL.md，使用同目录树的 scripts/task_rules.py 识别一项本次适用的反例与通过条件。仅核实当前项目，不重复已完成的操作。

需要长期使用时，先审查技能内容。按 [Codex 技能发现说明](https://learn.chatgpt.com/docs/build-skills)，可将技能目录放入用户级 `$HOME/.agents/skills` 或项目级 `.agents/skills`。下面只在目标不存在时为开工技能创建 Windows 目录联接，保留原库文件，避免维护两份代码。

```powershell
$root = (Get-Location).Path
$source = Join-Path $root 'skills/fynix-dev-start'
$base = Join-Path $HOME '.agents/skills'
$target = Join-Path $base 'fynix-dev-start'
if (-not (Test-Path -LiteralPath (Join-Path $source 'SKILL.md'))) { throw '请从经验库根目录操作' }
if (Get-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue) { throw '已有同名技能，请先核对当前指向' }
New-Item -ItemType Directory -Path $base -Force | Out-Null
New-Item -ItemType Junction -Path $target -Target $source
Get-Item -LiteralPath $target | Select-Object FullName,Target
```

既有同名技能保留原状。按需合并 [项目指令示例](../examples/AGENTS.example.md)，不要覆盖原有接续或权限说明。`vibe-error-sync` 属于可选技能，备份移除了接收地址。只有用户对来源会话和接收方明确授权后，才在本机另行配置。备份、恢复和目录联接均不授予投递权限。

### 迁移到不同目录

- `task_rules.py` 会从脚本位置定位规则库。文档中的旧绝对路径、启动提示和可选投递目录仍需按实际路径核对。`%USERPROFILE%` 表示当前账号主目录，PowerShell 中可用 `$HOME`。先校验原始快照，在工作副本内调整。
- 项目目录和经验库目录是两件事。`scripts/fynix_hooks.py` 的 `ROOTS`、自动剪辑外层识别和复刻台工作树校验，`scripts/studio_verify.py` 的 `STUDIO_ROOT` 及相关测试均有本机约定。更换业务目录应逐项核对，未知项目先用通用规则。不要扩大项目匹配范围。
- `scripts/hook_trial.ps1` 的状态查询按本机 Python 3.14 安装位置查找。换机时先核解释器路径。没有 Codex CLI 也可以单独使用开工检索。

## 4. 可选的本机 Hooks

查看[配置模板](../examples/hooks.example.json)与[提醒说明](../项目提示词/开发过程提醒.md)。模板内两个路径未配置。分别替换 `REPLACE_PYTHON_EXE` 和 `REPLACE_SKILLS_ROOT`，使用正斜杠和可信绝对路径。只合并所需事件到用户现有的 Hooks 配置，保留其他来源，不要直接覆盖。安装前核对命令、脚本和可访问目录。

```powershell
& ./scripts/hook_trial.ps1 Status
& ./scripts/hook_trial.ps1 Review
```

按 [Codex 审核说明](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks) 进入 `/hooks`，检查 `PreToolUse` 与 `PostToolUse` 两条定义对应的来源和脚本。本机信任由使用者决定，备份不携带信任。若原会话已有进行中的任务，等正常工具动作后核实提醒，无需为此重跑业务或重启正在工作的进程。要暂停提醒可用 `& ./scripts/hook_trial.ps1 Pause`，恢复用 `Resume`。

## 5. 后续更新和回退

保持远程仓库私有。源库更新后，只复制技能、规则、脚本、案例索引、分析和测试。保留 VES 编号，移除实际收件地址、来源会话标识和个人目录。不要上传会话、凭据、素材、业务代码、运行数据库及未整理的收件箱。

在单独分支检查变动和脱敏结果，更新快照说明及 `SHA256SUMS`，运行校验和回归。已有标签保持只读，新快照用新标签。回退时克隆旧标签到新的空目录，核验后再切换本机指向，勿覆盖开发中的改动。
