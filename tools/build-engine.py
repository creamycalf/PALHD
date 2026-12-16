"""Reproducible SDLPAL WASM builds. Verified source snapshots stay untouched.
Prerequisite: vendor/emsdk-main/emsdk.py install+activate 4.0.23.
"""
from pathlib import Path
import hashlib,json,os,subprocess,sys,concurrent.futures,shutil,time
ROOT=Path(__file__).resolve().parents[1];ENGINE=ROOT/'engine';SRC=ENGINE/'sdlpal';SDK=ROOT/'vendor/emsdk-main';BUILD=ENGINE/'build';DIST=ENGINE/'dist'
QA='--qa' in sys.argv
BRIDGE='--bridge' in sys.argv or QA
# --atb: user-requested ATB wait-mode battle (2026-12-04), separate build dir and candidate output; default builds unchanged.
ATB='--atb' in sys.argv
if ATB:BUILD=ENGINE/'build-atb'
if BRIDGE:DIST=DIST/('qa' if QA else 'bridge')
if ATB:DIST=ENGINE/'dist'/('atb-candidate-qa' if QA else 'atb-candidate' if BRIDGE else 'atb-candidate-plain')
if '--output-dir' in sys.argv:DIST=(ROOT/sys.argv[sys.argv.index('--output-dir')+1]).resolve()
PYTHON=sys.executable;EMCC=SDK/'upstream/emscripten/emcc.py';EMXX=SDK/'upstream/emscripten/em++.py'
for d in [BUILD,DIST]:d.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env['EM_CONFIG']=str(SDK/'.emscripten');env['EM_CACHE']=str(SDK/'upstream/emscripten/cache');env['PYTHONUTF8']='1'
env['EMSDK_PYTHON']=str(SDK/'python/3.13.3_64bit/python.exe');env['EMSDK_NODE']=str(SDK/'node/24.19.0_64bit/node.exe');env['PATH']=str(Path(env['EMSDK_PYTHON']).parent)+os.pathsep+str(Path(env['EMSDK_NODE']).parent)+os.pathsep+str(SDK/'upstream/emscripten')+os.pathsep+env['PATH']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,log):
    p=subprocess.run([str(a) for a in args],cwd=SRC/'emscripten',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
    log.write_text(p.stdout,encoding='utf-8')
    if p.returncode:print(p.stdout[-14000:],flush=True);raise RuntimeError(f'Command failed: {args[1]} (see {log})')
    return p.stdout
if not EMCC.exists():raise SystemExit('Install/activate vendor emsdk 4.0.23 first.')
original=ROOT/'vendor/sdlpal-master';manifest={str(p.relative_to(original)).replace('\\','/'):sha(p) for p in original.rglob('*') if p.is_file()}
for rel,digest in manifest.items():
    if not (SRC/rel).exists() or sha(SRC/rel)!=digest:raise SystemExit(f'Source snapshot changed: {rel}; baseline build refuses altered game source.')
(ENGINE/'source-manifest.json').write_text(json.dumps(dict(upstream='https://github.com/sdlpal/sdlpal',commit='170accc3e9bd69c22eaffe27f4ac2288980b2869',archive='vendor/sdlpal-source.zip',archiveSHA256=sha(ROOT/'vendor/sdlpal-source.zip'),files=manifest),indent=2),encoding='utf-8')
# Only generated platform adapter selects SDL2 API. Original tree stays byte-identical.
adapter=BUILD/('emscripten_adapter_bridge.cpp' if BRIDGE else 'emscripten_adapter.cpp')
adapter_text=(SRC/'emscripten/emscripten_adapter.cpp').read_text().replace('SDL_setenv_unsafe','SDL_setenv')
if BRIDGE:
    adapter_text='extern \"C\" void PAL_HD_RegisterFile(void*,const char*);\nextern \"C\" void PAL_HD_CloseFile(void*);\n'+adapter_text
    adapter_text=adapter_text.replace('return fopen(_stringtolower(fname),opts);','FILE *fp=fopen(_stringtolower(fname),opts); PAL_HD_RegisterFile(fp,fname); return fp;').replace('int ret = fclose(stream);','PAL_HD_CloseFile(stream); int ret = fclose(stream);')
adapter.write_text(adapter_text,encoding='utf-8')
flags=['-O2','-Wall','-fno-strict-aliasing','-I'+str(SRC/'emscripten'),'-I'+str(SRC),'-I'+str(SRC/'sdl_compat'),'-I'+str(SRC/'timidity'),'-DPAL_HAS_PLATFORM_SPECIFIC_UTILS','-DPAL_CLASSIC=1','-DUSE_SDL3=0','-sUSE_SDL=2','-sUSE_OGG=1','-sUSE_VORBIS=1']
# Build Emscripten ports once before parallel compilation to avoid cache races.
probe=BUILD/'probe.c';probe.write_text('#include <SDL.h>\nint probe(void){return SDL_MAJOR_VERSION;}\n')
run([PYTHON,EMCC,*flags,'-c',probe,'-o',BUILD/'probe.o'],BUILD/'ports.log')
sources=[]
for folder in [SRC/'sdl_compat',SRC/'adplug',SRC/'libmad',SRC/'timidity',SRC]:sources.extend(sorted(folder.glob('*.c')))
for folder in [SRC/'adplug',SRC]:sources.extend(sorted(folder.glob('*.cpp')))
sources.append(adapter)
# Preserve the upstream viewport guard except where it blocks an active native
# touch trigger on a valid edge tile. MAP and event collision still run below.
edge_dir=BUILD/'scene-edge-compatibility';edge_dir.mkdir(exist_ok=True)
edge_patch=ENGINE/'bridge/pal_scene_edge.patch'
edge_source=edge_dir/'scene.c'
edge_source.write_text((SRC/'scene.c').read_text(encoding='utf-8'),encoding='utf-8',newline='\n')
subprocess.run(['git','apply','--whitespace=nowarn',str(edge_patch)],cwd=edge_dir,check=True)
sources=[edge_source if p==SRC/'scene.c' else p for p in sources]
if BRIDGE:sources.extend([ENGINE/'bridge/pal_hd_bridge.c',ENGINE/'bridge/pal_video_fallback.c'])
layout_header=None
layout_sources={}
if BRIDGE:
    # Apply the Web menu presentation changes to staging copies of verified sources.
    layout_dir=BUILD/'item-menu-layout'
    layout_dir.mkdir(exist_ok=True)
    layout_patch=ENGINE/'bridge/pal_item_menu_layout.patch'
    layout_header=ENGINE/'bridge/pal_item_menu_layout.h'
    for name in ['itemmenu.c','script.c']:
        staged=layout_dir/name
        staged.write_text((SRC/name).read_text(encoding='utf-8'),encoding='utf-8',newline='\n')
        layout_sources[SRC/name]=staged
    subprocess.run(['git','apply','--whitespace=nowarn',str(layout_patch)],cwd=layout_dir,check=True)
    sources=[layout_sources.get(p,p) for p in sources]
    # Observe successful RNG frames in a generated copy; the verified source
    # and its decode, frame loop, fades and delay remain unchanged.
    rng_source=BUILD/'rngplay_observed.c'
    rng_text=(SRC/'rngplay.c').read_text(encoding='utf-8')
    marker='      VIDEO_UpdateScreen(NULL);'
    if rng_text.count(marker)!=1:raise RuntimeError('RNG observation boundary changed')
    rng_text=rng_text.replace(marker,'      PAL_HD_RNGFrame(iNumRNG, iStartFrame);\n'+marker)
    marker='   double         iDelay ='
    if rng_text.count(marker)!=1:raise RuntimeError('RNG preload boundary changed')
    rng_text=rng_text.replace(marker,'   PAL_HD_RNGPrepare(iNumRNG);\n'+marker)
    rng_source.write_text('extern void PAL_HD_RNGPrepare(int);\nextern void PAL_HD_RNGFrame(int,int);\n'+rng_text,encoding='utf-8')
    sources=[rng_source if p==SRC/'rngplay.c' else p for p in sources]
    # Read-only menu semantics, applied only to staging copies after layout patches.
    import runpy
    menu_patcher=ROOT/'tools/patch-menu-observer.py'
    sources,menu_sources=runpy.run_path(str(menu_patcher))['patch_menu_sources'](sources,SRC,BUILD)
    sources.append(ENGINE/'bridge/pal_menu_observer.c')
    dialog_patcher=ROOT/'tools/patch-dialog-observer.py'
    sources=runpy.run_path(str(dialog_patcher))['patch_dialog_sources'](sources,SRC,BUILD)
    sources.append(ENGINE/'bridge/pal_dialog_observer.c')
    # 剧情补丁层（2026-12-10，用户要求新增剧情）：新脚本与对话追加到原版之后，挂钩在原版事件点；原版数据文件不改
    sources=runpy.run_path(str(ROOT/'tools/patch-story.py'))['patch_story_sources'](sources,SRC,BUILD,ENGINE)
# 逍遥神剑两段掉血（2026-12-06，用户要求）：构建目录里的 fight.c 副本，ATB 变体另有 fight.c 改动，暂不叠加
if not ATB:
    import runpy
    sources=runpy.run_path(str(ROOT/'tools/patch-split-damage.py'))['patch_split_damage'](sources,SRC,BUILD)
atb_digest=''
if ATB:
    import runpy
    sources,atb_stage=runpy.run_path(str(ENGINE/'bridge/pal_atb_wait.py'))['patch_atb_sources'](sources,SRC,BUILD,ENGINE)
    flags=['-I'+str(atb_stage)]+[f for f in flags if f!='-DPAL_CLASSIC=1']+['-DENABLE_REVISIED_BATTLE=1']
    atb_digest=hashlib.sha256(b''.join(p.read_bytes() for p in sorted(atb_stage.glob('*.h')))).hexdigest()
def compile_one(p):
    key=str(p.relative_to(ENGINE)).replace('\\','_').replace('/','_');obj=BUILD/(key+'.o');log=BUILD/(key+'.log');cpp=p.suffix=='.cpp'
    args=[PYTHON,EMXX if cpp else EMCC,*flags]
    if QA and p.name in ('pal_hd_bridge.c','pal_story_patch.c'):args+=['-DPAL_HD_QA=1']
    if cpp:args+=['-std=c++11']
    else:args+=['-Dfopen=EMSCRIPTEN_fopen','-Dfclose=EMSCRIPTEN_fclose','-Dmain=EMSCRIPTEN_main']
    header_digest=''
    if p in layout_sources.values() or (BRIDGE and (p in menu_sources or p.name=='pal_menu_observer.c')):
        args+=['-I'+str(layout_header.parent)]
        header_digest=sha(layout_header)
        if BRIDGE:header_digest+=sha(ENGINE/'bridge/pal_menu_observer.h')+sha(ENGINE/'bridge/pal_battle_menu_observer.inc')
    if BRIDGE and (p.parent.name=='dialog-observer' or p.name=='pal_dialog_observer.c'):
        header_digest+=sha(ENGINE/'bridge/pal_dialog_observer.h')
    header_digest+=atb_digest
    args+=['-c',p,'-o',obj]
    fingerprint=hashlib.sha256((sha(p)+header_digest+json.dumps([str(a) for a in args])+sha(SDK/'.emscripten')).encode()).hexdigest();fp=BUILD/(key+'.sha')
    if not(obj.exists() and fp.exists() and fp.read_text()==fingerprint):run(args,log);fp.write_text(fingerprint)
    print('CC',p.name,flush=True);return obj
started=time.time()
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:objects=list(pool.map(compile_one,sources))
link=[PYTHON,EMXX,*flags,*objects,'-o',DIST/'sdlpal.js','--no-entry','-lidbfs.js','-sASYNCIFY=1','-sEXIT_RUNTIME=1','-sALLOW_MEMORY_GROWTH=1','-sINITIAL_MEMORY=134217728','-sSTACK_SIZE=5242880','-sMAX_WEBGL_VERSION=2','-sFULL_ES3=1',"-sEXPORTED_FUNCTIONS=['_EMSCRIPTEN_main','_malloc','_free']","-sEXPORTED_RUNTIME_METHODS=['cwrap','FS','IDBFS']"]
if BRIDGE:
    names=['PAL_MKFReadChunk','PAL_MKFDecompressChunk','YJ1_Decompress','YJ2_Decompress','PAL_SpriteGetFrame','PAL_RLEBlitToSurface','PAL_RLEBlitToSurfaceWithShadow','PAL_RLEBlitWithColorShift','PAL_RLEBlitMonoColor','PAL_FBPBlitToSurface','PAL_DrawCharOnSurface','SDL_UpperBlit','SDL_FillRect','SDL_FreeSurface','VIDEO_SetPalette','VIDEO_UpdateScreen','PAL_MapBlitToSurface','free','AUDIO_PlayMusic','AUDIO_PlaySound','AUDIO_EnableMusic','AUDIO_MusicEnabled','AUDIO_EnableSound','AUDIO_IncreaseVolume','AUDIO_DecreaseVolume']
    names.extend(['PAL_ApplyWave','SDL_CreateRenderer','PAL_BattleFadeScene'])
    link += ['--pre-js',ENGINE/'bridge/pal_hd_bridge.js',*[f'-Wl,--wrap={n}' for n in names],"-sEXPORTED_FUNCTIONS=['_EMSCRIPTEN_main','_malloc','_free','_PAL_HD_Enable','_PAL_HD_MusicOwned','_PAL_HD_ScreenHash','_PAL_HD_ReadState','_PAL_HD_BattleAct','_PAL_HD_Cheat','_PAL_HD_CheatTick']"]
if QA:link += ['-Wl,--wrap=PAL_StartFrame',"-sEXPORTED_FUNCTIONS=['_EMSCRIPTEN_main','_malloc','_free','_PAL_HD_Enable','_PAL_HD_MusicOwned','_PAL_HD_ScreenHash','_PAL_HD_ReadState','_PAL_HD_QA_QueueBattle','_PAL_HD_QA_PrepareMagic','_PAL_HD_QA_QueueRNG','_PAL_HD_BattleAct','_PAL_HD_Cheat','_PAL_HD_CheatTick','_PAL_HD_QA_AddItem','_PAL_HD_QA_SetCash','_PAL_HD_QA_AddMember','_PAL_HD_QA_RunScript','_PAL_StoryBossHP']"]
# 四人战斗试玩入口只在身法槽候选版导出（2026-12-08）
if ATB and BRIDGE:link[-1]=link[-1].replace("'_PAL_HD_ReadState'","'_PAL_HD_ReadState','_PAL_HD_ATB_JoinFour'")
# 补测用状态入口只在身法槽 QA 版导出（2026-12-09）
if ATB and QA:link[-1]=link[-1].replace("'_PAL_HD_ReadState'","'_PAL_HD_ReadState','_PAL_HD_ATB_QA_Status'")
run(link,BUILD/('link-qa.log' if QA else 'link-bridge.log' if BRIDGE else 'link.log'))
shutil.copyfile(SRC/'emscripten/jszip.min.js',DIST/'jszip.min.js')
record=dict(emscripten='4.0.23',sourceManifest='../../source-manifest.json' if BRIDGE else '../source-manifest.json',sourceFilesVerified=len(manifest),compileUnits=len(sources),logicModified=False,bridge=BRIDGE,qaOnly=QA,classicBattle=not ATB,platformAdaptation='generated adapter substitutes SDL_setenv for SDL3 SDL_setenv_unsafe',seconds=round(time.time()-started,1),artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in DIST.glob('sdlpal.*') if p.suffix in ['.js','.wasm']})
if BRIDGE:record['presentationPatch']={p.name:sha(p) for p in [layout_patch,layout_header,rng_source,menu_patcher,ENGINE/'bridge/pal_menu_observer.c',ENGINE/'bridge/pal_menu_observer.h',ENGINE/'bridge/pal_battle_menu_observer.inc',dialog_patcher,ENGINE/'bridge/pal_dialog_observer.c',ENGINE/'bridge/pal_dialog_observer.h',ENGINE/'bridge/pal_hd_bridge.js']}
record['logicModified']=True
record['compatibilityPatch']={'file':'bridge/pal_scene_edge.patch','sha256':sha(edge_patch),'scope':'Allow valid native touch-trigger tiles through viewport-only edge guard; original MAP and event collision still apply','sourceSnapshotsUnchanged':True}
if not ATB:record['splitDamagePatch']=dict(file='tools/patch-split-damage.py',sha256=sha(ROOT/'tools/patch-split-damage.py'),scope='User-requested 2026-12-06: object 347 (逍遥神剑) attack-all damage shown in two drops (40% then 60%); total unchanged; other magic untouched')
if ATB:record['atbWaitPatch']=dict(file='bridge/pal_atb_wait.py',sha256=sha(ENGINE/'bridge/pal_atb_wait.py'),scope='User-requested ATB wait-mode battle; classic status/equipment/coop/collect rules restored; see pal-25d/docs/DESIGN_身法槽战斗与招式编排提效_2026-12-04.md')
(DIST/'build-manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2),flush=True)
