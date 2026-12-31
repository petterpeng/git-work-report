# Git Work Report

> 根据本地 Git 提交及实际变更，生成可直接用于工作汇报的中文周报、月报、年报。

不只是统计提交次数，而是识别有价值的业务和工程成果：合并同一个需求的前后端改动，过滤琐碎开发配置，避免把一个功能拆成多条。每份报告附逐仓库核查表，包括零提交仓库。

## 功能

- 单仓库、多仓库及指定工作区内自动发现仓库（默认最多向下 4 层）。
- 按日期、作者邮箱筛选本地分支、远端跟踪分支和 HEAD。
- 根据实际代码差异核实工作成果，而非仅凭提交标题推测。
- 默认输出简洁的中文编号工作明细及提交数核查表。
- 只读：不 fetch、不切换分支、不提交、不推送、不读取未提交变更。

## 安装

需要 Git、Python 3.9+（含 IANA 时区数据；缺失时可安装 `tzdata`），以及支持 Agent Skills、能执行终端命令并访问本地仓库的智能体。

在 macOS / Linux 中，可安装到共享 Skills 目录：

```sh
mkdir -p ~/.agents/skills
git clone https://github.com/petterpeng/git-work-report.git ~/.agents/skills/git-work-report
```

如果目标目录已经存在，请先自行备份或使用原安装目录，不要覆盖个人版本。Windows 可将仓库下载至智能体支持的用户级 Skills 目录，并确认 Git 与 Python 可执行。

| 智能体 | 状态 |
| --- | --- |
| OpenAI Codex（CLI / IDE） | 已在实际 Codex 工作流使用 |
| Claude Code | 支持 Agent Skills；本 Skill 待端到端验证 |
| Cursor | 同上 |
| Gemini CLI | 同上 |
| GitHub Copilot Agent | 同上 |
| DeepSeek Harness (DSH) | 同上；支持共享 `~/.agents/skills` |
| JetBrains AI Assistant / Codex ACP | 同上 |

若智能体不扫描共享目录，将整个 `git-work-report` 文件夹安装到该智能体的 Skills 目录。不要只复制 `SKILL.md`，还需要 `scripts/collect_git.py`。

## 使用

**单仓库**：打开仓库根目录，然后对智能体说：

> 使用 git-work-report 生成本周工作报告。

**多仓库**：打开包含多个 Git 仓库的项目总目录，或明确提供目录：

```text
workspace/
├── backend/        # 独立 Git 仓库
├── frontend/       # 独立 Git 仓库
└── services/
    ├── orders/     # 独立 Git 仓库
    └── payments/   # 独立 Git 仓库
```

> 使用 git-work-report，统计 workspace 下所有仓库本月的个人开发成果。

**分散的仓库**：在请求中列出多个仓库的本地路径即可；无需修改脚本或配置远端地址。

默认使用各仓库的 `git config user.email` 识别本人提交。有多个历史邮箱时，向智能体明确提供需要匹配的邮箱。默认时区为 Asia/Shanghai，可指定其他时区。

## 报告示例（虚构）

1. 新增报销人员统计及详情查询功能；
2. 报销审批流程新增部门负责人角色；
3. 统一对外接口的身份认证规则；

### 核查记录

| 本地仓库 | 本人提交数 |
| --- | ---: |
| backend | 3 |
| frontend | 2 |
| services/orders | 0 |
| services/payments | 1 |
| 合计 | 6 |

## 命令行采集（可选）

在本仓库目录下执行：

```sh
# 当前 Git 仓库：将 --repo 替换为实际路径
python3 scripts/collect_git.py --repo /path/to/backend --start 2026-01-01 --end 2026-01-31

# 多仓库工作区
python3 scripts/collect_git.py --workspace /path/to/workspace --start 2026-01-01 --end 2026-01-31

# 指定多个仓库及作者
python3 scripts/collect_git.py --repo /path/to/backend --repo /path/to/frontend --start 2026-01-01 --end 2026-01-31 --email dev@example.com
```

脚本输出 JSON 证据及核查表，智能体再结合 Git diff 生成报告。脚本本身不调用大模型。

## 隐私与边界

采集脚本仅执行本地 Git 命令，不主动访问网络。生成报告时，代码差异、提交信息等可能被智能体发送给其模型服务，请遵守公司的源代码与数据保密规则，并只授权需要统计的仓库。不要把采集 JSON 或实际工作报告提交到本仓库。

Git 提交不等于上线、验收或实际工时。非 Git 工作应手工补充，报告中不虚构成果。

## License

MIT
