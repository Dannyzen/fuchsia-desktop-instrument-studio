#!/usr/bin/env python3
"""Contract tests for event-local SQ-02 change scoping."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/native_theme"))

from sq02_scope import (
    PIN_MIGRATION_BASE_SHA,
    pin_migration_allowed,
    sq02_changed,
    unexpected_scope_paths,
)


FUCHSIA_SHA = "773f2e123b0ecff7404e40dcd45c42a4db26854f"
INTEGRATION_SHA = "66547f7674197e072fb45f3be30e07d8c1cd5791"
PIN_PACKAGE = '{"fuchsia_source_git_revision":"' + FUCHSIA_SHA + '"}'
PIN_VERSIONS = (
    f"FUCHSIA_SOURCE_GIT_REVISION={FUCHSIA_SHA}\n"
    f"FUCHSIA_INTEGRATION_GIT_REVISION={INTEGRATION_SHA}\n"
)
FULL_PR_PATHS = frozenset({
    ".gitattributes",
    ".github/workflows/ci.yml",
    "PACKAGE.json",
    "README.md",
    "docs/architecture.md",
    "docs/fuchsia-main-773f2e12-port.md",
    "overlays/fuchsia/products/workbench/BUILD.bazel",
    "overlays/fuchsia/products/workbench/BUILD.gn",
    "overlays/fuchsia/products/workbench/workbench_session/BUILD.gn",
    "overlays/fuchsia/products/workbench/workbench_session/meta/workbench_session.cml",
    "overlays/fuchsia/src/fuchsia-desktop/agent-linux/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/browser/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/browser/meta/fuchsia_browser.cml",
    "overlays/fuchsia/src/fuchsia-desktop/browser/src/main.rs",
    "overlays/fuchsia/src/fuchsia-desktop/files/src/files_ui.rs",
    "overlays/fuchsia/src/fuchsia-desktop/files/src/main.rs",
    "overlays/fuchsia/src/fuchsia-desktop/settings/src/main.rs",
    "overlays/fuchsia/src/fuchsia-desktop/terminal/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/theme_model/src/lib.rs",
    "overlays/fuchsia/src/ui/bin/tiling_wm/BUILD.gn",
    "overlays/fuchsia/src/ui/bin/tiling_wm/README.md",
    "overlays/fuchsia/src/ui/bin/tiling_wm/meta/config.json5",
    "overlays/fuchsia/src/ui/bin/tiling_wm/meta/tiling_wm.cml",
    "overlays/fuchsia/src/ui/bin/tiling_wm/src/chrome.rs",
    "overlays/fuchsia/src/ui/bin/tiling_wm/src/instrument_studio_main.rs",
    "overlays/fuchsia/src/ui/bin/tiling_wm/src/main.rs",
    "overlays/patches/fuchsia-773f2e12-alpine-bazel-input.patch",
    "overlays/patches/fuchsia-773f2e12-instrument-studio-ui-visibility.patch",
    "overlays/patches/fuchsia-85d1818a-workbench-session-flatlandfactory.patch",
    "scripts/run-native-theme-sq02.py",
    "scripts/test-font-chrome-source.py",
    "scripts/test-fuchsia-main-773f2e12-port.py",
    "scripts/test-native-theme-p4-u1.py",
    "scripts/test-native-theme-sq02-receipts.py",
    "scripts/test-native-theme-sq02-scope.py",
    "tools/native_theme/sq02_harness.py",
    "tools/native_theme/sq02_receipt_verifier.py",
    "tools/native_theme/sq02_scope.py",
    "versions.env",
})


def cli_module():
    path = ROOT / "scripts/native-theme-sq02-scope.py"
    spec = importlib.util.spec_from_file_location("sq02_scope_cli", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ScopeTests(unittest.TestCase):
    def test_unrelated_files_and_docs_skip_sq02(self):
        self.assertFalse(sq02_changed([
            "overlays/fuchsia/src/fuchsia-desktop/files/src/main.rs",
            "scripts/test-files-grid-layout.py",
        ]))
        self.assertFalse(sq02_changed(["README.md", "docs/production-status.md", "design/sketch.md"]))

    def test_sq02_inputs_and_workflow_run_sq02(self):
        self.assertTrue(sq02_changed(["tools/native_theme/sq02_harness.py"]))
        self.assertTrue(sq02_changed([".github/workflows/ci.yml"]))
        self.assertTrue(sq02_changed([".gitignore"]))
        self.assertTrue(sq02_changed(["scripts/native-theme-sq02-scope.py"]))
        self.assertTrue(sq02_changed([
            "overlays/fuchsia/src/fuchsia-desktop/desktop_ui/src/tokens.rs"
        ]))
        self.assertTrue(sq02_changed([
            "overlays/fuchsia/src/ui/bin/tiling_wm/src/instrument_studio_main.rs"
        ]))
        instrument_studio_test_paths = [
            "overlays/fuchsia/src/ui/bin/tiling_wm/BUILD.gn",
            "overlays/fuchsia/src/ui/bin/tiling_wm/src/chrome.rs",
            "scripts/test-fuchsia-main-773f2e12-port.py",
        ]
        self.assertTrue(sq02_changed(instrument_studio_test_paths))
        self.assertEqual(unexpected_scope_paths(instrument_studio_test_paths), [])

    def test_initial_multicommit_push_uses_default_branch_merge_base(self):
        cli = cli_module()
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            def git(*args: str) -> str:
                return subprocess.run(
                    ["git", *args], cwd=repo, check=True, capture_output=True, text=True,
                ).stdout.strip()
            git("init", "-q", "-b", "main")
            git("config", "user.name", "SQ02 test")
            git("config", "user.email", "sq02@example.invalid")
            (repo / "README.md").write_text("base\n")
            git("add", "README.md"); git("commit", "-q", "-m", "base")
            base = git("rev-parse", "HEAD")
            git("switch", "-q", "-c", "feature")
            controlled = repo / "tools/native_theme/sq02_harness.py"
            controlled.parent.mkdir(parents=True); controlled.write_text("controlled\n")
            git("add", controlled.relative_to(repo).as_posix()); git("commit", "-q", "-m", "sq02")
            unrelated = repo / "overlays/fuchsia/src/fuchsia-desktop/files/src/main.rs"
            unrelated.parent.mkdir(parents=True); unrelated.write_text("files\n")
            git("add", unrelated.relative_to(repo).as_posix()); git("commit", "-q", "-m", "files")
            head = git("rev-parse", "HEAD")
            git("update-ref", "refs/remotes/origin/main", base)
            resolved = cli.resolve_comparison_base(repo, "0" * 40, head, "origin/main")
            self.assertEqual(resolved, base)
            paths = cli.changed_paths(repo, resolved, head)
            self.assertTrue(sq02_changed(paths))
            self.assertIn(controlled.relative_to(repo).as_posix(), paths)
            self.assertIn(unrelated.relative_to(repo).as_posix(), paths)
            with self.assertRaises(ValueError):
                cli.resolve_comparison_base(repo, "0" * 40, head, "origin/../main")

    def test_mixed_change_preserves_fail_closed_scope(self):
        changed = [
            "tools/native_theme/sq02_harness.py",
            "README.md",
            "overlays/fuchsia/src/fuchsia-desktop/files/src/main.rs",
        ]
        self.assertTrue(sq02_changed(changed))
        self.assertEqual(
            unexpected_scope_paths(changed),
            ["overlays/fuchsia/src/fuchsia-desktop/files/src/main.rs"],
        )


    def test_real_pr_full_range_admits_only_the_verified_pin_migration(self):
        self.assertEqual(len(FULL_PR_PATHS), 39)
        admitted = pin_migration_allowed(
            FULL_PR_PATHS,
            comparison_base_sha=PIN_MIGRATION_BASE_SHA,
            package_text=PIN_PACKAGE,
            versions_text=PIN_VERSIONS,
        )
        self.assertTrue(admitted)
        self.assertEqual(unexpected_scope_paths(FULL_PR_PATHS, pin_migration=admitted), [])

    def test_pin_migration_rejects_wrong_pin_and_missing_companion(self):
        wrong_pin = pin_migration_allowed(
            FULL_PR_PATHS,
            comparison_base_sha=PIN_MIGRATION_BASE_SHA,
            package_text=PIN_PACKAGE.replace(FUCHSIA_SHA, "0" * 40),
            versions_text=PIN_VERSIONS,
        )
        self.assertFalse(wrong_pin)
        self.assertTrue(unexpected_scope_paths(FULL_PR_PATHS, pin_migration=wrong_pin))

        incomplete = FULL_PR_PATHS - {".gitattributes"}
        admitted = pin_migration_allowed(
            incomplete,
            comparison_base_sha=PIN_MIGRATION_BASE_SHA,
            package_text=PIN_PACKAGE,
            versions_text=PIN_VERSIONS,
        )
        self.assertFalse(admitted)
        self.assertTrue(unexpected_scope_paths(incomplete, pin_migration=admitted))

        malformed = pin_migration_allowed(
            FULL_PR_PATHS,
            comparison_base_sha=PIN_MIGRATION_BASE_SHA,
            package_text="{",
            versions_text=PIN_VERSIONS,
        )
        self.assertFalse(malformed)
        ignored_env_rows = pin_migration_allowed(
            FULL_PR_PATHS,
            comparison_base_sha=PIN_MIGRATION_BASE_SHA,
            package_text=PIN_PACKAGE,
            versions_text="\n# comment\nmissing-delimiter\n" + PIN_VERSIONS,
        )
        self.assertTrue(ignored_env_rows)

    def test_verified_pin_migration_still_rejects_unrelated_path(self):
        admitted = pin_migration_allowed(
            FULL_PR_PATHS,
            comparison_base_sha=PIN_MIGRATION_BASE_SHA,
            package_text=PIN_PACKAGE,
            versions_text=PIN_VERSIONS,
        )
        self.assertTrue(admitted)
        self.assertEqual(
            unexpected_scope_paths(
                FULL_PR_PATHS | {"overlays/fuchsia/src/fuchsia-desktop/unrelated.txt"},
                pin_migration=admitted,
            ),
            ["overlays/fuchsia/src/fuchsia-desktop/unrelated.txt"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
