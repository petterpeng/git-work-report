# Git Work Report

**程序员的周报 / 月报助手：不用再手动翻查、汇总多个 Git 仓库。打开项目工作区，问 AI 一句话，就能把不同仓库的个人提交转化为可直接粘贴的工作成果。**

`Git Work Report` 是一个面向开发者的 Agent Skill，支持 Codex 等具备 Skills 和本地终端能力的智能体。

| 以前 | 使用 Git Work Report |
| --- | --- |
| 挨个打开前端、后端、各子项目查看提交 | 自动发现工作区内的 Git 仓库 |
| 逐条阅读提交说明，判断具体做了什么 | AI 结合提交和实际代码差异归纳成果 |
| 手工合并重复事项，筛掉环境配置等小改动 | 按业务价值归并，过滤无需单列的变更 |
| 整理格式、核对是否漏掉仓库 | 输出简洁的工作明细和逐仓库核查表 |

## 一句话生成工作报告

![Git Work Report 模拟使用效果：一句话自动采集四个虚构 Git 仓库的提交，生成三条成果及核查表](demo.png)

> **上图为模拟演示**，所有项目名称、提交数量和业务成果均为虚构，不包含真实工作数据。

适用于开发周报、月报、年度成果、阶段复盘。无需写冗长的 Commit Message，也不需要为每个仓库配置 GitHub / GitLab API。

## 为什么不直接让 AI 总结 git log？

普通的提交日志容易漏掉子仓库、把前后端的同一功能统计两次，或者用简单配置和代码格式化凑成果。

本 Skill 将确定性的证据采集交给 Python 脚本，将业务语义归纳交给 AI：

- **自动覆盖多仓库**：递归发现指定工作区内的 Git 仓库，默认深度 4 层，也支持单独指定多个路径。
- **只统计本人**：默认读取各仓库的 `git config user.email`，支持多个历史邮箱。
- **看实际变更**：结合 Git diff 核实，对同一业务成果进行跨仓库归并，拒绝凑数。
- **结果可核查**：以简洁的一行一项呈现，每个仓库的提交数都列出，包括 0 条提交的仓库。

## 快速安装

### 方式一：直接让智能体安装（推荐）

打开你正在使用的 AI 编程工具，直接复制下面这句话发送给它：

> 请帮我从 https://github.com/petterpeng/git-work-report 安装 git-work-report Skill，放到你支持的全局 Skills 目录，保留完整的 SKILL.md 和 scripts/collect_git.py，并确认可以正常识别和调用。若已经安装，请不要覆盖原版本。

智能体会根据自身支持的目录完成安装，不需要你手动敲命令。安装完成后，在自己的项目工作区中直接说「生成本周工作报告」即可。

依赖：Git、Python 3.9+（含 IANA 时区数据；缺失时可安装 `tzdata`），以及支持 Agent Skills、可执行终端命令并访问本地仓库的智能体。

### 方式二：命令行安装（可选）

macOS / Linux（支持通用 Skills 目录的智能体）：

```sh
mkdir -p ~/.agents/skills
git clone https://github.com/petterpeng/git-work-report.git ~/.agents/skills/git-work-report
```

如果目录已经存在，请先备份，不要覆盖个人版本。Windows 用户可将仓库下载至对应智能体的用户级 Skills 目录，并确认 Git 与 Python 可执行。

### 智能体兼容性

| 智能体 | Agent Skills 支持 |
| --- | --- |
| OpenAI Codex（CLI / IDE） | 支持 |
| Claude Code | 支持 |
| Cursor | 支持 |
| Gemini CLI | 支持 |
| GitHub Copilot Agent | 支持 |
| DeepSeek Harness（DSH） | 支持 |
| TRAE | 支持 |

不同智能体的 Skills 目录可能不同。如果不扫描共享目录，将整个 `git-work-report` 文件夹安装至对应工具支持的 Skills 目录，保留 `SKILL.md` 及 `scripts/collect_git.py`。TRAE 国内版全局目录为 `~/.trae-cn/skills/`，也支持项目级 `.trae/skills/`；使用项目级 `.agents/skills/` 时，可在「设置 → 技能与命令」中启用该目录。

## 三种仓库使用方式

| 场景 | 对智能体说 |
| --- | --- |
| 单仓库（打开当前项目） | 使用 git-work-report 生成本周工作报告 |
| 多仓库（打开项目总目录） | 统计当前工作区下所有仓库，生成本月个人开发成果 |
| 不同目录的仓库 | 统计 /path/to/backend、/path/to/frontend 两个仓库上月的成果 |

典型多仓库目录：

```text
workspace/
├── backend/        # 独立 Git 仓库
├── frontend/       # 独立 Git 仓库
└── services/
    ├── orders/     # 独立 Git 仓库
    └── payments/   # 独立 Git 仓库
```

默认时区为 Asia/Shanghai。也可以指定起止日期、时区以及本人使用过的多个 Git 邮箱。不需要配置远端仓库地址。

## 命令行采集（可选）

在 Skill 目录下执行：

```sh
# 单仓库
python3 scripts/collect_git.py --repo /path/to/backend --start 2026-01-01 --end 2026-01-31

# 多仓库工作区
python3 scripts/collect_git.py --workspace /path/to/workspace --start 2026-01-01 --end 2026-01-31

# 指定多个仓库和作者
python3 scripts/collect_git.py --repo /path/to/backend --repo /path/to/frontend --start 2026-01-01 --end 2026-01-31 --email dev@example.com
```

脚本输出 JSON 证据及核查表，不调用大模型；智能体再结合 Git diff 生成报告。

## 隐私与边界

- 脚本只读取本机 Git 历史，不 fetch、不切换分支、不提交、不推送、不读取未提交变更。
- 智能体分析时，提交信息、代码差异等可能进入其模型服务。请遵守公司的代码保密要求，只授权需要统计的仓库，不要公开实际工作报告及采集 JSON。
- Git 提交不等于上线、验收或实际工时。Git 中不可见的工作需手动补充，不虚构成果。

## License

MIT
