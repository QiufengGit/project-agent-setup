# Codex 项目权限

仅在用户要求初始化或补全 Codex 工作区时执行。任务、笔记和项目技能继续放在 `.agents/`。该目录可写后，项目里的技能也可编辑，变动前核对来源与范围。

## 初始化

1. 在目标工作区根检查 `.codex/`、`.codex/config.toml` 和 `.agents/` 的实际路径。遇到符号链接、外部挂载或权限冲突时先核实边界。不要对内部工程逐个配置。
2. 缺少配置文件时，按需创建 `.codex/`，将[最小配置](../assets/codex-config.toml)原样写入 `.codex/config.toml`。按新建方式写入，避免覆盖并发修改。该项目配置可跟随 Git 保存。只读预览时不写文件。
3. 已有等效配置时保持原样。只有无冲突时才合并缺项，确保 `default_permissions` 位于 TOML 顶层，已有注释和其他表保持原样。保留自定义权限、明确的只读限制、托管策略及旧式 `sandbox_mode` 或 `sandbox_workspace_write`。有冲突时说明具体设置，不直接切换策略。
4. 当前沙箱保护 `.codex/` 和 `.agents/` 时，按需为本次具体写入申请权限。保持目录原名和系统权限，不启用完全访问，不更改账号的信任列表、审批或网络设置。

## 生效与验证

Codex 仅自动加载受信任项目的配置。首次打开项目时由用户确认信任。配置继承 `:workspace`，对有效工作区根下的 `.agents/` 增加写权限。额外附加的工作区根也会使用这一规则。

从项目根正常新开会话，不指定 `--sandbox` 或 `--approve-for-me` 等覆盖权限的预设。在新沙箱内对 `.agents/` 做一次临时文件的写入、读回和清理，核对 `.git/`、`.codex/` 和 `.aws/` 仍受保护。不要修改实际任务或技能来测试。旧会话的单次授权写入不能证明新配置已生效。无法实测时说明已配置和待验证的部分。

参阅 [Codex 权限配置](https://developers.openai.com/codex/permissions) 和 [项目配置与信任](https://developers.openai.com/codex/config-basic)。
