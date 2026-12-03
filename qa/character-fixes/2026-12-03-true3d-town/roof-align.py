from pathlib import Path
p=Path('app/experiments/yuhang-3d-town/town.mjs');s=p.read_text(encoding='utf-8');a=s.index('const ridge1=');b=s.index('houses.push',a)
s=s[:a]+'''const roofPoint=(x,y,h)=>innVertex([x,y+h*19.5959179423],h);
const FL=roofPoint(175,185,lift),FR=roofPoint(420,300,lift),BL=roofPoint(335,120,lift),BR=roofPoint(550,230,lift),R1=roofPoint(245,115,lift+2.4),R2=roofPoint(465,225,lift+2.4);
quad(FL,FR,R2,R1,rgb('777b6c'));quad(R1,R2,BR,BL,rgb('686c5f'));tri(FR,BR,R2,rgb('866143'));tri(FL,R1,BL,rgb('866143'));
'''+s[b:]
p.write_text(s,encoding='utf-8')
