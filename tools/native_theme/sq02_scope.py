"""Shared event-local path scope for the NativeThemeV1 SQ-02 gate."""

from __future__ import annotations

from collections.abc import Iterable
import json

SQ02_TRACKED_PATHS = frozenset({
    ".gitignore",
    "tools/native_theme/desktop-ui-host-qualifier/rust-toolchain.toml",
    "tools/native_theme/desktop-ui-host-qualifier/Cargo.toml",
    "tools/native_theme/desktop-ui-host-qualifier/Cargo.lock",
    "scripts/test-native-theme-p4-u1.py",
    "scripts/test-fuchsia-main-773f2e12-port.py",
    "overlays/fuchsia/src/ui/bin/tiling_wm/src/chrome.rs",
    "overlays/fuchsia/src/ui/bin/tiling_wm/src/observability.rs",
    "overlays/fuchsia/src/ui/bin/tiling_wm/src/instrument_studio_main.rs",
    "overlays/fuchsia/src/ui/bin/tiling_wm/meta/tiling_wm.cml",
    "overlays/fuchsia/src/ui/bin/tiling_wm/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/desktop_ui/src/tokens.rs",
    "overlays/fuchsia/src/fuchsia-desktop/desktop_ui/src/qualification.rs",
    "overlays/fuchsia/src/fuchsia-desktop/desktop_ui/src/lib.rs",
    "overlays/fuchsia/src/fuchsia-desktop/desktop_ui/src/chrome.rs",
    "overlays/fuchsia/src/fuchsia-desktop/desktop_ui/BUILD.gn",
    "overlays/fuchsia/products/workbench/workbench_session/meta/workbench_session.cml",
    ".github/workflows/ci.yml",
    "overlays/fuchsia/src/fuchsia-desktop/theme_model/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/theme_model/src/qualification.rs",
    "scripts/native-theme-sq02-scope.py",
    "scripts/run-native-theme-sq02.py",
    "scripts/test-native-theme-sq02-harness.py",
    "scripts/test-native-theme-sq02-receipts.py",
    "scripts/test-native-theme-sq02-scope.py",
    "scripts/test-native-theme-sq02.py",
    "tools/native_theme/sq02-requirements.txt",
    "tools/native_theme/sq02_harness.py",
    "tools/native_theme/sq02_receipt_verifier.py",
    "tools/native_theme/sq02_scope.py",
    "tools/native_theme/sq02-rust-qualifier/Cargo.lock",
    "tools/native_theme/sq02-rust-qualifier/Cargo.toml",
    "tools/native_theme/sq02-rust-qualifier/rust-toolchain.toml",
    "tools/native_theme/sq02-rust-qualifier/src/main.rs",
})
DOC_SCOPE_PATHS = frozenset({"README.md"})
DOC_SCOPE_PREFIXES = ("docs/", "design/")

PIN_COMPANION_PATHS = frozenset({
    "PACKAGE.json",
    "versions.env",
    "overlays/fuchsia/products/workbench/BUILD.bazel",
    "overlays/fuchsia/products/workbench/workbench_session/meta/workbench_session.cml",
})
PIN_MIGRATION_BASE_SHA = "e402f322051870a0249c76c86ad245668950a7e5"
PIN_MIGRATION_FUCHSIA_SHA = "773f2e123b0ecff7404e40dcd45c42a4db26854f"
PIN_MIGRATION_INTEGRATION_SHA = "66547f7674197e072fb45f3be30e07d8c1cd5791"
PIN_MIGRATION_PATHS = PIN_COMPANION_PATHS | frozenset({
    ".gitattributes",
    "overlays/fuchsia/products/workbench/BUILD.gn",
    "overlays/fuchsia/products/workbench/workbench_session/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/agent-linux/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/browser/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/browser/meta/fuchsia_browser.cml",
    "overlays/fuchsia/src/fuchsia-desktop/browser/src/main.rs",
    "overlays/fuchsia/src/fuchsia-desktop/files/src/files_ui.rs",
    "overlays/fuchsia/src/fuchsia-desktop/files/src/main.rs",
    "overlays/fuchsia/src/fuchsia-desktop/settings/src/main.rs",
    "overlays/fuchsia/src/fuchsia-desktop/terminal/BUILD.gn",
    "overlays/fuchsia/src/fuchsia-desktop/theme_model/src/lib.rs",
    "overlays/fuchsia/src/ui/bin/tiling_wm/README.md",
    "overlays/fuchsia/src/ui/bin/tiling_wm/meta/config.json5",
    "overlays/fuchsia/src/ui/bin/tiling_wm/src/main.rs",
    "overlays/patches/fuchsia-773f2e12-alpine-bazel-input.patch",
    "overlays/patches/fuchsia-773f2e12-instrument-studio-ui-visibility.patch",
    "overlays/patches/fuchsia-85d1818a-workbench-session-flatlandfactory.patch",
    "scripts/test-font-chrome-source.py",
})




def is_doc_path(path: str) -> bool:
    return path in DOC_SCOPE_PATHS or path.startswith(DOC_SCOPE_PREFIXES)


def sq02_changed(paths: Iterable[str]) -> bool:
    return bool(set(paths) & SQ02_TRACKED_PATHS)


def pin_migration_allowed(
    paths: Iterable[str],
    *,
    comparison_base_sha: str,
    package_text: str,
    versions_text: str,
) -> bool:
    changed = set(paths)
    if comparison_base_sha != PIN_MIGRATION_BASE_SHA or not PIN_MIGRATION_PATHS <= changed:
        return False
    try:
        package = json.loads(package_text)
    except (json.JSONDecodeError, TypeError):
        return False
    if not isinstance(package, dict) or package.get("fuchsia_source_git_revision") != PIN_MIGRATION_FUCHSIA_SHA:
        return False
    values: dict[str, list[str]] = {}
    for raw in versions_text.splitlines():
        if not raw or raw.lstrip().startswith("#") or "=" not in raw:
            continue
        key, value = raw.split("=", 1)
        values.setdefault(key, []).append(value)
    return (
        values.get("FUCHSIA_SOURCE_GIT_REVISION") == [PIN_MIGRATION_FUCHSIA_SHA]
        and values.get("FUCHSIA_INTEGRATION_GIT_REVISION") == [PIN_MIGRATION_INTEGRATION_SHA]
    )


def unexpected_scope_paths(paths: Iterable[str], *, pin_migration: bool = False) -> list[str]:
    allowed = SQ02_TRACKED_PATHS | (PIN_MIGRATION_PATHS if pin_migration else frozenset())
    return sorted(path for path in set(paths) - allowed if not is_doc_path(path))
