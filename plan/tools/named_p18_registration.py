from pathlib import Path
p=Path(__file__).with_name('named_registration.py');s=p.read_text(encoding='utf-8');start=s.index('policies=');end=s.index('\nn=int(',start)
s=s[:start]+"policies={625:{i:'scale-foot' for i in [2,3,4,5]},491:{6:'foot'}}"+s[end:]
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
