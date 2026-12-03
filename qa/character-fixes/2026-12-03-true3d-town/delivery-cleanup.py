from pathlib import Path
p=Path('app/experiments/yuhang-3d-town/town.mjs');s=p.read_text(encoding='utf-8');a=s.index('const original=await');b=s.index('const groundVertexCount=',a)
s=s[:a]+'''// Only geometry positions are needed; the old reference-image colour sampler was obsolete.
let groundTiles=0;for(let row=80;row<232;row++)for(let col=8;col<61;col++){const sx=col*32+(row%2)*16,sy=row*8;if(sx<250||sy<640||sy>1856)continue;const[x,z]=world(sx,sy);quad([x-1,0,z],[x,0,z+1],[x+1,0,z],[x,0,z-1],[.3,.4,.2]);groundTiles++;}
'''+s[b:];p.write_text(s,encoding='utf-8')
p=Path('qa/character-fixes/2026-12-03-true3d-town/delivery-audit.py');s=p.read_text(encoding='utf-8').replace('p=Path(p)','p=hd/p');p.write_text(s,encoding='utf-8')
