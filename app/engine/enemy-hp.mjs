/** 敌人血量显示（2026-12-16，Claude）。用户："战斗系统那看看能否加一个敌人的血量展示"。
 * 设计 pal-25d/docs/DESIGN_敌人血量显示_2026-12-16.md。只读引擎导出的 enemies[{hp,maxHp,x,y,name}] 和 battle.boss，
 * 画在高清输出画面最上层，不改任何规则。普通敌人：脚下小血条，数字在右边；Boss：左上角大血条 + 名字。
 * 位置避让（用户 2026-12-16：别和新版战斗系统互相挡）：右上角是身法条，上方正中是仙术名和提示，敌人头顶是原版飘出的伤害数字，
 * 我方头顶是指令面板，底部是我方状态框。所以 Boss 条放左上角，小条放脚下、数字放条右边。
 * 掉血时白色残影慢慢缩回。开关：localStorage pal-enemy-hp=0 或网址 ?enemyhp=0 关闭。 */
const READ_MS = 50;
export function enemyHpEnabled(){
  if (/[?&]enemyhp=0(&|$)/.test(globalThis.location?.search ?? '')) return false;
  try { return localStorage.getItem('pal-enemy-hp') !== '0'; } catch { return true; }
}
// 对话显示中（战斗里的剧情对白）：血条、身法条都不画（用户 2026-12-16：看着乱）
export const dialogueOpen=()=>{const d=globalThis.document?.getElementById('dialogue-shell');return !!d&&!d.hidden;};
export class EnemyHP {
  constructor(presenter) { this.p = presenter; this.last = 0; this.state = null; this.view = new Map(); this.on = enemyHpEnabled(); }
  setEnabled(v) { this.on = !!v; try { localStorage.setItem('pal-enemy-hp', v ? '1' : '0'); } catch {} }
  read() {
    const now = performance.now(), M = globalThis.Module;
    if (now - this.last < READ_MS) return this.state;
    this.last = now;
    try { M?._PAL_HD_ReadState?.(); } catch { return this.state = null; }
    const s = M?.palNativeState;
    this.state = s?.inBattle ? s : null;
    if (!this.state) this.view.clear();
    return this.state;
  }
  // 头顶高度：演出层记下的敌人图（脚底+高度），离引擎站位最近的那个；找不到按 40
  height(x, y) {
    const list = [...(this.p.fx?.enemies ?? []), ...(this.p.fx?.prevEnemies ?? [])];
    let best = null, bd = 1e9;
    for (const [fx, fy, h] of list) { const d = Math.abs(fx - x) + Math.abs(fy - y); if (d < bd) { bd = d; best = h; } }
    return bd < 40 && best ? best : 40;
  }
  draw(ctx) {
    if (!this.on || dialogueOpen()) return;
    const s = this.read(); if (!s?.enemies?.length) return;
    const now = performance.now(), W = ctx.canvas.width, H = ctx.canvas.height, sx = W / 320, sy = H / 200, u = H / 800;
    const alive = s.enemies.filter(e => e.id && e.maxHp > 0);
    const picking = globalThis.Module?.palMenuState?.kind === 'target' && alive.some(e => (globalThis.Module.palMenuState.items || []).some(it => it.text === e.name));   // 正在选敌人当目标
    const boss = s.battle?.boss && alive.length ? alive.reduce((a, b) => b.maxHp > a.maxHp ? b : a) : null;
    ctx.save(); ctx.textAlign = 'center'; ctx.textBaseline = 'top';
    for (const e of alive) {
      const hp = e.hp > 32767 ? 0 : Math.max(0, e.hp), k = Math.min(1, hp / e.maxHp), key = e.index ?? e.id;
      let v = this.view.get(key); if (!v || v.id !== e.id) { v = { id: e.id, shown: k, ghost: k, at: -1e9 }; this.view.set(key, v); }
      if (k < v.shown - 0.001) { v.ghost = Math.max(v.ghost, v.shown); v.at = now; }
      v.shown = k; if (now - v.at > 350) v.ghost = Math.max(k, v.ghost - (now - (v.t ?? now)) / 900); v.t = now;
      if (hp <= 0 && v.ghost <= 0.002) continue;
      if (e === boss) { this.bossBar(ctx, e, hp, k, v, W, u); continue; }
      // 小血条平时不显示：选目标时全部显示；刚掉血的 2 秒内显示，之后 0.5 秒淡出（用户 2026-12-16：一直挂着看着乱）
      const since = now - v.at, fade = picking ? 1 : since < 2000 ? 1 : since < 2500 ? 1 - (since - 2000) / 500 : 0;
      if (fade <= 0) continue;
      ctx.globalAlpha = fade;
      const bw = 30 * sx, bh = Math.max(3, 2.6 * sy), cx = e.x * sx, y0 = Math.min(H - 8 * u, (e.y + 3) * sy);   // 脚下 3 像素
      const x0 = Math.max(4, Math.min(W - bw - 60 * u, cx - bw / 2));
      bar(ctx, x0, y0, bw, bh, k, v.ghost, u);
      ctx.font = `${Math.round(Math.max(10, 12 * u))}px "Microsoft YaHei",sans-serif`; ctx.lineWidth = 3 * u; ctx.strokeStyle = 'rgba(0,0,0,0.85)'; ctx.fillStyle = '#fff4dc';
      ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      const t = `${hp}`; ctx.strokeText(t, x0 + bw + 4 * u, y0 + bh / 2); ctx.fillText(t, x0 + bw + 4 * u, y0 + bh / 2);
      ctx.globalAlpha = 1;
    }
    ctx.restore();
  }
  // Boss 条：左上角一条细线，楷体名字，不加黑底方框（用户 2026-12-16：看着乱）
  bossBar(ctx, e, hp, k, v, W, u) {
    const bw = Math.min(W * 0.3, 380 * u), bh = 5 * u, x0 = 30 * u, y0 = 46 * u;
    ctx.save();
    ctx.shadowColor = 'rgba(0,0,0,0.9)'; ctx.shadowBlur = 4 * u;
    ctx.font = `${Math.round(19 * u)}px KaiTi,STKaiti,"Kaiti SC",serif`; ctx.fillStyle = '#f0d9a8'; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    ctx.fillText(e.name || '首领', x0, y0 - 7 * u);
    ctx.font = `${Math.round(12 * u)}px "Microsoft YaHei",sans-serif`; ctx.fillStyle = 'rgba(233,220,192,0.85)'; ctx.textAlign = 'right';
    ctx.fillText(`${hp} / ${e.maxHp}`, x0 + bw, y0 - 7 * u);
    ctx.shadowBlur = 0;
    bar(ctx, x0, y0, bw, bh, k, v.ghost, u, true);
    ctx.restore();
  }
}
function bar(ctx, x, y, w, h, k, ghost, u, slim) {
  if (!slim) { ctx.fillStyle = 'rgba(0,0,0,0.7)'; ctx.fillRect(x - 1.5 * u, y - 1.5 * u, w + 3 * u, h + 3 * u); }
  ctx.fillStyle = slim ? 'rgba(20,10,8,0.55)' : 'rgba(70,20,16,0.9)'; ctx.fillRect(x, y, w, h);
  if (slim) { ctx.fillStyle = 'rgba(240,192,112,0.55)'; ctx.fillRect(x, y + h + 1.5 * u, w, Math.max(1, 0.8 * u)); }   // 底下一道细金线
  if (ghost > k) { ctx.fillStyle = 'rgba(255,240,220,0.85)'; ctx.fillRect(x + w * k, y, w * (ghost - k), h); }   // 掉血残影
  const g = ctx.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, '#f0664e'); g.addColorStop(1, '#a8281c');
  ctx.fillStyle = g; ctx.fillRect(x, y, w * k, h);
  ctx.fillStyle = 'rgba(255,255,255,0.25)'; ctx.fillRect(x, y, w * k, Math.max(1, h * 0.35));
}
