/** 身法条（战斗改造第一期，2026-12-08，Claude）。设计 pal-25d/docs/DESIGN_身法槽接入高清游戏_2026-12-08.md。
 * 用户 2026-12-05 定：只有一条槽，每个人的头像在槽上滑动，滑到终点就轮到这个人。
 * 只在 ?atb=1（身法槽候选引擎）时挂载；只读引擎导出的 meter/state，画在高清输出画面最上层，不改任何规则。
 * 我方：头像（rgm 立绘头部）在槽上方；敌方：红色编号标记在槽下方。state：0 充能中，1 待指令，2 行动中。
 */
const READ_MS = 50;           // 读引擎状态的间隔
const EASE = 0.35;            // 头像滑动的平滑系数

export class ATBBar {
  constructor(presenter) {
    this.p = presenter; this.pos = new Map(); this.last = 0; this.state = null; this.t = 0;
  }
  read() {
    const now = performance.now(), M = globalThis.Module;
    if (now - this.last < READ_MS) return this.state;
    this.last = now;
    try { M?._PAL_HD_ReadState?.(); } catch { return this.state = null; }
    const s = M?.palNativeState;
    this.state = s?.inBattle && s.battle?.atb ? s : null;
    if (!this.state) this.pos.clear();
    return this.state;
  }
  slide(key, target) {
    const old = this.pos.get(key);
    // 槽被清零（刚行动完）时直接跳回起点，不要倒着滑过整条槽
    const v = old === undefined || target < old - 0.25 ? target : old + (target - old) * EASE;
    this.pos.set(key, v); return v;
  }
  draw(ctx) {
    { const d = globalThis.document?.getElementById('dialogue-shell'); if (d && !d.hidden) return; }   // 2026-12-16 对白时不画（用户：看着乱）
    const s = this.read(); if (!s) return;
    this.t++;
    const W = ctx.canvas.width, H = ctx.canvas.height, u = H / 800;      // 以 800 高为基准缩放
    // 2026-12-09 用户：挪到右上方、做小，别挡中间的字（仙术名、提示、伤害数字）
    const bw = Math.min(W * 0.30, 380 * u), x0 = W - bw - 36 * u, y = 38 * u, th = 6 * u;
    ctx.save();
    // 槽
    // 2026-12-17 对齐水墨菜单：墨底、上金线下淡金线、左侧朱砂竖条（同对话框）
    { const px = x0 - 22 * u, py = y - 30 * u, pw = bw + 34 * u, ph = 58 * u;
      const bg = ctx.createLinearGradient(px, 0, px + pw, 0); bg.addColorStop(0, 'rgba(12,9,6,0.62)'); bg.addColorStop(0.3, 'rgba(12,9,6,0.86)'); bg.addColorStop(1, 'rgba(12,9,6,0.9)');
      ctx.fillStyle = bg; ctx.fillRect(px, py, pw, ph);
      ctx.fillStyle = 'rgba(240,192,112,0.6)'; ctx.fillRect(px, py, pw, 1 * u); ctx.fillStyle = 'rgba(240,192,112,0.25)'; ctx.fillRect(px, py + ph - 1 * u, pw, 1 * u);
      ctx.fillStyle = '#a8382a'; ctx.fillRect(px, py + ph * 0.18, 3 * u, ph * 0.64); }
    const g = ctx.createLinearGradient(x0, 0, x0 + bw, 0);
    g.addColorStop(0, '#3a2a1c'); g.addColorStop(0.85, '#b08a52'); g.addColorStop(1, '#f0c070');
    ctx.fillStyle = g; round(ctx, x0, y - th / 2, bw, th, th / 2); ctx.fill();
    ctx.strokeStyle = 'rgba(240,192,112,0.4)'; ctx.lineWidth = 1 * u; ctx.stroke();
    // 终点
    ctx.fillStyle = '#f2d27a'; ctx.font = `${11 * u}px KaiTi, STKaiti, serif`; ctx.textAlign = 'center';
    ctx.fillText('行动', x0 + bw, y + 22 * u);
    ctx.beginPath(); ctx.moveTo(x0 + bw, y - 9 * u); ctx.lineTo(x0 + bw, y + 9 * u); ctx.strokeStyle = '#f2d27a'; ctx.lineWidth = 2 * u; ctx.stroke();
    // 敌方（槽下方）：怪物小图（abc 第 0 帧），没有高清图时用红色编号圆点；挨得近的左右错开，小三角仍指真实位置
    const foes = [];
    (s.enemies || []).forEach((e, i) => {
      if (!e.hp || e.hp > 32767 || e.meter === undefined) return;   // 血量是无符号导出，打成负数会变成很大的数，算阵亡
      foes.push({ i, e, x: x0 + bw * this.slide('e' + i, Math.min(e.meter, 100) / 100) });
    });
    const er = 9 * u; spread(foes, 2 * er * 0.95, x0, x0 + bw);
    for (const f of foes) {
      const { e, i, x } = f, dx = f.dx ?? x, yy = y + 16 * u, r = er;
      ctx.beginPath(); ctx.moveTo(x, y + 4 * u); ctx.lineTo(dx - 3 * u, yy - r + 1 * u); ctx.lineTo(dx + 3 * u, yy - r + 1 * u); ctx.closePath();
      ctx.fillStyle = '#d0453a'; ctx.fill();
      ctx.beginPath(); ctx.arc(dx, yy, r, 0, Math.PI * 2); ctx.fillStyle = e.state === 2 ? '#7a2a22' : '#2a1614'; ctx.fill();
      ctx.save(); ctx.beginPath(); ctx.arc(dx, yy, r - 1 * u, 0, Math.PI * 2); ctx.clip();
      const pic = this.foe(ctx, e.sprite, dx, yy, r);
      ctx.restore();
      ctx.beginPath(); ctx.arc(dx, yy, r, 0, Math.PI * 2); ctx.strokeStyle = e.state === 2 ? '#ffd0c4' : '#d0453a'; ctx.lineWidth = (e.state === 2 ? 2 : 1.2) * u; ctx.stroke();
      ctx.font = `bold ${(pic ? 6.5 : 8) * u}px sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      if (pic) { ctx.fillStyle = '#d0453a'; ctx.beginPath(); ctx.arc(dx + r * 0.72, yy + r * 0.72, 3.6 * u, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = '#fff'; ctx.fillText(String(i + 1), dx + r * 0.72, yy + r * 0.72 + 0.3 * u); }
      else { ctx.fillStyle = '#fff'; ctx.fillText(String(i + 1), dx, yy + 0.5 * u); }
      ctx.textBaseline = 'alphabetic';
    }
    // 我方（槽上方，待指令的放大加金边，行动中的发白光）；挨得近的左右错开，小三角仍指真实位置
    const players = s.battle.players || [], mates = [];
    players.forEach((p, i) => {
      const m = s.party?.[i]; if (!m) return;
      const dead = !m.hp; mates.push({ i, p, m, dead, x: x0 + bw * this.slide('p' + i, dead ? 0 : Math.min(p.meter, 100) / 100) });
    });
    spread(mates, 2 * 13 * u * 0.9, x0, x0 + bw);
    mates.sort((a, b) => (a.p.state === 1) - (b.p.state === 1));   // 待指令的最后画，压在最上面
    for (const { p, m, dead, x, dx: ax } of mates) {
      const dx = ax ?? x, ready = p.state === 1, acting = p.state === 2;
      const r = (ready ? 16 : 13) * u, cy = y - 15 * u - (ready ? 3 * u : 0);
      ctx.beginPath(); ctx.moveTo(x, y - 4 * u); ctx.lineTo(dx - 4 * u, cy + r - 2 * u); ctx.lineTo(dx + 4 * u, cy + r - 2 * u); ctx.closePath();
      ctx.fillStyle = ready ? '#f2d27a' : '#d9c9a4'; ctx.fill();
      if (ready || acting) { ctx.shadowColor = ready ? '#ffd76a' : '#ffffff'; ctx.shadowBlur = (ready ? 10 + 4 * Math.sin(this.t / 6) : 12) * u; }
      ctx.beginPath(); ctx.arc(dx, cy, r, 0, Math.PI * 2); ctx.fillStyle = '#1a130d'; ctx.fill(); ctx.shadowBlur = 0;
      ctx.save(); ctx.beginPath(); ctx.arc(dx, cy, r - 2 * u, 0, Math.PI * 2); ctx.clip();
      if (dead) ctx.filter = 'grayscale(1) brightness(0.6)';
      if (!this.face(ctx, m.avatar, dx, cy, r)) { ctx.fillStyle = '#56627a'; ctx.fillRect(dx - r, cy - r, 2 * r, 2 * r); ctx.fillStyle = '#fff'; ctx.font = `${11 * u}px "Microsoft YaHei"`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText((m.name || '?').slice(0, 1), dx, cy); ctx.textBaseline = 'alphabetic'; }
      ctx.restore();
      ctx.beginPath(); ctx.arc(dx, cy, r, 0, Math.PI * 2); ctx.strokeStyle = ready ? '#f2d27a' : acting ? '#ffffff' : '#b0925e'; ctx.lineWidth = (ready ? 2 : 1.5) * u; ctx.stroke();
    }
    ctx.restore();
  }
  /** 怪物小图：abc 战斗图第 0 帧，按逻辑尺寸等比缩进圆里（偏下对齐，脚不出圈太多） */
  foe(ctx, sprite, x, cy, r) {
    const a = this.p.assets; if (!(sprite >= 0) || !a?.has?.('abc', sprite, 0)) return false;
    const f = a.frames?.get?.(`abc:${sprite}:0`); const [w, h] = f?.logicalSize ?? [64, 64];
    const k = (2.15 * r) / Math.max(w, h);
    ctx.save(); ctx.translate(x - (w * k) / 2, cy - (h * k) / 2); ctx.scale(k, k);
    const ok = a.draw(ctx, 'abc', sprite, 0, 0, 0, w, h);
    ctx.restore(); return ok;
  }
  /** 立绘头部放进圆里：立绘按逻辑尺寸画，取上部 60% 的中间 */
  face(ctx, avatar, x, cy, r) {
    const a = this.p.assets; if (!a?.has?.('rgm', avatar, 0)) return false;
    const f = a.frames?.get?.(`rgm:${avatar}:0`); const [w, h] = f?.logicalSize ?? [64, 64];
    const k = (2.3 * r) / w;
    ctx.save(); ctx.translate(x - (w * k) / 2, cy - r * 1.05); ctx.scale(k, k);
    const ok = a.draw(ctx, 'rgm', avatar, 0, 0, 0, w, h);
    ctx.restore(); return ok;
  }
}

/** 把挨得太近的图标左右推开：按真实位置排序，相邻间距不足 gap 就往右推，再整组平移回原来的平均位置，并限制在槽范围内。
 * 结果写在每项的 dx 上（真实位置 x 不变，小三角仍指向它）。 */
function spread(items, gap, lo, hi) {
  if (items.length < 2) return;
  const order = [...items].sort((a, b) => a.x - b.x);
  let pos = order.map(o => o.x);
  for (let k = 1; k < pos.length; k++) if (pos[k] - pos[k - 1] < gap) pos[k] = pos[k - 1] + gap;
  // 只对被推过的连续组做居中：组内平均位置回到原来的平均位置
  let k = 0;
  while (k < pos.length) {
    let j = k; while (j + 1 < pos.length && pos[j + 1] - pos[j] <= gap + 1e-6) j++;
    if (j > k) { let shift = 0; for (let q = k; q <= j; q++) shift += order[q].x - pos[q]; shift /= (j - k + 1); for (let q = k; q <= j; q++) pos[q] += shift; }
    k = j + 1;
  }
  const over = pos.at(-1) - (hi + gap * 0.4), under = (lo - gap * 0.4) - pos[0];
  if (over > 0) pos = pos.map(v => v - over); else if (under > 0) pos = pos.map(v => v + under);
  order.forEach((o, q) => { o.dx = pos[q]; });
}

function round(ctx, x, y, w, h, r) {
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
