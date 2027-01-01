"""离线演练发版检查。使用临时项目运行真实的 uv version。"""

from contextlib import chdir
from io import BytesIO
from json import dumps
from pathlib import Path
from subprocess import CalledProcessError
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import release


class ReleaseTest(TestCase):
    def setUp(self) -> None:
        root = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(root))
        self.enterContext(patch.dict("os.environ", UV_OFFLINE="1", UV_PYTHON_DOWNLOADS="never"))
        release.PROJECT.write_text(
            '[project]\nname = "maibot-plugin-sdk"\nversion = "2.9.0"\nrequires-python = ">=3.10"\n'
        )
        release.SDK.parent.mkdir()
        release.SDK.write_text('__version__ = "2.9.0"\n')
        Path("uv.lock").write_text(
            'version = 1\nrevision = 3\nrequires-python = ">=3.10"\n\n'
            '[[package]]\nname = "maibot-plugin-sdk"\nversion = "2.9.0"\nsource = { virtual = "." }\n'
        )
        release.CHANGELOG.write_text(
            "# Changelog\n\n## [Unreleased]\n\n### 主要功能\n\n- 新功能\n\n## [2.9.0] - 2026-01-01\n\n- 旧功能\n",
            encoding="utf-8",
        )
        self.tags = self.enterContext(patch("release.subprocess.check_output", return_value=""))
        self.pypi = self.enterContext(patch("release.urlopen"))
        self.pypi.side_effect = lambda *args, **kwargs: BytesIO(b'{"info":{"version":"2.9.0"},"releases":{"2.9.0":[]}}')

    def test_prepare_and_validate_pr_and_merge(self) -> None:
        notes = release.prepare("2.10.0")
        self.assertEqual(notes, "### 主要功能\n\n- 新功能")
        self.assertEqual(release.check_versions(), "2.10.0")
        self.assertEqual(release.changelog_sections("2.10.0"), ("", notes))
        for branch in ("release/v2.10.0", ""):
            self.assertEqual(release.check_change("2.9.0", branch, "2.10.0"), notes)

    def test_ordinary_change_has_no_release_or_network_request(self) -> None:
        for branch in ("feat/tools", ""):
            self.assertEqual(release.check_change("2.9.0", branch, "2.9.0"), "")
        self.pypi.assert_not_called()

    def test_invalid_targets(self) -> None:
        for version in ("2.9.0", "2.8.9", "2.10", "2.10.0rc1", "v3.0.0", "03.0.0", "3.0.0\nx=y"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                release.prepare(version)
        self.pypi.assert_not_called()

    def test_lockfile_mismatch(self) -> None:
        lock = Path("uv.lock")
        lock.write_text(lock.read_text().replace("2.9.0", "2.8.0"))
        with self.assertRaisesRegex(ValueError, "uv.lock"):
            release.check_versions()

    def test_source_mismatch(self) -> None:
        release.SDK.write_text('__version__ = "2.8.0"\n')
        with self.assertRaisesRegex(ValueError, "__version__"):
            release.check_versions()

    def test_empty_changelog(self) -> None:
        release.CHANGELOG.write_text("## [Unreleased]\n\n### 修复\n\n## [2.9.0] - 2026-01-01\n\n- 已发布\n")
        with self.assertRaisesRegex(ValueError, "Unreleased"):
            release.prepare("2.10.0")

    def test_duplicate_or_wrong_section(self) -> None:
        text = release.CHANGELOG.read_text()
        for bad in (text * 2, text.replace("2.9.0", "2.8.0"), text.replace("01-01", "02-31")):
            with self.subTest(text=bad), self.assertRaises(ValueError):
                release.CHANGELOG.write_text(bad)
                release.changelog_sections("2.9.0")

    def test_release_branch_and_version_must_match(self) -> None:
        with self.assertRaisesRegex(ValueError, "未提升"):
            release.check_change("2.9.0", "release/v2.9.0", "2.9.0")
        for branch in ("release/v2.8.0", "feat/tools"):
            with self.subTest(branch=branch), self.assertRaisesRegex(ValueError, "release/v2.9.0"):
                release.check_change("2.8.0", branch, "2.9.0")

    def test_pending_changes_during_merge(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unreleased"):
            release.check_change("2.8.0", "", "2.9.0")

    def test_existing_tag(self) -> None:
        self.tags.return_value = "v2.10.0\n"
        with self.assertRaisesRegex(ValueError, "Git 标签"):
            release.prepare("2.10.0")
        self.pypi.assert_not_called()

    def test_occupied_or_older_pypi_version(self) -> None:
        with self.assertRaisesRegex(ValueError, "PyPI 已存在"):
            release.check_available("2.9.0")
        with self.assertRaisesRegex(ValueError, "必须高于"):
            release.check_available("2.8.0")

    def test_network_failure_stops_before_writing(self) -> None:
        self.pypi.side_effect = TimeoutError("PyPI timeout")
        with self.assertRaises(TimeoutError):
            release.prepare("2.10.0")
        self.assertEqual(release.check_versions(), "2.9.0")

    def test_uv_failure_leaves_project_unchanged(self) -> None:
        def fail_after_write(command, *, cwd, check):
            (cwd / release.PROJECT).write_text("incomplete")
            raise CalledProcessError(1, command)

        with patch("release.subprocess.run", side_effect=fail_after_write), self.assertRaises(CalledProcessError):
            release.prepare("2.10.0")
        self.assertEqual(release.check_versions(), "2.9.0")


class ReleaseTreeTest(TestCase):
    repo = "owner/sdk"
    branch = "release/v2.10.0"
    head = "a" * 40
    sha = "b" * 40
    tree = "c" * 40
    checkout = f"{sha}\n{tree}\n"

    def setUp(self) -> None:
        self.enterContext(patch.dict("os.environ", GITHUB_REPOSITORY=self.repo, GITHUB_SHA=self.sha))
        self.read = self.enterContext(patch("release.subprocess.check_output"))
        self.pr = {
            "merged_at": "2026-01-01T00:00:00Z",
            "merge_commit_sha": self.sha,
            "base": {"ref": "main"},
            "head": {"repo": {"full_name": self.repo}, "ref": self.branch, "sha": self.head},
            "html_url": "https://github.com/owner/sdk/pull/1",
        }

    def test_pr_requires_the_tested_merge_tree_to_match_its_head(self) -> None:
        self.read.side_effect = [self.checkout, self.tree, self.checkout, "d" * 40]
        release.check_release_tree("2.10.0", self.branch, self.head)
        self.read.assert_called_with(["git", "rev-parse", f"{self.head}^{{tree}}"], text=True)
        with self.assertRaisesRegex(ValueError, "文件树不一致"):
            release.check_release_tree("2.10.0", self.branch, self.head)

    def test_squash_can_change_commit_but_not_tree(self) -> None:
        pulls = dumps([self.pr])
        self.read.side_effect = [self.checkout, pulls, self.tree, self.checkout, pulls, "d" * 40]
        release.check_release_tree("2.10.0", "", "")
        self.read.assert_called_with(
            ["gh", "api", f"repos/{self.repo}/git/commits/{self.head}", "--jq", ".tree.sha"], text=True
        )
        with self.assertRaisesRegex(ValueError, "文件树不一致"):
            release.check_release_tree("2.10.0", "", "")

    def test_only_one_matching_merged_release_pr_is_accepted(self) -> None:
        head = self.pr["head"]
        for pulls in (
            [],
            [self.pr, self.pr],
            [dict(self.pr, merged_at=None)],
            [dict(self.pr, merge_commit_sha=self.head)],
            [dict(self.pr, base={"ref": "dev"})],
            [dict(self.pr, head=dict(head, ref="release/v2.9.0"))],
            [dict(self.pr, head=dict(head, repo={"full_name": "fork/sdk"}))],
        ):
            with self.subTest(pulls=pulls), self.assertRaisesRegex(ValueError, "实际匹配"):
                self.read.return_value = dumps(pulls)
                release.merged_release_head(self.repo, self.sha, "2.10.0")

    def test_wrong_checkout_is_rejected_before_looking_up_the_pr(self) -> None:
        self.read.return_value = f"{self.head}\n{self.tree}\n"
        with self.assertRaisesRegex(ValueError, "事件提交"):
            release.check_release_tree("2.10.0", "", "")
        self.read.assert_called_once()

    def test_github_api_error_is_fatal(self) -> None:
        self.read.side_effect = [self.checkout, CalledProcessError(1, ["gh", "api"])]
        with self.assertRaises(CalledProcessError):
            release.check_release_tree("2.10.0", "", "")
