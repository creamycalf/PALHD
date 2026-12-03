from pathlib import Path
import json,hashlib,math
q=Path('qa/character-fixes/2026-12-03-true3d-town'); c=json.loads((q/'check.json').read_text())
rows='\n'.join('|'+str(t['viewport'][0])+'×'+str(t['viewport'][1])+'|'+str(t['content'][0])+'×'+str(t['content'][1])+'|'+f"{t['content'][1]/(24*math.sqrt(2)*16):.3f}"+'|' for t in c['tests'])
text='''# 余杭真实几何 Demo v2：恢复原坐标道路

2026-12-03。仅独立实验，不接入正式游戏。入口 http://127.0.0.1:4173/app/experiments/yuhang-3d-town/index.html 。本文件取代本轮v1交接；旧草地版被root指出道路不清、太空，留档v1-grass-rejected.png与handoff-v1.md，不计通过。

## 本轮实际变化

取消模糊色块地面。按正式scenes/manifest.json当前顺序读取map1全部启用高清图，按每条x/y/width/height原世界坐标合成为4096×4096纹理，逻辑0–2048范围，2纹理像素/逻辑像素；原路面、井前碎石、客栈铺地、竹篱、菜田及植被可辨。运行时读取来源，不改任何正式素材/清单。sourceRecords记录15个来源、原图尺寸与逻辑覆盖；不把合成纹理密度当原生细节密度。

撤掉六栋猜测位置的房屋。改为重建原客栈一栋：四面闭合墙、双坡屋顶、山墙，按原脚印与可见屋顶轮廓落位，贴图按固定镜头投射对应原高清图。原客栈脚印局部点(200,265)/(420,365)/(525,310)/(305,210)，加原点(944,576)；屋檐/屋脊按可见原图轮廓锁定。两棵真实几何树脚移到原图(1022,706)/(1500,1025)。将这三处的旧投影从地面局部遮掉，避免双份实体。

**实际几何重建范围只有客栈和两树**。其余房屋、竹篱、井、桶、植被仍是贴到地面的高清图，未建3D，不得称完整城镇3D。客栈采用固定视角投影纹理，背面纹理未制作。两棵树为低多边形无叶片细节，与地面高清植物画法仍不一致。屋缘/树脚遮除区以原草地采样补底，尚有细小重复纹理和边缘可改进。

镜头固定yaw=π/4、pitch=π/6，正交半高12。此前v1 pitch=atan(1/√2)令地面轴斜率偏大，此次按2:1原版投影更正为30度。没有自动旋转、拖动、滚轮或测试旋转入口，相机只跟随行走平移。

保留实体投影、角色接触影、深度测试及现李逍遥冻结素材的等比显示。几何材质纹理目前复用已有画面，不是全新PBR材质。没有迁引擎或安装工具。

## 检查

node --check通过；四视口加载0页面错误，17902三角面，深度测试启用。键盘1216,928→1296,968，重置后指针按钮1216,928→1264,904；拖动滚轮后相机角度与缩放不变。check.json为最终v2记录。1920×1080固定截图已目检，路面/客栈门槛/石板与角色落脚清楚，屋顶草色缺口已按真实轮廓修正。四图均已重新生成；其余分辨率未逐处目检。用户视觉验收开放。

## 宽屏与分辨率适配

无头Chromium实际CSS视口与内容区如下。DPR=1、浏览器页面缩放1；系统设备缩放未从真实桌面读取。这是浏览器模拟视口，并非四台实体显示器实机。

|浏览器视口|画布内容区及缓冲|显示像素/原逻辑像素|
|---|---|---|
'''+rows+'''

四图见fixed-WIDTHxHEIGHT.png，header/footer共126CSS像素；正交相机按内容比例扩展水平视野，不拉伸模型与人物。源合成4096×4096、逻辑2048×2048并不意味着所有来源达到2倍原生密度；各生成图的真实密度见sourceRecords。1920图路面石块、瓦片轮廓清楚，2560内容区放大倍率高于合成2纹理像素/逻辑像素，清晰度仍待逐处目检，不能称宽屏终验通过。树冠低多边形分面可见，草地补底重复纹理尚待修。

按钮四视口均保留在内容区，指针事件已模拟；本Demo无剧情对白。手机真机触控/旋转、4K、高DPR、浏览器非100%缩放未测。高分视口软件渲染FPS仅短样本，不是性能通过结论。

## 场景动态与人物落脚

仅Demo角色行走/跟随接触影，没有新增正式环境动态。正式仍仅map6两处三水域蒙版，map18水纹静态。角色Y=0，客栈门前石板及井边路面已可按原坐标辨认；深度测试支持实体遮挡，但未穷尽前后遮挡与全可达位置。

移动仍检查原map1阻挡，加实验范围x960–1600/y600–1072及客栈模型包围盒，后两者是额外Demo限制，与原引擎碰撞不同；展示的是客栈局部，不能称全余杭可走。树模型未另添阻挡。主游戏碰撞、剧情、坐标、存档、人物和UI均未改。下一步应逐栋从原脚印做几何并保留门洞与地坪，完善树冠叶团和接缝；不能把贴在地面的其余房屋统计成已建模。

## 过场动画（后置）

本轮无变化。旧路线123画面/239帧，885未覆盖；新标准1候选关键帧/0完整镜头，6AVI和16FBP待做。证据CINEMATICS-STATUS.md、qa/character-fixes/2026-11-24-cinematic-lookdev/与character11-rng系列。游戏内容优先项完成或用户明确调整后恢复；单图和推拉不算新完整动画。

## 剧情场景音乐参考（音乐音效最后）

[用户指定参考](https://www.youtube.com/watch?v=fjUQZqLovcY&list=RDfjUQZqLovcY&start_radio=1)。进入音乐阶段辨认截取，记录曲目、视频起止、场景/剧情映射及接入验证。目前未截取、未接入。游戏内容优先、过场后置、音乐音效最后。
'''
(q/'handoff.md').write_text(text,encoding='utf-8')
Path('app/experiments/yuhang-3d-town/README.md').write_text('''# 余杭真实几何固定视角实验 v2

入口：http://127.0.0.1:4173/app/experiments/yuhang-3d-town/index.html 。复用本地项目服务器。

WASD/方向键/左下按钮行走。固定原版2:1方向，无法拖拽/滚轮/自动转镜头，相机只跟随角色平移。出生1216,928，展示客栈局部。原碰撞按钮显示原MAP阻挡，角色归位恢复出生点。

v2按正式地图清单世界坐标复用高清纹理，恢复可辨认的碎石路、客栈门前石板、竹篱菜田，撤掉六栋猜测位置的模型，改为原脚印客栈闭合实体与两棵原树脚位置的几何树。其余建筑仍在地面纹理中，未做几何。投影贴图只覆盖固定视角可见面；树冠低多边形、补底接缝及全部前后遮挡仍待改进。不是完整城镇重建或用户验收通过。

移动检查原map1阻挡，加Demo范围及客栈模型包围盒，额外限制与原碰撞不同。不改主游戏碰撞、坐标、剧情、存档或manifest。未迁引擎/安装工具。

完整来源、四种宽屏截图、原生密度与放大倍率、检查和未测范围：qa/character-fixes/2026-12-03-true3d-town/handoff.md与verification.json。4K、高DPR、手机真机未测。旧草地版v1留档，不是最终版本。
''',encoding='utf-8')
v={'date':'2026-12-03','version':'v2-original-roads','scope':'independent inn courtyard demo only','status':'candidate, user visual acceptance open','camera':{'yaw':math.pi/4,'pitch':math.pi/6,'orthographicHalfHeight':12},'geometryScope':['one original inn closed-wall/gable-roof solid','two original-position crown solids'],'bakedScope':'other buildings/fences/well/buckets/plants remain on ground texture, not reconstructed','terrainSource':c['tests'][0]['sourceRecords'],'terrainCompositePixels':[4096,4096],'logicalRange':[0,0,2048,2048],'errors':c['errors'],'keyboardMovement':[c['beforeMove']['pos'],c['afterMove']['pos']],'pointerMovement':c['afterTouch']['pos'],'cameraDragWheelUnchanged':all(c['cameraAfterInput'][k]==c['cameraAfterDragWheel'][k] for k in ['yaw','pitch','zoom']),'viewports':c['tests'],'visualInspected':['fixed-1920x1080.png'],'notTested':['4K','DPR>1','real monitor scaling','physical phone touch','all occlusion positions','remaining buildings geometry'],'collision':'original map1 plus inn model box and demo rectangle; differs from original','mainGameModified':False}
paths=list(Path('app/experiments/yuhang-3d-town').glob('*'))+list(q.glob('fixed-*.png'))+[q/'check.json',q/'handoff.md']
v['hashes']={str(p).replace(chr(92),'/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
(q/'verification.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
