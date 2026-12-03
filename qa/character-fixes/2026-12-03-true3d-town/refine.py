from pathlib import Path
p=Path('app/experiments/yuhang-3d-town/town.mjs');s=p.read_text(encoding='utf-8')
s=s.replace('verts.push(...p,...n,...col);','verts.push(...p,...n,...(typeof col==="function"?col(p):col));')
s=s.replace('let groundTiles=0;', '''function groundColor(p){const sx=16*(p[0]-p[2]+70)+16,sy=8*(p[0]+p[2]+150)+32;let green=0;for(let dy=-24;dy<=24;dy+=12)for(let dx=-24;dx<=24;dx+=12){const i=(Math.min(2111,Math.max(0,Math.round(sy+dy)))*2080+Math.min(2079,Math.max(0,Math.round(sx+dx))))*4;green+=pix[i+1]>pix[i]*1.03&&pix[i+1]>pix[i+2]*1.08?1:0;}const a=green/25;return [.49*(1-a)+.28*a,.47*(1-a)+.37*a,.35*(1-a)+.19*a];}
let groundTiles=0;''')
s=s.replace('[x,0,z-1],color);groundTiles++','[x,0,z-1],groundColor);groundTiles++')
s=s.replace("ac.clearRect(0,0,128,256);assets.draw(ac,'mgo',2,dir*3+(keys.size?(phase%2?1:2):0),0,0,128,256);", "ac.setTransform(1,0,0,1,0,0);ac.clearRect(0,0,128,256);ac.setTransform(5.12,0,0,5.12,7.68,0);assets.draw(ac,'mgo',2,dir*3+(keys.size?(phase%2?1:2):0),0,0,22,50);")
s=s.replace('w=.9,h=2.8','w=.7,h=2.8')
p.write_text(s,encoding='utf-8')
