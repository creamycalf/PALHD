/* Presentation-only observations of actual native dialogue draws and timing. */
#include "pal_dialog_observer.h"
#include <emscripten.h>
static int capture_line=0;
static void publish(void){EM_ASM({window.dispatchEvent(new CustomEvent('pal-dialogue-state',{detail:Module.palDialogueState?structuredClone(Module.palDialogueState):null}));});}
void PAL_HD_DialogBegin(int location,int face,int rng){
 capture_line=0;
 EM_ASM({Module.palDialogueState=({supported:$0!==3&&!$2,active:$0!==3&&!$2,location:$0,avatar:$1,name:"",lines:[],serial:(Module.palDialogueSerial=(Module.palDialogueSerial||0)+1)});},location,face,rng);publish();
}
void PAL_HD_DialogName(LPCWSTR text){
 EM_ASM({const d=Module.palDialogueState;if(!d||d.supported===false)return;d.active=true;let a=[];if($0)for(let i=0;i<256;i++){const c=HEAPU32[($0>>2)+i];if(!c)break;a.push(c);}d.name=String.fromCodePoint(...a);const end=d.name.codePointAt(d.name.length-1);if(end===58||end===65306||end===8758)d.name=d.name.slice(0,-1);},text);publish();
}
void PAL_HD_DialogPage(void){capture_line=0;EM_ASM({if(Module.palDialogueState)Module.palDialogueState.lines=[];});publish();}
void PAL_HD_DialogClear(void){capture_line=0;EM_ASM({if(Module.palDialogueState){Module.palDialogueState.active=false;Module.palDialogueState.lines=[];}});publish();}
void PAL_HD_DialogIcon(int active){EM_ASM({Module.palDialogueIcon=!!$0;},active);}
void PAL_HD_DialogLine(void){
 capture_line=1;
 EM_ASM({if(!Module.palDialogueState)Module.palDialogueState=({supported:true,active:true,location:0,avatar:0,name:"",serial:(Module.palDialogueSerial=(Module.palDialogueSerial||0)+1),lines:[]});const d=Module.palDialogueState;if(d.supported!==false){d.active=true;d.lines.push([]);}});publish();
}
void PAL_HD_DialogChar(unsigned code,int color){
 if(!capture_line)return;
 EM_ASM({const d=Module.palDialogueState;if(d?.active){const row=d.lines.at(-1);if(row)row.push({code:$0,color:$1});}},code,color);publish();
}
void PAL_HD_DialogTextEnd(void){capture_line=0;}
void PAL_HD_DialogEnd(void){capture_line=0;EM_ASM({Module.palDialogueState=null;});publish();}
