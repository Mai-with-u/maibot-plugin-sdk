# 发布 maibot-plugin-sdk

维护者从 `main` 运行 **Prepare Release**，在发版 PR 上完成全部 CI。合并后，**Publish SDK** 核对代码一致性，在 `main` 构建并验证 wheel 和 sdist。通过 `pypi` 环境审批后上传这两个包，最后创建指向合并提交的 Git 标签和 GitHub Release。手动创建标签或 Release 不会触发上传。

## 准备发版

1. 核对上一个标签以来的改动，将面向插件作者的内容写入 [CHANGELOG.md](../CHANGELOG.md) 顶部的 `## [Unreleased]`。按需使用 `### 主要功能` 和 `### 细节`，至少写一条以 `- ` 开头的记录。
2. 按[版本规则](../CONTRIBUTING.md#版本号)选择正式版本。检查旧插件的关键字参数、返回值、权限和 Host 协议是否仍然兼容。涉及新 Host 能力时写明升级顺序。
3. 在 **Actions → Prepare Release → Run workflow** 选择 `main`，输入 `X.Y.Z`。目标版本必须高于当前项目和 PyPI 上的版本，且标签 `vX.Y.Z` 尚未使用。
4. 审查自动创建的 `release/vX.Y.Z` → `main` PR。若页面显示 **Approve workflows to run**，由有写权限的维护者批准运行。确认版本、说明、兼容性和全部 CI 结果后合并。
5. 由 `pypi` 环境的审批人核对版本、提交 SHA 和分发包产物 ID 后批准部署。完成后核对 [PyPI 文件](https://pypi.org/project/maibot-plugin-sdk/#files)及 [GitHub Releases](https://github.com/Mai-with-u/maibot-plugin-sdk/releases)。

`pyproject.toml` 的 `project.version` 是版本来源。工作流用 `uv version` 同步项目和锁文件，并为直接加载源码的 MaiBot Runner 同步 `maibot_sdk.__version__`。准备发版时按北京时间生成日期，保留空的 `[Unreleased]`。发布说明取自合并提交中该版本的正文，修改说明时请编辑 CHANGELOG。

## 合并前后检查

- **PR** 执行完整 [CI](../.github/workflows/ci.yml)。Ruff、Mypy、发版脚本测试和 Python 3.10 至 3.13 测试通过后，构建任务检查版本与变更记录，分别在独立环境安装 wheel 和 sdist。发版 PR 还要求 CI 检出的预合并提交与发版分支最新提交的 Git 文件树一致。
- **合并到 main** 后不再运行全量 CI。只有 `pyproject.toml` 变化时才触发 [Publish SDK](../.github/workflows/publish.yml)。若项目版本未变，检查结束后跳过构建和发布。
- **版本提升** 时，工作流按合并提交 SHA 定位本仓库的 `release/vX.Y.Z` → `main` PR。它读取该 PR 记录的来源提交，核对其 Git 文件树与 `main` 合并提交一致。Squash 合并可以改变提交 SHA，文件内容和路径必须与 PR 测试时一致。
- **正式构建和上传** 使用 `main` 合并提交构建并独立安装两个分发包。审批通过后，上传任务按本次正式构建的产物 ID 下载分发包，使用 PyPI Trusted Publishing。只有该任务拥有 OIDC 权限。上传成功后，独立任务使用同一份产物中的说明创建 Release。

## 首次启用

| 位置 | 设置 |
| --- | --- |
| GitHub → Settings → Actions → General | 保持 `GITHUB_TOKEN` 默认只读，启用 **Allow GitHub Actions to create and approve pull requests**。准备工作流单独申请分支和 PR 写权限，只创建 PR，留给维护者审查。 |
| GitHub → Rules → Rulesets → `main` | 强制通过 PR 合并、解决审查对话并与基线同步，禁止强推和删除。将 GitHub Actions 的 `lint`、`test (3.10)` 至 `test (3.13)` 和 `build` 设为必需检查，管理员也必须通过。另设审查规则要求 1 人批准，推送更改后重新审批，仅允许管理员在合并 PR 时绕过这条审查规则。 |
| GitHub → Rules → Rulesets → `v*` 标签 | 禁止更新和删除，保留发布工作流创建新标签的权限。 |
| GitHub → Environments → `pypi` | 部署分支仅允许 `main`。配置发布审批人，审批前核对本次合并提交。 |
| PyPI → Publishing | 核对项目 `maibot-plugin-sdk` 的 Trusted Publisher 为 `Mai-with-u/maibot-plugin-sdk`、工作流 `publish.yml`、环境 `pypi`。 |

## 故障处理

- **分支已推送，PR 创建失败**。检查 Actions 创建 PR 的权限，从已有的 `release/vX.Y.Z` 分支补建 PR，核对分支内容后再合并。
- **合并前又有改动进入 main**。同步最新 `main`，核对新增的 `[Unreleased]` 条目，将本次包含的内容归入目标版本，重新跑 CI。
- **文件树不一致**。查看日志中的 PR 提交、检出提交及各自的文件树。若已合并，先核对差异和版本占用，通过新的发版 PR 让最终代码完整通过 CI。
- **上传任务失败**。检查 PyPI 上该版本的文件。没有文件时，排除错误后重跑失败任务。若已上传部分文件，先核对已上传文件和原始产物的哈希，保留本次产物并处理缺失文件，避免用重新构建的包拼接同一版本。
- **PyPI 已成功，GitHub Release 创建失败**。在原 Actions 运行中选择 **Re-run failed jobs**，只重跑失败任务。已有标签必须指向原合并提交。标签指向异常时，先核对提交和发布记录，不移动已有标签。
