from pathlib import Path
import sys
p=Path(__file__).with_name('named_registration.py');s=p.read_text(encoding='utf-8');start=s.index('policies=');end=s.index('\nn=int(',start)
s=s[:start]+"policies={460:{0:'scale-foot',1:'scale-foot'},470:{2:'scale-foot',6:'scale-foot',10:'scale-foot',14:'scale-foot'},623:{i:'scale-foot' for i in range(4)},624:{i:('scale-foot' if i in [2,4] else 'foot') for i in range(8)}}"+s[end:]
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
