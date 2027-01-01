"""SDK 发版检查和版本同步。使用 Python 3.12，在仓库根目录运行。"""
# ruff: noqa: I001, UP006, UP035

from datetime import datetime
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from typing import Tuple
from urllib.request import urlopen
from zoneinfo import ZoneInfo

import argparse
import json
import os
import re
import subprocess
import tomllib

PACKAGE = "maibot-plugin-sdk"
PROJECT = Path("pyproject.toml")
LOCK = Path("uv.lock")
SDK = Path("maibot_sdk/__init__.py")
CHANGELOG = Path("CHANGELOG.md")
VERSION_LINE = re.compile(r'^__version__ = "([^"]+)"$', re.MULTILINE)
UNRELEASED = "## [Unreleased]"


def version_key(version: str) -> Tuple[int, ...]:
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise ValueError(f"正式版本应为 X.Y.Z，收到 {version!r}")
    return tuple(map(int, version.split(".")))


def require_newer(version: str, previous: str) -> None:
    if version_key(version) <= version_key(previous):
        raise ValueError(f"目标版本 {version} 必须高于 {previous}")


def project_version(text: str) -> str:
    project = tomllib.loads(text)["project"]
    if project["name"] != PACKAGE:
        raise ValueError(f"项目名称应为 {PACKAGE}，实际为 {project['name']}")
    version = project["version"]
    version_key(version)
    return version


def check_versions() -> str:
    version = project_version(PROJECT.read_text(encoding="utf-8"))
    sdk = VERSION_LINE.findall(SDK.read_text(encoding="utf-8"))
    packages = tomllib.loads(LOCK.read_text(encoding="utf-8"))["package"]
    locked = [package["version"] for package in packages if package["name"] == PACKAGE]
    if sdk != [version] or locked != [version]:
        raise ValueError(f"SDK 版本不一致，pyproject.toml={version}，__version__={sdk}，uv.lock={locked}")
    return version


def changelog_sections(version: str) -> Tuple[str, str]:
    text = CHANGELOG.read_text(encoding="utf-8")
    headings = list(re.finditer(r"^## .+$", text, re.MULTILINE))
    titles = [h.group() for h in headings]
    if titles[:1] != [UNRELEASED] or titles.count(UNRELEASED) != 1:
        raise ValueError(f"CHANGELOG.md 必须以唯一的 {UNRELEASED} 章节开头")
    prefix = f"## [{version}]"
    if len(titles) < 2 or sum(t.startswith(prefix) for t in titles) != 1:
        raise ValueError(f"CHANGELOG.md 的首个正式版本应为唯一的 {prefix} - YYYY-MM-DD")
    if not re.fullmatch(rf"{re.escape(prefix)} - [0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}", titles[1]):
        raise ValueError(f"CHANGELOG.md 首个正式版本标题不正确，期望 {prefix} - YYYY-MM-DD，实际为 {titles[1]}")
    datetime.strptime(titles[1][-10:], "%Y-%m-%d")
    pending = text[headings[0].end() : headings[1].start()].strip()
    end = headings[2].start() if len(headings) > 2 else len(text)
    released = text[headings[1].end() : end].strip()
    return pending, released


def require_notes(notes: str, section: str) -> None:
    if not re.search(r"^[-*] +\S", notes, re.MULTILINE):
        raise ValueError(f"CHANGELOG.md 的 {section} 章节至少需要一条变更记录")


def check_available(version: str) -> None:
    """在准备和发布两个阶段检查版本占用。网络或响应异常会终止发版。"""
    version_key(version)
    tag = f"v{version}"
    if subprocess.check_output(["git", "tag", "--list", tag], text=True).strip():
        raise ValueError(f"Git 标签 {tag} 已存在")
    with urlopen(f"https://pypi.org/pypi/{PACKAGE}/json", timeout=20) as response:
        data = json.load(response)
    if version in data["releases"]:
        raise ValueError(f"PyPI 已存在 {PACKAGE}=={version}")
    require_newer(version, data["info"]["version"])
    print(f"{tag} 可用，PyPI 当前版本为 {data['info']['version']}")


def prepare(version: str) -> str:
    previous = check_versions()
    require_newer(version, previous)
    pending, _ = changelog_sections(previous)
    require_notes(pending, "Unreleased")
    check_available(version)

    # uv 先写入 pyproject.toml 再解析依赖，先在临时目录确认锁文件可用。
    with TemporaryDirectory() as tmp:
        staged = Path(tmp)
        for path in (PROJECT, LOCK):
            copyfile(path, staged / path)
        subprocess.run(["uv", "version", "--no-sync", version], cwd=staged, check=True)
        subprocess.run(["uv", "lock", "--check"], cwd=staged, check=True)
        current = project_version((staged / PROJECT).read_text(encoding="utf-8"))
        if current != version:
            raise ValueError(f"uv 写入的版本 {current} 与目标 {version} 不一致")
        for path in (PROJECT, LOCK):
            copyfile(staged / path, path)

    source = SDK.read_text(encoding="utf-8")
    SDK.write_text(VERSION_LINE.sub(f'__version__ = "{current}"', source), encoding="utf-8")
    date = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    text = CHANGELOG.read_text(encoding="utf-8")
    heading = f"{UNRELEASED}\n\n## [{current}] - {date}"
    CHANGELOG.write_text(re.sub(r"^## \[Unreleased\]$", heading, text, count=1, flags=re.MULTILINE), encoding="utf-8")
    check_versions()
    return changelog_sections(current)[1]


def check_change(previous: str, branch: str, version: str) -> str:
    """普通提交返回空字符串，发版提交返回该版本的 Release 正文。"""
    pending, released = changelog_sections(version)
    require_notes(released, version)
    if previous == version:
        if branch.startswith("release/"):
            raise ValueError(f"发版分支 {branch} 未提升项目版本")
        return ""
    require_newer(version, previous)
    if branch and branch != f"release/v{version}":
        raise ValueError(f"版本变更应来自 release/v{version}，当前分支为 {branch}")
    if pending:
        raise ValueError("发版 PR 的 Unreleased 必须为空，请核对合并期间新增的变更")
    check_available(version)
    return released


def merged_release_head(repo: str, sha: str, version: str) -> str:
    branch = f"release/v{version}"
    pulls = json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/commits/{sha}/pulls"]))
    matches = [
        pr
        for pr in pulls
        if pr["merged_at"]
        and pr["merge_commit_sha"] == sha
        and pr["base"]["ref"] == "main"
        and pr["head"]["repo"] is not None
        and pr["head"]["repo"]["full_name"] == repo
        and pr["head"]["ref"] == branch
    ]
    if len(matches) != 1:
        raise ValueError(f"提交 {sha} 应唯一对应本仓库 {branch} 合入 main 的 PR，实际匹配 {len(matches)} 个")
    print(f"发版 PR {matches[0]['html_url']}")
    return matches[0]["head"]["sha"]


def check_release_tree(version: str, branch: str, pr_head: str) -> None:
    """PR 预合并提交和 main 正式提交都必须与同一发版分支提交的文件树一致。"""
    sha, tree = subprocess.check_output(["git", "rev-parse", "HEAD", "HEAD^{tree}"], text=True).split()
    if sha != os.environ["GITHUB_SHA"]:
        raise ValueError(f"检出提交 {sha} 与事件提交 {os.environ['GITHUB_SHA']} 不一致")
    if branch:
        if not re.fullmatch(r"[0-9a-f]{40}", pr_head):
            raise ValueError(f"无效的发版 PR 提交 {pr_head!r}")
        expected = subprocess.check_output(["git", "rev-parse", f"{pr_head}^{{tree}}"], text=True).strip()
    else:
        repo = os.environ["GITHUB_REPOSITORY"]
        pr_head = merged_release_head(repo, sha, version)
        # Squash 合并后原提交不一定在 main 的历史中，按 PR 记录的 SHA 读取。
        expected = subprocess.check_output(
            ["gh", "api", f"repos/{repo}/git/commits/{pr_head}", "--jq", ".tree.sha"], text=True
        ).strip()
    print(f"发版 PR 提交 {pr_head}，文件树 {expected}")
    print(f"检出提交 {sha}，文件树 {tree}")
    if tree != expected:
        if branch:
            raise ValueError("预合并提交与发版分支的文件树不一致，请同步最新 main 并重新运行 CI")
        raise ValueError("main 合并提交与发版 PR 的文件树不一致，发布已中止，请核对这两个提交的差异")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notes", type=Path, required=True, help="输出当前版本的 Markdown 正文")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare").add_argument("version")
    check = commands.add_parser("check")
    check.add_argument("--base", required=True, help="PR 基线或推送前的 main 提交 SHA")
    check.add_argument("--branch", default="", help="PR 来源分支")
    check.add_argument("--pr-head", default="", help="PR 来源分支的提交 SHA")
    check.add_argument("--output", type=Path, required=True, help="GitHub Actions 步骤输出文件")
    args = parser.parse_args()
    if args.command == "prepare":
        notes = prepare(args.version)
    else:
        if not re.fullmatch(r"[0-9a-f]{40}", args.base):
            raise ValueError(f"无效的基线提交 {args.base!r}")
        base = subprocess.check_output(["git", "show", f"{args.base}:pyproject.toml"], text=True)
        previous = project_version(base)
        version = check_versions()
        notes = check_change(previous, args.branch, version)
        if notes:
            check_release_tree(version, args.branch, args.pr_head)
        print(f"基线 {args.base}，版本 {previous} -> {version}，发版={bool(notes)}")
        with args.output.open("a", encoding="utf-8") as output:
            print(f"version={version if notes else ''}", file=output)
    if notes:
        args.notes.parent.mkdir(parents=True, exist_ok=True)
        args.notes.write_text(notes + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
