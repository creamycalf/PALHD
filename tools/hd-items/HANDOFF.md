# BALL completed; ABC next

2026-11-14: all 249 visible BALL slots registered in `resources/pal98-hd/items/manifest.json`, using 248 unique active generated PNGs. BALL has 251 structural slots; 248 and 249 are entirely transparent and must remain blank. Pixel/hash evidence is in `items/empty-slots.json`. Slots 22 and 244 are exact source duplicates and share the generated PNG, recorded in `items/coverage.json`.

All images were produced with the built-in image_gen tool after viewing the original source. Adjacent versioned `.prompt.txt` files preserve full prompts. Original generated PNG bytes remain unchanged. Rejected older versions may remain on disk; only `manifest.json` identifies active versions. Do not scan all PNG files as active artwork.

`tools/hd-items/verify.py` passed: 249 registered visible slots, 0 remaining visible slots, 0 file/alpha/geometry/hash errors. It does not prove semantic or whole-game acceptance. Every item was visually reviewed as source and output; browser comparisons were inspected at original logical registration times four in sequential batches. Root has performed actual equipment UI checks; other in-engine reviews remain part of root's full-game acceptance.

`tools/hd-items/foreground-bounds.py` preserves source foreground placement after omitting old flat cast shadows and damaged stray pixels. It changes manifest metadata only, never source or generated PNG pixels. The manifest records exact source palette exclusions and special regions. If any item is re-registered, rerun this script afterwards. Source sprite frame remains 48 by 47 with anchor 24,47.

Useful utilities: `inventory.json` supplies item names and duplicate IDs; `compare.cjs N...` renders source/HD at their original logical geometry to `comparison.png`; `reference-review.cjs` enlarges a selected source batch. Python runtime: `C:/Users/lxx/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`.

Next assignment is ABC enemies (153 groups / 626 source frames); no ABC generation has started. Do not do F party characters: the RGM agent owns those in `battle-party/`. This agent owns `resources/pal98-hd/battle/`, `resources/pal98-hd/items/`, and `tools/hd-items/`. Root owns the main HD manifest/app and links submanifests. Use `tools/hd-reference/register.py` for ABC registration with an explicitly correct column count and original per-frame alignment; inspect every original pose and output, preserve frame counts, facing and timing. Do not replace multiple different animation poses with a repeated still image.

Generated files from this agent remain backed up under `C:/Users/lxx/.codex/generated_images/01a1d4ed-9f94-7662-b6f4-ae11433476ff/`. Built-in generation accepts local references after `view_image`; preserve transparency. No CLI or API fallback was authorized.

## 剧情场景音乐参考（音乐音效最后）

2026-11-28 用户指定参考视频：[剧情场景音乐参考](https://www.youtube.com/watch?v=fjUQZqLovcY&list=RDfjUQZqLovcY&start_radio=1)。后续进入音乐制作阶段时，根据该视频辨认各剧情/场景对应的具体音乐并截取适用片段，记录曲目、视频起止位置、场景/剧情映射与接入验证。当前仅登记参考，尚未截取或接入；不改变游戏内容优先、过场后置、音乐音效最后的顺序。每份后续交接都必须独立保留此参考及执行要求。
