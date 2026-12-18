/* Observation-only render bridge, GPL-3.0. Gameplay sources remain untouched.
 * All intercepted functions call the original implementation exactly once.
 */
#include "main.h"
#include <emscripten.h>

typedef struct { FILE *fp; int archive; } HDFile;
typedef struct { const void *ptr; unsigned size; int archive,chunk,frame; } HDResource;
typedef struct { SDL_Surface *ptr; unsigned id; } HDSurface;
static HDFile files[256];
static HDResource resources[8192];
static unsigned resource_cursor=0,surface_serial=0;
static HDSurface surfaces[256];
static int draw_depth=0,blit_depth=0;
static int enabled=1;
static unsigned pending_scene_wave=0;
static int battle_fade_step=-1;

VOID __real_PAL_BattleFadeScene(VOID);
VOID __wrap_PAL_BattleFadeScene(VOID);

/* Optional presentation IO at the original visual-resource loading boundary.
 * The host may await a texture here; no game state or source bytes are changed.
 * Absent hooks keep the observation-only/native path completely synchronous. */
EM_ASYNC_JS(void,hd_wait_visual,(int archive,int chunk),{
  try { await Module.palHDPrepareChunk(archive,chunk); }
  catch(error) { console.warn('PAL HD texture fallback',error); }
});
static void prepare_visual(int archive,int chunk){
  if(!enabled)return;
  int needed=EM_ASM_INT({try{return Module.palHDNeedsChunk?.($0,$1)?1:0;}catch(e){return 0;}},archive,chunk);
  if(needed)hd_wait_visual(archive,chunk);
}

EMSCRIPTEN_KEEPALIVE void PAL_HD_Enable(int value) { enabled=value; }
/* 2026-12-16 身法槽版：高清画面时不画状态框里的小身法槽（右上角已有身法条），网页按画面模式设 Module.palHideBoxMeter */
int PAL_HD_HideBoxMeter(void){return EM_ASM_INT({return Module.palHideBoxMeter?1:0;});}
void PAL_HD_RegisterFile(FILE *fp,const char *name) {
  static const char *names[]={"unknown","abc","ball","data","f","fbp","fire","gop","map","mgo","pat","rgm","rng","sss","mus","sounds"};
  const char *base=name;int a=0,i;for(const char *p=name;*p;p++)if(*p=='/'||*p=='\\')base=p+1;
  for(i=1;i<16;i++)if(!strncmp(base,names[i],strlen(names[i]))&&base[strlen(names[i])]=='.'){a=i;break;}
  for(i=0;i<256;i++)if(files[i].fp==fp||!files[i].fp){files[i].fp=fp;files[i].archive=a;break;}
}
void PAL_HD_CloseFile(FILE *fp){for(int i=0;i<256;i++)if(files[i].fp==fp)files[i].fp=NULL;}
static int archive_for(FILE *fp){for(int i=0;i<256;i++)if(files[i].fp==fp)return files[i].archive;return 0;}
static HDResource identify(const void *p){for(int i=0;i<8192;i++)if(resources[i].ptr==p)return resources[i];return (HDResource){p,0,0,-1,-1};}
static void register_resource(const void *p,unsigned n,int a,int c,int f){
  if(!p||!n)return;
  for(int i=0;i<8192;i++)if(resources[i].ptr==p){resources[i]=(HDResource){p,n,a,c,f};return;}
  resources[resource_cursor++%8192]=(HDResource){p,n,a,c,f};
}
static void surface_snapshot(SDL_Surface *s,unsigned id,int initial){
  if(!s||!s->format||!s->pixels)return;
  SDL_Palette *p=s->format->palette;
  EM_ASM({if(Module.palBridge)Module.palBridge.surface($0,$1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12);},
    id,s->w,s->h,s->pitch,s->format->BitsPerPixel,s->pixels,p?p->colors:NULL,p?p->ncolors:0,initial,s->clip_rect.x,s->clip_rect.y,s->clip_rect.w,s->clip_rect.h);
}
static unsigned touch_surface(SDL_Surface *s){
  if(!s)return 0;
  for(int i=0;i<256;i++)if(surfaces[i].ptr==s)return surfaces[i].id;
  for(int i=0;i<256;i++)if(!surfaces[i].ptr){surfaces[i]=(HDSurface){s,++surface_serial};surface_snapshot(s,surface_serial,1);return surface_serial;}
  EM_ASM({if(Module.palBridge)Module.palBridge.overflow=true;});return 0;
}
static void record_scene_wave(SDL_Surface *s){
  if(!pending_scene_wave||s!=gpScreen)return;
  unsigned id=pending_scene_wave;
  pending_scene_wave=0;
  if(enabled&&gpGlobals&&gpGlobals->wScreenWave)EM_ASM({Module.palBridge?.sceneWave($0,$1,$2,$3,$4);},
    id,gpGlobals->wScreenWave,s->pixels,s->pitch,s->format->BytesPerPixel);
}
void PAL_HD_RNGPrepare(int chunk){prepare_visual(12,chunk);}
void PAL_HD_RNGFrame(int chunk,int frame){
  if(!enabled||!gpScreen)return;
  unsigned id=touch_surface(gpScreen);
  EM_ASM({Module.palBridge?.rng($0,$1,$2,$3,$4,$5);},
    chunk,frame,id,gpScreen->pixels,gpScreen->pitch,gpScreen->format->BytesPerPixel);
}
INT __real_PAL_MKFReadChunk(LPBYTE,UINT,UINT,FILE*);
VOID __wrap_PAL_BattleFadeScene(VOID){
  if(!enabled){__real_PAL_BattleFadeScene();return;}
  unsigned backup=touch_surface(gpScreenBak),target=touch_surface(g_Battle.lpSceneBuf);
  battle_fade_step=0;
  EM_ASM({Module.palBridge?.battleFade('start',$0,$1,0);},backup,target);
  __real_PAL_BattleFadeScene();
  battle_fade_step=-1;
  EM_ASM({Module.palBridge?.battleFade('end',$0,$1,72);},backup,target);
}
INT __wrap_PAL_MKFReadChunk(LPBYTE b,UINT n,UINT c,FILE *f){int r=__real_PAL_MKFReadChunk(b,n,c,f);if(r>0){int a=archive_for(f);register_resource(b,r,a,c,0);prepare_visual(a,c);}return r;}
INT __real_PAL_MKFDecompressChunk(LPBYTE,UINT,UINT,FILE*);
INT __wrap_PAL_MKFDecompressChunk(LPBYTE b,UINT n,UINT c,FILE *f){int r=__real_PAL_MKFDecompressChunk(b,n,c,f);if(r>0){int a=archive_for(f);register_resource(b,r,a,c,0);prepare_visual(a,c);}return r;}
LPCBITMAPRLE __real_PAL_SpriteGetFrame(LPCSPRITE,INT);
LPCBITMAPRLE __wrap_PAL_SpriteGetFrame(LPCSPRITE p,INT f){LPCBITMAPRLE r=__real_PAL_SpriteGetFrame(p,f);HDResource a=identify(p);if(r)register_resource(r,1,a.archive,a.chunk,f);return r;}
static void record_rle(LPCBITMAPRLE b,SDL_Surface *s,PAL_POS pos,int shadow,int shift,int mono){
  if(!enabled||!b||!s)return;
  record_scene_wave(s);
  HDResource r=identify(b);unsigned id=touch_surface(s);
  EM_ASM({if(Module.palBridge)Module.palBridge.rle($0,$1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13);},b,r.archive,r.chunk,r.frame,id,(SHORT)PAL_X(pos),(SHORT)PAL_Y(pos),shadow,shift,mono,s->clip_rect.x,s->clip_rect.y,s->clip_rect.w,s->clip_rect.h);
}
INT __real_PAL_RLEBlitToSurface(LPCBITMAPRLE,SDL_Surface*,PAL_POS);
INT __wrap_PAL_RLEBlitToSurface(LPCBITMAPRLE b,SDL_Surface*s,PAL_POS p){if(!draw_depth)record_rle(b,s,p,0,0,-1);draw_depth++;int r=__real_PAL_RLEBlitToSurface(b,s,p);draw_depth--;return r;}
INT __real_PAL_RLEBlitToSurfaceWithShadow(LPCBITMAPRLE,SDL_Surface*,PAL_POS,BOOL);
INT __wrap_PAL_RLEBlitToSurfaceWithShadow(LPCBITMAPRLE b,SDL_Surface*s,PAL_POS p,BOOL sh){if(!draw_depth)record_rle(b,s,p,sh,0,-1);draw_depth++;int r=__real_PAL_RLEBlitToSurfaceWithShadow(b,s,p,sh);draw_depth--;return r;}
INT __real_PAL_RLEBlitWithColorShift(LPCBITMAPRLE,SDL_Surface*,PAL_POS,INT);
INT __wrap_PAL_RLEBlitWithColorShift(LPCBITMAPRLE b,SDL_Surface*s,PAL_POS p,INT sh){if(!draw_depth)record_rle(b,s,p,0,sh,-1);draw_depth++;int r=__real_PAL_RLEBlitWithColorShift(b,s,p,sh);draw_depth--;return r;}
INT __real_PAL_RLEBlitMonoColor(LPCBITMAPRLE,SDL_Surface*,PAL_POS,BYTE,INT);
INT __wrap_PAL_RLEBlitMonoColor(LPCBITMAPRLE b,SDL_Surface*s,PAL_POS p,BYTE c,INT sh){if(!draw_depth)record_rle(b,s,p,0,sh,c);draw_depth++;int r=__real_PAL_RLEBlitMonoColor(b,s,p,c,sh);draw_depth--;return r;}
INT __real_PAL_FBPBlitToSurface(LPBYTE,SDL_Surface*);
INT __wrap_PAL_FBPBlitToSurface(LPBYTE b,SDL_Surface*s){if(enabled&&b&&s){HDResource a=identify(b);unsigned id=touch_surface(s);EM_ASM({if(Module.palBridge)Module.palBridge.fbp($0,$1,$2,$3);},b,a.archive,a.chunk,id);}return __real_PAL_FBPBlitToSurface(b,s);}
void __real_PAL_DrawCharOnSurface(uint16_t,SDL_Surface*,PAL_POS,uint8_t,BOOL);
void __wrap_PAL_DrawCharOnSurface(uint16_t ch,SDL_Surface*s,PAL_POS pos,uint8_t color,BOOL small){
  unsigned id=0;int x=(SHORT)PAL_X(pos),y=(SHORT)PAL_Y(pos),w=small?8:PAL_CharWidth(ch),h=small?8:PAL_FontHeight();
  if(enabled&&s){id=touch_surface(s);EM_ASM({if(Module.palBridge)Module.palBridge.glyphBefore($0,$1,$2,$3,$4,$5,$6,$7,$8,$9,$10);},id,ch,x,y,w,h,color,small,s->pixels,s->pitch,s->format->BytesPerPixel);}
  unsigned char *probe=NULL;
  if(enabled&&s&&s->format->BytesPerPixel==1){
    probe=malloc(s->pitch*s->h);if(probe){SDL_Surface scratch=*s;scratch.pixels=probe;memset(probe,color^255,s->pitch*s->h);__real_PAL_DrawCharOnSurface(ch,&scratch,pos,color,small);}
  }
  __real_PAL_DrawCharOnSurface(ch,s,pos,color,small);
  if(enabled&&s)EM_ASM({if(Module.palBridge)Module.palBridge.glyphAfter($0,$1,$2,$3);},s->pixels,s->pitch,s->format->BytesPerPixel,probe);
  free(probe);
}
int __real_SDL_UpperBlit(SDL_Surface*,const SDL_Rect*,SDL_Surface*,SDL_Rect*);
int __wrap_SDL_UpperBlit(SDL_Surface *src,const SDL_Rect *sr,SDL_Surface *dst,SDL_Rect *dr){
  unsigned si=0,di=0;SDL_Rect a=sr?*sr:(SDL_Rect){0,0,src->w,src->h},b=dr?*dr:(SDL_Rect){0,0,src->w,src->h};int record=enabled&&!blit_depth;
  if(record){si=touch_surface(src);di=touch_surface(dst);
    if(battle_fade_step>=0&&src==gpScreenBak)EM_ASM({Module.palBridge?.battleFade('step',$0,$1,$2);},si,touch_surface(g_Battle.lpSceneBuf),battle_fade_step);
    EM_ASM({if(Module.palBridge)Module.palBridge.beforeBlit($0,$1,$2,$3,$4,$5);},si,src->pixels,src->pitch,src->format->BytesPerPixel,src->w,src->h);}
  blit_depth++;int r=__real_SDL_UpperBlit(src,sr,dst,dr);blit_depth--;
  if(record&&r==0){SDL_Rect d=dr?*dr:(SDL_Rect){b.x,b.y,a.w,a.h};EM_ASM({if(Module.palBridge)Module.palBridge.blit($0,$1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11);},si,di,a.x+d.x-b.x,a.y+d.y-b.y,d.w,d.h,d.x,d.y,dst->clip_rect.x,dst->clip_rect.y,dst->clip_rect.w,dst->clip_rect.h);}
  return r;
}
int __real_SDL_FillRect(SDL_Surface*,const SDL_Rect*,Uint32);
int __wrap_SDL_FillRect(SDL_Surface*s,const SDL_Rect*r,Uint32 color){if(enabled&&s){unsigned id=touch_surface(s);SDL_Rect a=r?*r:(SDL_Rect){0,0,s->w,s->h};EM_ASM({if(Module.palBridge)Module.palBridge.fill($0,$1,$2,$3,$4,$5,$6,$7,$8,$9);},id,a.x,a.y,a.w,a.h,color,s->clip_rect.x,s->clip_rect.y,s->clip_rect.w,s->clip_rect.h);}return __real_SDL_FillRect(s,r,color);}
void __real_SDL_FreeSurface(SDL_Surface*);
void __wrap_SDL_FreeSurface(SDL_Surface*s){for(int i=0;i<256;i++)if(surfaces[i].ptr==s){if(enabled){surface_snapshot(s,surfaces[i].id,0);EM_ASM({if(Module.palBridge)Module.palBridge.freeSurface($0);},surfaces[i].id);}surfaces[i].ptr=NULL;break;}__real_SDL_FreeSurface(s);}
VOID __real_VIDEO_SetPalette(SDL_Color*);
VOID __wrap_VIDEO_SetPalette(SDL_Color*p){__real_VIDEO_SetPalette(p);if(enabled&&p)EM_ASM({if(Module.palBridge)Module.palBridge.setPalette($0);},p);}
VOID __real_VIDEO_UpdateScreen(const SDL_Rect*);
VOID __wrap_VIDEO_UpdateScreen(const SDL_Rect*r){
  record_scene_wave(gpScreen);
  if(enabled&&battle_fade_step>=0){
    /* The original loop presents 72 intermediate buffer blends. */
    if(battle_fade_step<72)battle_fade_step++;
  }
  __real_VIDEO_UpdateScreen(r);
  if(!enabled)return;
  unsigned screen=touch_surface(gpScreen);
  for(int i=0;i<256;i++)if(surfaces[i].ptr)surface_snapshot(surfaces[i].ptr,surfaces[i].id,0);
  EM_ASM({if(Module.palBridge)Module.palBridge.present($0,$1,$2,$3,$4,$5,$6,$7);},screen,gpGlobals?gpGlobals->wNumScene:0,gpGlobals?(SHORT)PAL_X(gpGlobals->viewport):0,gpGlobals?(SHORT)PAL_Y(gpGlobals->viewport):0,gpGlobals?gpGlobals->wPartyDirection:0,gpGlobals?gpGlobals->wLayer:0,gpGlobals?gpGlobals->fInBattle:0,gpGlobals?gpGlobals->dwFrameNum:0);
}
/* Audio routing preserves native requests and falls back immediately. */
#include "audio.h"
static int hd_music_owned=0,hd_music_enabled=-1;
EMSCRIPTEN_KEEPALIVE void PAL_HD_MusicOwned(int owned){
  if(hd_music_enabled<0)hd_music_enabled=gAudioDevice.fMusicEnabled;
  hd_music_owned=!!owned;gAudioDevice.fMusicEnabled=hd_music_enabled&&!hd_music_owned;
}
EMSCRIPTEN_KEEPALIVE unsigned PAL_HD_ScreenHash(void){
  unsigned hash=2166136261u;if(!gpScreen||!gpScreen->pixels)return 0;
  const unsigned char *p=gpScreen->pixels;for(int y=0;y<gpScreen->h;y++)for(int x=0;x<gpScreen->w*gpScreen->format->BytesPerPixel;x++){hash^=p[y*gpScreen->pitch+x];hash*=16777619u;}return hash;
}
VOID __real_AUDIO_PlayMusic(INT,BOOL,FLOAT);
VOID __wrap_AUDIO_PlayMusic(INT id,BOOL loop,FLOAT fade){
  PAL_HD_MusicOwned(0);__real_AUDIO_PlayMusic(id,loop,fade);
  EM_ASM({try{Module.palHDAudio?.music?.($0,!!$1,$2);}catch(e){console.error('PAL HD music',e);}},id,loop,fade);
}
VOID __real_AUDIO_PlaySound(INT);
VOID __wrap_AUDIO_PlaySound(INT id){
  int owned=0;if(gAudioDevice.fSoundEnabled)owned=EM_ASM_INT({try{return Module.palHDAudio?.sound?.($0)===true?1:0;}catch(e){console.error('PAL HD sound',e);return 0;}},abs(id));
  if(!owned)__real_AUDIO_PlaySound(id);
}
VOID __real_AUDIO_EnableMusic(BOOL);
VOID __wrap_AUDIO_EnableMusic(BOOL on){hd_music_enabled=!!on;__real_AUDIO_EnableMusic(on&&!hd_music_owned);EM_ASM({try{Module.palHDAudio?.musicEnabled?.(!!$0);}catch(e){console.error('PAL HD music enable',e);}},on);}
BOOL __wrap_AUDIO_MusicEnabled(VOID){return hd_music_enabled<0?gAudioDevice.fMusicEnabled:hd_music_enabled;}
VOID __real_AUDIO_EnableSound(BOOL);
VOID __wrap_AUDIO_EnableSound(BOOL on){__real_AUDIO_EnableSound(on);EM_ASM({try{Module.palHDAudio?.soundEnabled?.(!!$0);}catch(e){console.error('PAL HD sound enable',e);}},on);}
static void hd_volume_changed(void){EM_ASM({try{Module.palHDAudio?.volume?.($0/128,$1/128);}catch(e){console.error('PAL HD volume',e);}},gAudioDevice.iMusicVolume,gAudioDevice.iSoundVolume);}
VOID __real_AUDIO_IncreaseVolume(VOID);
VOID __wrap_AUDIO_IncreaseVolume(VOID){__real_AUDIO_IncreaseVolume();hd_volume_changed();}
VOID __real_AUDIO_DecreaseVolume(VOID);
VOID __wrap_AUDIO_DecreaseVolume(VOID){__real_AUDIO_DecreaseVolume();hd_volume_changed();}
/* Read-only QA state: no setters, no changes to game rules or scripts. */
#include "battle.h"
/* 2026-12-09 战斗指令面板放在轮到的人头顶：导出该人站位脚底中心 x 和立绘顶端 y（原画面坐标）。
 * 帧查找照抄 PAL_SpriteGetFrame，不调用它（桥接版里它被 --wrap 接管）。只读。 */
static int hd_actor_x(void){WORD i=g_Battle.UI.wCurPlayerIndex;return i<=gpGlobals->wMaxPartyMemberIndex?PAL_X(g_Battle.rgPlayer[i].posOriginal):-1;}
static int hd_actor_top(void){
  WORD i=g_Battle.UI.wCurPlayerIndex;if(i>gpGlobals->wMaxPartyMemberIndex)return -1;
  const BATTLEPLAYER*p=&g_Battle.rgPlayer[i];int y=PAL_Y(p->posOriginal);LPCSPRITE s=p->lpSprite;if(!s)return y-64;
  int n=s[0]|(s[1]<<8),f=p->wCurrentFrame;if(f<0||f>=n)f=0;int off=((s[f*2]|(s[f*2+1]<<8))<<1);if(off==0x18444)off=(WORD)off;
  return y-PAL_RLEGetHeight(&s[off]);
}
/* Battle backgrounds use a direct indexed copy, then PAL_ApplyWave, rather
 * than SDL blitting. Observe that boundary before fighter/effect rendering. */
VOID __real_PAL_ApplyWave(SDL_Surface*);
VOID __wrap_PAL_ApplyWave(SDL_Surface*s){
  int battle=enabled&&gpGlobals&&gpGlobals->fInBattle&&s==g_Battle.lpSceneBuf&&g_Battle.lpBackground;
  unsigned source=0,destination=0;
  if(battle){source=touch_surface(g_Battle.lpBackground);destination=touch_surface(s);}
  __real_PAL_ApplyWave(s);
  if(battle)EM_ASM({Module.palBridge?.battleBackground($0,$1,$2,$3,$4,$5,$6,$7,$8);},
    source,destination,g_Battle.sBackgroundColorShift,gpGlobals->wScreenWave,
    g_Battle.lpBackground->pixels,g_Battle.lpBackground->pitch,s->pixels,s->pitch,s->format->BytesPerPixel);
}
EMSCRIPTEN_KEEPALIVE void PAL_HD_ReadState(void){
  if(!gpGlobals)return;
  int scene=gpGlobals->wNumScene;SCENE *s=scene>0&&scene<MAX_SCENES?&gpGlobals->g.rgScene[scene-1]:NULL;
  EM_ASM({Module.palNativeState=({scene:$0,map:$1,x:$2,y:$3,viewport:{x:$4,y:$5},direction:$6,layer:$7,frame:$8,inBattle:!!$9,cash:$10,saveSlot:$11,inMainGame:!!$12,enteringScene:!!$13,party:[],inventory:[],events:[],enemies:[]});},scene,s?s->wMapNum:-1,(SHORT)PAL_X(gpGlobals->viewport)+(SHORT)PAL_X(gpGlobals->partyoffset),(SHORT)PAL_Y(gpGlobals->viewport)+(SHORT)PAL_Y(gpGlobals->partyoffset),(SHORT)PAL_X(gpGlobals->viewport),(SHORT)PAL_Y(gpGlobals->viewport),gpGlobals->wPartyDirection,gpGlobals->wLayer,gpGlobals->dwFrameNum,gpGlobals->fInBattle,gpGlobals->dwCash,gpGlobals->bCurrentSaveSlot,gpGlobals->fInMainGame,gpGlobals->fEnteringScene);
  for(int i=0;i<=gpGlobals->wMaxPartyMemberIndex&&i<MAX_PLAYABLE_PLAYER_ROLES;i++){
    int r=gpGlobals->rgParty[i].wPlayerRole;if(r>=MAX_PLAYER_ROLES)continue;PLAYERROLES*p=&gpGlobals->g.PlayerRoles;
    const WCHAR *role_name=PAL_GetWord(p->rgwName[r]);
    EM_ASM({let chars=[];if($12)for(let i=0;i<256;i++){const c=HEAPU32[($12>>2)+i];if(!c)break;chars.push(c);}Module.palNativeState.party.push({role:$0,x:$1,y:$2,frame:$3,level:$4,hp:$5,maxHp:$6,mp:$7,maxMp:$8,sprite:$9,battleSprite:$10,avatar:$11,name:String.fromCodePoint(...chars)});},r,gpGlobals->rgParty[i].x,gpGlobals->rgParty[i].y,gpGlobals->rgParty[i].wFrame,p->rgwLevel[r],p->rgwHP[r],p->rgwMaxHP[r],p->rgwMP[r],p->rgwMaxMP[r],p->rgwSpriteNum[r],p->rgwSpriteNumInBattle[r],p->rgwAvatar[r],role_name);
  }
  for(int i=0;i<MAX_INVENTORY;i++){INVENTORY*p=&gpGlobals->rgInventory[i];if(p->wItem)EM_ASM({Module.palNativeState.inventory.push({id:$0,amount:$1,inUse:$2});},p->wItem,p->nAmount,p->nAmountInUse);}
  if(s&&gpGlobals->g.lprgEventObject)for(int i=s->wEventObjectIndex;i<gpGlobals->g.rgScene[scene].wEventObjectIndex;i++){
    EVENTOBJECT*e=&gpGlobals->g.lprgEventObject[i];EM_ASM({Module.palNativeState.events.push({id:$0,x:$1,y:$2,state:$3,layer:$4,sprite:$5,trigger:$6,auto:$7,mode:$8});},i+1,e->x,e->y,e->sState,e->sLayer,e->wSpriteNum,e->wTriggerScript,e->wAutoScript,e->wTriggerMode);
  }
  if(gpGlobals->fInBattle){EM_ASM({Module.palNativeState.battle=({phase:$0,result:$1,actor:$2,actorX:$3,actorTop:$4});},g_Battle.Phase,g_Battle.BattleResult,(int)g_Battle.UI.wCurPlayerIndex,hd_actor_x(),hd_actor_top());for(int i=0;i<=g_Battle.wMaxEnemyIndex&&i<MAX_ENEMIES_IN_TEAM;i++){BATTLEENEMY*e=&g_Battle.rgEnemy[i];
    /* 2026-12-16 敌人血量显示：多报最大血量（开战时从原版敌人表复制的初始值）、站位（脚底中心）、名字；只读 */
    int maxHp=0;const WCHAR*nm=NULL;if(e->wObjectID){WORD eid=gpGlobals->g.rgObject[e->wObjectID].enemy.wEnemyID;if(gpGlobals->g.lprgEnemy&&eid<gpGlobals->g.nEnemy)maxHp=gpGlobals->g.lprgEnemy[eid].wHealth;nm=PAL_GetWord(e->wObjectID);}
    EM_ASM({let a=[];if($6)for(let i=0;i<64;i++){const c=HEAPU32[($6>>2)+i];if(!c)break;a.push(c);}Module.palNativeState.enemies.push({index:$7,id:$0,hp:$1,state:$2,maxHp:$3,x:$4,y:$5,name:String.fromCodePoint(...a)});},e->wObjectID,e->e.wHealth,e->state,maxHp,PAL_X(e->pos),PAL_Y(e->pos),nm,i);}
  EM_ASM({if(Module.palNativeState.battle)Module.palNativeState.battle.boss=!!$0;},g_Battle.fIsBoss);}
}
#include "map.h"
VOID __real_PAL_MapBlitToSurface(LPCPALMAP,SDL_Surface*,const SDL_Rect*,BYTE);
VOID __wrap_PAL_MapBlitToSurface(LPCPALMAP map,SDL_Surface*s,const SDL_Rect*rect,BYTE layer){
  if(s==gpScreen&&layer==0)pending_scene_wave=0;
  unsigned id=0;if(enabled&&map&&s&&rect){id=touch_surface(s);EM_ASM({Module.palBridge?.mapBoundary(false,$0,$1,$2,$3,$4,$5,$6);},map->iMapNum,id,layer,rect->x,rect->y,rect->w,rect->h);}
  __real_PAL_MapBlitToSurface(map,s,rect,layer);
  if(enabled&&map&&s&&rect)EM_ASM({Module.palBridge?.mapBoundary(true,$0,$1,$2,$3,$4,$5,$6);},map->iMapNum,id,layer,rect->x,rect->y,rect->w,rect->h);
  // Scene wave runs inside PAL_MakeScene between this boundary and its first sprite draw.
  if(id&&s==gpScreen&&layer==1&&gpGlobals&&(gpGlobals->wScreenWave||gpGlobals->sWaveProgression))
    pending_scene_wave=id;
}
/* Free invalidates pointer identities, including child sprite-frame pointers. */
#include <malloc.h>
void __real_free(void*);
void __wrap_free(void*p){
  if(p){uintptr_t begin=(uintptr_t)p,end=begin+malloc_usable_size(p);
    for(int i=0;i<8192;i++)if((uintptr_t)resources[i].ptr>=begin&&(uintptr_t)resources[i].ptr<end)resources[i].ptr=NULL;
    EM_ASM({Module.palBridge?.forgetNative($0,$1);},begin,end);
  }__real_free(p);
}
/* 2026-12-06 read-only: who is acting and with what, so the presentation layer can tell a thrown sword
 * from a coin dart (both use fire 31) and skip enemy casts. Packs enemy|coop|role|type|object; no state is written. */
EMSCRIPTEN_KEEPALIVE int PAL_HD_BattleAct(void){
  if(!gpGlobals||!gpGlobals->fInBattle)return -1;
  int p=g_Battle.wMovingPlayerIndex;if(p<0||p>gpGlobals->wMaxPartyMemberIndex)p=0;
  const BATTLEACTION*a=&g_Battle.rgPlayer[p].action;
  return (g_Battle.fEnemyMoving?1<<30:0)|(g_Battle.fThisTurnCoop?1<<29:0)|((gpGlobals->rgParty[p].wPlayerRole&7)<<24)|((a->ActionType&15)<<16)|(a->wActionID&0xFFFF);
}
#ifdef PAL_HD_QA
/* Separate QA artifact only. Never included in production bridge exports. */
static int qa_battle_team=-1;
static int qa_rng=-1;
EMSCRIPTEN_KEEPALIVE int PAL_HD_QA_QueueRNG(int chunk){if(!gpGlobals||chunk<0||chunk>11)return 0;qa_rng=chunk;return 1;}
EMSCRIPTEN_KEEPALIVE int PAL_HD_QA_QueueBattle(int team){if(!gpGlobals||team<0||team>=gpGlobals->g.nEnemyTeam||gpGlobals->fInBattle)return 0;qa_battle_team=team;return 1;}
/* Isolated visual fixture: equip one original spell before a QA battle.
 * No spell, enemy, script or damage-rule record is rewritten. */
EMSCRIPTEN_KEEPALIVE int PAL_HD_QA_PrepareMagic(int object,int field){
  if(!gpGlobals||gpGlobals->fInBattle||object<295||object>=398||field<0||field>=gpGlobals->g.nBattleField)return 0;
  int role=gpGlobals->rgParty[0].wPlayerRole;if(role>=MAX_PLAYER_ROLES)return 0;
  for(int i=0;i<MAX_PLAYER_MAGICS;i++)gpGlobals->g.PlayerRoles.rgwMagic[i][role]=0;
  gpGlobals->g.PlayerRoles.rgwMagic[0][role]=object;
  gpGlobals->g.PlayerRoles.rgwMP[role]=gpGlobals->g.PlayerRoles.rgwMaxMP[role]=999;
  gpGlobals->wNumBattleField=field;return 1;
}
/* QA fixtures (2026-12-06): give one throwable item, cash for coin darts, extra party members for co-op magic. */
EMSCRIPTEN_KEEPALIVE int PAL_HD_QA_AddItem(int object,int count){if(!gpGlobals||object<0x3D||object>=0x128)return 0;PAL_AddItemToInventory(object,count);return 1;}
EMSCRIPTEN_KEEPALIVE int PAL_HD_QA_SetCash(int cash){if(!gpGlobals)return 0;gpGlobals->dwCash=cash;return 1;}
EMSCRIPTEN_KEEPALIVE int PAL_HD_QA_AddMember(int role){
  if(!gpGlobals||gpGlobals->fInBattle||role<0||role>=MAX_PLAYER_ROLES||gpGlobals->wMaxPartyMemberIndex>=MAX_PLAYERS_IN_PARTY-1)return 0;
  for(int i=0;i<=gpGlobals->wMaxPartyMemberIndex;i++)if(gpGlobals->rgParty[i].wPlayerRole==role)return 0;
  int n=++gpGlobals->wMaxPartyMemberIndex;gpGlobals->rgParty[n].wPlayerRole=role;
  gpGlobals->g.PlayerRoles.rgwHP[role]=gpGlobals->g.PlayerRoles.rgwMaxHP[role]=999;
  gpGlobals->g.PlayerRoles.rgwMP[role]=gpGlobals->g.PlayerRoles.rgwMaxMP[role]=999;return 1;
}
void PAL_Story_QAFrame(void);
VOID __real_PAL_StartFrame(VOID);
VOID __wrap_PAL_StartFrame(VOID){
  __real_PAL_StartFrame();
  PAL_Story_QAFrame();
  if(qa_rng>=0){int chunk=qa_rng;qa_rng=-1;PAL_RNGPlay(chunk,0,999,16);EM_ASM({Module.palQARNGDone=true;});}
  if(qa_battle_team>=0&&!gpGlobals->fInBattle){int team=qa_battle_team;qa_battle_team=-1;int result=PAL_StartBattle(team,FALSE);EM_ASM({Module.palQAResult=$0;},result);}
}
#endif
INT __real_YJ1_Decompress(LPCVOID,LPVOID,INT);
INT __wrap_YJ1_Decompress(LPCVOID src,LPVOID dst,INT n){HDResource a=identify(src);int r=__real_YJ1_Decompress(src,dst,n);if(r>0&&a.archive)register_resource(dst,r,a.archive,a.chunk,0);return r;}
INT __real_YJ2_Decompress(LPCVOID,LPVOID,INT);
INT __wrap_YJ2_Decompress(LPCVOID src,LPVOID dst,INT n){HDResource a=identify(src);int r=__real_YJ2_Decompress(src,dst,n);if(r>0&&a.archive)register_resource(dst,r,a.archive,a.chunk,0);return r;}

/* ===================== 金手指（用户 2026-12-15："加一个金手指功能吧……你看着来吧"；2026-12-16"都弄吧"） =====================
   只在网页上用户自己打开时生效，开关存在浏览器本地，不写进存档。不做穿墙、瞬移、改剧情进度、学全仙术。
   PAL_HD_Cheat(op,arg)：一次性的几项；PAL_HD_CheatTick(flags)：网页每 100ms 调一次，处理持续生效的开关。 */
extern void PAL_Story_CheatGu(void);
EMSCRIPTEN_KEEPALIVE int PAL_HD_Cheat(int op,int arg){
 if(!gpGlobals)return 0;
 int n=gpGlobals->wMaxPartyMemberIndex;
 switch(op){
  case 1: gpGlobals->dwCash+=arg>0?arg:10000; return 1;                       /* 银两 */
  case 2: for(int i=0;i<=n;i++){WORD r=gpGlobals->rgParty[i].wPlayerRole;      /* 全队回满、解除异常和毒 */
            gpGlobals->g.PlayerRoles.rgwHP[r]=gpGlobals->g.PlayerRoles.rgwMaxHP[r];gpGlobals->g.PlayerRoles.rgwMP[r]=gpGlobals->g.PlayerRoles.rgwMaxMP[r];
            PAL_CurePoisonByLevel(r,99);for(int j=0;j<kStatusAll;j++)gpGlobals->rgPlayerStatus[r][j]=0;}
          return 1;
  case 3: for(int i=0;i<=n;i++){WORD r=gpGlobals->rgParty[i].wPlayerRole;      /* 全队升级（原版升级函数，数值按原版规则长） */
            if(gpGlobals->g.PlayerRoles.rgwLevel[r]<99){PAL_PlayerLevelUp(r,arg>0?arg:1);
             gpGlobals->g.PlayerRoles.rgwHP[r]=gpGlobals->g.PlayerRoles.rgwMaxHP[r];gpGlobals->g.PlayerRoles.rgwMP[r]=gpGlobals->g.PlayerRoles.rgwMaxMP[r];}}
          return 1;
  case 4: { static const WORD med[]={0x65,0x5F,0x6B,0x69,0x6C,0x68,0x66};     /* 常用药各 ×10：金创药 还魂香 灵山仙芝 还神丹 雪莲子 鼠儿果 蟠果 */
            for(unsigned i=0;i<sizeof(med)/sizeof(med[0]);i++)PAL_AddItemToInventory(med[i],10);return 1; }
  case 5: PAL_Story_CheatGu(); return 1;                                         /* 炼蛊材料各 ×10 */
  case 9: { extern int cheat_last_gained; return cheat_last_gained; }           /* 只读，测试用：上一仗（或这一仗到现在）得到的经验 */
  case 10: return gpGlobals->wChaseRange;                                        /* 只读，测试用：怪物追人范围 */
 }
 return 0;
}
static int cheat_exp_seen=-1;int cheat_last_gained=0;
EMSCRIPTEN_KEEPALIVE void PAL_HD_CheatTick(int flags){
 if(!gpGlobals)return;
 if(flags&4){gpGlobals->wChaseRange=0;gpGlobals->wChasespeedChangeCycles=1;}   /* 怪物不追人（同驱魔香） */
 if(!gpGlobals->fInBattle){cheat_exp_seen=-1;return;}
 int n=gpGlobals->wMaxPartyMemberIndex;
 if(flags&1)for(int i=0;i<=n;i++){WORD r=gpGlobals->rgParty[i].wPlayerRole;     /* 战斗无敌：我方体力一直满 */
   if(gpGlobals->g.PlayerRoles.rgwHP[r]>0)gpGlobals->g.PlayerRoles.rgwHP[r]=gpGlobals->g.PlayerRoles.rgwMaxHP[r];}
 if((flags&2)&&!g_Battle.fIsBoss)for(int i=0;i<=g_Battle.wMaxEnemyIndex;i++)     /* 一击必杀：只管普通战斗，Boss 和剧情战（原版标成 Boss 的）不动 */
   if(g_Battle.rgEnemy[i].wObjectID&&(SHORT)g_Battle.rgEnemy[i].e.wHealth>1)g_Battle.rgEnemy[i].e.wHealth=1;   /* 原版扣血后按有符号判死（fight.c 748），负数＝已死，不能再拉回 1 */
 if(flags&8){if(cheat_exp_seen<0)cheat_exp_seen=g_Battle.iExpGained;           /* 经验 ×2：这一仗新得的经验再加一份 */
   if(g_Battle.iExpGained>cheat_exp_seen){int d=g_Battle.iExpGained-cheat_exp_seen;g_Battle.iExpGained+=d;cheat_exp_seen=g_Battle.iExpGained;}}
 cheat_last_gained=g_Battle.iExpGained;
}
