# 老仙剑原始参考图提取

`extract.py` / `room.py` 从本地 `resources/pal98-runtime` 的 MAP/GOP/PAT/SSS/DATA/MGO 读取真实数据。输出为原生像素，未放大、未生图，无角色和 UI 的地图可作为后续高清重绘参考。

实现依据：本地 `vendor/sdlpal-master/yj1.c` 的 YJ2 自适应 Huffman/LZ 解压、`map.c` 瓦片布局和 `palcommon.c` RLE 解码。相关移植代码按 GPL-3.0 使用，版权声明与完整许可见上游源文件及 `vendor/sdlpal-master/COPYING`（或上游 LICENSE）。美术数据不属于此代码许可。

运行：

```powershell
& C:\Users\lxx\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe tools/hd-reference/room.py
```

主要产物位于 `resources/pal98-reference/`：

- `xiaoyao-room-composite.png`：逍遥房间，528×320，MAP/GOP chunk 12；PAT chunk 0 前 768 字节日间盘，VGA 通道左移 2 位。
- `map-10-composite.png`：整个客栈大厅，848×519，原图裁除外围纯黑边。
- 每张地图 `base` / `foreground` 为原来的两个瓦片层。**它们不是完整可直接全局压在人后/前的深度遮罩**；原引擎会依据瓦片高度和人物脚点重新排序。
- `xiaoyao-room-walkable.json` / `.png`：逐像素可走查询结果，1/白为可走；精确复用源 `MAP` 的 `0x2000` 阻挡位和 `scene.c PAL_CheckObstacleWithRange` 格子归属算法。未包含运行时事件人物碰撞。
- `map-12-collision.json`：256 行×64 列，行索引 `2*y+h`，1 为阻挡。
- `scene-events.json`：相关 SSS 场景及原始事件对象，含脚本入口和房间内坐标。`script-excerpts.json` 只存原始指令证据，没有在此工具中执行脚本。
- `hero-0.png` 至 `hero-11.png`：原逍遥透明动画，DATA chunk 3 的 `rgwSpriteNum[0] = 2`，MGO chunk 2，12 帧。按原版 South / West / North / East 分四组，每组 3 帧。

坐标：

原地图 world `(x,y)` → 完整导出图 `(x+16,y+32)`。
逍遥房间从完整图裁切 `[1088,184,1616,504]`，因此 world → room 为 `(x-1072,y-152)`，room → world 为 `(x+1072,y+152)`。

源地图周围空白地带也可能没有阻挡位。房间演示还需限制裁图范围并排除纯黑背景，此限制是展示边界，不能冒称原地图碰撞。建议起点 room `(240,136)` 对应 world `(1312,288)`。

场景编号注意：原 `Scene[0]` 的地图是 20（开场梦境小块）；客栈房间为 `Scene[1]`（游戏场景号 2），地图 12，进入脚本 3545，事件 1–32。不要把地图 chunk 0 当作初始房间；该 chunk 为空。

房间门口事件 4：world `(1152,384)` / room `(80,232)`，触发脚本 59；初始 state=0，需要原剧情改变状态后才有效。此脚本开始指令 `(0x46,49,94,0)` 设置队伍位置，`(0x59,4,0,0)` 切到游戏场景号4（Scene[3]，地图10大厅）。这里仅记录源证据，试玩如果直接启用门口需说明属于演示接线。

## 大厅碰撞与人物遮挡

运行 `occlusion.py`，产出 `map-10-walkable.json/.png`（848×519）以及 `xiaoyao-room-occlusion.json`、`map-10-occlusion.json`、`tiles-12/` 和 `tiles-10/` 原始透明瓦片 PNG。

遮挡 JSON 每项记录原 x/y/h/layer、tileId、height（原 4-bit 高度）、底图矩形 baseRect、重画矩形 coverRect、像素宽高和 sortYWorld。所有矩形已经是对应裁图像素坐标。只有 height>0 的瓦片可成为覆盖候选。

`cover-tiles.mjs` 提供可直接 import 的 `createCoverSelector(metadata)`，移植原版 `PAL_CalcCoverTiles` 的邻域扫描、候选高度判定和人物/瓦片 Y 排序。用法：

```js
const select = createCoverSelector(metadata);
// 先画完整底图，再画hero。角色坐标是原world脚点，尺寸为原native sprite尺寸。
const covers = select(heroWorldX, heroWorldY, frameWidth, frameHeight);
for (const tile of covers) ctx.drawImage(tileImage[tile.image], ...tile.coverRect);
```

`heroDrawRect` 给原版人物准确落图矩形（脚点末端有+4偏移）。`createCoverSelector` 只为一个玩家角色筛选最终盖住玩家的图块；若加入多NPC，需组装统一 draw list 一次排序。

高清图与旧图一样使用这些元数据时，**不要直接把旧低分辨率RGB瓦片贴到高清背景上**。可以用瓦片 alpha 拼覆盖遮罩，再从同位置的高清背景取像素，实现对齐旧轮廓的近似遮挡；但生图物体边缘与原图可能存在偏差，这仍需视觉验收，不能声称是新图精确物体分层。

门口往返数据在 `room-hall-portals.json`：

- 房间 event4 `(80,232)` → 大厅 `(784,248)`（world1568,1504），script59。
- 大厅 event51 `(832,224)` → 房间 `(128,208)`（world1200,360），script55。
- 大厅 world→crop offset为 `(-784,-1256)`。

## 客栈楼梯：保留原碰撞，以原脚本跨过断开的区域

`stairs.py` 直接读取 SSS 指令生成 `inn-stairs.json`。大厅下层与上层在原 MAP 可走区域中不连通，这是原作通过事件驱动楼梯移动造成的正常情况，不能为了寻路手改源碰撞。

- 上楼事件47：world `(1248,1456)`，crop `(464,200)`，state1 / triggerMode4；脚本35655–35681。方向设1(West)，`(-10,-10)`、`(-6,-6)`重复6对，共12步，每步等待1帧。总移动 `(-96,-96)`；从事件中心运行落在上层 `(368,104)`。
- 下楼事件48：world `(1168,1368)`，crop `(384,112)`；脚本35682–35708。方向设3(East)，`(+10,+10)`、`(+6,+6)`重复6对，最终落在下层 `(480,208)`。
- 两者都是相对当前队伍位置移动，不是固定传送，第三参数均0，设置 `wLayer=0`。`0x6E` 直接移动 viewport/队伍，并不检查 MAP 障碍；脚本执行期间暂停普通寻路输入和再次触发。
- 原触碰规则是 `abs(dx)+2*abs(dy)<16`，不是圆形触发半径。

像素BFS核验（源mask∩非黑背景）：下层起点 `(480,280)` 能到事件47，上层起点 `(784,248)` 能到事件48和房门；上下层组件分别132734和31111像素，完全不相交。两个脚本从各自事件中心产生的目的点都属于另一层组件。上述证据保存在 JSON 中。
