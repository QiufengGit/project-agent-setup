# Project Agent Setup

三份轻量的项目管理 Skill，可以单独安装，也可以配合使用。

| Skill | 用途 | 入口 |
| --- | --- | --- |
| `project-workspace` | 初始化工作区，整理目录，交接和恢复任务 | [SKILL.md](skills/project-workspace/SKILL.md) |
| `project-notes` | 记录重要决策、备选方案和验证依据 | [SKILL.md](skills/project-notes/SKILL.md) |
| `project-git` | 按版本保存和恢复任务记录、笔记与成果 | [SKILL.md](skills/project-git/SKILL.md) |

在目标项目里，`.agents/tasks/` 记录任务做到哪一步，`.agents/notes/` 记录为什么这样做，`results/` 保存实验数据、图表和报告。

## 文件结构与依赖

```text
project-agent-setup/
├── skills/
│   ├── project-workspace/    # 工作区管理与目录模板
│   ├── project-notes/        # 提案与决策记录
│   └── project-git/          # 版本管理与检查脚本
├── tests/
├── package.json
└── README.md
```

手动安装时，请复制对应 Skill 的整个目录，保留 `SKILL.md` 和配套的模板、脚本。

安装器需要 Node.js 和 npm，版本管理需要 Git。使用可选的 [checkpoint.py](skills/project-git/scripts/checkpoint.py) 检查仓库时，还需要 Python 3.8 或更高版本。

## 从 GitHub 安装

在目标项目目录执行以下命令，为 Codex 安装全部三份 Skill。

```bash
npx skills@1.7.0 add QiufengGit/project-agent-setup --skill project-workspace project-notes project-git --agent codex
```

只安装其中一份时，在 `--skill` 后保留对应名称即可。默认安装到当前项目，多个项目共用时加 `--global`。

## 从本地目录安装

将路径替换为本仓库的实际位置。下面以 `project-workspace` 为例。

```bash
npx skills@1.7.0 add /path/to/project-agent-setup --skill project-workspace --agent codex
```

## 使用

新项目可以先让 `$project-workspace` 初始化工作区。它会建立目录导航，默认启用 Git，并优先沿用已有仓库。Codex 在受信任的项目中会自动加载 [`.agents/` 读写配置](skills/project-workspace/references/codex-permissions.md)。

- **继续任务**　用 `$project-workspace` 读取上次的任务记录，列出未完成的工作和下一步。
- **记录决策**　用 `$project-notes` 记下为什么选方案 B，以及哪些实验支持这个决定。
- **保存版本**　用 `$project-git` 把这版报告、图表和复现脚本一起提交，告诉我提交号。

每个独立版本完成后，Agent 会核对本次改动并单独提交。只有在远程分支已配置且获得授权后才会推送。详见[成果管理与版本恢复](skills/project-git/references/versions.md)。

## npm 本地打包（可选）

在仓库根目录运行 `npm pack`，生成 `project-agent-setup-0.2.0.tgz`。在目标项目中安装归档后，再导入需要的 Skill。

```bash
npm install --no-save --package-lock=false --ignore-scripts /path/to/project-agent-setup-0.2.0.tgz
npx skills@1.7.0 add ./node_modules/project-agent-setup --skill project-workspace --agent codex
```
