from pathlib import Path
p=Path(__file__).with_name('freeze_m103.py')
s=p.read_text(encoding='utf-8').replace('plan/inventory/M1-03/freeze-check.json','plan/inventory/主角/P01-freeze-check.json').replace("'coreTests':{'pass':5,'fail':0},",'')
exec(compile(s,str(p),'exec'),{'__file__':str(p)})
