/** Accessible HD menu surface; transactions and focus remain in PAL. */
import {createCheatPanel} from './cheat-panel.mjs';
export function createMenuShell({sendKey,assets,getMode}) {
  const root=document.createElement('section');root.id='menu-shell';root.hidden=true;
  root.setAttribute('role','dialog');root.setAttribute('aria-modal','true');
  root.innerHTML='<header class="menu-heading"><div><small>仙剑奇侠传 · 故梦新绘</small><h2></h2></div><button class="menu-back" type="button">返回</button></header><div class="menu-body"><nav class="menu-list" aria-label="菜单选项"></nav><aside class="menu-detail"><span class="menu-seal">仙</span><h3></h3><p class="menu-description"></p><p class="menu-meta"></p><button class="menu-confirm" type="button">确认</button></aside></div><footer class="menu-help">点选查看 · 确认执行　｜　方向键选择 · 回车确认 · Esc 返回</footer>';
  document.querySelector('#stage').append(root);
  // 2026-12-16 用户定菜单换成"水墨叠在游戏上"（方案 I，见 pal-25d/docs/DESIGN_水墨菜单落地_2026-12-16.md）；?menu=old 或 localStorage pal-menu-style=old 回到旧样式
  const inkStyle=new URLSearchParams(location.search).get('menu')!=='old'&&localStorage.getItem('pal-menu-style')!=='old';
  document.body.classList.toggle('menu-ink',inkStyle);
  let cheatFocus=false;
  const cheat=createCheatPanel();
  const cheatEntry=document.createElement('button');cheatEntry.type='button';cheatEntry.className='menu-option menu-cheat';
  cheatEntry.innerHTML='<span>金手指<span class="menu-sub">银两、回满、无敌等，默认全关</span></span>';
  cheatEntry.onclick=()=>{cheatFocus=true;render();openCheat();};
  function openCheat(){document.querySelector('#cheat-panel')?.style.setProperty('--menu-scene',root.style.getPropertyValue('--menu-scene'));cheat.open(()=>{render();});}
  // 主菜单在「系统」上再按下键 → 落到「金手指」；上键回去；回车打开。只拦真实键盘（模拟按键不拦）
  addEventListener('keydown',e=>{
    if(!e.isTrusted||!inkStyle||cheat.isOpen||!current||current.kind!=='main'||root.hidden)return;
    const last=(current.items?.length||1)-1;
    if(!cheatFocus&&e.key==='ArrowDown'&&current.selected===last){e.preventDefault();e.stopImmediatePropagation();cheatFocus=true;render();return;}
    if(!cheatFocus)return;
    if(e.key==='ArrowUp'||e.key==='ArrowDown'){e.preventDefault();e.stopImmediatePropagation();if(e.key==='ArrowUp'){cheatFocus=false;render();}return;}
    if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopImmediatePropagation();openCheat();return;}
    if(e.key==='Escape')cheatFocus=false;
  },true);
  // 存档栏：直接读存档文件头（布局见 engine/sdlpal/global.c SAVEDGAME_COMMON），列出第几次存档、同行、修行、银两、存档时间
  const ROLE_NAMES=['李逍遥','赵灵儿','林月如','巫后','阿奴','—'];
  function readSlot(n){
    try{const FS=window.Module?.FS;if(!FS)return null;const path='/data/'+n+'.rpg';const b=FS.readFile(path);if(!b||b.length<700)return null;
      const dv=new DataView(b.buffer,b.byteOffset,b.byteLength),w=o=>dv.getUint16(o,true);
      const times=w(0),count=Math.min(w(6),4)+1,cash=dv.getUint32(40,true),people=[];
      for(let i=0;i<count;i++){const r=w(44+i*10);if(r>5)continue;people.push(ROLE_NAMES[r]+' 修行'+w(580+r*2));}
      let when='';try{const t=FS.stat(path).mtime;const d=new Date(t);if(d.getFullYear()>2000)when=(d.getMonth()+1)+'月'+d.getDate()+'日 '+String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');}catch{}
      return {line:people.map(p=>p.split(' ')[0]).join('、')+'　'+people[0]?.split(' ')[1],detail:'同行：'+people.join('，')+'\n银两：'+cash.toLocaleString()+'\n第 '+times+' 次存档'+(when?'\n存于 '+when:'')};
    }catch{return null;}
  }
  const mainSubs={状态:'查看同伴的修行、数值与装备',仙术:'施展仙术，疗伤或驱邪',物品:'使用、装备物品',系统:'存档、读档与设置'};
  const list=root.querySelector('.menu-list'),confirm=root.querySelector('.menu-confirm');
  const preview=document.createElement('canvas');preview.className='menu-preview';preview.width=192;preview.height=192;preview.hidden=true;root.querySelector('.menu-seal').after(preview);
  let previewKey=null;
  async function showPreview(bitmap){
    if(bitmap===previewKey)return;previewKey=bitmap;
    preview.hidden=true;root.querySelector('.menu-seal').hidden=bitmap!==undefined;
    if(bitmap===undefined)return;
    try{await assets.preloadChunk('ball',bitmap);if(previewKey!==bitmap)return;
      const ctx=preview.getContext('2d');ctx.clearRect(0,0,192,192);ctx.save();ctx.scale(4,4);
      const drawn=assets.draw(ctx,'ball',bitmap,0,0,0,48,48);ctx.restore();preview.hidden=!drawn;
    }catch{preview.hidden=true;}
  }
  let current=null,busy=false,revision=0,signature='',lastFocus='',pendingCancel=null;
  const statusControls=document.createElement('div');statusControls.className='status-controls';
  for(const [text,key] of [['上一位','ArrowLeft'],['下一位','ArrowRight'],['返回','Escape']]){const button=document.createElement('button');button.type='button';button.textContent=text;button.onclick=()=>void pulse(key);statusControls.append(button);}root.append(statusControls);
  const statusCard=document.createElement('article');statusCard.className='status-card';root.append(statusCard);let statusSignature='';
  async function showStatus(){
    const member=current?.items?.[current.selected];if(!member)return;
    const key=JSON.stringify(member);if(statusSignature===key)return;statusSignature=key;statusCard.replaceChildren();
    const heading=document.createElement('div');heading.className='status-identity';
    const portrait=document.createElement('canvas');portrait.width=312;portrait.height=364;
    const title=document.createElement('div'),name=document.createElement('h2');name.textContent=member.text;
    const level=document.createElement('p');level.textContent='修行 '+member.level;title.append(name,level);
    if(member.exp!==undefined){const exp=document.createElement('p');exp.textContent='历练 '+member.exp+' / '+member.nextExp;title.append(exp);}
    for(const [label,value,max] of [['体力',member.hp,member.maxHp],['真气',member.mp,member.maxMp]]){
      const row=document.createElement('p');row.textContent=label+'　'+value+' / '+max;const bar=document.createElement('meter');bar.min=0;bar.max=Math.max(1,max);bar.value=value;title.append(row,bar);
    }
    heading.append(portrait,title);statusCard.append(heading);
    const stats=document.createElement('dl');stats.className='status-statistics';
    for(const [label,field] of [['武术','attack'],['灵力','magicPower'],['防御','defense'],['身法','dexterity'],['吉运','fleeRate']]){
      if(member[field]===undefined)continue;const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=label;dd.textContent=member[field];stats.append(dt,dd);
    }statusCard.append(stats);
    const equipment=document.createElement('div');equipment.className='status-equipment';
    const slots=['头戴','披挂','身穿','手持','脚穿','佩戴'];
    for(const item of member.equipment||[]){
      const card=document.createElement('section'),label=document.createElement('small'),name=document.createElement('p'),icon=document.createElement('canvas');icon.width=96;icon.height=96;
      label.textContent=slots[item.slot]||'装备';name.textContent=item.text||'未装备';card.append(label,icon,name);equipment.append(card);
      if(item.object)void assets.preloadChunk('ball',item.bitmap).then(()=>{const ctx=icon.getContext('2d');ctx.scale(2,2);assets.draw(ctx,'ball',item.bitmap,0,0,0,48,48);}).catch(()=>{});
    }statusCard.append(equipment);
    try{await assets.preloadChunk('rgm',member.avatar);const ctx=portrait.getContext('2d');ctx.scale(4,4);assets.draw(ctx,'rgm',member.avatar,0,0,0,78,91);}catch{}
  }
  let sceneImage='';
  const sceneTimer=setInterval(()=>{
    if(current)return;window.Module?._PAL_HD_ReadState?.();const state=window.Module?.palNativeState;
    if(state?.scene>0&&state.inMainGame&&!state.enteringScene&&state.frame>1&&!state.inBattle){sceneImage=document.querySelector('#hd-screen').toDataURL('image/jpeg',.85);}
  },500);
  const partyPanel=document.createElement('div');partyPanel.className='menu-party';root.querySelector('.menu-body').before(partyPanel);
  let partySignature='';
  async function showParty(){
    window.Module?._PAL_HD_ReadState?.();const party=window.Module?.palNativeState?.party||[];
    const key=JSON.stringify(party);if(key===partySignature)return;partySignature=key;partyPanel.replaceChildren();partyPanel.dataset.count=String(party.length);
    for(const member of party){
      const card=document.createElement('div');card.className='menu-member';
      const portrait=document.createElement('canvas');portrait.width=312;portrait.height=364;
      const info=document.createElement('div'),name=document.createElement('h3');name.textContent=member.name||'队员';info.append(name);
      const level=document.createElement('small');level.textContent='修行 '+member.level;info.append(level);
      for(const [label,value,max] of [['体力',member.hp,member.maxHp],['真气',member.mp,member.maxMp]]){
        const row=document.createElement('p');row.textContent=label+'　'+value+' / '+max;
        const bar=document.createElement('meter');bar.min=0;bar.max=Math.max(1,max);bar.value=value;bar.setAttribute('aria-label',label);info.append(row,bar);
      }
      card.append(portrait,info);partyPanel.append(card);
      const chunk=member.avatar;portrait.dataset.avatar=String(chunk);if(Number.isInteger(chunk))try{await assets.preloadChunk('rgm',chunk);const ctx=portrait.getContext('2d');ctx.scale(4,4);assets.draw(ctx,'rgm',chunk,0,0,0,78,91);}catch{}
    }
  }
  const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const pulse=async key=>{sendKey(key,true);try{await delay(85);}finally{sendKey(key,false);}await delay(120);};
  const titles={menu:'江湖行囊',start:'故梦新绘',main:'行走江湖',inventory:'物品',magic:'仙术','shop-buy':'购买物品','shop-sell':'出售物品','save-slots':'存档',confirm:'请确认',system:'系统','battle-actions':'战斗指令',target:'选择目标','gu-note':'炼蛊笔记'};
  const active=()=>current&&!root.hidden;
  function render(){
    root.hidden=!current||getMode()!=='hd';document.body.classList.toggle('hd-menu-open',!root.hidden);
    if(root.hidden)return;
    root.dataset.kind=current.kind;
    root.dataset.enemyTarget=String(current.kind==='target'&&(current.items||[]).some(it=>it.x!==undefined));   // 2026-12-17 选敌人：高清版不列名字，照原版让敌人闪烁
    window.Module?._PAL_HD_ReadState?.();root.dataset.battle=String(!!window.Module?.palNativeState?.inBattle);
    root.dataset.cheatFocus=String(cheatFocus&&current.kind==='main');
    if(current.kind==='main'&&sceneImage)root.style.setProperty('--menu-scene',`url("${sceneImage}")`);
    if(current.kind==='main')void showParty();
    if(current.kind==='status')void showStatus();
    if(current.kind==='status'){statusControls.children[0].disabled=current.selected<=0;statusControls.children[1].disabled=current.selected>=current.items.length-1;}
    root.querySelector('.menu-help').textContent=['start','main'].includes(current.kind)?'点选进入 · 方向键选择 · 回车确认 · Esc 返回':'点选查看 · 确认执行　｜　方向键选择 · 回车确认 · Esc 返回';
    root.querySelector('h2').textContent=current.title||(current.kind==='save-slots'&&slotMode==='load'?'读档':null)||titles[current.kind]||'江湖行囊';
    root.setAttribute('aria-label',root.querySelector('h2').textContent);
    const items=current.items||[];
    if(current.kind==='menu')root.querySelector('h2').textContent=items.some(i=>i.text.includes('装备'))?'物品':'请选择';
    const nextSignature=JSON.stringify([current.id,current.kind,items.map(i=>[i.index,i.text,i.enabled,i.amount,i.hp,i.mp])]);
    if(signature!==nextSignature){
      signature=nextSignature;list.replaceChildren();
      items.forEach((item,i)=>{
        const button=document.createElement('button');button.type='button';button.className='menu-option';button.dataset.index=item.index??i;
        const mark=document.createElement('span');mark.className='menu-option-mark';mark.textContent=String(i+1).padStart(2,'0');
        const label=document.createElement('span');label.textContent=item.text||'—';
        const amount=document.createElement('small');amount.textContent=item.amount!==undefined?'× '+item.amount:(inkStyle&&item.price!==undefined?item.price+' 两':(inkStyle?'':'›'));
        button.append(mark,label,amount);
        if(current.kind==='main'&&mainSubs[item.text]){const sub=document.createElement('span');sub.className='menu-sub';sub.textContent=mainSubs[item.text];label.append(sub);}button.setAttribute('data-unavailable',String(item.enabled===false));
        // 战斗主指令：用玉章图标，按方向键摆成十字（2026-12-09）
        const medal={'攻击':0,'仙术':1,'合击':2,'其他':3}[item.text];
        if(current.kind==='battle-actions'&&medal!==undefined){button.dataset.icon=String(medal);const icon=document.createElement('span');icon.className='battle-medal';button.prepend(icon);}
        if(current.kind==='target'&&item.hp!==undefined){const health=document.createElement('span');health.className='target-health';health.textContent='体力 '+item.hp+' / '+item.maxHp;button.append(health);}
        if(item.enabled===false)button.setAttribute('aria-description','可查看详情，当前无法执行');
        if(item.bitmap!==undefined){
          const icon=document.createElement('canvas');icon.className='menu-item-icon';icon.width=96;icon.height=96;button.prepend(icon);
          void assets.preloadChunk('ball',item.bitmap).then(()=>{const ctx=icon.getContext('2d');ctx.scale(2,2);assets.draw(ctx,'ball',item.bitmap,0,0,0,48,48);}).catch(()=>{});
        }
        if(current.kind==='save-slots'&&inkStyle){const info=readSlot(i+1);const line=document.createElement('span');line.className='slot-info';line.textContent=info?info.line:'空';button.append(line);if(info)button.dataset.slotDetail=info.detail;}
        button.onclick=async()=>{const id=current?.id;await choose(item.index??i);if(current?.id===id&&['main','start','menu','confirm','battle-actions','target'].includes(current?.kind)&&current.selected===(item.index??i)&&item.enabled!==false&&!busy)await pulse('Enter');};list.append(button);
      });
    }
    if(inkStyle&&current.kind==='main'){if(cheatEntry.parentNode!==list)list.append(cheatEntry);cheatEntry.classList.toggle('selected',cheatFocus);const n=cheat.count();cheatEntry.querySelector('.menu-sub').textContent=n?'已开 '+n+' 项':'银两、回满、无敌等，默认全关';}
    for(const button of list.children){if(button===cheatEntry)continue;const selected=!cheatFocus&&Number(button.dataset.index)===current.selected;button.classList.toggle('selected',selected);button.setAttribute('aria-current',String(selected));button.disabled=busy;}
    const focusKey=current.id+':'+current.selected;if(focusKey!==lastFocus){lastFocus=focusKey;list.querySelector('.selected')?.scrollIntoView({block:'nearest'});}
    const selected=items.find((item,i)=>(item.index??i)===current.selected);
    void showPreview(selected?.bitmap);
    root.querySelector('.menu-detail h3').textContent=selected?.text||'请选择';
    const descriptions={状态:'查看修行与身体状况，检视随身装备。',仙术:'选择仙术，调息疗伤。',物品:'整理行囊，使用物品或更换装备。',系统:'保存旅程、读取回忆，调整游戏设置。'};
    const slotButton=current.kind==='save-slots'?list.querySelector('.selected'):null;
    root.querySelector('.menu-description').textContent=(slotButton?.dataset.slotDetail)||(current.empty&&!items.length?current.empty:'')||selected?.description||descriptions[selected?.text]||((selected?.enabled===false)?'当前无法使用此项。':(inkStyle&&selected?.bitmap!==undefined?'':'选择后点击确认，继续旅程。'));
    root.querySelector('.menu-meta').textContent=[selected?.amount!==undefined?'持有 '+selected.amount:null,selected?.mp!==undefined?'真气 '+selected.mp:null,selected?.price!==undefined?'价格 '+selected.price:null,current.cash!==undefined?'银两 '+current.cash:null].filter(Boolean).join('　');
    confirm.disabled=busy||!selected||selected.enabled===false;
    root.setAttribute('aria-busy',String(busy));
  }
  async function choose(index){
    if(busy||!active())return;
    busy=true;render();const id=current.id;
    try{
      for(let step=0;step<(current.items?.length||0)+1;step++){
        if(!active()||current.id!==id)return;
        if(pendingCancel===id)return;
        if(current.selected===index)return;
        const before=revision;
        const target=current.items.find((item,i)=>(item.index??i)===index);
        if(target?.selectionKey){await pulse(target.selectionKey);continue;}
        const distance=index-current.selected,columns=current.columns||1;
        let key=distance>0?'ArrowRight':'ArrowLeft';
        if(columns===1&&current.kind!=='target')key=distance>0?'ArrowDown':'ArrowUp';
        else if(columns>1&&Math.abs(distance)>=columns)key=distance>0?'ArrowDown':'ArrowUp';
        if(['inventory','magic'].includes(current.kind)&&current.pageSize>1&&Math.abs(distance)>=current.pageSize)key=distance>0?'PageDown':'PageUp';
        await pulse(key);
        const deadline=performance.now()+1500;
        while(revision===before&&performance.now()<deadline)await delay(20);
        if(revision===before)return;
      }
    }finally{busy=false;render();const cancel=pendingCancel;pendingCancel=null;if(cancel!==null&&current?.id===cancel)await pulse('Escape');}
  }
  confirm.onclick=async()=>{if(!busy&&active()&&!confirm.disabled)await pulse('Enter');};
  root.querySelector('.menu-back').onclick=async()=>{if(!active())return;if(busy)pendingCancel=current.id;else await pulse('Escape');};
  // 读档和存档用的是同一种菜单，看上一层选的是哪项来定标题（2026-12-16）
  let slotMode='save',lastPick='';
  const update=event=>{const next=event.detail??window.Module?.palMenuState??null;
    if(current&&current.kind!=='save-slots')lastPick=current.items?.find((it,i)=>(it.index??i)===current.selected)?.text||'';
    if(next?.kind==='save-slots'&&current?.kind!=='save-slots')slotMode=/读取|回忆|读档/.test(lastPick)?'load':'save';
    if(next?.kind!=='main')cheatFocus=false;
    current=next;revision++;render();placeBattleMenu();};
  addEventListener('pal-menu-state',update);
  // 2026-12-09 用户定：战斗指令面板跟着轮到的人走（先放状态框上方，后改为人物头顶）（原画面 320 宽；状态框左边 4 人时 14、其余 91，间距 77，框宽约 76）
  function placeBattleMenu(){
    const desktop=matchMedia('(min-width:601px) and (min-height:501px)').matches;
    if(!active()||current.kind!=='battle-actions'||!desktop||!root.offsetParent){for(const k of ['left','top','bottom'])root.style.removeProperty(k);return;}
    window.Module?._PAL_HD_ReadState?.();const s=window.Module?.palNativeState||{},n=s.party?.length||1,actor=Math.min(Math.max(s.battle?.actor??0,0),n-1);
    const W=root.offsetParent.clientWidth,H=root.offsetParent.clientHeight,w=root.offsetWidth,h=root.offsetHeight;
    // 2026-12-09 用户改主意：放在战场上那个人物的头顶（引擎导出立绘顶端 actorTop）；拿不到坐标时退回状态框上方
    const head=s.battle?.actorX>=0&&s.battle?.actorTop>=0,cx=(head?s.battle.actorX:(n>=4?14:91)+77*actor+38)/320*W;
    root.style.left=Math.round(Math.max(W*.01,Math.min(W*.99-w,cx-w/2)))+'px';
    if(head){root.style.top=Math.round(Math.max(H*.12,s.battle.actorTop/200*H-h-H*.035))+'px';root.style.bottom='auto';}
    else{root.style.removeProperty('top');root.style.removeProperty('bottom');}
  }
  // 2026-12-09 用户定：战斗主指令四枚玉章排成四宫格（先是一排只用左右键，后改四宫格），方向键按格子走。
  // 只转换真实键盘按键（自己发给引擎的模拟按键 isTrusted=false 不拦）；原版画面（面板隐藏）和手机布局不管。
  const rowHeld=new Set(),ROW=['攻击','仙术','合击','其他'];
  const rowNav=event=>{
    if(!event.isTrusted||!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(event.key))return;
    if(event.type==='keyup'){if(rowHeld.delete(event.key)){event.preventDefault();event.stopImmediatePropagation();}return;}
    if(!active()||current.kind!=='battle-actions'||!matchMedia('(min-width:601px) and (min-height:501px)').matches)return;
    const items=current.items||[];if(items.length!==4||!items.every(item=>ROW.includes(item.text)))return;
    event.preventDefault();event.stopImmediatePropagation();rowHeld.add(event.key);
    if(busy)return;
    // 四宫格：0 攻击 1 仙术 / 2 合击 3 其他；左右换列、上下换行，目标格用不了就不动
    const at=items.findIndex((item,i)=>(item.index??i)===current.selected),to=event.key==='ArrowLeft'||event.key==='ArrowRight'?at^1:at^2;
    if(at>=0&&items[to]&&items[to].enabled!==false)void choose(items[to].index??to);
  };
  addEventListener('keydown',rowNav,true);addEventListener('keyup',rowNav,true);
  // 2026-12-17 用户："攻击最好还是还原原版那种，人闪烁…手机版最好加上可以直接点人的攻击"
  // 点战场上的敌人：选目标时＝选中并确认；指令阶段＝直接"攻击"这个敌人（先点攻击，等目标菜单出来再点人）。电脑上鼠标点也一样。
  const screen=document.getElementById('hd-screen');
  const toNative=e=>{const r=screen.getBoundingClientRect();return [(e.clientX-r.left)/r.width*320,(e.clientY-r.top)/r.height*200];};
  const pickNear=(items,[x,y])=>{let best=null,bd=1e9;for(const it of items){if(it.x===undefined||it.enabled===false)continue;
    const d=Math.hypot((x-it.x)/34,(y-(it.y-22))/40);if(d<bd){bd=d;best=it;}}return bd<=1.15?best:null;};   // 以敌人身体中部为心、约 68×80 的椭圆
  const waitKind=async(kind,ms=1500)=>{const end=performance.now()+ms;while(performance.now()<end){if(active()&&current.kind===kind&&!busy)return true;await delay(20);}return false;};
  const hit=async pt=>{
    if(busy||!active()||getMode()!=='hd')return false;
    if(current.kind==='target'){const it=pickNear(current.items||[],pt);if(!it)return false;const id=current.id;await choose(it.index);if(current?.id===id&&current.selected===it.index&&!busy)await pulse('Enter');return true;}
    if(current.kind==='battle-actions'){
      window.Module?._PAL_HD_ReadState?.();const foes=(window.Module?.palNativeState?.enemies||[]).filter(e=>e.id&&e.hp>0).map(e=>({x:e.x,y:e.y}));
      if(!pickNear(foes,pt))return false;
      const atk=(current.items||[]).find(it=>it.text==='攻击');if(!atk||atk.enabled===false)return false;
      const id=current.id;await choose(atk.index??0);if(current?.id!==id||current.selected!==(atk.index??0))return true;
      await pulse('Enter');if(!await waitKind('target'))return true;
      const it=pickNear(current.items||[],pt);if(!it)return true;const tid=current.id;await choose(it.index);if(current?.id===tid&&current.selected===it.index&&!busy)await pulse('Enter');return true;}
    return false;};
  screen?.addEventListener('pointerup',e=>{if(e.button>0)return;const pt=toNative(e);if(pt[0]<0||pt[0]>320||pt[1]<0||pt[1]>200)return;void hit(pt);});
  return {refresh:render,root,captureScene(packet){},dispose(){clearInterval(sceneTimer);removeEventListener('pal-menu-state',update);removeEventListener('keydown',rowNav,true);removeEventListener('keyup',rowNav,true);root.remove();}};
}
