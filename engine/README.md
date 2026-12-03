# SDLPAL WebAssembly build and display bridge

This folder runs the original SDLPAL C/C++ game core against the user's PAL98 data. It does not implement replacement story scripts, navigation, collision or battle rules in JavaScript.

## Rebuild

Prerequisites are Python 3, Git for bridge builds, and the official Emscripten SDK 4.0.23 installed and activated in `vendor/emsdk-main`. The installed SDK is local to this workspace and needs no permanent system PATH change.

```powershell
$env:EMSDK_KEEP_DOWNLOADS='1'
python vendor/emsdk-main/emsdk.py install 4.0.23
python vendor/emsdk-main/emsdk.py activate 4.0.23
python tools/build-engine.py
python tools/build-engine.py --bridge
```

`tools/build-engine-download.py` can resume the pinned official Windows compiler archive in byte ranges if the ordinary SDK downloader is too slow. It validates HTTP Content-Range and final length. The downloaded compiler archive SHA256 observed here is `c2e1b9a2eed20f9d5903780b559ce2b384132713f07936512e6d962dd5a5dae6` (release hash `aaa43392544d695232b70eda706d751f18980c2a`). Node and Python are installed by emsdk. Current SDK layout uses Node 24.19.0 and Python 3.13.3; update the explicit paths in the build script only when deliberately changing SDK.

Builds verify all 806 files against `vendor/sdlpal-master`. `source-manifest.json` records their individual SHA256 values and source archive SHA256, upstream commit `170accc3e9bd69c22eaffe27f4ac2288980b2869`. The `engine/sdlpal` tree remains byte-identical. The generated platform adapter substitutes SDL2 `SDL_setenv` for SDL3 `SDL_setenv_unsafe`, and bridge builds register file handles for resource identification. Bridge and QA builds apply `bridge/pal_item_menu_layout.patch` to build-directory copies of `itemmenu.c` and `script.c` to reserve space for battle item descriptions above the party HUD. Their build manifests record the hashes of the patch and its header. Emscripten fetches the SDL2, Ogg and Vorbis ports on first build.

Both variants explicitly compile with `PAL_CLASSIC=1`; `ENABLE_REVISIED_BATTLE` is absent. Classic turn-based battle, original native movement, scripts, inventory, event collision, save/load and battle logic remain in the core. This preserves SDLPAL's implementation, including its existing bug fixes; it is not a claim that SDLPAL is binary-identical to the historical DOS/Windows executable.

The build now applies `bridge/pal_scene_edge.patch` to a staging copy of `scene.c`. The port's viewport margin previously stopped the player at world `(1840,504)`, one step short of the original scene 19 exit. The patch permits an active original touch trigger through that viewport-only guard while retaining the following MAP tile and blocking-event checks. Build manifests explicitly report `logicModified: true`; the source snapshots and original MAP/SSS archives remain unchanged. The production bridge was rebuilt after natural scene 19 → 17 → 20 traversal and matching blocked-water checks. Evidence is under `qa/character-fixes/2026-11-26-character15-pre-suzhou/`; `engine-before-edge` preserves the earlier bridge. Existing uninstrumented dist binaries have not been rebuilt in this batch. `--output-dir` supports separate candidate builds for review.

Outputs:

- `dist/sdlpal.js`, `dist/sdlpal.wasm`: uninstrumented comparison build.
- `dist/bridge/sdlpal.js`, `dist/bridge/sdlpal.wasm`: linker-wrapper bridge build.
- Each directory has a build manifest with compiler version, source-verification count and binary hashes.

## Smoke test

```powershell
node engine/serve.mjs
node engine/test-baseline.cjs
node engine/test-bridge.cjs
```

The isolated test server on localhost:4175 serves this directory's dist files plus the user's existing `resources/pal98-runtime.zip` as `/data.zip`. It does not modify the game archives. `dist/index.html` is a test harness; the product UI lives in the root-owned `app/full-game.html`.

The baseline browser test reaches the original Li Xiaoyao room and aunt dialogue. Bridge testing also captures native asset IDs, glyphs, palette changes and copies; each emitted screen snapshot is hashed against the live native framebuffer. Enabling/disabling recording within the same frame is checked to leave that framebuffer unchanged. Results and screenshot: `bridge/sample-frame.json`, `bridge-play.png`; vanilla comparison: `baseline-play.png`, `baseline-log.json`.

These tests cover startup/opening and bridge invariance, not a full game playthrough. Resource structural checks are separately recorded in `rea-analysis/pal98-completeness-local.md`.

## License

The source and derivative bridge are GPL-3.0, see `sdlpal/LICENSE`. Preserve the corresponding source, build tooling and license when distributing this engine. The user's original commercial game assets are separate from the engine source and are not relicensed by this folder.
