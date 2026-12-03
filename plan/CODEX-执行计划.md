# Codex 执行计划（严格执行）

版本：2026-12-03 v3（改为“定标 → 批量自审自修 → 按章验收”）　维护：Claude
总规划（背景与理由）：`pal-25d/docs/PLAN_整体游戏规划_2026-12-03.md`
美术规格：`plan/美术规格-2.5D兼容.md`

> **本文件的规则优先于历史交接文档。** 历史交接只作为资料查阅，不作为排期依据。
> 用户在当前对话里的明确指令，优先于本文件。

---

## 1. 每个窗口开工时必须做（按顺序，不得跳过）

1. 读本文件。
2. 读 `plan/STATUS.md`（一张表，只记录“现在到哪了”）。
3. 读当前阶段的队列文件 `plan/queue/<阶段>.json`，找出所有 `status` 为 `todo` 或 `rework` 的单元，按 `order` 升序排列。
4. 读上一个窗口的交接卡 `plan/handoffs/<上一个窗口名>.md`（不超过 40 行）。
4b. **读取用户审图结果**：如果 `plan/review/` 里有新的 `*.json`（审图页保存的结果），逐条同步到队列：`verdict=pass` → 对应单元转为 `accepted`；`rework` → 转为 `rework`，把 `badFrames` 和 `note` 写进单元的 `notes`，作为返修依据；`skip` → 不变。同步后把该文件移到 `plan/review/done/`，避免重复处理。
4c. 运行 `git status --short | Measure-Object`，并跑一次 `py -3.11 pal-25d/tools/git_stage.py` 预览。如果上一个窗口留下了没提交的成果（例如窗口中途断了），先按第 7c 节补交一次，提交信息写“<上一窗口名>：中断补交”，再开工。
5. **不要**通读 `HANDOFF-LATEST.md`、`PROJECT-STATUS.md` 或历史 `qa/` 目录。只有当某个单元的 `refs` 字段指向它们时，才读对应的那一段。

## 2. 窗口命名与轮换

- **命名**：`仙剑98重制-{阶段}-{模块或地域}-{两位序号}`，例如 `仙剑98重制-M1-苏州-03`、`仙剑98重制-C1-人物圣经-01`。
- **每个窗口的工作量上限**（满足任意一条就必须收尾）：
  - 完成 **6 个生图单元**；
  - 累计调用生图 **12 次**；
  - 系统提示上下文偏高，或者你察觉到前面的内容已经开始被压缩；
  - 当前阶段的队列已经清空。
- **收尾流程**（必须全部完成）：
  1. 把队列里每个处理过的单元的 `status`、`outputs`、`checks`、`notes` 写回；
  2. 更新 `plan/STATUS.md` 里对应的那一行（覆盖，不追加）；
  3. 按 `plan/handoffs/_模板.md` 写本窗口的交接卡，存为 `plan/handoffs/<本窗口名>.md`，**不超过 40 行**；
  3b. 跑冻结检查，通过后按第 7c 节 git 提交（`git_stage.py --stage` → `git commit`），把提交号写进交接卡最后一行；
  4. 在对话最后输出：
     ```
     下一个窗口名：仙剑98重制-…-NN
     启动提示词：读取 plan/CODEX-执行计划.md，按其第 1 节开工；上一窗口：<本窗口名>。
     ```
- **禁止**：在 `AGENTS.md`、`HANDOFF-LATEST.md`、`PROJECT-STATUS.md` 顶部继续追加长段历史。确实需要更新时，只改对应的一行指针。

## 3. 节省上下文的硬性规定

- 生图结果直接保存到文件，**不要**在对话里反复打开大图。需要目检时，先用脚本拼一张联系表（长边不超过 1600px），一个单元最多看 1 次。
- 能用脚本判断的不用眼睛：配准、尺寸、透明度、锚点、配色偏差，一律跑脚本（第 6 节）。
- 只读需要的文件片段，不 `cat` 整个 manifest（几十万字节）。查询用 `node -e` 或 `py` 小脚本，只输出需要的字段。
- 交接卡和队列备注只写结论和证据路径，不写过程叙述。

## 4. 阶段与队列

| 阶段代号 | 内容 | 队列文件 |
|---|---|---|
| P0 | 整顿：生成全部队列、人物圣经名单、`AGENTS.md` 瘦身、按章节分组 | `plan/queue/P0.json` |
| G0 | **定标（一次性）**：4 张代表性地图 + 4 位主角与 2 位关键 NPC 的人物圣经，用户确认后存为金样 | `plan/queue/G0-golden.json` |
| M1 | 地图补齐：按原剧情顺序，城镇 → 全部室内 → 迷宫 → 状态变体 | `plan/queue/M1-maps.json` |
| C1 | 人物圣经：每个 A 级角色一张定型设定图，用户确认 | `plan/queue/C1-bible.json` |
| C2 | 人物帧统一：按人物圣经返修 A、B 级角色的地图帧、战斗帧、立绘 | `plan/queue/C2-sprites.json` |
| U1 | 物品、菜单、界面：联系表抽检后返修 | `plan/queue/U1-ui.json` |
| B1 | 战斗背景与特效（配合 Claude 的战斗 2.5D） | `plan/queue/B1-battle.json` |
| K1 | 过场分层关键帧（Claude 提供镜头表之后才开始） | `plan/queue/K1-cine.json` |

- 当前阶段由 `plan/STATUS.md` 的“当前阶段”字段决定。M1 和 C1 可以由不同窗口并行，但**同一时间只能有一个窗口写 manifest**（见第 7 节）。
- **P0 的第一项工作**：运行 `py -3.11 pal-25d/tools/map_inventory.py`，得到 `plan/inventory/maps.json` 和 `maps.md`（223 张地图按首次使用场景排序，带建议状态）。据此生成 `M1-maps.json`：`todo` 的地图按分块拆成单元；`lowres` 的地图记一条“超分评估”单元，不重画；`integrated` 的地图记一条“配准检查”单元；`unused` 的不进队列。

### 队列单元格式（每条一个 JSON 对象）
```json
{
  "id": "M1-map23-ne",
  "order": 230,
  "type": "map-region | character-bible | sprite-set | portrait | item-sheet | ui | battle-bg | effect | cine-layer",
  "target": {"map": 23, "x": 1024, "y": 0, "w": 512, "h": 512},
  "refs": ["resources/pal98-reference/map-23-composite-full.png"],
  "spec": "plan/美术规格-2.5D兼容.md#地图分块",
  "status": "todo | generated | integrated | autochecked | review | accepted | rework | blocked",
  "attempts": 0,
  "outputs": [],
  "checks": {},
  "notes": ""
}
```
- 状态顺序：`todo → generated → integrated → autochecked → ai-pass → accepted-auto`，按章验收通过后整章转为 `accepted`。
- 任何一步不合格转为 `rework` 并**自动重画**，`attempts` 加 1；**自动重画上限 2 次**，第 3 次仍不合格就转为 `needs-human`，写明原因，**不要卡住，继续做下一个单元**。
- `needs-human` 的单元汇总在 `plan/exceptions.md`（例外清单，每条一行：id、问题、联系表路径），用户在按章验收时集中处理。
- 每个单元都带 `chapter` 字段（P0 时分好），用于按章验收。
- 金样（G0）阶段的单元仍需用户确认，状态停在 `review`，确认后转为 `accepted`。

## 5. 单元标准流程

### 地图分块（type: map-region）
1. 按目标坐标裁出原版参考图，必须是原世界坐标，`worldOriginInFull` 为 (16,32)。
2. 按美术规格写提示词，以参考图作为配准底图生成。像素密度不低于 2.5，目标 3。
3. 保存为 `resources/pal98-hd/scenes/<id>-vN.png`，同名 `.prompt.txt` 记录提示词。
4. 串行写入 `resources/pal98-hd/scenes/manifest.json`（见第 7 节），字段沿用现有格式，必须带 `sourceMapChunkSHA256`、`pixelsPerLogicalPixel`。
5. 生成该地图的深度：`py -3.11 pal-25d/tools/bake_depth.py --map <N>`（只读原数据，约 1 秒）。生图**之前**也要先跑一次这一步，再跑 `deco_mask.py --map <N>`，拿到植被允许图（见美术规格“人去不到处的植被点缀”），作为生图约束一起使用。
6. 跑配准检查 `py -3.11 pal-25d/tools/check_region.py --map <N> --id <区域id>`，把 `verdict`、`badTiles`、`maxShift` 和联系表路径记到 `checks`。`pass` → 推进到 `autochecked`；`warn` 或 `fail` → 在本批的 AI 自审里重点看这一格：确认是真错位就转为 `rework` 重画；是重复纹理（栅栏、屋瓦）造成的误报，就在备注里写明，按自审结果推进。注意：配准“通过”不代表内容正确（例如树林被画成湖，配准也可能通过），内容必须在 AI 自审里确认。
7. 填写灯位初稿 `pal-25d/data/lights/map<N>.json`（格式见美术规格）；有水面流向或瀑布的地图，同时填写 `pal-25d/data/regions/map<N>.json`（见美术规格“水面与瀑布”）。
8. 状态推进到 `autochecked`；不合格转为 `rework`。

### 人物圣经（type: character-bible）
- 输入：原版精灵帧（`mgo`）、立绘（`rgm`），以及现有高清版本。
- 输出：一张定型设定图（正、侧、背三视图，配色条，头身比标注），保存在 `resources/pal98-hd/characters/bible/<角色>-vN.png`，同时把要点写入 `characters/bible/<角色>.json`。
- G0 定标里的 4 位主角和 2 位关键 NPC：状态停在 `review`，等用户确认，确认后存为金样。其余角色：以金样为风格和比例标准，走 AI 自审，通过即 `accepted-auto`，在按章验收时由用户随章确认。
- 确认（或自审通过）后，该角色所有相关单元都必须以它为参照。
- 已冻结的项目不动：李逍遥 F0 十一键及来源图、月如 F2 十帧、首领缩头五帧（见 `AGENTS.md` 冻结清单）。

### 人物帧（type: sprite-set）
- 以人物圣经为参照生成。精灵图**不画脚下阴影**。锚点和逻辑尺寸沿用原 manifest 条目。
- 生成后跑 `py -3.11 pal-25d/tools/check_sprites.py --chunk <mgo编号…>`，把异常帧（height/foot/jitter/color/facing）列入 `notes`，联系表在 `pal-25d/data/sprites/mgo-<编号>.jpg`。有 height 或 foot 异常的必须返修；color 和 facing 只是提示，看联系表判断。
- 已知真问题（2026-12-03 工具首跑发现）：李逍遥地图行走 mgo:2 的 3–11 帧比 0–2 帧矮约 18%（两套来源图混用），一转身就会变矮。**不要擅自修改**：先登记在 `C2-sprites.json`，等人物圣经确认后统一处理。

### AI 自审（每批一次，只看一张批量联系表）
1. 用 `py -3.11 pal-25d/tools/batch_sheet.py --map <N> --ids <本批区域…>` 或 `--mgo <编号…>`（人物先跑 check_sprites）生成批量联系表，每页长边不超过 1600 像素。**只打开这一张图**，不要逐个打开大图。
2. 对每一格按下面的清单逐项判断，任何一项不合格就转 `rework`，并在 `notes` 写明是哪一项：
   - **地图**：① 内容和原版一致（不能把树林画成湖、不能多出或少掉建筑、桥、门）；② 道路、门洞、台阶、出口的位置和形状一致；③ 物件位置和大小一致；④ 风格与金样一致（光向左上、柔和、无浓重投影、无波光白沫）；⑤ 没有人物和动物；⑥ 接缝处没有明显断裂；⑦ 室外“人去不到”的地方按植被允许图丰富了植被，路面和墙面没有乱画。
   - **人物**：① 身份和人物圣经一致（脸型、发型发饰、服装配色、年龄）；② 头身比与金样一致，同组各帧高度一致（脚本 height/jitter）；③ 朝向和原版一致；④ 脚底落在格子底线上（脚本 foot），没有自带的脚下阴影；⑤ 动作可读，没有明显穿模和缺肢。
3. 脚本结论和 AI 自审都通过 → `ai-pass` → `accepted-auto`。
4. **系统性问题要回头修**：同一类问题在一批里出现 2 次以上（例如“人物普遍偏矮”“光向反了”），先改提示词模板或规格的对应条目，在 `plan/STATUS.md` 记一行，然后对已经 `accepted-auto` 的同类单元做一次批量复查，不能只修眼前这一张。

### 按章验收（用户参与的主要环节）
- 一章的地图和人物全部到达 `accepted-auto` 或 `needs-human` 后，在 `plan/STATUS.md` 写“第 N 章可验收”，并生成本章汇总：每张地图一格的批量联系表、本章例外清单、本章精灵检查异常汇总。
- 用户在正式游戏里试玩这一章；有 2.5D 渲染接入时，同时用 2.5D 预览看。看到问题截图说明，或者在审图页里点“返修”。
- Codex 把用户反馈转为 `rework` 单元，优先处理；如果属于系统性问题，按上面第 4 条回头复查。
- 用户确认后，整章转为 `accepted`。**不要等全部章节都画完才验收第一章**：第一章验收通过之前，后面的章节最多先做到第二章为止，防止系统性偏差扩散。

## 6. 自动检查（能用脚本就不用眼睛）

| 检查 | 工具 | 状态 |
|---|---|---|
| 深度烘焙与精确物体遮罩 | `pal-25d/tools/bake_depth.py --map N` | **已有** |
| 植被点缀允许图（人去不到处可加多高的植物） | `pal-25d/tools/deco_mask.py --map N` | **已有**（起点自动取原版全部事件点，可用 `--start` 追加；室内自动判定、不加花草，可用 `--place` 指定） |
| 全地图清单（223 张，按剧情顺序，带建议状态） | `pal-25d/tools/map_inventory.py` → `plan/inventory/maps.json`、`maps.md` | **已有** |
| 配准检查（只判最终画面可见部分；pass/warn/fail + 联系表） | `pal-25d/tools/check_region.py --map N [--id 区域]`（`--all-maps` 全查） | **已有** |
| 精灵检查（height/foot/jitter/color/facing + 原版对照联系表） | `pal-25d/tools/check_sprites.py --chunk N…`（`--all` 全查，约 40 秒） | **已有**（放置规则已与正式 HDAssets.draw 核对） |
| 审图页（用户逐项看联系表，点“通过/返修”，人物可逐帧点坏帧） | 用户运行 `node pal-25d/tools/serve.mjs`，打开 `http://127.0.0.1:4190/pal-25d/review/`；结果写入 `plan/review/*.json` | **已有**（Codex 按第 1 节 4b 读取） |
| 批量联系表（AI 自审用，一批一张） | `pal-25d/tools/batch_sheet.py --map N [--ids …]` 或 `--mgo …` | **已有** |
| Git 暂存（只挑该提交的文件，拦截越界改动） | `pal-25d/tools/git_stage.py [--stage] [--baseline]` | **已有**（规则见第 7c 节） |
| 2.5D 预览 | `pal-25d/proto/?scene=town|inn|room|harbor|cliff` | 已有；任意地图预览属于“2.5D 接入正式游戏”工作，由 Claude 后续做 |

以上工具都已就绪，`autochecked` 必须有工具结果为依据，不得用“目检看着还行”代替。工具报错或明显误判时，写进 `plan/STATUS.md` 的“待协调”栏，不要自己改工具。

## 7. 共享文件与并发

- **manifest 唯一写入者**：同一时间只有一个 Codex 窗口写 `resources/pal98-hd/**/manifest.json`。写之前创建 `plan/locks/manifest.lock`（内容为窗口名和时间），写完删除。看到锁存在且不是自己的，就等待或换做不需要写 manifest 的单元。
- **`pal-25d/` 归 Claude**：Codex 只运行其中的工具，并写入 `pal-25d/data/lights/`，不修改代码。
- 正式游戏代码（`app/`、`engine/`）在 2.5D 接入期间由 Claude 修改，Codex 不改；如需改动，写进 `plan/STATUS.md` 的“待协调”栏。
- 冻结素材的哈希不得变化。每个窗口收尾时，用 `node --test tests/core.test.mjs` 或现有的冻结哈希检查确认一次。

## 7b. 与 Claude 的衔接（Codex 不能直接呼叫 Claude）
- Claude 负责的工具和渲染层**先做好、再交给你用**；还没做好的，第 6 节表格里标的是“规划中”。
- 遇到依赖 Claude 但尚未就绪的工作：**不要等待、不要自己造替代工具**。在 `plan/STATUS.md` 的“待协调”栏写一行（日期、单元 id、需要什么），把该单元停在当前状态，然后继续做队列里不受影响的其他单元。用户看到后会转给 Claude。
- Claude 交付新工具时，会更新第 6 节表格的状态，并在 `plan/STATUS.md` 写明交付时间。下一个窗口开工时读到就可以直接使用。
- 只读 `pal-25d/` 下的工具、数据格式和预览页面，不修改代码；数据只写入 `pal-25d/data/lights/`、`pal-25d/data/regions/`，以及工具自己会写的输出目录（`data/deco/`、`data/check/`、`data/sprites/`、`map*-depth*`）。

## 7c. Git 提交规则（2026-12-03 新增）

**为什么有这一节**：工作区 `.gitignore` 整体忽略了 `resources/`，新画的高清图直接 `git add` 看不到；同时还有两万多个不该提交的文件，包括 qa 截图、原版提取音频、参考图、废弃候选和引擎产物。所以**一律用脚本暂存，禁止 `git add -A`、`git add .`、`git add resources`**：
```
py -3.11 pal-25d/tools/git_stage.py            # 先预览，看数字是否合理
py -3.11 pal-25d/tools/git_stage.py --stage    # 再暂存
git commit -m "<本窗口名>：<一句话摘要>"
```
脚本只收这些：已登记启用（manifest 引用）的高清图，`plan/`，`pal-25d/data/lights|regions/`，以及已跟踪文件的改动。碰撞、原版数据或测试文件有改动时，它会报错退出（退出码 2），这时按第 9 节停下来问用户。

**什么时候提交**（只有这几个时间点，不要每张图都提交）：

| 时间点 | 做法 | 提交信息示例 |
|---|---|---|
| P0 开工、改任何文件之前 | 基线提交：`git_stage.py --stage --baseline` | `P0 前基线：保存现有全部成果` |
| 每个窗口收尾（第 2 节收尾第 3 步之后） | 冻结检查通过后提交一次 | `仙剑98重制-M1-余杭-03：完成 6 个分块，2 个转 rework` |
| 批量改动之前（批量改 manifest、系统性回头复查、批量重画） | 先提交当前状态，再动手 | `仙剑98重制-M1-苏州-02：系统性复查前存档` |
| 金样确认 | 提交后打标签 `git tag golden-v1` | `G0 金样确认` |
| 第 N 章用户验收通过 | 提交后打标签 `git tag ch<N>-accepted` | `第 1 章验收通过` |

**规矩**：
- 冻结检查不通过就**不提交**，先在交接卡里写明原因。
- 提交信息用中文，以窗口名开头。提交和打标签时**不加任何作者或署名行**，用仓库现有的 git 用户。
- **只提交，不推送**（`git push` 由用户决定）。原因：远端 GitHub 还是空的；高清图走 Git LFS，现有约 2.3GB，可能超过免费额度。
- 禁止 `git commit --amend`、`git rebase`、`git reset --hard`、`git push --force`、`git clean`。要撤回某个单元，只用 `git checkout <提交号> -- <该单元的文件>` 恢复它自己的文件，再正常提交。
- `app/`、`engine/` 和 `pal-25d/` 代码由 Claude 自己提交，脚本会自动跳过。看到“Claude 区跳过 N 个”是正常的，不要手动加。
- 落选的候选图不提交（它们没有被 manifest 引用，脚本不会收）。要保留的话，在单元 `notes` 里写路径就够了。

## 8. 每份交接卡必须包含的固定小节（用户长期要求）
场景动态与人物落脚、宽屏与分辨率适配、过场动画（后置）、剧情场景音乐参考（音乐音效最后）。**每节 1–3 行即可**，没有变化就写“本窗口无变化”。

## 9. 遇到以下情况要停下来问用户，不要自行决定
- 需要改碰撞、事件、剧情脚本或战斗数值；
- 需要改冻结素材；
- （同一单元自动重画仍不合格时，不要停下来问，转为 `needs-human` 放进例外清单，继续做下一个。）
- 原版资料互相矛盾（例如立绘和地图像素的服装不一致），需要选择以哪个为准。
- `git_stage.py` 报“禁改区有改动”或“超过上限”；或者需要 `git push`、改写历史。
