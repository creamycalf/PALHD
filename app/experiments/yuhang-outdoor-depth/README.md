# 余杭与十里坡固定视角室外曲面实验

打开 http://127.0.0.1:4173/app/experiments/yuhang-outdoor-depth/index.html 。服务器用项目既有4173服务。方向键/WASD或下方触控键行走；两场景切换、高清基准与立体投影对照、原碰撞显示、回起点可操作。竖屏显示旋转提示。

2026-12-03更新：镜头固定原版斜俯视角，不提供旋转或自动摆动。客栈屋顶和墙面独立深度/日照明暗；三组树冠/灌木以6逻辑像素网格构建半球曲面壳，方向漫反射插值；建筑树木地面接触影，人物脚底影和原图纹理保留。静态几何合并为每对象一个GPU缓冲，避免逐网格绘制。图像坐标保持不变，曲面z用于深度遮挡。

这是单视角纹理曲面壳，尚无完整树冠枝叶、实体屋檐厚度和背面。固定视角下的整体3D观感仍需用户选择；技术深度测试通过不代表美术通过。保留底图以消除旧遮罩补洞裂隙，不是全地形真实几何重建。原MAP碰撞函数沿用，未加模型边界或修改正式游戏。

四种宽屏与横屏触控实际检查见 qa/character-fixes/2026-12-03-outdoor-depth/handoff.md、verification.json 和PNG。源图十里坡边沿锯齿、较大留边及超原生密度的放大仍待修，未宣称宽屏终验通过。依赖正式高清素材，仅引用不修改；不接剧情、存档或正式资源manifest。


## 离线交付

本Demo准确运行时文件为 qa/character-fixes/2026-12-03-outdoor-depth/delivery-dependencies.json 的 files 数组，共27个，全部路径相对PAL包根目录，含尺寸与SHA256；约25.7MB。特别补入 resources/pal98-reference/map-1-collision.json 与 map-4-collision.json。QA图、提示、脚本均不是运行时依赖。HDAssets.load会合并所有packs并预热六组原场景角色/头像，故清单包含它们，不能只打包李逍遥图。

使用PC本地HTTP启动器或Android WebView已有本地HTTP资源桥，以PAL包根目录为网站根，打开 /app/experiments/yuhang-outdoor-depth/index.html。所有/app/与/resources/路径从网站根解析；不支持直接file://打开。无需互联网、API密钥或模型服务；须浏览器支持ES模块、WebGL1、Canvas2D、fetch、createImageBitmap、ResizeObserver。Python/Node仅作为开发检查服务器可选，不是浏览器端必需依赖。加载失败新增明确提示，避免缺资源时一直停在载入画面。

隔离交付检查：delivery-check.cjs启动只暴露上述27文件的本地HTTP服务器，不允许回退读取工作区其他文件，27/27实际请求200，两场景切换与四向行走0页面错误/0控制台警告；结果delivery-check.json，截图delivery-allowlist-1920x1200.png。这证明当前Web运行时依赖闭合，不等于安装版原生环境验收。

未验：实际PC发行压缩包启动器、APK真机WebView/WebGL能力及资源桥、触摸延迟和GPU性能、4K/DPR2/系统缩放、完整剧情/对白/存档、所有坐标遮挡和整体3D美术确认；既有源边锯齿、大幅侧边留白、超源密度放大仍未修。不得把依赖闭合写成这些验收通过。
