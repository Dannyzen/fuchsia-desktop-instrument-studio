# Fuchsia main 773f2e12 tiling_wm port

## Pins

- Fuchsia: `773f2e123b0ecff7404e40dcd45c42a4db26854f`
- Jiri integration: `66547f7674197e072fb45f3be30e07d8c1cd5791`
- Product target: `//products/workbench:workbench_slim.x64`

## Authoritative build graph

`src/ui/bin/tiling_wm/BUILD.bazel` from the pinned Fuchsia tree remains authoritative for the upstream reference binary, component manifest, component, and `tiling_wm_tests` package. The overlay deliberately does not contain a `BUILD.bazel` at that path.

The overlay `BUILD.gn` has two layers:

1. The explicit section above the `BAZEL2GN` sentinel owns the Instrument Studio binary, a declaration-order-safe Instrument Studio manifest target, structured config, historical `tiling_wm` package label, historical `tiling-wm-tests` package, driver package, and the aggregate `tests` group.
2. The generated section below the sentinel comes from the untouched upstream `BUILD.bazel` and is regenerated with `fx bazel2gn` in the fully overlaid pinned tree.

The two binaries use distinct source roots. Upstream `bin` and `tiling_wm_bin_test` use the byte-exact pinned `src/main.rs`. Instrument Studio uses `src/instrument_studio_main.rs`, custom modules, embedded Roboto and Material Icons inputs, desktop UI/theme dependencies, Inspect, structured config, and the custom component package.

The explicit `instrument_studio_component_manifest` target intentionally compiles the same `meta/tiling_wm.cml` above the sentinel. GN structured-config templates call `get_target_outputs()` and therefore require their manifest target to have been declared earlier in the same file. The generated upstream `tiling_wm_component_manifest` remains untouched below the sentinel for the upstream component.

Fuchsia 773f2e12 restricts packaged configuration value files to a platform allowlist. The overlay uses the current configuration-capability model instead: tiling_wm and Browser declare typed config uses with the previous values as transitional defaults, and Workbench declares and offers `fuchsia.element.UrlToCollection` plus `fuchsia.element.DefaultCollection` from itself to Element Manager. This preserves the prior runtime values without packaged CVFs or platform allowlist edits.

This split keeps these targets independently buildable:

- upstream: `bin`, `tiling_wm_bin_test`, `tiling_wm_component`, `tiling_wm_tests`
- Instrument Studio: `instrument_studio_bin`, `instrument_studio_bin_test`, `instrument_studio_component`, `tiling_wm`, `tiling-wm-tests`, `driver_package`

`scripts/test-fuchsia-main-773f2e12-port.py` fails if either graph is lost, the upstream source copy changes, conflict markers return, the old Workbench network schema returns, or the CI runner stops supporting pinned Python `3.12.9`.

## Overlay collision disposition

The 96-path upstream comparison found four overlay collisions.

- `products/workbench/BUILD.bazel`: merged onto the new `networking: standard` product schema while preserving Instrument Studio product and package changes.
- `products/workbench/workbench_session/meta/workbench_session.cml`: merged overlay retained, including the current upstream capability changes.
- `src/ui/bin/tiling_wm/README.md`: current upstream text retained.
- `src/ui/bin/tiling_wm/BUILD.gn`: replaced with the explicit GN plus generated Bazel split described above.

## Legacy patches

- `fuchsia-85d1818a-workbench-session-flatlandfactory.patch` is obsolete at this pin and has been removed from the applied patch set. The upstream Workbench session already contains both required `FlatlandFactory` routes. The old hunk no longer applies because the file moved substantially.
- `fuchsia-85d1818a-session-manager-pty-route.patch` remains required. The current core shard routes PTY into `session-manager`; this patch supplies the separate optional route from `session-manager` to the active session.
- `fuchsia-85d1818a-session-manager-pty-route-golden.patch` remains required for the matching golden manifest.
- `fuchsia-773f2e12-instrument-studio-ui-visibility.patch` adds only the Instrument Studio package scopes to the Bazel-owned Carnelian, framebuffer, view-extension, Scenic, element-manager, and slim-product font visibility lists, plus generated GN mirrors where Bazel2GN owns one. It preserves the upstream targets and dependencies; `fx bazel2gn` verifies generated GN against the patched Bazel authority.
- The optional `agent-linux` SSH package maps the tracked comment-only `authorized_keys.template` to `data/authorized_keys`. Clean-checkout builds therefore contain no accepted client key and require no ignored credential file.

Both PTY patches apply cleanly in the exact pinned source before overlay and configuration.

## Pinned-tree API moves

The Terminal package now takes its renamed shell binary from `//src/developer/zxsh:sh`. Fuchsia moved the target from the removed `//src/zircon/bin/zxsh:sh` path while preserving the `sh` target contract.

## Regeneration and build boundary

Regeneration, configure, focused tests, and product build run only in the project-local isolated Jiri checkout. No generated Fuchsia tree, CIPD package, build output, or credentials belong in this repository. The candidate commit records source and reproducibility metadata; the isolated lab records command, timing, exit, manifest, and artifact hashes.
