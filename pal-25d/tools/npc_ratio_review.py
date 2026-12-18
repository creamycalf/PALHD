"""路人比例复核页（2026-12-07，用户：路人整体不改，只把头身比偏差大的 27 组排对比表，圈出别扭的才重画）。
设计 pal-25d/docs/DESIGN_路人比例复核页_2026-12-07.md。只读素材。
用法：py -3 pal-25d/tools/npc_ratio_review.py  → pal-25d/qa/review-npc27-2026-12-07.html（经 serve.mjs 4190 端口打开）
选择存进 plan/review/decisions-2026-12-07.json（和总审图页同一个文件，键名 npc-mgoN，页面先读再合并保存）。"""
import json, sys, html
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import check_sprites as CS
ROOT = CS.ROOT
OUT = ROOT / 'pal-25d/qa/review-npc27-img'
PAGE = ROOT / 'pal-25d/qa/review-npc27-2026-12-07.html'
REF = 2                                            # 李逍遥 mgo2 做身高参照
K = 4                                              # 游戏逻辑像素 → 页面像素


def crop_alpha(arr):
    m = arr[..., 3] > 40; ys, xs = np.where(m)
    return Image.fromarray(arr).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def main():
    hr = json.loads((ROOT / 'pal-25d/data/head-ratio.json').read_text(encoding='utf-8'))['rows']
    q = json.loads((ROOT / 'plan/queue/C2-sprites.json').read_text(encoding='utf-8-sig'))
    cat = {u['target'].get('mgo'): u.get('category') for u in q if isinstance(u.get('target'), dict)}
    name = {u['target'].get('mgo'): u['target'].get('name', '') for u in q if isinstance(u.get('target'), dict)}
    sel = sorted([r for r in hr if cat.get(r['mgo']) in ('npc-plain', None) and (r['hd'] < 2.1 or r['hd'] > 3.3)], key=lambda r: r['hd'])
    assets = CS.load_assets(); orig = CS.load_orig('mgo'); OUT.mkdir(parents=True, exist_ok=True)

    def hd(n):
        a = assets[f'mgo:{n}:0']; big = np.array(CS.hd_frame(a)); return crop_alpha(big)   # hd_frame：放大 CS.SC 倍的逻辑画布

    def og(n):
        atlas, fr = orig[n]; o = {x['frame']: x for x in fr}[0]; x, y, w, h = o['rect']
        return crop_alpha(np.array(CS.image(CS.CAT / atlas).crop((x, y, x + w, y + h))))

    ref = hd(REF); s = K / CS.SC
    ref = ref.resize((round(ref.width * s), round(ref.height * s)), Image.LANCZOS)
    cards = []
    for r in sel:
        n = r['mgo']
        try: h, o = hd(n), og(n)
        except Exception as e: print('跳过', n, e); continue
        o2 = o.resize((o.width * K, o.height * K), Image.NEAREST)
        h2 = h.resize((round(h.width * s), round(h.height * s)), Image.LANCZOS)
        W = ref.width + h2.width + 24; H = max(ref.height, h2.height)
        pair = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pair.alpha_composite(ref, (0, H - ref.height)); pair.alpha_composite(h2, (ref.width + 24, H - h2.height))
        for tag, im in (('orig', o2), ('hd', h2), ('pair', pair)): im.save(OUT / f'mgo{n}-{tag}.png')
        cards.append(dict(n=n, name=name.get(n) or '', hd=r['hd'], orig=r['orig'], kind='头偏大' if r['hd'] < 2.1 else '头偏小'))
    data = json.dumps(cards, ensure_ascii=False)
    PAGE.write_text(TEMPLATE.replace('__DATA__', data).replace('__N__', str(len(cards))), encoding='utf-8')
    print(f'{len(cards)} 组 → {PAGE.relative_to(ROOT)}')


TEMPLATE = r'''<!doctype html><html lang="zh"><meta charset="utf-8"><title>路人比例复核 __N__ 组</title>
<style>body{background:#1d1f24;color:#e6e6e6;font:15px/1.6 system-ui,"Microsoft YaHei";margin:20px}h1{font-size:20px}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:14px}.c{background:#2a2d34;border-radius:8px;padding:12px;border:2px solid transparent}
.c.redo{border-color:#e0703a}.c.keep{border-color:#4caf7a}.row{display:flex;gap:14px;align-items:flex-end;background:#3a3f48;border-radius:6px;padding:8px;overflow-x:auto}
.row figure{margin:0;text-align:center}.row img{display:block;image-rendering:auto}.row .o{image-rendering:pixelated}figcaption{font-size:12px;color:#aab}
button{font:inherit;padding:4px 14px;margin-right:6px;border-radius:5px;border:1px solid #666;background:#3a3d45;color:#eee;cursor:pointer}
button.on{background:#e0703a;border-color:#e0703a}button.k.on{background:#4caf7a;border-color:#4caf7a}input{width:60%;font:inherit;background:#1d1f24;color:#eee;border:1px solid #555;border-radius:4px;padding:3px 6px}
#st{position:fixed;right:16px;top:12px;background:#333;padding:4px 10px;border-radius:5px}</style>
<h1>路人比例复核（__N__ 组）</h1>
<p>这些是路人里头身比和主角差得最多的组（自动量，有误差；小孩、老人本来就不同）。每组：<b>原版</b>放大 ｜ <b>现在游戏用的高清</b> ｜ <b>和李逍遥站在一起</b>（游戏里同一比例）。看着别扭的点“重画”，没问题的点“不改”，可以写备注。选完自动保存。</p>
<div id="st">未保存</div><div class="g" id="g"></div>
<script>
const D=__DATA__,FILE='decisions-2026-12-07';let S={items:{}};
const st=document.getElementById('st');
async function load(){try{S=await (await fetch('/decision?file='+FILE)).json();S.items=S.items||{};}catch(e){}render();}
async function save(){st.textContent='保存中…';try{const cur=await (await fetch('/decision?file='+FILE)).json();const items=Object.assign(cur.items||{},Object.fromEntries(Object.entries(S.items).filter(([k])=>k.startsWith('npc-'))));
 const r=await fetch('/decision?file='+FILE,{method:'POST',body:JSON.stringify({items})});st.textContent=r.ok?'已保存 '+new Date().toLocaleTimeString():'保存失败';}catch(e){st.textContent='保存失败';}}
function set(n,choice,note){const k='npc-mgo'+n,c=D.find(x=>x.n===n);const it=S.items[k]||{};if(choice!==undefined)it.choice=it.choice===choice?'':choice;if(note!==undefined)it.note=note;
 it.label='路人比例 mgo'+n+' '+(c.name||'');it.at=new Date().toISOString();S.items[k]=it;render();save();}
function render(){const g=document.getElementById('g');g.innerHTML='';for(const c of D){const it=S.items['npc-mgo'+c.n]||{};const d=document.createElement('div');d.className='c '+(it.choice||'');
 d.innerHTML=`<b>mgo${c.n}</b> ${c.name} <span style="color:#fc8">${c.kind}</span>（高清 1:${c.hd}，原版 1:${c.orig}）
 <div class="row"><figure><img class="o" src="review-npc27-img/mgo${c.n}-orig.png"><figcaption>原版</figcaption></figure>
 <figure><img src="review-npc27-img/mgo${c.n}-hd.png"><figcaption>现在的高清</figcaption></figure>
 <figure><img src="review-npc27-img/mgo${c.n}-pair.png"><figcaption>左：李逍遥　右：这个人</figcaption></figure></div>
 <p><button class="${it.choice==='redo'?'on':''}">重画</button><button class="k ${it.choice==='keep'?'on':''}">不改</button> <input placeholder="备注（可不写）" value="${(it.note||'').replace(/"/g,'&quot;')}"></p>`;
 const [b1,b2]=d.querySelectorAll('button');b1.onclick=()=>set(c.n,'redo');b2.onclick=()=>set(c.n,'keep');d.querySelector('input').onchange=e=>set(c.n,undefined,e.target.value);g.appendChild(d);}}
load();
</script></html>'''

if __name__ == '__main__':
    main()
