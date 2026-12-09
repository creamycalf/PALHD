/** Accessible HD menu surface; transactions and focus remain in PAL. */
export function createMenuShell({sendKey,assets,getMode}) {
  const root=document.createElement('section');root.id='menu-shell';root.hidden=true;
  root.setAttribute('role','dialog');root.setAttribute('aria-modal','true');
  root.innerHTML='<header class="menu-heading"><div><small>仙剑奇侠传 · 故梦新绘</small><h2></h2></div><button class="menu-back" type="button">返回</button></header><div class="menu-body"><nav class="menu-list" aria-label="菜单选项"></nav><aside class="menu-detail"><span class="menu-seal">仙</span><h3></h3><p class="menu-description"></p><p class="menu-meta"></p><button class="menu-confirm" type="button">确认</button></aside></div><footer class="menu-help">点选查看 · 确认执行　｜　方向键选择 · 回车确认 · Esc 返回</footer>';
  document.querySelector('#stage').append(root);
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
    const portrait=document.createElement('canvas');portrait.width=234;portrait.height=273;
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
    try{await assets.preloadChunk('rgm',member.avatar);const ctx=portrait.getContext('2d');ctx.scale(3,3);assets.draw(ctx,'rgm',member.avatar,0,0,0,78,91);}catch{}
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
      const portrait=document.createElement('canvas');portrait.width=156;portrait.height=182;
      const info=document.createElement('div'),name=document.createElement('h3');name.textContent=member.name||'队员';info.append(name);
      const level=document.createElement('small');level.textContent='修行 '+member.level;info.append(level);
      for(const [label,value,max] of [['体力',member.hp,member.maxHp],['真气',member.mp,member.maxMp]]){
        const row=document.createElement('p');row.textContent=label+'　'+value+' / '+max;
        const bar=document.createElement('meter');bar.min=0;bar.max=Math.max(1,max);bar.value=value;bar.setAttribute('aria-label',label);info.append(row,bar);
      }
      card.append(portrait,info);partyPanel.append(card);
      const chunk=member.avatar;portrait.dataset.avatar=String(chunk);if(Number.isInteger(chunk))try{await assets.preloadChunk('rgm',chunk);const ctx=portrait.getContext('2d');ctx.scale(2,2);assets.draw(ctx,'rgm',chunk,0,0,0,78,91);}catch{}
    }
  }
  const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const pulse=async key=>{sendKey(key,true);try{await delay(85);}finally{sendKey(key,false);}await delay(120);};
  const titles={menu:'江湖行囊',start:'故梦新绘',main:'行走江湖',inventory:'物品',magic:'仙术','shop-buy':'购买物品','shop-sell':'出售物品','save-slots':'存档',confirm:'请确认',system:'系统','battle-actions':'战斗指令',target:'选择目标'};
  const active=()=>current&&!root.hidden;
  function render(){
    root.hidden=!current||getMode()!=='hd';document.body.classList.toggle('hd-menu-open',!root.hidden);
    if(root.hidden)return;
    root.dataset.kind=current.kind;
    if(current.kind==='main'&&sceneImage)root.style.setProperty('--menu-scene',`url("${sceneImage}")`);
    if(current.kind==='main')void showParty();
    if(current.kind==='status')void showStatus();
    if(current.kind==='status'){statusControls.children[0].disabled=current.selected<=0;statusControls.children[1].disabled=current.selected>=current.items.length-1;}
    root.querySelector('.menu-help').textContent=['start','main'].includes(current.kind)?'点选进入 · 方向键选择 · 回车确认 · Esc 返回':'点选查看 · 确认执行　｜　方向键选择 · 回车确认 · Esc 返回';
    root.querySelector('h2').textContent=current.title||titles[current.kind]||'江湖行囊';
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
        const amount=document.createElement('small');amount.textContent=item.amount===undefined?'›':'× '+item.amount;
        button.append(mark,label,amount);button.setAttribute('data-unavailable',String(item.enabled===false));
        // 战斗主指令：用玉章图标，按方向键摆成十字（2026-12-09）
        const medal={'攻击':0,'仙术':1,'合击':2,'其他':3}[item.text];
        if(current.kind==='battle-actions'&&medal!==undefined){button.dataset.icon=String(medal);const icon=document.createElement('span');icon.className='battle-medal';button.prepend(icon);}
        if(current.kind==='target'&&item.hp!==undefined){const health=document.createElement('span');health.className='target-health';health.textContent='体力 '+item.hp+' / '+item.maxHp;button.append(health);}
        if(item.enabled===false)button.setAttribute('aria-description','可查看详情，当前无法执行');
        if(item.bitmap!==undefined){
          const icon=document.createElement('canvas');icon.className='menu-item-icon';icon.width=96;icon.height=96;button.prepend(icon);
          void assets.preloadChunk('ball',item.bitmap).then(()=>{const ctx=icon.getContext('2d');ctx.scale(2,2);assets.draw(ctx,'ball',item.bitmap,0,0,0,48,48);}).catch(()=>{});
        }
        button.onclick=async()=>{const id=current?.id;await choose(item.index??i);if(current?.id===id&&['main','start','menu','confirm','battle-actions','target'].includes(current?.kind)&&current.selected===(item.index??i)&&item.enabled!==false&&!busy)await pulse('Enter');};list.append(button);
      });
    }
    for(const button of list.children){const selected=Number(button.dataset.index)===current.selected;button.classList.toggle('selected',selected);button.setAttribute('aria-current',String(selected));button.disabled=busy;}
    const focusKey=current.id+':'+current.selected;if(focusKey!==lastFocus){lastFocus=focusKey;list.querySelector('.selected')?.scrollIntoView({block:'nearest'});}
    const selected=items.find((item,i)=>(item.index??i)===current.selected);
    void showPreview(selected?.bitmap);
    root.querySelector('.menu-detail h3').textContent=selected?.text||'请选择';
    const descriptions={状态:'查看修行与身体状况，检视随身装备。',仙术:'选择仙术，调息疗伤。',物品:'整理行囊，使用物品或更换装备。',系统:'保存旅程、读取回忆，调整游戏设置。'};
    root.querySelector('.menu-description').textContent=selected?.description||descriptions[selected?.text]||((selected?.enabled===false)?'当前无法使用此项。':'选择后点击确认，继续旅程。');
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
  const update=event=>{current=event.detail??window.Module?.palMenuState??null;revision++;render();placeBattleMenu();};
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
  return {refresh:render,root,captureScene(packet){},dispose(){clearInterval(sceneTimer);removeEventListener('pal-menu-state',update);removeEventListener('keydown',rowNav,true);removeEventListener('keyup',rowNav,true);root.remove();}};
}
