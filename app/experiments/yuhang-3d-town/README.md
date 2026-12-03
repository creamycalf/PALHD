# 余杭真实几何固定视角实验 v2

入口：http://127.0.0.1:4173/app/experiments/yuhang-3d-town/index.html 。复用本地项目服务器。

WASD/方向键/左下按钮行走。固定原版2:1方向，无法拖拽/滚轮/自动转镜头，相机只跟随角色平移。出生1216,928，展示客栈局部。原碰撞按钮显示原MAP阻挡，角色归位恢复出生点。

v2按正式地图清单世界坐标复用高清纹理，恢复可辨认的碎石路、客栈门前石板、竹篱菜田，撤掉六栋猜测位置的模型，改为原脚印客栈闭合实体与两棵原树脚位置的几何树。其余建筑仍在地面纹理中，未做几何。投影贴图只覆盖固定视角可见面；树冠低多边形、补底接缝及全部前后遮挡仍待改进。不是完整城镇重建或用户验收通过。

移动检查原map1阻挡，加Demo范围及客栈模型包围盒，额外限制与原碰撞不同。不改主游戏碰撞、坐标、剧情、存档或manifest。未迁引擎/安装工具。

完整来源、四种宽屏截图、原生密度与放大倍率、检查和未测范围：qa/character-fixes/2026-12-03-true3d-town/handoff.md与verification.json。4K、高DPR、手机真机未测。旧草地版v1留档，不是最终版本。

## 离线运行与阶段包

必须通过本地HTTP服务打开，不能双击HTML用file地址运行。文件路径从PAL根目录开始保留，精确39文件清单见 `qa/character-fixes/2026-12-03-true3d-town/delivery-dependencies.json` 的 requiredFiles；场景图和人物图约71.58MB均为本地读取，没有CDN、在线字体、API或联网生图。

已有PC阶段包：运行包内Start-PC.cmd启动本地服务，然后在浏览器打开 `http://127.0.0.1:4176/app/experiments/yuhang-3d-town/index.html`。Demo不替换主游戏入口。

开发工作区：在PAL根运行 `node tools/server.mjs`，打开上方4173入口。没有Node但已有Python的独立文件夹也可在该文件夹根运行 `py -3.11 -m http.server 4173 --bind 127.0.0.1`，然后打开同一入口；不需要额外安装包。

打包时现有app树复制已包含Demo代码，runtime_files(hd)已包含所有必需HD清单/贴图，**还必须显式加入 resources/pal98-reference/map-1-collision.json**。废弃原图采色器已移除，map-1-composite-full.png不再需要。QA截图/脚本不是运行依赖，可选附带交接证据。若需要Node启动方式，另外携带tools/server.mjs和合适的Node运行时及许可证；最小浏览器文件清单不含服务器二进制。

离线依赖闭包已实际验证：拦截全部网络请求，仅从39个声明文件返回内容，禁止其他文件和外网；39个均请求成功，四向移动与碰撞显示/归位按钮运行，无页面错误、无漏项请求。证据offline-check.json及offline-1920x1080.png。截图读回产生的4条GPU stall性能警告已记录，不是资源错误。未验证Android WebView中从主游戏菜单进入Demo，也未做APK内Demo触控/性能验收；阶段包可附候选，不能声称正式3D游戏可交付。
