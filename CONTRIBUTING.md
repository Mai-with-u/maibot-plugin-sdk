# 贡献指南

感谢你对 maibot-plugin-sdk 的关注。

## 开发环境

```bash
git clone https://github.com/Mai-with-u/maibot-plugin-sdk.git
cd maibot-plugin-sdk
uv sync --locked --extra dev
```

## 代码规范

- 使用 [Ruff](https://docs.astral.sh/ruff/) 进行格式化和 lint
- 使用 [Mypy](https://mypy-lang.org/) 进行类型检查
- 提交前运行下列检查。发版脚本的单元测试使用 Python 3.12。

```bash
uv run --locked --extra dev ruff check maibot_sdk/ .github/scripts/
uv run --locked --extra dev ruff format --check maibot_sdk/ .github/scripts/
uv run --locked --extra dev mypy maibot_sdk/
uv run --locked --extra dev pytest
uv run --no-project --python 3.12 python -m unittest discover -s .github/scripts
```

## 提交流程

1. Fork 本仓库
2. 创建特性分支: `git checkout -b feature/xxx`
3. 将面向插件作者的改动写入 [CHANGELOG.md](CHANGELOG.md) 的 `[Unreleased]`，按需注明 Host 要求和迁移方式
4. 提交更改并确保通过 lint 和测试
5. 发起 Pull Request 到 `main` 分支

## 版本号

按 [Semantic Versioning](https://semver.org/lang/zh-CN/) 评估本次变更对插件作者的影响。

- MAJOR 用于不兼容的公开 API 变更，例如删除仍受支持的参数或直接重命名关键字参数。
- MINOR 用于向后兼容的新功能和弃用声明。
- PATCH 用于向后兼容的问题修复。

普通 PR 保持版本号不变。维护者通过 [Prepare Release](docs/release.md) 统一更新版本、准备发版 PR 并发布。
