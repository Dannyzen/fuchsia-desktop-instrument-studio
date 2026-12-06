#!/usr/bin/env python3
"""Source contract for the Fuchsia 773f2e12 tiling_wm graph split."""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TILING = ROOT / "overlays/fuchsia/src/ui/bin/tiling_wm"
BUILD = TILING / "BUILD.gn"
SENTINEL = "## BAZEL2GN SENTINEL - DO NOT EDIT BELOW THIS LINE ##"
GENERATED_TAIL_SHA256 = "0ca321e45d4755e2d5527078b33ef775130b69951002087187bf033170961273"
UPSTREAM_MAIN_SHA256 = "660b1c9331f8864061001a30e733efeb0627e072616908c8d4589f766c136856"
FUCHSIA_SHA = "773f2e123b0ecff7404e40dcd45c42a4db26854f"
INTEGRATION_SHA = "66547f7674197e072fb45f3be30e07d8c1cd5791"

build = BUILD.read_text()
assert build.count(SENTINEL) == 1, "BUILD.gn must contain one bazel2gn sentinel"
explicit, generated = build.split(SENTINEL, 1)
generated_tail = SENTINEL.encode() + BUILD.read_bytes().split(SENTINEL.encode(), 1)[1]
assert hashlib.sha256(generated_tail).hexdigest() == GENERATED_TAIL_SHA256
assert not (TILING / "BUILD.bazel").exists(), "overlay must preserve upstream BUILD.bazel authority"

for text in (
    'rustc_binary("instrument_studio_bin")',
    'rustc_test("instrument_studio_bin_test")',
    'output_name = "instrument_studio_tiling_wm_bin_test"',
    'source_root = "src/instrument_studio_main.rs"',
    '"//prebuilt/third_party/fonts/material/MaterialIcons-Regular.ttf"',
    '"//prebuilt/third_party/fonts/roboto/Roboto-Regular.ttf"',
    'fuchsia_component_manifest("instrument_studio_component_manifest")',
    'fuchsia_structured_config_rust_lib("tiling_wm_config")',
    'fuchsia_component("instrument_studio_component")',
    'fuchsia_package("tiling_wm")',
    'fuchsia_unittest_package("tiling-wm-tests")',
    'fuchsia_package("driver_package")',
):
    assert text in explicit, f"missing explicit Instrument Studio graph entry: {text}"

assert "with_unit_tests = true" not in explicit
for shared in ("sources", "inputs", "deps"):
    assert explicit.count(f"{shared} = _instrument_studio_{shared}") == 2

assert explicit.count('cm_label = ":instrument_studio_component_manifest"') == 2
assert 'component_name = "tiling_wm"' in explicit
assert 'fuchsia_structured_config_values("tiling_wm_config_values")' not in explicit

for gn in (ROOT / "overlays/fuchsia").rglob("*.gn"):
    assert "fuchsia_structured_config_values(" not in gn.read_text(), f"deprecated CVF wrapper: {gn}"
    assert 'cvf("' not in gn.read_text(), f"packaged CVF remains: {gn}"

workbench_session = (
    ROOT / "overlays/fuchsia/products/workbench/workbench_session/BUILD.gn"
).read_text()
assert "workbench_element_manager_config" not in workbench_session

browser_build = (ROOT / "overlays/fuchsia/src/fuchsia-desktop/browser/BUILD.gn").read_text()
assert "default_config" not in browser_build

tiling_cml = (TILING / "meta/tiling_wm.cml").read_text()
for text in (
    'config: "fuchsia.instrumentstudio.tilingwm.GapPx"',
    'key: "gap_px"',
    "default: 12",
    'config: "fuchsia.instrumentstudio.tilingwm.ActiveBorderPx"',
    'key: "active_border_px"',
    "default: 3",
    'config: "fuchsia.instrumentstudio.tilingwm.WrapFocus"',
    'key: "wrap_focus"',
    "default: true",
):
    assert text in tiling_cml

browser_cml = (
    ROOT / "overlays/fuchsia/src/fuchsia-desktop/browser/meta/fuchsia_browser.cml"
).read_text()
assert 'config: "fuchsia.instrumentstudio.browser.Html"' in browser_cml
assert 'default: "https://example.com/"' in browser_cml
assert 'config: "fuchsia.instrumentstudio.browser.UseVulkan"' in browser_cml
assert "default: false" in browser_cml

session_cml = (
    ROOT / "overlays/fuchsia/products/workbench/workbench_session/meta/workbench_session.cml"
).read_text()
assert 'config: "fuchsia.element.UrlToCollection"' in session_cml
assert 'config: "fuchsia.element.DefaultCollection"' in session_cml
assert 'value: "elements"' in session_cml
assert 'from: "self"' in session_cml
assert 'from: "void"' not in session_cml
assert not (TILING / "meta/config.json5").exists()

for text in (
    'rustc_binary("bin")',
    'sources = [ "src/main.rs" ]',
    'rustc_test("tiling_wm_bin_test")',
    'fuchsia_component_manifest("tiling_wm_component_manifest")',
    'fuchsia_component("tiling_wm_component")',
    'fuchsia_unittest_package("tiling_wm_tests")',
):
    assert text in generated, f"missing Bazel-generated upstream graph entry: {text}"

assert '":tiling-wm-tests"' in explicit
assert '":tiling_wm_tests"' in explicit
for marker in ("<<<<<<<", "=======", ">>>>>>>"):
    assert marker not in build, f"unresolved conflict marker: {marker}"

upstream_main = (TILING / "src/main.rs").read_bytes()
assert hashlib.sha256(upstream_main).hexdigest() == UPSTREAM_MAIN_SHA256
custom_main = (TILING / "src/instrument_studio_main.rs").read_text()
assert "mod chrome;" in custom_main
assert "fidl_fuchsia_instrumentstudio_theme as ftheme" in custom_main
assert b"fidl_fuchsia_instrumentstudio_theme" not in upstream_main

versions = (ROOT / "versions.env").read_text()
assert f"FUCHSIA_SOURCE_GIT_REVISION={FUCHSIA_SHA}" in versions
assert f"FUCHSIA_INTEGRATION_GIT_REVISION={INTEGRATION_SHA}" in versions

patches = ROOT / "overlays/patches"
assert not (patches / "fuchsia-85d1818a-workbench-session-flatlandfactory.patch").exists()
for name in (
    "fuchsia-773f2e12-alpine-bazel-input.patch",
    "fuchsia-773f2e12-instrument-studio-ui-visibility.patch",
    "fuchsia-85d1818a-session-manager-pty-route.patch",
    "fuchsia-85d1818a-session-manager-pty-route-golden.patch",
):
    assert (patches / name).is_file(), f"missing required patch: {name}"

product = (ROOT / "overlays/fuchsia/products/workbench/BUILD.bazel").read_text()
slim = product.split('name = "assembly_config_slim"', 1)[1]
assert '"networking": "standard"' in slim
product_gn = (ROOT / "overlays/fuchsia/products/workbench/BUILD.gn").read_text()
assert "//src/chromium:web_engine_bazel" not in product_gn
assert "//src/fonts/asset_providers:bazel_inputs" not in product_gn

terminal = (ROOT / "overlays/fuchsia/src/fuchsia-desktop/terminal/BUILD.gn").read_text()
assert '"//src/developer/zxsh:sh"' in terminal
assert '"//src/zircon/bin/zxsh:sh"' not in terminal

agent_linux = (ROOT / "overlays/fuchsia/src/fuchsia-desktop/agent-linux/BUILD.gn").read_text()
assert 'sources = [ "authorized_keys.template" ]' in agent_linux
assert 'outputs = [ "data/authorized_keys" ]' in agent_linux
assert '    "authorized_keys",' not in agent_linux
visibility_patch = (patches / "fuchsia-773f2e12-instrument-studio-ui-visibility.patch").read_text()
assert '"//products/workbench:__pkg__"' in visibility_patch
assert 'name = "small-open-fonts-collection"' in visibility_patch

workflow = (ROOT / ".github/workflows/ci.yml").read_text()
assert "runs-on: ubuntu-24.04" in workflow
assert "python-version: '3.12.9'" in workflow

print("fuchsia 773f2e12 tiling_wm graph contract: PASS")
