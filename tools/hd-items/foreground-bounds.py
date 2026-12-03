"""Register shadow-free redraws in original foreground bounds; never edit PNG pixels."""
from pathlib import Path
import json
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
path=ROOT/'resources/pal98-hd/items/manifest.json'
m=json.loads(path.read_text('utf8'))
catalog=json.loads((ROOT/'resources/pal98-catalog/ball/manifest.json').read_text('utf8'))
# Exact palette colors of original flat cast shadows, verified on enlarged source.
colors={6:[[108,100,76],[116,112,84],[128,124,96]],8:[[112,92,64]],11:[[108,100,76],[116,112,84],[128,124,96],[96,88,64]],12:[[140,112,72]],13:[[160,148,120],[84,76,56],[96,88,64],[108,100,76],[116,112,84],[128,124,96]],22:[[108,100,76],[116,112,84],[96,88,64]],24:[[124,108,76]],244:[[108,100,76],[116,112,84],[96,88,64]]}
colors.update({14:[[108,100,76]],15:[[128,124,96],[116,112,84]],21:[[112,92,64]],25:[[124,108,76]],26:[[108,100,76]],28:[[116,112,84],[108,100,76]],29:[[124,108,76]],30:[[108,100,76]],31:[[108,100,76]],33:[[116,112,84]],34:[[116,112,84],[128,124,96]],36:[[112,92,64]],37:[[88,68,44]],42:[[124,108,76]],46:[[124,108,76]],50:[[152,148,124]],51:[[112,92,64]],52:[[108,100,76],[136,120,88]],53:[[176,164,136],[160,148,120]],62:[[152,148,124],[164,160,144]],67:[[164,160,144],[152,148,124]]})
colors.update({80:[[124,108,76]],96:[[124,108,76]],98:[[136,120,88],[124,108,76]],99:[[160,148,120],[152,148,124],[108,100,76],[116,112,84],[128,124,96]],100:[[124,108,76]],101:[[136,120,88]],102:[[136,120,88]]})
colors.update({103:[[124,108,76]],104:[[152,148,124],[160,148,120]],105:[[124,108,76],[136,120,88]],106:[[124,108,76]]})
colors.update({108:[[160,148,120],[116,112,84],[176,164,136]],109:[[124,108,76]],110:[[136,120,88]]})
colors.update({111:[[116,112,84]],114:[[128,124,96]]})
colors.update({115:[[124,108,76]],117:[[136,120,88]],118:[[124,108,76]]})
colors.update({119:[[136,120,88],[116,112,84],[112,92,64],[88,68,44]],120:[[116,112,84],[108,100,76]],121:[[124,108,76]],122:[[108,100,76]],123:[[164,160,144],[152,148,124],[108,100,76],[124,108,76]],124:[[136,120,88]]})
colors.update({126:[[136,120,88]],127:[[128,124,96],[136,120,88]],128:[[124,108,76],[136,120,88]],129:[[116,112,84]],130:[[124,108,76],[152,148,124],[128,124,96]]})
colors.update({131:[[136,120,88]],132:[[136,120,88]],133:[[124,108,76]]})
colors.update({134:[[128,124,96]],135:[[124,108,76]],137:[[116,112,84],[108,100,76]],138:[[128,124,96]]})
colors.update({141:[[116,112,84]],143:[[128,124,96],[116,112,84]],144:[[128,124,96],[116,112,84],[108,100,76]]})
colors.update({147:[[116,112,84]],148:[[168,144,108]]})
colors.update({149:[[128,124,96]]})
colors.update({151:[[124,108,76],[136,120,88]],153:[[152,148,124],[116,112,84]],154:[[116,112,84],[128,124,96]]})
colors.update({157:[[116,112,84]]})
colors.update({160:[[136,136,136]]})
colors.update({163:[[152,148,124],[164,160,144]]})
colors.update({166:[[132,160,168],[120,148,156],[108,100,76]],167:[[112,92,64],[136,120,88]]})
colors[167].append([124,108,76])
colors.update({172:[[88,68,44]],174:[[124,108,76]]})
colors.update({175:[[124,108,76]],179:[[136,120,88]],180:[[136,120,88]]})
colors[175].append([136,120,88])
colors.update({196:[[136,120,88]]})
colors.update({201:[[128,124,96],[136,120,88],[116,112,84]]})
colors.update({212:[[116,112,84],[128,124,96]]})
colors.update({222:[[124,108,76],[136,120,88],[112,92,64]]})
colors.update({227:[[116,112,84],[128,124,96]]})
colors.update({233:[[84,76,56],[108,100,76],[72,64,44]]})
colors.update({235:[[116,112,84],[128,124,96]]})
colors.update({242:[[72,72,72],[88,88,88],[104,104,104]]})
evidence=[]
for group in catalog['assets']:
 n=group['chunk']
 if n not in colors:continue
 frame=group['frames'][0];key=frame['id']
 if key not in m['assets']:continue
 im=Image.open(ROOT/'resources/pal98-catalog'/group['atlas']).convert('RGBA')
 x,y,w,h=frame['rect'];im=im.crop((x,y,x+w,y+h))
 points=[(i%w,i//w) for i,p in enumerate(im.get_flattened_data()) if p[3] and list(p[:3]) not in colors[n]]
 l=min(p[0] for p in points);t=min(p[1] for p in points)
 r=max(p[0] for p in points)+1;b=max(p[1] for p in points)+1
 bounds=[l,t,r-l,b-t]
 old=m['assets'][key]['spriteBounds'];m['assets'][key]['spriteBounds']=bounds
 evidence.append({'id':key,'sourceSHA256':group['sourceSHA256'],'excludedShadowRGB':colors[n],'foregroundBounds':bounds,'previousBounds':old,'reason':'Generated image omits original flat cast shadow; preserve foreground size and position.'})
# Explicit source-pixel regions for damaged source chunks. PNG atlas has 4px padding.
regions={112:[11,22,31,16],116:[24,26,7,4],150:[13,13,23,23],173:[18,9,13,13],186:[13,0,19,47],195:[18,22,14,9],201:[11,15,25,14],202:[9,10,15,21]}
for n,bounds in regions.items():
 key=f'ball:{n}:0'
 if key not in m['assets']:continue
 group=next(g for g in catalog['assets'] if g['chunk']==n)
 m['assets'][key]['spriteBounds']=bounds
 evidence.append({'id':key,'sourceSHA256':group['sourceSHA256'],'foregroundBounds':bounds,'reason':'Visually verified original object region excludes disconnected damaged edge residue; source data, logical frame and anchor unchanged.'})
m['foregroundRegistration']=evidence
path.write_text(json.dumps(m,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(evidence))
