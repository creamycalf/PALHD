/** Resolution-independent artwork and status composition. The native engine
 * owns menu values, selection, transactions and all gameplay state. */
export class HDUI {
  constructor(assets){this.assets=assets;}
  async load(){
    try{const r=await fetch('/resources/pal98-hd/ui/yuhang2/ink-menu-v2.png');if(r.ok)this.inkBackdrop=await createImageBitmap(await r.blob());}catch{}
    try{
      const response=await fetch('/resources/pal98-hd/ui/yuhang2/jade-menu-backdrop-v1.png');
      if(!response.ok)throw Error('Menu backdrop '+response.status);
      this.backdrop=await createImageBitmap(await response.blob());
    }catch(error){console.warn('UI artwork fallback:',error.message);}
    try{
      const response=await fetch('/resources/pal98-hd/ui/scene1/jade-cloud-panel-v1.png');
      if(!response.ok)throw Error('UI panel '+response.status);
      this.panel=await createImageBitmap(await response.blob());
    }catch(error){console.warn('UI artwork fallback:',error.message);}
    try{
      const response=await fetch('/resources/pal98-hd/ui/scene1/jade-battle-actions-v1.png');
      if(!response.ok)throw Error('Battle actions '+response.status);
      this.actions=await createImageBitmap(await response.blob());
    }catch(error){console.warn('UI artwork fallback:',error.message);}
    return this;
  }
  panelRect(ctx,w,h){
    if(!this.panel)return;
    const image=this.backdrop||this.panel,edge=this.backdrop?120:180,corner=Math.min(7,w/2,h/2);
    const xs=[0,edge,image.width-edge,image.width],ys=[0,edge,image.height-edge,image.height];
    const dx=[0,corner,w-corner,w],dy=[0,corner,h-corner,h];
    for(let row=0;row<3;row++)for(let col=0;col<3;col++){
      ctx.drawImage(image,xs[col],ys[row],xs[col+1]-xs[col],ys[row+1]-ys[row],
        dx[col],dy[row],dx[col+1]-dx[col],dy[row+1]-dy[row]);
    }
  }
  panelTile(ctx,row,col,w,h){
    if(!this.panel)return;
    // Nine-slice artwork stays in the native UI slots; only border strips
    // stretch, so small menus retain readable corners and a quiet center.
    const image=this.backdrop||this.panel,edge=this.backdrop?120:180;
    if(row===1||col===1){
      // Native box middles repeat once per sprite tile. Repeating a complete
      // engraved edge would create dozens of tiny ornaments and seams.
      ctx.drawImage(image,650,400,100,100,0,0,w,h);
      return;
    }
    const sx=col===0?0:col===2?image.width-edge:edge;
    const sy=row===0?0:row===2?image.height-edge:edge;
    const sw=col===1?image.width-edge*2:edge;
    const sh=row===1?image.height-edge*2:edge;
    ctx.drawImage(image,sx,sy,sw,sh,0,0,w,h);
  }
  get ink(){return !globalThis.document?.documentElement.classList.contains('menu-old');}   // 2026-12-17 水墨菜单开着时，画布里的框也用水墨
  inkBox(ctx,w,h,lines=true){   // 墨底，上金线、下淡金线，左侧朱砂竖条——与对话框、身法条同一套
    const g=ctx.createLinearGradient(0,0,w,h);g.addColorStop(0,'rgba(22,16,11,.94)');g.addColorStop(1,'rgba(10,7,5,.94)');ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
    if(!lines)return;
    ctx.fillStyle='rgba(240,192,112,.7)';ctx.fillRect(0,0,w,.6);ctx.fillStyle='rgba(240,192,112,.3)';ctx.fillRect(0,h-.6,w,.6);ctx.fillRect(0,0,.4,h);ctx.fillRect(w-.4,0,.4,h);
    ctx.fillStyle='#a8382a';ctx.fillRect(1.2,h*.2,1.3,h*.6);
  }
  draw(ctx,e){
    if(e.archive==='fbp'&&e.chunk===2)return this.startBackground(ctx,e);
    if(e.archive==='fbp'&&(e.chunk===0||e.chunk===1))return this.background(ctx,e);
    if(e.archive!=='data'||![9,12].includes(e.chunk))return false;
    const f=e.frame,w=e.width,h=e.height;
    ctx.save();ctx.translate(e.x,e.y);ctx.lineJoin='round';ctx.lineCap='round';
    const battleAction=e.chunk===9&&f>=40&&f<=43;
    if(e.mono){
      // The battle menu uses palette bank 0x10 for disabled actions.
      ctx.filter=battleAction&&e.color!==0x10?'saturate(.75) brightness(.78)':'grayscale(1) brightness(.55)';
    }
    else if(e.colorShift)ctx.filter=`brightness(${Math.max(0,1+e.colorShift/15)})`;
    const gold='#cfb77a',light='#efdfb1',jade='#1b3029';
    let handled=true;
    if(e.chunk===12){
      ctx.fillStyle='#f0d783';ctx.strokeStyle='#c19a43';ctx.lineWidth=.45;
      ctx.beginPath();
      if(f===0){ctx.moveTo(3,5);ctx.lineTo(13,5);ctx.lineTo(8,11);}
      else if(f===1){ctx.moveTo(8,12);ctx.bezierCurveTo(-1,7,3,1,8,5);ctx.bezierCurveTo(13,1,17,7,8,12);}
      else {ctx.moveTo(8,3);ctx.bezierCurveTo(4,8,5,12,8,12);ctx.bezierCurveTo(12,12,11,7,8,3);}
      ctx.closePath();ctx.fill();ctx.stroke();
    }else if(f<18){
      const index=f%9,row=Math.floor(index/3),col=index%3,style=Math.floor(f/9);
      const right=style===0&&col===2?23:w;
      if(!e.shadow&&this.ink){   // 九宫格框：整体墨底，外缘一条金线
        const g=ctx.createLinearGradient(0,0,0,h);g.addColorStop(0,'rgba(22,16,11,.94)');g.addColorStop(1,'rgba(10,7,5,.94)');ctx.fillStyle=g;ctx.fillRect(0,0,right,h);
        ctx.fillStyle=row===0?'rgba(240,192,112,.7)':'rgba(240,192,112,.3)';if(row===0)ctx.fillRect(0,0,right,.6);if(row===2)ctx.fillRect(0,h-.6,right,.6);
        ctx.fillStyle='rgba(240,192,112,.3)';if(col===0)ctx.fillRect(0,0,.4,h);if(col===2)ctx.fillRect(right-.4,0,.4,h);
        if(col===0&&row===1){ctx.fillStyle='#a8382a';ctx.fillRect(1.2,0,1.3,h);}
        ctx.restore();return true;}
      ctx.fillStyle=e.shadow?'#0008':jade;ctx.fillRect(0,0,right,h);
      if(!e.shadow){
        this.panelTile(ctx,row,col,right,h);
        ctx.strokeStyle=gold;ctx.lineWidth=.7;ctx.beginPath();
        if(row===0){ctx.moveTo(col===0?3:0,3);ctx.lineTo(col===2?right-3:right,3);}
        if(row===2){ctx.moveTo(col===0?3:0,h-3);ctx.lineTo(col===2?right-3:right,h-3);}
        if(col===0){ctx.moveTo(3,row===0?3:0);ctx.lineTo(3,row===2?h-3:h);}
        if(col===2){ctx.moveTo(right-3,row===0?3:0);ctx.lineTo(right-3,row===2?h-3:h);}
        ctx.stroke();
        if(row!==1&&col!==1){const x=col===0?7:right-7,y=row===0?7:h-7;ctx.fillStyle=gold;ctx.beginPath();ctx.moveTo(x,y-2);ctx.lineTo(x+2,y);ctx.lineTo(x,y+2);ctx.lineTo(x-2,y);ctx.closePath();ctx.fill();}
      }
    }else if(f===18||f===70||f>=44&&f<=46){
      const singleLine=f>=44&&f<=46;
      if(!e.shadow&&this.ink&&(f===18||f===70)){this.inkBox(ctx,w,h);ctx.restore();return true;}   // 战斗状态框等
      ctx.fillStyle=e.shadow?'#0008':singleLine?'#bac2a9':jade;ctx.fillRect(0,0,w,h);
      if(!e.shadow){ctx.strokeStyle=gold;ctx.lineWidth=.7;
        if(f===18||f===70){this.panelRect(ctx,w,h);ctx.strokeRect(.7,.7,w-1.4,h-1.4);ctx.strokeStyle='#758267';ctx.lineWidth=.3;ctx.strokeRect(2,2,w-4,h-4);}
        else{ctx.beginPath();ctx.moveTo(0,2);ctx.lineTo(w,2);ctx.moveTo(0,h-2);ctx.lineTo(w,h-2);if(f!==45){const x=f===44?2:w-2;ctx.moveTo(x,2);ctx.lineTo(x,h-2);}ctx.stroke();}
      }
    }else if(f>=19&&f<=39||f>=56&&f<=65){
      const digit=f===39?'/':String(f>=56?f-56:f>=29?f-29:f-19);
      ctx.font='700 8px PALHDSerif';ctx.textBaseline='alphabetic';ctx.textAlign='center';
      let ink=f>=56?(this.ink?'#c9a870':'#7fd8b6'):f>=29&&f<39?'#99c4ff':light;
      // Cash/current-quantity labels are black in the original engine, so
      // their single-line panels remain pale; adapt numerals to that panel.
      const transform=ctx.getTransform(),point=new DOMPoint(w/2,h/2).matrixTransform(transform);
      const pixel=ctx.getImageData(Math.max(0,Math.min(ctx.canvas.width-1,point.x)),Math.max(0,Math.min(ctx.canvas.height-1,point.y)),1,1).data;
      if(pixel[0]*.2126+pixel[1]*.7152+pixel[2]*.0722>140)ink='#413d2b';
      ctx.fillStyle=e.ink??(e.shadow?'#0009':ink);
      ctx.fillText(digit,w/2,7.2,w-.3);
    }else if(battleAction&&this.actions){
      const rects=[[20,17,598,586],[636,18,598,585],[20,640,598,584],[636,640,598,584]];
      const rect=rects[f-40],size=Math.min(w,h)-1;
      ctx.drawImage(this.actions,...rect,(w-size)/2,(h-size)/2,size,size);
    }else if(battleAction){
      ctx.translate(w/2,h/2);ctx.strokeStyle=gold;ctx.fillStyle=jade;ctx.lineWidth=.7;
      ctx.beginPath();for(let i=0;i<8;i++){const a=Math.PI/8+i*Math.PI/4,x=Math.cos(a)*14,y=Math.sin(a)*14;ctx[i?'lineTo':'moveTo'](x,y);}ctx.closePath();ctx.fill();ctx.stroke();
      ctx.beginPath();ctx.arc(0,0,11,0,Math.PI*2);ctx.stroke();ctx.fillStyle=light;ctx.strokeStyle=light;ctx.lineWidth=1.2;
      if(f===40){ctx.rotate(Math.PI/4);ctx.beginPath();ctx.moveTo(0,-8);ctx.lineTo(2,-4);ctx.lineTo(1,4);ctx.lineTo(-1,4);ctx.lineTo(-2,-4);ctx.closePath();ctx.fill();ctx.beginPath();ctx.moveTo(-4,4);ctx.lineTo(4,4);ctx.moveTo(0,4);ctx.lineTo(0,8);ctx.stroke();}
      else if(f===41){ctx.beginPath();ctx.arc(0,0,8,-Math.PI/2,Math.PI/2);ctx.arc(0,4,4,Math.PI/2,-Math.PI/2,true);ctx.arc(0,-4,4,Math.PI/2,-Math.PI/2);ctx.fill();ctx.fillStyle=jade;ctx.beginPath();ctx.arc(0,-4,1.2,0,Math.PI*2);ctx.fill();ctx.fillStyle=light;ctx.beginPath();ctx.arc(0,4,1.2,0,Math.PI*2);ctx.fill();}
      else if(f===42){ctx.beginPath();ctx.moveTo(-7,6);ctx.lineTo(4,-7);ctx.lineTo(6,-8);ctx.lineTo(6,-5);ctx.lineTo(-5,8);ctx.moveTo(7,6);ctx.lineTo(-4,-7);ctx.lineTo(-6,-8);ctx.lineTo(-6,-5);ctx.lineTo(5,8);ctx.stroke();}
      else{ctx.strokeRect(-6,-5,12,11);ctx.beginPath();ctx.moveTo(-6,-1);ctx.lineTo(6,-1);ctx.moveTo(-3,-5);ctx.lineTo(-3,-8);ctx.lineTo(3,-8);ctx.lineTo(3,-5);ctx.stroke();ctx.fillRect(-1,-2,2,3);}
    }else if(f===47||f>=66&&f<=69){
      ctx.fillStyle=e.shadow?'#0009':f===66||f===68?'#e2a179':light;ctx.beginPath();
      if(f===47){ctx.moveTo(0,h*.4);ctx.lineTo(w*.65,h*.4);ctx.lineTo(w*.65,0);ctx.lineTo(w,h/2);ctx.lineTo(w*.65,h);ctx.lineTo(w*.65,h*.6);ctx.lineTo(0,h*.6);}
      else if(f<=67){ctx.moveTo(w/2,0);ctx.lineTo(w,h);ctx.lineTo(0,h);}
      else {ctx.moveTo(0,0);ctx.lineTo(w,0);ctx.lineTo(w/2,h);}
      ctx.closePath();ctx.fill();
    }else if(f>=53&&f<=55){ctx.fillStyle=light;ctx.beginPath();ctx.ellipse(w/2,h/2,w/2,h/2,0,0,Math.PI*2);ctx.fill();}
    else handled=false;
    ctx.restore();return handled;
  }
  startBackground(ctx,e){
    ctx.save();ctx.translate(e.x,e.y);
    this.background(ctx,{x:0,y:0,chunk:2});
    ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle='#e6d19c';
    ctx.font='600 24px PALHDSerif';ctx.fillText('仙剑奇侠传',160,49);
    ctx.fillStyle='#a2b7a0';ctx.font='8px PALHDSerif';ctx.fillText('故人依旧 · 山河新绘',160,72);
    ctx.save();ctx.translate(115,89);this.panelRect(ctx,90,46);ctx.restore();
    ctx.font='7px PALHDSerif';ctx.fillStyle='#bcc5ae';ctx.fillText('↑ ↓ 选择    确认 · 回车    返回 · Esc',160,165);
    ctx.restore();return true;
  }
  composeStatus(ctx,packet,paint){
    // Recompose only a complete native status-page draw. No inferred game
    // values, selection writes or input changes; exit uses native saved blits.
    const start=packet.events.findLastIndex(e=>e.surface===packet.screen&&e.archive==='fbp'&&e.chunk===0);
    if(start<0)return;
    const events=packet.events.slice(start+1).filter(e=>e.surface===packet.screen&&['rle','glyph'].includes(e.op));
    if(!events.some(e=>e.archive==='rgm'))return;
    ctx.save();
    ctx.fillStyle='#f1ead8';ctx.fillRect(0,0,320,200);if(this.inkBackdrop)ctx.drawImage(this.inkBackdrop,0,0,320,200);
    const panel=(x,y,w,h)=>{ctx.fillStyle='#fffdf3a6';ctx.fillRect(x,y,w,h);ctx.strokeStyle='#607c6555';ctx.lineWidth=.35;ctx.strokeRect(x,y,w,h);};
    panel(10,36,91,146);
    ctx.fillStyle='#223d35';ctx.font='600 12px PALHDSerif';ctx.textAlign='left';ctx.fillText('人物',15,23);
    ctx.strokeStyle='#567d6855';ctx.beginPath();ctx.moveTo(15,29);ctx.lineTo(305,29);ctx.stroke();
    ctx.font='6px PALHDSerif';ctx.fillStyle='#4c6558';ctx.fillText('← → 切换人物    返回 · Esc',113,190);
    const slots=[[219,29],[267,29],[219,81],[267,81],[219,133],[267,133]];
    const original=[[190,0],[248,40],[252,102],[202,134],[142,142],[82,126]];
    const nameY=[38,78,140,172,180,164],names=['头戴','披挂','身穿','手持','脚穿','配戴'];
    slots.forEach(([x,y],i)=>{panel(x,y+8,43,43);ctx.fillStyle='#587363';ctx.font='5px PALHDSerif';ctx.fillText(names[i],x+4,y+15);});
    const drawAt=(e,x,y,s=1)=>{ctx.save();ctx.translate(x,y);ctx.scale(s,s);ctx.translate(-e.x,-e.y);paint({...e,ink:e.archive==='rgm'||e.archive==='ball'?undefined:'#29453b'});ctx.restore();};
    for(const e of events){
      if(e.shadow||(e.op==='glyph'&&e.color===0))continue;
      if(e.archive==='rgm'){drawAt(e,105,48,1.32);continue;}
      if(e.archive==='ball'){
        const i=original.findIndex(([x,y])=>Math.abs(e.x-x)<6&&Math.abs(e.y-y)<6);
        if(i>=0)drawAt(e,slots[i][0]+9,slots[i][1]+15,.5);
        continue;
      }
      if(e.x<85){drawAt(e,16+(e.x-6)*.9,43+(e.y-6)*.72,.67);continue;}
      if(e.op==='glyph'&&e.y===8){drawAt(e,116+(e.x-110)*.65,12,.65);continue;}
      if(e.op==='glyph'){
        const i=nameY.indexOf(e.y);
        if(i>=0){const row=events.filter(a=>a.op==='glyph'&&a.y===e.y&&a.color!==0);const left=Math.min(...row.map(a=>a.x));drawAt(e,slots[i][0]+4+(e.x-left)*.4,slots[i][1]+40,.4);}
        else if(e.x>=185&&e.y>=58&&(e.y-58)%18===0){const row=(e.y-58)/18;drawAt(e,110+(row%2)*49+(e.x-185)*.48,150+Math.floor(row/2)*7,.45);}
      }
    }
    ctx.restore();
  }
  background(ctx,e){
    ctx.save();ctx.translate(e.x,e.y);
    const wash=ctx.createLinearGradient(0,0,320,200);
    wash.addColorStop(0,'#203c32');wash.addColorStop(.55,'#152b25');wash.addColorStop(1,'#0e211d');
    ctx.fillStyle=wash;ctx.fillRect(0,0,320,200);
    if(this.backdrop||this.panel)ctx.drawImage(this.backdrop||this.panel,0,0,320,200);
    ctx.strokeStyle='#b5a16c';ctx.lineWidth=.6;ctx.strokeRect(3.5,3.5,313,193);
    // Subtle ink-water lines in otherwise empty margins, leaving every native
    // label, portrait and equipment slot at its original coordinate.
    ctx.strokeStyle='#819d7920';ctx.lineWidth=.35;
    for(let row=0;row<7;row++){ctx.beginPath();ctx.moveTo(85,155+row*5);ctx.bezierCurveTo(150,130+row*5,230,200+row*2,314,167+row*4);ctx.stroke();}
    const box=(x,y,w,h)=>{
      const fill=ctx.createLinearGradient(x,y,x+w,y+h);fill.addColorStop(0,'#304c3c');fill.addColorStop(.5,'#142f28');fill.addColorStop(1,'#081e1a');
      ctx.fillStyle=fill;ctx.fillRect(x,y,w,h);ctx.strokeStyle='#c7ae70';ctx.lineWidth=.5;ctx.strokeRect(x+.5,y+.5,w-1,h-1);ctx.strokeStyle='#8ca18077';ctx.strokeRect(x+2,y+2,w-4,h-4);
      for(const [cx,cy] of [[x+3,y+3],[x+w-3,y+3],[x+3,y+h-3],[x+w-3,y+h-3]]){
        ctx.fillStyle='#ddca8d';ctx.beginPath();ctx.moveTo(cx,cy-1);ctx.lineTo(cx+1,cy);ctx.lineTo(cx,cy+1);ctx.lineTo(cx-1,cy);ctx.closePath();ctx.fill();
      }
    };
    if(e.chunk===0){
      for(const [x,y] of [[193,3],[251,43],[255,105],[205,137],[145,145],[85,129]])box(x,y,49,49);
    }else if(e.chunk===1){
      box(12,12,60,60);
      ctx.fillStyle='#e3d4a9';ctx.font='600 16px PALHDSerif';ctx.textBaseline='top';
      ['头戴','披挂','身穿','手持','脚穿','配带'].forEach((s,i)=>ctx.fillText(s,92,11+i*22,32));
      ['武术','灵力','防御','身法','吉运'].forEach((s,i)=>ctx.fillText(s,226,10+i*22,32));
    }
    ctx.restore();return true;
  }
}
