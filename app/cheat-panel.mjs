/** 金手指面板（2026-12-16）。用户 2026-12-15："加一个金手指功能吧……你看着来吧"，2026-12-16"都弄吧"。
 *  一次性项调 Module._PAL_HD_Cheat(op,arg)；开关项存 localStorage，每 100ms 调 Module._PAL_HD_CheatTick(flags)。
 *  开关只在这台浏览器生效，不写进存档。不做穿墙、瞬移、改剧情进度、学全仙术（会卡剧情或打乱原版设计）。 */
const KEY='pal-cheats';
const ITEMS=[
  {once:1,op:1,arg:10000,name:'银两 +1 万',desc:'立刻多一万两银子。'},
  {once:1,op:2,name:'全队回满',desc:'同行的人体力、真气补满，解除中毒和异常状态。'},
  {once:1,op:3,arg:1,name:'全队升一级',desc:'按原版升级规则长一级，数值照原版涨。新仙术仍按原版在战斗后学会。'},
  {once:1,op:4,name:'常用药各十份',desc:'金创药、还魂香、灵山仙芝、还神丹、雪莲子、鼠儿果、蟠果，各加十份。'},
  {once:1,op:5,name:'炼蛊材料各十份',desc:'炼蛊配方里用到的每种材料各加十份。'},
  {bit:1,name:'战斗无敌',desc:'战斗中我方体力一直是满的。剧情战照常。'},
  {bit:2,name:'一击必杀',desc:'普通战斗里敌人只剩一口气。Boss 和剧情战不受影响，免得剧情走岔。'},
  {bit:4,name:'怪物不追人',desc:'和驱魔香一样，迷宫里的怪物不再追你。'},
  {bit:8,name:'经验加倍',desc:'每一仗得到的经验翻一倍。'},
];
export function createCheatPanel(){
  const root=document.createElement('section');root.id='cheat-panel';root.hidden=true;root.setAttribute('role','dialog');root.setAttribute('aria-label','金手指');
  root.innerHTML='<header><h2>金手指</h2><button type="button" class="cheat-close">返回</button></header><div class="cheat-body"><nav class="cheat-list"></nav><aside class="cheat-detail"><h3></h3><p class="cheat-desc"></p><p class="cheat-state"></p><button type="button" class="cheat-do"></button></aside></div><footer>方向键选择 · 回车使用或开关 · Esc 返回　　开关只在这台设备上生效，不写进存档</footer>';
  document.querySelector('#stage').append(root);
  const list=root.querySelector('.cheat-list');let sel=0,toast='';
  let flags=+(localStorage.getItem(KEY)||0)||0;
  const save=()=>localStorage.setItem(KEY,String(flags));
  setInterval(()=>{if(flags&&window.Module?._PAL_HD_CheatTick)try{window.Module._PAL_HD_CheatTick(flags);}catch{}},100);
  function render(){
    list.replaceChildren();
    ITEMS.forEach((it,i)=>{const b=document.createElement('button');b.type='button';b.className='cheat-item'+(i===sel?' selected':'');
      const on=it.bit&&(flags&it.bit);b.innerHTML=`<span>${it.name}</span><small>${it.once?'一次性':(on?'已开':'关')}</small>`;if(on)b.classList.add('on');
      if(i===5)b.classList.add('first-toggle');
      b.onclick=()=>{sel=i;toast='';render();};b.ondblclick=()=>{sel=i;act();};list.append(b);});
    const it=ITEMS[sel];root.querySelector('.cheat-detail h3').textContent=it.name;root.querySelector('.cheat-desc').textContent=it.desc;
    root.querySelector('.cheat-state').textContent=toast||(it.once?'用一次生效一次。':((flags&it.bit)?'现在：开着':'现在：关着'));
    root.querySelector('.cheat-do').textContent=it.once?'使　用':((flags&it.bit)?'关　闭':'打　开');
  }
  function act(){
    const it=ITEMS[sel];
    if(it.once){const ok=window.Module?._PAL_HD_Cheat?.(it.op,it.arg||0);toast=ok?'已生效。':'现在用不了（游戏还没开始？）';}
    else{flags^=it.bit;save();toast='';}
    render();
  }
  root.querySelector('.cheat-do').onclick=act;
  let onClose=null;
  const close=()=>{root.hidden=true;onClose?.();};
  root.querySelector('.cheat-close').onclick=close;
  const keys=e=>{
    if(root.hidden||!e.isTrusted)return;
    if(!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Enter',' ','Escape'].includes(e.key))return;
    e.preventDefault();e.stopImmediatePropagation();if(e.type!=='keydown')return;
    if(e.key==='ArrowDown'){sel=(sel+1)%ITEMS.length;toast='';}
    else if(e.key==='ArrowUp'){sel=(sel+ITEMS.length-1)%ITEMS.length;toast='';}
    else if(e.key==='Enter'||e.key===' ')act();
    else if(e.key==='Escape'){close();return;}
    render();
  };
  addEventListener('keydown',keys,true);addEventListener('keyup',keys,true);
  return {open(cb){onClose=cb;sel=0;toast='';root.hidden=false;render();},get isOpen(){return !root.hidden;},count:()=>ITEMS.filter(it=>it.bit&&(flags&it.bit)).length};
}
