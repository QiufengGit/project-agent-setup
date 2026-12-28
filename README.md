# Project Agent Setup

让科研项目在换账号、换机器或换 Agent 后仍能找回任务、决策和每个版本的成果。三个 Skill 可以配合使用，也可单独安装。

| Skill | 什么时候用 | 做什么 |
| --- | --- | --- |
| [project-workspace](skills/project-workspace/SKILL.md) | 初始化、整理、交接或恢复项目 | 管理目录和任务入口，把默认 Git 规则写进目标项目的 `AGENTS.md` |
| [project-notes](skills/project-notes/SKILL.md) | 形成有长期价值的判断 | 在 `.agents/notes/` 保存提案、决策理由、验证依据和后续修订 |
| [project-git](skills/project-git/SKILL.md) | 保存版本、管理成果、同步或恢复历史 | 分离本轮改动，优先跟踪任务、笔记和 `results/`，验证提交与远程状态 |

## 从 GitHub 安装

在目标项目目录执行。安装器需要 Node.js 和 npm。

```bash
npx skills@1.7.0 add QiufengGit/project-agent-setup --skill project-workspace project-notes project-git --agent codex
```

已有前两项且只需新增 Git 管理时可单独安装。要获得新版初始化和笔记协作规则，请使用上面的完整命令更新三项。更新前保留自行修改过的技能内容。

```bash
npx skills@1.7.0 add QiufengGit/project-agent-setup --skill project-git --agent codex
```

`--skill` 后也可只指定 `project-workspace` 或 `project-notes`。使用 `npx skills@1.7.0 add QiufengGit/project-agent-setup --list` 查看可安装项。默认项目级安装，跨项目使用可加 `--global`。安装器可能生成 `skills-lock.json`，核实来源和目录约定后处理。

## 第一次使用

安装完成后在目标项目中给 Agent 发送以下指令。

> 用 $project-workspace 初始化当前项目，按 $project-git 建立 Git 基线。保留独立代码仓库，检查被忽略的任务、笔记和成果，完成后告诉我提交号和未纳入的内容。

对于已有工作区，让 Agent 更新既有的工作区约定块并保留其他规则。安装操作只提供 Skill。首次初始化时，Agent 会检查仓库边界，复用已有 Git 仓库，在独立且尚未受管理的工作区执行 `git init`，检查后提交可分享的初始内容。只安装 `project-workspace` 也能使用基本 Git 流程。

如需自动推送，在相应项目中明确允许的目标和范围。例如，确认远程地址与分支无误后可使用下面的授权说明。

> 本项目允许把我授权的工作成果自动推送到 origin 的 main 分支，正式发布时一并推送对应的带注释标签。远程目的地变化时重新核实。

自动提交和推送由 Agent 在初始化、重要阶段完成、独立版本完成或正式交接时执行，不安装 Git hooks、后台守护进程，也不会为每次保存或对话生成提交。已有长期授权在其范围内沿用。没有远程、没有推送授权或推送失败时，保留本地提交并说明同步状态。只读或明确要求暂缓提交时遵循用户要求。

## 默认跟踪什么

| 项目内容 | 处理方式 |
| --- | --- |
| `AGENTS.md`、各级 `README.md` | 记录目录约定、导航和重要入口变化 |
| `.agents/tasks/YYYY-MM-DD-topic/` | 默认提交进度、阶段结论、证据入口与下一步。每项持续任务保留一个恢复入口 |
| `.agents/notes/`、`.agents/skills/` | 提交长期决策及其生命周期变化、可共享的项目技能与相关模板 |
| `results/YYYY-MM-DD-topic/` | 重点跟踪复现源码、配置、数据表、图表、报告及正式 PDF、源码包等交付物。允许在日期目录上层分类 |
| `scripts/`、`resources/` | 保存通用脚本、必要资源及其来源、版本或校验信息 |
| `code/` | 跟踪本仓库自有源码。内部独立仓库分别提交，父仓库记录相对路径、来源、提交和必要差异 |
| 本机环境、凭据、受限数据、临时文件 | 排除或脱敏。`.agents/.gitignore` 精确忽略 `/local.md`，避免连带忽略任务和笔记 |

日期标识任务或运行。同一成果在原目录迭代，Git 保存历史版本。旧版已可恢复且新版通过验证后，工作目录可只保留当前交付。独立实验另存运行记录。对大型文件，使用已配置的 Git LFS 或可验证的外部索引。详见[成果、独立仓库与同步](skills/project-git/references/versions.md)。

## 一个版本怎样保存和恢复

假设一份报告从 v1 修订到 v2。分别在两个版本完成时让 Agent 执行下面的任务，把版本号换成当前版本。

> 用 $project-git 保存本次报告 v2。核对源文件、数据表、图表和正式交付物，更新关联任务和笔记。只提交本轮成果，保留其他人的暂存修改，报告本地提交和远程状态。

同一次修订更新了报告、任务和决策时，三者一起进入一个 commit。单独形成的决策或仅有进度变化的正式交接也可以独立提交。正式发布时再创建带注释的标签。查找历史内容时可用以下命令，路径和版本替换为自己的记录。

```bash
git log --oneline -- results/2026-01-02-study/
git log --oneline -- .agents/tasks/2026-01-02-study/state.md
git show v1:results/2026-01-02-study/README.md
```

换机器还需要取回独立仓库、外部大文件并恢复本机环境。已提交到本地的版本只有成功同步后才能从远程取得。任务记录不会恢复已经退出的训练作业或完整聊天历史。

## 可选的本地检查工具

三个 Skill 都可以直接配合 Git 命令使用。`project-git` 附带 [checkpoint.py](skills/project-git/scripts/checkpoint.py)，需要 Python 3.8+ 和 Git。下面的命令从目标仓库根执行，假设已项目级安装。全局安装时使用实际脚本路径。

```bash
python3 .agents/skills/project-git/scripts/checkpoint.py
```

默认只读。重点检查 `ignored`、`private`、`large`、`nested/link`、`index/conflict` 和删除项。`review` 仅表示路径可供审查，仍须检查文件正文、来源和本轮归属。单文件体积复核提示默认为 50 MiB，可用 `--large-mib` 调整。指定 `--commit` 和逐个核实的文件路径才会提交，工具本身不推送。操作示例见 [project-git](skills/project-git/SKILL.md)。

## 本地安装与开发

各目录是独立的安装单元。分享时保留所选 Skill 的整个目录，包含其中的模板、脚本和引用资料。原仓库只维护通用规则和工具，项目的实际任务、数据和决策留在各自仓库。

```bash
npx skills@1.7.0 add /path/to/project-agent-setup --skill project-workspace project-notes project-git --agent codex
```

也可在仓库根用 `npm pack` 生成本地归档。包只带 README、包元数据和 `skills/`，没有自动安装脚本。在目标目录安装本地归档后，从解包目录导入需要的 Skill。

```bash
npm install --no-save --package-lock=false --ignore-scripts /path/to/project-agent-setup-0.2.0.tgz
npx skills@1.7.0 add ./node_modules/project-agent-setup --skill project-git --agent codex
```

在源码仓库根运行 `python3 -B -m unittest discover -s tests -v`。测试使用临时工作树、独立测试身份和本地裸仓库，不连接外部服务器。
