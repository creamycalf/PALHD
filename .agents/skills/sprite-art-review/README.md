# sprite-art-review

给 AI agent 用的审图 skill：把原版、参考版和新图按同样大小并排，检查人物和地图，写返修单和可以直接贴给画图 agent 的话。经验来自《仙剑奇侠传》98 版的高清重制。

它不画图，也不自动判合格。最后由人看图决定。

## 怎么用
需要 Python 3，以及 `pip install pillow numpy`。

- **Codex**：本仓库里直接可用。别的项目，把整个文件夹放进该项目的 `.agents/skills/`，或用户目录的 `~/.agents/skills/`。
- **Claude Code**：把整个文件夹放进 `.claude/skills/` 或 `~/.claude/skills/`。
- **其他 agent**：放进它自己的 skill 文件夹。没有这个功能的，直接说“先读 `.agents/skills/sprite-art-review/SKILL.md`，照着做”。

然后说：“看下这批新图对不对。”

检查脚本能不能用：`python scripts/compare.py selftest`

只在 Windows 上试过。不含任何游戏图片。
