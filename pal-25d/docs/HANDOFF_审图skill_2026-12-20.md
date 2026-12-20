# 交接：通用审图 skill（2026-12-20）

- **做了什么：** 按设计新增 `.agents/skills/sprite-art-review/`（正文、检查清单、配置说明、返修模板、Codex 显示信息、README、`scripts/compare.py`）和本项目导图工具 `pal-25d/tools/review_frames.py`。本机 `.claude/skills/sprite-art-review/` 有一个指路文件，不进仓库。和设计没有出入。
- **怎么跑：** `python .agents/skills/sprite-art-review/scripts/compare.py selftest`；`python -B pal-25d/tools/review_frames.py abc:82 --out <目录>`，高清版用 `--pack` 或环境变量 `PAL98_HD_PACK`，新稿用 `--audit`。
- **已验证：** 自检通过；abc:82、mgo:15 真图四行对比能出；不给高清版也能出；标尺和同身高图已看过。
- **没验证：** 没在 Codex 或其他 agent 里实际触发过；没在 Mac、Linux 上跑过；地图审图只有清单，没有专用脚本。
- **注意：** 原版帧和高清版索引来自本机素材，仓库里没有，所以别人克隆后 `review_frames.py` 不能直接用，`compare.py` 可以。对比图不提交。脚本报的是图的最低点，鞭子和影子会误报，要看图。
- **下一步：** Codex 提交到 GitHub；用几轮后把新教训补进正文。整套重制 skill 等游戏做完再写。
## 场景动态与人物落脚
只做检查，不改素材和落脚点。
## 宽屏与分辨率适配
不涉及；地图清单里有一条提醒。
## 过场动画（后置）
不涉及。
## 剧情场景音乐参考（音乐音效最后）
不涉及。
