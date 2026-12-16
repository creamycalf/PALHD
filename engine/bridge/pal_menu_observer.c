/* Read-only semantic UI observer. Original engine owns input and results. */
#include "main.h"
#include "pal_menu_observer.h"
#include <emscripten.h>
static int menu_serial=0;
static const char *next_context=NULL;
void PAL_HD_MenuContext(const char *kind){next_context=kind;}
int PAL_HD_MenuBegin(const char *kind){
 int id=++menu_serial;if(next_context){kind=next_context;next_context=NULL;}
 EM_ASM({const stack=Module.palMenuStack||(Module.palMenuStack=[]);stack.push({id:$0,kind:UTF8ToString($1),items:[]});},id,kind);return id;
}
void PAL_HD_MenuReset(int id,int selected,int columns,int pageSize,int flags,int mp){
 EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(s){s.selected=$1;s.columns=$2;s.pageSize=$3;s.flags=$4;s.playerMP=$5;s.cash=$6;s.items=[];}},id,selected,columns,pageSize,flags,mp,gpGlobals?gpGlobals->dwCash:0);
}
/* 2026-12-16 物品／仙术说明：本运行包没有 desc.dat，原版说明写在对象的说明脚本里（0xFFFF 印字），这里只读脚本把字拼出来，不执行脚本 */
static const WCHAR *desc_from_script(WORD obj,int magic){
 static WCHAR buf[512];int n=0,guard=0;
 if(!gpGlobals||!gpGlobals->g.lprgScriptEntry||obj>=MAX_OBJECTS)return NULL;
 WORD sc=gpGlobals->g.rgObject[obj].item.wScriptDesc;(void)magic;   /* 原版 magicmenu.c 仙术也读 item.wScriptDesc */
 buf[0]=0;
 while(sc&&sc<gpGlobals->g.nScriptEntry&&gpGlobals->g.lprgScriptEntry[sc].wOperation!=0&&guard++<16){
  if(gpGlobals->g.lprgScriptEntry[sc].wOperation==0xFFFF){LPCWSTR m=PAL_GetMsg(gpGlobals->g.lprgScriptEntry[sc].rgwOperand[0]);
   if(m)for(int i=0;m[i]&&n<510;i++)buf[n++]=m[i];buf[n]=0;}
  sc++;
 }
 return n?buf:NULL;
}
extern const WCHAR *PAL_Story_GuPreview(WORD v);
extern const WCHAR *PAL_Story_GuHint(void);
void PAL_HD_MenuRow(int id,int index,int value,int word,int enabled,int x,int y,int amount,int bitmap,int mp,int price,const WCHAR *description){
 if(!description&&bitmap>=0)description=desc_from_script((WORD)value,0);
 else if(!description&&mp>=0)description=desc_from_script((WORD)value,1);
 const WCHAR *text=PAL_GetWord(word);
 EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(!s)return;const wide=p=>{if(!p)return '';let a=[];for(let i=0;i<4096;i++){const c=HEAPU32[(p>>2)+i];if(!c)break;a.push(c);}return String.fromCodePoint(...a);};
 const row=({index:$1,value:$2,word:$3,text:wide($12),enabled:!!$4});if($5>=0){row.x=$5;row.y=$6;}if($7>=0)row.amount=$7;if($8>=0)row.bitmap=$8;if($9>=0)row.mp=$9;if($10>=0)row.price=$10;if($13)row.description=wide($13).split('*').join(String.fromCharCode(10));s.items.push(row);
 },id,index,value,word,enabled,x,y,amount,bitmap,mp,price,0,text,description);
}
static void publish(void){
 EM_ASM({const state=Module.palMenuStack?.at(-1)||null;const serial=JSON.stringify(state);if(Module.palMenuLast===serial)return;Module.palMenuLast=serial;const snapshot=state?JSON.parse(serial):null;Module.palMenuState=snapshot;try{Module.palHDMenu?.(snapshot);}catch(e){console.warn('Menu observer consumer',e);}window.dispatchEvent(new CustomEvent('pal-menu-state',{detail:snapshot}));});
}
void PAL_HD_MenuPublish(int id){(void)id;publish();}
void PAL_HD_MenuEnd(int id){EM_ASM({Module.palMenuStack=(Module.palMenuStack||[]).filter(s=>s.id!==$0);},id);publish();}
void PAL_HD_MenuRead(int id,LPCMENUITEM items,int count,int selected){
 PAL_HD_MenuReset(id,selected,1,count,0,-1);
 int shop=EM_ASM_INT({return Module.palMenuStack?.find(s=>s.id===$0)?.kind==='shop-buy'?1:0;},id);
 for(int i=0;i<count;i++){
  WORD v=items[i].wValue;const WCHAR *d=shop&&gpGlobals->lpObjectDesc?PAL_GetObjectDesc(gpGlobals->lpObjectDesc,v):NULL;
  PAL_HD_MenuRow(id,i,v,items[i].wNumWord,items[i].fEnabled,PAL_X(items[i].pos),PAL_Y(items[i].pos),-1,shop?gpGlobals->g.rgObject[v].item.wBitmap:-1,-1,shop?gpGlobals->g.rgObject[v].item.wPrice:-1,d);
 }
 /* Native buy menus label each row by its object id; only enrich known shop context. */
 EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(s?.kind==='menu'){const first=s.items[0]?.word;s.kind=({7:'start',3:'main',11:'system',43:'save-slots',19:'confirm'})[first]||'menu';}},id);
 PAL_HD_MenuPublish(id);
}
void PAL_HD_MenuInventory(int id,int count,int selected,int flags,int columns,int pageSize){
 PAL_HD_MenuReset(id,selected,columns,pageSize,flags,-1);
 for(int i=0;i<count&&i<MAX_INVENTORY;i++){WORD v=gpGlobals->rgInventory[i].wItem;int amount=gpGlobals->rgInventory[i].nAmount;
  int enabled=(gpGlobals->g.rgObject[v].item.wFlags&flags)&&((SHORT)amount>(SHORT)gpGlobals->rgInventory[i].nAmountInUse);
  const WCHAR *d=gpGlobals->lpObjectDesc?PAL_GetObjectDesc(gpGlobals->lpObjectDesc,v):NULL;
  { const WCHAR *g=PAL_Story_GuPreview(v); if(g)d=g; }   /* 炼蛊挑料时：说明区改成"炼过会得到什么"（用户 2026-12-15 同意，失败配方不记 2026-12-16） */
  PAL_HD_MenuRow(id,i,v,v,enabled,-1,-1,amount,gpGlobals->g.rgObject[v].item.wBitmap,-1,gpGlobals->g.rgObject[v].item.wPrice/(flags==kItemFlagSellable?2:1),d);
 }
 { const WCHAR *h=PAL_Story_GuHint(); if(h)EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(s){let a=[];for(let i=0;i<64;i++){const c=HEAPU32[($1>>2)+i];if(!c)break;a.push(c);}s.title=String.fromCodePoint(...a);s.gu=1;}},id,h); }
 PAL_HD_MenuPublish(id);
}
void PAL_HD_MenuStatus(int id,int selected){
 int count=gpGlobals->wMaxPartyMemberIndex+1;
 PAL_HD_MenuReset(id,selected,1,count,0,-1);
 for(int i=0;i<count;i++){
  int role=gpGlobals->rgParty[i].wPlayerRole;
  PAL_HD_MenuRow(id,i,role,gpGlobals->g.PlayerRoles.rgwName[role],TRUE,-1,-1,-1,-1,-1,-1,NULL);
  EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);const r=s?.items.at(-1);if(r)Object.assign(r,{role:$1,avatar:$2,level:$3,hp:$4,maxHp:$5,mp:$6,maxMp:$7});},id,role,gpGlobals->g.PlayerRoles.rgwAvatar[role],gpGlobals->g.PlayerRoles.rgwLevel[role],gpGlobals->g.PlayerRoles.rgwHP[role],gpGlobals->g.PlayerRoles.rgwMaxHP[role],gpGlobals->g.PlayerRoles.rgwMP[role],gpGlobals->g.PlayerRoles.rgwMaxMP[role]);
  EM_ASM({const r=Module.palMenuStack?.find(s=>s.id===$0)?.items.at(-1);if(r)Object.assign(r,{attack:$1,magicPower:$2,defense:$3,dexterity:$4,fleeRate:$5,exp:$6,nextExp:$7,equipment:[]});},id,PAL_GetPlayerAttackStrength(role),PAL_GetPlayerMagicStrength(role),PAL_GetPlayerDefense(role),PAL_GetPlayerDexterity(role),PAL_GetPlayerFleeRate(role),gpGlobals->Exp.rgPrimaryExp[role].wExp,gpGlobals->g.rgLevelUpExp[gpGlobals->g.PlayerRoles.rgwLevel[role]]);
  for(int slot=0;slot<MAX_PLAYER_EQUIPMENTS;slot++){
   int object=gpGlobals->g.PlayerRoles.rgwEquipment[slot][role];const WCHAR *name=object?PAL_GetWord(object):NULL;
   EM_ASM({const r=Module.palMenuStack?.find(s=>s.id===$0)?.items.at(-1);if(r){let a=[];if($4)for(let i=0;i<4096;i++){let c=HEAPU32[($4>>2)+i];if(!c)break;a.push(c);}r.equipment.push({slot:$1,object:$2,word:$2,text:String.fromCodePoint(...a),bitmap:$3});}},id,slot,object,object?gpGlobals->g.rgObject[object].item.wBitmap:-1,name);
  }
 }
 PAL_HD_MenuPublish(id);
}
void PAL_HD_MenuAction(int id,int index,const char *text,const char *key,int enabled){
 EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(s)s.items.push({index:$1,value:$1,text:UTF8ToString($2),selectionKey:$3?UTF8ToString($3):undefined,enabled:!!$4});},id,index,text,key,enabled);
}
void PAL_HD_MenuTarget(int id,int selected,int item,int equip){
 PAL_HD_MenuReset(id,selected,1,gpGlobals->wMaxPartyMemberIndex+1,0,-1);
 for(int i=0;i<=gpGlobals->wMaxPartyMemberIndex;i++){
  int role=gpGlobals->rgParty[i].wPlayerRole,enabled=!equip||(gpGlobals->g.rgObject[item].item.wFlags&(kItemFlagEquipableByPlayerRole_First<<role));
  PAL_HD_MenuRow(id,i,role,gpGlobals->g.PlayerRoles.rgwName[role],enabled,-1,-1,-1,-1,-1,-1,NULL);
  EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);const r=s?.items.at(-1);if(r)Object.assign(r,{avatar:$1,hp:$2,maxHp:$3,mp:$4,maxMp:$5});},id,gpGlobals->g.PlayerRoles.rgwAvatar[role],gpGlobals->g.PlayerRoles.rgwHP[role],gpGlobals->g.PlayerRoles.rgwMaxHP[role],gpGlobals->g.PlayerRoles.rgwMP[role],gpGlobals->g.PlayerRoles.rgwMaxMP[role]);
 }
 EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(s){s.targetType=$2?'equip':'player';if($1)s.object=$1;}},id,item,equip);
 PAL_HD_MenuPublish(id);
}


