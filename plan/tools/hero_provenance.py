"""Attach actual reference paths and SHA256 to this window's generation records."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];E=R/'plan/inventory/主角';H='resources/pal98-hd/';A=H+'actors/hero-2026-12-05/';B=H+'characters/bible/'
refs={
'mgo2-v2-draft1.json':[B+'李逍遥-v2.png'],
'mgo2-v3-generation.json':[A+'mgo-0002-v2-draft1.png'],
'mgo2-v4-draft1.json':[H+'actors/story-2026-12-04/mgo-0002-v1.png'],
'mgo2-v5-generation.json':[A+'mgo-0002-v4-draft1.png',A+'mgo-0003-v3.png'],
'mgo3-v2-draft1.json':[H+'actors/story-2026-12-04/mgo-0003-v1.png'],
'mgo3-v3-generation.json':[A+'mgo-0003-v2-draft1.png'],
'mgo7-v2-draft1.json':[H+'actors/story-2026-12-04/mgo-0007-v1.png'],
'mgo7-v3-generation.json':[A+'mgo-0007-v2-draft1.png',A+'mgo-0003-v3.png'],
'mgo361-v3-generation.json':['plan/inventory/主角/mgo361-edit-input.png','plan/inventory/主角/repair-original6x.png'],
'mgo365-v2-generation.json':['plan/inventory/主角/mgo365-edit-input.png','plan/inventory/主角/repair-original6x.png'],
'mgo400-v2-generation.json':['plan/inventory/主角/mgo400-edit-input.png','plan/inventory/主角/repair-original6x.png'],
'mgo208-v1-draft1.json':['plan/inventory/主角/mgo208-original6x.png',B+'李逍遥-v2.png'],
'mgo208-v2-generation.json':[A+'mgo-0208-v1-draft1.png'],
'mgo228-v1-draft1.json':['plan/inventory/主角/mgo228-original6x.png',B+'李逍遥-v2.png',B+'赵灵儿-v2.png'],
'mgo228-v2-generation.json':[A+'mgo-0228-v1-draft1.png'],
'mgo245-v1-generation.json':['plan/inventory/主角/mgo245-original6x.png',B+'林月如-costume245-v1.png'],
'mgo242-v1-generation.json':['plan/inventory/主角/mgo242-original6x.png',B+'李逍遥-v2.png'],
'mgo5-v1-generation.json':['plan/inventory/主角/mgo5-original6x.png',B+'阿奴-v3.png'],
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name,paths in refs.items():
 p=E/name
 if not p.exists():continue
 d=json.loads(p.read_text(encoding='utf-8-sig'));d.update(tool='builtin image_gen',requestedTransparentBackground=True,sourceReferences=paths,referenceSHA256={x:sha(R/x) for x in paths})
 prompt=d.get('prompt')
 if prompt and (R/prompt).exists():d['promptSHA256']=sha(R/prompt)
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Reference provenance recorded')
