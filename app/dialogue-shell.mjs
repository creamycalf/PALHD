import {LEGACY_GLYPHS} from './engine/font.mjs';

/** Presentation of the characters drawn by PAL; native code owns all pacing. */
export function createDialogueShell({assets,sendKey,getMode}) {
  const root=document.createElement('section');root.id='dialogue-shell';root.hidden=true;root.setAttribute('aria-label','剧情对白');
  const portrait=document.createElement('canvas');portrait.width=312;portrait.height=364;portrait.className='dialogue-portrait';
  const content=document.createElement('div');content.className='dialogue-content';
  const name=document.createElement('h2'),text=document.createElement('div');text.className='dialogue-lines';
  const next=document.createElement('button');next.type='button';next.className='dialogue-next';next.textContent='继续';next.setAttribute('aria-label','确认或加快对白');
  content.append(name,text,next);root.append(portrait,content);document.querySelector('#stage').append(root);
  let current=null,avatar=-1,request=0,pressing=false;
  const enabled=()=>getMode()==='hd';
  next.onclick=async()=>{if(pressing||root.hidden)return;pressing=true;sendKey('Enter',true);try{await new Promise(r=>setTimeout(r,85));}finally{sendKey('Enter',false);pressing=false;}};
  function refresh(){
    root.hidden=!enabled()||!current?.active||(!current.name&&!current.lines?.some(row=>row.length));
    if(root.hidden)return;
    name.textContent=current.name||'';name.hidden=!current.name;
    text.replaceChildren();
    const rows=current.location===1?(current.lines||[]):[(current.lines||[]).flat()];
    for(const row of rows){
      const line=document.createElement('p');
      for(const token of row){const char=document.createElement('span');char.textContent=LEGACY_GLYPHS.get(token.code)??String.fromCodePoint(token.code);char.dataset.color=String(token.color);line.append(char);}
      text.append(line);
    }
    const chunk=current.avatar;portrait.hidden=!(chunk>0);root.classList.toggle('without-portrait',!(chunk>0));
    if(chunk>0&&avatar!==chunk){avatar=chunk;const id=++request;const ctx=portrait.getContext('2d');ctx.clearRect(0,0,312,364);
      void assets.preloadChunk('rgm',chunk).then(()=>{if(id!==request)return;ctx.save();ctx.scale(4,4);assets.draw(ctx,'rgm',chunk,0,0,0,78,91);ctx.restore();});
    }
    root.dataset.avatar=String(chunk);root.dataset.serial=String(current.serial);
  }
  addEventListener('pal-dialogue-state',e=>{current=e.detail;refresh();});
  return {enabled,refresh,root};
}
