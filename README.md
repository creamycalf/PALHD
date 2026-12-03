# PAL 工作区

2026-12-03：GitHub仓库 https://github.com/creamycalf/PALHD 仅提交程序、资源元数据与制作记录，不上传高清图片、音乐、字体或原游戏数据包，不使用Git LFS。完整运行素材保留本地工作区及 `deliverables/2026-12-03-yuhang4-stage/` 阶段包。克隆源码后需自行将本地阶段包中的 `resources/` 目录复制到项目根目录，再执行 `npm start`，打开 `http://127.0.0.1:4173/`；源码仓库本身不含完整运行素材。

当前地图登记154区域/36编号/38场景，新增scene36–39园景、完整/破墙房间变体及三间分离房。登记量不等于全地图/剧情/用户终验完成；后续地图从scene40/map35继续。四种桌面宽屏已做发行包布局截图，默认内容区仍1280×800，有较大留边，不能称现代宽屏视觉适配完成。人物/引擎/UI冻结保持，Android版本为0.5.4.20261203，真机安装与全新完整剧情回归尚未完成。

新窗口继续工作先读 [最新交接](HANDOFF-LATEST.md)。本轮人物修改、验证范围和未完成项都集中在该文件。

当前总进度见[游戏内容与剩余工作](PROJECT-STATUS.md)。按用户最新排期先做游戏内容，[过场动画单独后置](CINEMATICS-STATUS.md)，音乐音效最后；每份后续交接沿用[交接模板](HANDOFF-TEMPLATE.md)，持续更新过场状态。

当前入口为 `index.html` 和 `app/full-game.html`。2026 年 11 月 19 日从 `PAL4` 迁入现有程序、高清素材、构建工具和 R5b 阶段包。全量美术、音频和通关验收仍未完成。

## 运行

- 苏州前剧情试玩：打开 `http://127.0.0.1:4173/app/full-game.html?trial=pre-suzhou`（当前开发服务为 4173）。「新的故事」从原开场开始；「旧的回忆」五个存档依次为：莲池机关后、山神庙授剑后、姥姥诀别后、客栈决战前、抵达苏州。此模式使用独立的本机存档空间，已有试玩进度会保留。普通入口存档不受影响。
- PC Web 双击 `启动仙剑高清试玩.cmd`，然后在 `http://127.0.0.1:4176/` 打开游戏。此入口需要 Node.js。方向键控制四向行走，空格或回车确认，Esc 返回或打开菜单。
- 手机、平板可在浏览器使用画面旁的方向、确认和返回按钮。需要通过局域网试玩时，在 Windows PowerShell 设置 `$env:PAL_HOST='0.0.0.0'` 和 `$env:PAL_PORT='4176'` 后运行 `node tools/server.mjs`，在同一 Wi-Fi 的设备上打开电脑的局域网地址。若本地试玩服务已占用该端口，可以为局域网服务设另一个端口。
- 安卓离线阶段包在 `deliverables/2026-11-19-layout/`。此前的触控修复版保留在 `deliverables/2026-11-19-touch/`，R5b 的安卓包、PC ZIP 和源码 ZIP 保留在 `deliverables/2026-11-16-r5b/`。
- 当前开发版另有人物形象、比例与等比显示修订，尚未重新打包进上述发行目录。具体文件见最新交接。
- 同一浏览器、协议、域名和端口共用网页版存档。换设备、换端口或重装 Android 前，可用游戏设置里的存档备份和导入。

## 文件位置

- `app/` 含网页入口、触控和高清展示层。`android/` 含 Android WebView 源码和本地调试签名文件。
- `engine/` 含 SDLPAL 源码、展示桥和已编译的 WebAssembly。构建说明见 `engine/README.md`，本地 SDK 在 `vendor/emsdk-main/`。
- `resources/pal98-hd/` 含高清资源清单、图像、音频、字体和候选素材。`resources/pal98-runtime.zip` 为运行时数据。原始工作副本和参考资源也已迁入 `resources/`。
- `qa/` 含原有候选稿与验证记录。`archive/PAL4/` 含旧交接、队列及迁移时的 SHA-256 清单。旧队列为历史记录。

## 维护

- 通用展示和触控层继续使用原引擎输入。移动、碰撞、剧情、物品位置和战斗的实现保存在引擎与运行时数据中。
- `node --test tests/core.test.mjs tests/yuhang-world.test.mjs tests/engine-graphics.test.mjs tests/touch-input.test.mjs` 运行单元回归。启动 4176 端口后，可另跑 `tests/full-game-browser.cjs`、`tests/full-game-touch-play.cjs`、`tests/release-mobile.cjs` 和 `tests/full-game-lifecycle.cjs`。这些浏览器脚本使用本机已有的 Playwright。
- 在当前电脑可用 `vendor/emsdk-main/python/3.13.3_64bit/python.exe tools/release/build.py --release-name 新目录名` 构建阶段包。打包脚本读取本机的 Android SDK 和 JDK，且使用 `android/` 中的本地调试签名。

## 素材验收

当前四位主角与带头像 NPC 的资源登记和验收证据见 [人物素材盘点](qa/character-audit/README.md)。

- 对可处理的原创或自有角色素材，给每位有头像的主角和 NPC 使用同一份造型参考。并排检查头像、全身图和行走帧中的脸型、服装、发型发饰与身形比例。剧情明确换装时按对应造型逐套核对。
- 每套行走图在引擎内逐方向检查。人物朝向和脸的视角要与实际移动矢量一致，转身后的第一帧和完整步态循环都要检查。头像或帧表的静态预览不能替代实机走查。
- 既有音轨按当前编号、播放映射和循环点做兼容性回归。对可处理的自有音乐做提质或技术变奏时，以保留主旋律、节奏和乐句为验收条件。

迁移有意省略旧版重复发行目录、临时构建文件、旧模拟器数据、自动接力运行状态和已弃用的 `resources/newpal/` 原始档。`archive/PAL4/migration-sha256.json` 记录复制当时的内容，后续源码和 QA 文件会随开发更新。
