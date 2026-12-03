from pathlib import Path
import json, hashlib

ROOT = Path('F:/aiworkspace/codexworkspace/rea/PAL')
OUT = ROOT/'qa/character-fixes/2026-12-03-yuhang4-handoff'
SHOP = ROOT/'qa/character-fixes/2026-12-02-yuhang3-shops'
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,s): p.write_text(s,encoding='utf-8')
def dump(p,o): write(p,json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
manifest = read(ROOT/'resources/pal98-hd/scenes/manifest.json')
active = [s for s in manifest['segments'] if s.get('active',True)]
assert len(active)==129 and len({s['map'] for s in active})==29
before=read(SHOP/'scenes-manifest-before.json')['segments']
by_id={s['id']:s for s in manifest['segments']}
assert all(by_id[s['id']]==s for s in before)
baseline=read(ROOT/'qa/character-fixes/2026-11-30-yuhang3-handoff/verification.json')
hashes={p:sha(ROOT/p) for p in baseline['hashes']}
locked={p:hashes[p]==h for p,h in baseline['hashes'].items() if p!='resources/pal98-hd/scenes/manifest.json'}
assert all(locked.values())
party=read(ROOT/'resources/pal98-hd/battle-party/manifest.json')['assets']
f0={k:v for k,v in party.items() if k.startswith('f:0:')}
assert len(f0)==11
f0_images={v['image'] for v in f0.values()}
assert len(f0_images)==4
frozen_images={p:sha(ROOT/'resources/pal98-hd'/p) for p in sorted(f0_images)}
selected=[by_id['yuhang3-shop'+str(n)] for n in (28,29,30)]
assert all(sha(ROOT/'resources/pal98-hd'/s['image'])==s['sha256'] for s in selected)
shopv={'date':'2026-12-03','productionDate':'2026-12-02','regions':129,'mapNumbers':29,'scenes':31,'previous126RegionsUnchanged':True,'entries':selected,'renderCheck':read(SHOP/'render-check.json'),'lockedFilesUnchanged':locked,'manifestSHA256':hashes['resources/pal98-hd/scenes/manifest.json'],'artifactsSHA256':{p.name:sha(p) for p in SHOP.iterdir() if p.suffix in ('.png','.txt')},'review':'Three formal HDMaps cold loads and six static exit/counter samples; no actor occlusion or story traversal acceptance.','collisionModified':False,'actorCoordinatesModified':False,'userSavesModified':False,'widescreenProductionAcceptance':False,'storyQA':'deferred','apkRebuilt':False,'pcRebuilt':False}
dump(SHOP/'verification.json',shopv)
common='''## 宽屏与分辨率适配

本轮将16:9、16:10及固定原版视角要求写入AGENTS.md和交接模板。正式游戏在1920×1080、2560×1440、1920×1200、2560×1600、3840×2160的内容区/窗口、DPR与设备缩放、清晰度、构图、人物尺度、UI对白和触控热区尚未整体验证，全部登记待测，不能称宽屏通过。店铺证据是1280×400静态拼接画布，两侧各640×400，对原320×200区域放大2倍，并非浏览器或显示器分辨率验收；该批未记录实际设备缩放。素材源尺寸、逻辑覆盖和像素密度见verification.json entries；后续需另记录实际渲染尺寸与放大倍率。

地图裁片保持原世界坐标/道路/门洞/出口/事件与遮挡，不把每块图强改成16:9或16:10、不拉伸人物或裁路填屏。应以较小区域重新生细节或补外围解决不足。标题、菜单和全屏插画兼顾两种比例安全区。原引擎320×200逻辑视口仍保留；宽屏补景/显示层扩展方案尚未完成。手机继续强制横屏。独立Demo也须实测内容区，不能用CSS缩放或旋转镜头当验收。

## 场景动态与人物落脚

本轮三间店铺是静态图，没有新增正式环境动画；正式动态仍仅map6入口/西侧两处三水域蒙版。map18世界坐标统一水纹仍是静态。树叶、河流、瀑布、雪、火、夜景流星、黑水镇闪电等按地域预留分层，其他未做；独立Demo光照、视差不算正式动态。三店铺原出口与柜台附近共六处静态对照已保留，未穷尽实际人物脚底、四向行走、桌边遮挡、接缝及全部可达位置；没有新自然剧情验证。原碰撞、事件、角色坐标及用户存档未改，不能以原画同样问题或原屏哈希替代视觉判断。同步SCENE-AMBIENT-STATUS.md。

## 过场动画（后置）

本轮无变化，继续后置。旧路线123独立画面/239播放帧、885未覆盖，只代表旧技术覆盖；新标准1候选关键帧、0完整镜头，尚无新完整动画用户确认，6AVI、16FBP待做。单图、推拉和旧RNG技术覆盖不算次世代2.5D剧情动画。证据CINEMATICS-STATUS.md、qa/character-fixes/2026-11-24-cinematic-lookdev/及character11-rng系列。游戏内容/地图优先项完成或用户明确调整后恢复；音乐音效最后。

## 剧情场景音乐参考（音乐音效最后）

用户指定参考：[剧情场景音乐参考](https://www.youtube.com/watch?v=fjUQZqLovcY&list=RDfjUQZqLovcY&start_radio=1)。进入音乐阶段后按视频辨认并截取，记录曲目、视频起止位置、剧情/场景映射及接入验证。目前仅登记，未截取、未接入。游戏内容优先、过场后置、音乐音效最后。
'''
shoptext='''# 苏州三店铺接入交接

2026-12-03整理，素材制作于2026-12-02。scene30/map28、scene31/map29、scene32/map30共三张实际image_gen生成并接入，当前129启用区域/29地图编号/31场景；旧126条区域对象逐条不变。数量仅表示登记覆盖，用户终验开放。

- map28：yuhang3-shop28-v2.png，世界框[560,256,656,448]。v1招牌误字已改为“當”，v1原始图保留。提示链shop28-prompt.txt→shop28-fix-prompt.txt，原始图shop28-v2-original.png。
- map29：yuhang3-shop29-v1.png，世界框[672,384,544,368]。左桌原图物体为铜像，不是NPC；旧提示误称水壶，后续不可复用错误身份。
- map30：yuhang3-shop30-v1.png，世界框[416,448,576,384]。实际成功提示为shop30-final-prompt.txt；shop30-prompt.txt是失败重试前版本。

全部原始版本、精确提示词、SHA256与最终manifest映射已保留于verification.json。layout-evidence.json是生图前原场景/事件快照，其中not-generated为历史状态；当前以verification.json和正式manifest为准。register.py是首次批登记脚本，不可重跑，否则会把map28选图退回v1。

正式HDMaps三图冷加载成功。map28事件535/536、map29事件539/540、map30事件542/543六张静态原版/高清坐标对照见同目录PNG和render-check.json。前轮已目检；本次收尾仅核对落盘记录和哈希，没有新增自然走图、实际人物遮挡或宽屏验收。下一项scene33/map31与scene34/map50独立变体。

'''+common
write(SHOP/'handoff.md',shoptext)
handoff='''# 仙剑98版重制---余杭4 接续交接

2026-12-03。用户要求写交接并新开“仙剑98版重制---余杭4”，整体接续制作；不再停留于准备或重复询问是否开始。本交接优先于下方旧排期。

## 当前优先级与用户新要求

主窗口继续实际地图/场景生图与正式接入，从苏州按原剧情地域顺序推进全部城镇、全部房屋/房间、迷宫和昼夜/机关/剧情变体，并继续后续地域。全部地图完成后最后统一校对剧情；现在不重跑新开局通关、逐剧情或物品穷尽，不把旧剧情缺口当开工阻塞。先核原图/碰撞/门洞/事件，生图后检查接入与明显落脚/遮挡/接缝；不改碰撞、角色坐标或剧情迁就图。用户说其余美术接近齐全，不代表全美术验收完成。

同时用户已授权两个子agent独立实验：余杭城镇+十里坡室外层次；真实几何简化城镇。最新验收目标是画面看起来立体、固定原版斜俯视角、不能转镜头。强调建筑/树木/远近地形体积、材质光影、落脚、遮挡。旧Demo曾多次被指出与纯2D无区别，技术上有网格/视差不等于用户通过。共享manifest、UI及根状态文档由主窗口串行合并，实验不替换正式游戏。

## 本轮实际完成

正式资源当前129启用区域/29不同地图编号/31场景；106旧区域基础上本窗口增加23条。scene22至32已生成登记，但不等于每图全部细节/变体/人物脚底终验。

|场景/地图|新增区域|证据目录（qa/character-fixes/下）|
|---|---:|---|
|22/map18 苏州抵达|6|2026-12-01-yuhang3-suzhou|
|23、24/map23 城内共图|4|2026-12-01-yuhang3-city|
|25/map38 四间民居|4|2026-12-01-yuhang3-houses|
|26/map26 厅堂|1|2026-12-01-yuhang3-hall|
|27/map36 三客房、28/map37 连排房|4|2026-12-01-yuhang3-guestrooms|
|29/map27 红毯独立房|1|2026-12-01-yuhang3-private-room|
|30/map28、31/map29、32/map30 三店铺|3|2026-12-02-yuhang3-shops|

各目录handoff.md、verification.json保存生成图、精确提示、最终选图与SHA。原图及失败候选不删、不混用。map28最终v2招牌“當”；map29桌上铜像不是NPC；map30仅final-prompt是成功提示；客房map37实际六床，旧提示误写五床，不复用误计数。旧register/snapshot/merge一次性脚本不可盲目重跑。

本交接verification.json记录当前manifest、全部启用图哈希与缺失/错配检查、冻结文件对照、F0十一条映射和四张来源图。人物/引擎/UI锁定文件与2026-11-30交接最终基线一致，店铺前126条区域对象逐条不变。仅技术登记与局部静态目检，无新的完整剧情验收或用户终验。

## 下一项直接实际生图

从scene33/map31院落/比武场开始，先核原base/foreground/composite-full/collision、原事件与门洞，再取合适裁片实际生成。scene34/map50是另一原图变体，须独立核查并制作，不能混成一张。map31原GOP底图含烘焙观众，即使元数据containsActors:false也不能直接认定无人；需区分原烘焙人群和动态NPC/前景，避免一律no people误删。东南远处还有小片原地图，不能以主院一块当整图完成。此图尚未实际生图。

现有静态连接队列：qa/character-fixes/2026-12-01-yuhang3-suzhou/queue/README.md、scene-queue.json。仅scene22–48首段工作集/保守可能连接，不是全游戏或严格剧情顺序证明；随原连接继续扩展。后续：35/map32厅堂、36/map15园景、37/map51房、38/map33房、39/map34三房、40/map35山路、41/map42迷宫、42/map131变体、43/map39、44/map44小屋、45/map40、46/map41、47/map70分离平台、48/map43并向49及后续扩展。不要重新做完整盘点而停掉生图。

原参考在resources/pal98-reference/，full图坐标偏移worldOriginInFull=[16,32]。裁图工具tools/hd-reference/map-region-reference.py；可审阅复用通用register-scene.py，不重跑旧批脚本。正式scenes/manifest.json由主窗口串行写。默认内置image_gen，开工前读C:/Users/lxx/.codex/skills/.system/imagegen/SKILL.md；每图留原始版本、精确提示、哈希及最终映射。延续用户选定高清2.5D、地域化自然疏密花草风格。

## 两个立体实验的实际状态

交接时collaboration.list_agents仅有root，没有可确认仍运行的子agent；新窗口应按授权恢复/启动两个独立子任务，不能声称旧代理仍在跑。

1. app/experiments/yuhang-outdoor-depth/：余杭客栈前map1与十里坡map4正式图，屋顶/墙五面与树平面、山石面/灌木层。证据qa/character-fixes/2026-12-02-outdoor-depth/check.json及截图，root复查在2026-12-02-yuhang3-shops/root-experiment-check.json、outdoor-root.png。键盘位置272,352→384,408，记录0页面错误；保留原地图碰撞。旧版仍有自动摆动/转动，未完成最新固定视角验收；两树仍平面，体积观感待提升。README/独立handoff/verification尚缺，新任务须补。
2. app/experiments/yuhang-3d-town/：WebGL真实几何简化六房屋、树、地面，深度测试已启用；地面由原map1采样色块，角色billboard，非完整美术重建。原碰撞之外还有Demo模型边界阻挡，必须明确与原引擎碰撞的差异。证据2026-12-02-true3d-town/check.json、angle-a/b.png；root复查true3d-root.png与root-experiment-check.json，键盘1040,1240→1136,1288，重置后触控→1104,1208，记录0错误、depthTest=true。房屋小、镜头远、草地色块重复，原图道路/模型对齐和固定镜头立体观感尚未通过。README/独立handoff/verification尚缺。

以上URL均为http://127.0.0.1:4173/加目录/index.html。后续固定原视角为默认且不提供普通转镜头入口；用近街构图、实体屋檐/墙体/树冠、统一光照接触影与前后遮挡验证，实测16:9/16:10，不能仅提交两角度截图。

更早房间实验app/experiments/yuhang-depth-demo/及2026-12-01-yuhang3-depth-demo/：v1伪法线提亮未产生充分立体感；v2分层视差技术成立，但root见墙边黑缝/地面补洞接缝，视觉质量未通过，不当正式方案。Blender仅讨论解释，未安装；未迁Godot或自动将全部2D转换3D。几何实验仍需处理模型与原通路/遮挡的一致性。

## 人物、UI与剩余其他素材

李逍遥F0十一键和四来源图冻结，禁止擅改。月如用户选comparison-v3-4x右侧风格，F2十帧已接入，本轮后冻结；原版梳辫只作将来特殊版本，现在不替换。首领ABC87保持scene1-chief-smaller-head-v1.png所选旧高清人物/衣服/体型/动作、只缩头的五帧，禁止瘦长成人重设计。灵儿70键已纠黑长发/小低髻/窄蓝带，旧棕蓬发丸子巨蝴蝶结撤回。主角按现李对应剧情/战斗实际画法，不是一律大头幼童；小怪/Boss不改Q。

少量NPC36/42/48/49/96、FIRE15/24等剩余/候选精确状态保留qa/character-fixes/2026-11-30-yuhang3-handoff/extra-material-status.json，本交接复制一份，不重新启动全人物审查。当前完整可操作菜单/原native姓名avatar身份读取/底部逐字对白区保留；人物、UI、桥接不被独立实验替换。

'''+common+'''
## 验证、发行与环境

本次只补收尾文档、核文件哈希/映射、历史冷加载记录与代理状态，未重跑剧情或声称新增宽屏测试。verification.json记录最终哈希；snapshot-files.json对本次文档和各实验现有文件封存哈希。原806源码快照未动；实际engine/dist/bridge构建qaOnly=false、logicModified=true沿用历史scene19边界兼容修复，不能因为engine/dist根旧构建logicModified=false误报当前桥接。APK/PC未重打，用户存档未改。

4173服务上一轮PID38664仍可复用，本次未重查存活，接续先检查端口再决定是否启动；不恢复已关闭Node89212旧自然剧情浏览器。PowerShell显式PAL目录、py -3.11、UTF-8，无Git，不写时区标注。正式加载顺序保留既有portraits、actors/npc、items、battle、enemy-battle、battle-party；scenes独立地图清单。后续每份交接独立包含宽屏、动态落脚、过场后置、音乐参考四节，并同步根状态台账。
'''
write(OUT/'handoff.md',handoff)
extra=ROOT/'qa/character-fixes/2026-11-30-yuhang3-handoff/extra-material-status.json'
(OUT/'extra-material-status.json').write_bytes(extra.read_bytes())
assets={s['image']:{'sha256':sha(ROOT/'resources/pal98-hd'/s['image']),'matchesManifest':sha(ROOT/'resources/pal98-hd'/s['image'])==s.get('sha256')} for s in active}
assert all(v['matchesManifest'] for v in assets.values())
v={'date':'2026-12-03','newThreadTitle':'仙剑98版重制---余杭4','currentRegions':129,'currentMapNumbers':29,'currentScenes':31,'countMeaning':'registered regions, not full visual/story acceptance','nextScene':33,'nextMap':31,'variantScene':34,'variantMap':50,'hashes':hashes,'lockedFilesUnchanged':locked,'previous126RegionsUnchanged':True,'F0Invariant':{'mappingCount':11,'sourceImageCount':4,'mapping':f0,'sourceHashes':frozen_images,'manifestMatchesBaseline':locked['resources/pal98-hd/battle-party/manifest.json']},'activeAssets':assets,'agentsCurrentlyRunning':[],'demosAccepted':False,'fixedCameraValidation':'pending','widescreenProductionAcceptance':False,'storyQA':'deferred','collisionModified':False,'actorCoordinatesModified':False,'userSavesModified':False,'apkRebuilt':False,'pcRebuilt':False,'cinematics':{'oldPictures':123,'oldPlaybackFrames':239,'uncovered':885,'newCandidateKeyframes':1,'newCompleteShots':0,'AVIremaining':6,'FBPremaining':16},'musicExtracted':False,'extraMaterialStatusSHA256':sha(extra)}
dump(OUT/'verification.json',v)
summary='''2026-12-03 余杭4接续：当前129启用区域/29地图编号/31场景，scene30/map28、31/map29、32/map30三店铺已实际生图接入（map28最终v2）。下一项直接scene33/map31院落/比武场，再独立scene34/map50变体，继续苏州和后续全地图；剧情统一校对后置。两个室外/真几何Demo仍未通过固定原视角立体观感及宽屏验收，当前无可确认运行的子agent，应按用户授权恢复独立任务。每份交接保留宽屏、动态落脚、过场后置、音乐参考；人物/引擎/UI冻结。最新完整交接qa/character-fixes/2026-12-03-yuhang4-handoff/handoff.md、verification.json及extra-material-status.json。用户授权新开“仙剑98版重制---余杭4”直接整体接续。'''
for name in ['AGENTS.md','HANDOFF-LATEST.md','PROJECT-STATUS.md']:
 p=ROOT/name;t=p.read_text('utf-8-sig');pos=t.find('\n')+1;t=t[:pos]+'\n<!-- yuhang4-current -->\n'+summary+'\n<!-- /yuhang4-current -->\n'+t[pos:];write(p,t)
for name,entry in [('SCENE-AMBIENT-STATUS.md','2026-12-03 余杭4交接：129区域/29编号/31场景，三店铺静态接入，无新增正式环境动画；仍仅map6两处三水域蒙版。店铺六处出口/柜台静态检查，实际人物脚底/遮挡/全可达位置及宽屏待验；原碰撞/角色坐标不变。两个立体Demo独立且未获固定视角视觉通过。证据2026-12-03-yuhang4-handoff/及2026-12-02-yuhang3-shops/。'),('CINEMATICS-STATUS.md','2026-12-03 余杭4交接：本轮无变化，继续后置。旧123画面/239帧、885未覆盖；新1候选关键帧/0完整镜头，6AVI/16FBP待做。证据2026-11-24-cinematic-lookdev/及character11-rng系列；游戏内容/地图优先项完成或用户明确调整后恢复，音乐音效最后。')]:
 p=ROOT/name;t=p.read_text('utf-8-sig');pos=t.find('\n')+1;write(p,t[:pos]+'\n'+entry+'\n'+t[pos:])
paths=[ROOT/n for n in ['AGENTS.md','HANDOFF-LATEST.md','PROJECT-STATUS.md','SCENE-AMBIENT-STATUS.md','CINEMATICS-STATUS.md']]
paths+=list(OUT.glob('*.md'))+list(OUT.glob('*.json'))+list(SHOP.glob('*.json'))+[SHOP/'handoff.md']
for d in ['yuhang-depth-demo','yuhang-outdoor-depth','yuhang-3d-town']:
 paths += [p for p in (ROOT/'app/experiments'/d).rglob('*') if p.is_file()]
dump(OUT/'snapshot-files.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
print(json.dumps({'regions':len(active),'maps':len({s['map'] for s in active}),'lockedUnchanged':all(locked.values()),'assetsMatch':all(v['matchesManifest'] for v in assets.values()),'handoff':str(OUT/'handoff.md')},ensure_ascii=False))
