// 战斗招式 2.5D 样板（演示，不接入正式游戏，不修改任何正式文件）。
// 三种模式：原版（按 sdlpal fight.c 时序与坐标回放原版高清帧）/ 2.5D 增强（原版帧 + 光影）/ 立体重演（同样时长与命中时段，
// 招式在“地面坐标 + 离地高度”里重新编排：远小近大、前后遮挡、影子随高度变化、镜头只平移不转角度）。
import {HDAssets} from '/app/hd-assets.mjs';

const $ = s => document.querySelector(s);
const canvas = $('#view'), ctx = canvas.getContext('2d');
const R = 3;                         // 离屏精灵缓存：每个原版像素 3 个像素
const BF = 40;                       // BATTLE_FRAME_TIME = 1000 / BATTLE_FPS(25)

// ---------- 原版数据（data.mkf / sss.mkf 解析结果，见设计文档第四节） ----------
const HERO_POS = [240, 170];                          // g_rgPlayerPos：单人
const ENEMIES = [[70, 140], [100, 110], [160, 100]];  // 敌队 6：三只蜜蜂（abc:6），EnemyPos[i][2]
const ENEMY_SPRITE = 6, TARGET = 1;
// 每帧时长 = (wSpeed + 5) × 10 ms；总帧数 = n + (n − wFireDelay) × wEffectTimes
const MOVES = {
  yujian: {name: '御剑术', kind: 'normal', fire: 5, n: 26, times: 0, fireDelay: 10, speed: 0, offset: [0, 0],
    impacts: [13, 15, 17, 19, 21, 23, 25], fx: {light: [150, 205, 255], r: 95, spark: [200, 230, 255], shake: 1.6, circle: [120, 200, 255]}},
  wanjian: {name: '万剑诀', kind: 'field', fire: 21, n: 28, times: 0, fireDelay: 16, speed: 0, at: [160, 168],
    impacts: [16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27], fx: {light: [170, 215, 255], r: 110, spark: [210, 235, 255], shake: 1.8, circle: [140, 210, 255]}},
  // 剑神：对象 363，召唤型（wType 9）。召唤精灵 f:(7+10)=17，位置 (240,165)，每帧 90ms；
  // 随后执行法术 89（御剑伏魔1）：fire:52，全场型，位置 (160,200)，8 帧 × 3 遍 = 24 帧，每帧 80ms
  jianshen: {name: '剑神', kind: 'summon', summon: {chunk: 17, n: 5, ms: 90, at: [240, 165]}, fire: 52, n: 8, times: 2, fireDelay: 0, speed: 3, at: [160, 200],
    impacts: [3, 6, 9, 12, 15, 18, 21], fx: {light: [255, 232, 180], r: 130, spark: [255, 240, 200], shake: 2.2, circle: [255, 220, 150]}},
};
const PRE_FX = 15;   // rgwBattleEffectIndex[李逍遥][0]=0 → data:10 第 15–24 帧

// ---------- 时间轴：按原版逐帧生成 ----------
function buildTimeline(m) {
  const T = []; let hx = HERO_POS[0], hy = HERO_POS[1];
  const push = (ms, o) => T.push({ms, hero: [hx, hy], heroFrame: 0, ...o});
  push(700, {phase: 'idle'});
  for (let i = 0; i < 4; i++) { hx -= 4 - i; hy -= Math.trunc((4 - i) / 2); push(BF, {phase: 'step'}); }   // PreMagicAnim：后撤 4 步
  push(BF * 2, {phase: 'step'});
  if (m.kind !== 'summon') {
    for (let i = 0; i < 10; i++) push(BF, {phase: 'pre', heroFrame: 5, preFx: PRE_FX + i, preI: i});
    push(BF, {phase: 'pre', heroFrame: 5});
  } else {
    push(BF, {phase: 'pre', heroFrame: 5});
    for (let i = 0; i < 10; i++) push(BF, {phase: 'shift', heroFrame: 5, shift: i + 1});   // SummonMagicAnim：全队变色 10 帧
    push(600, {phase: 'fade', heroFrame: 5, summon: 0});                                     // PAL_BattleFadeScene（时长为近似值）
    for (let i = 0; i < m.summon.n - 1; i++) push(m.summon.ms, {phase: 'summon', summon: i, hidden: true});
  }
  push(BF, {phase: 'cast', heroFrame: 5, hidden: m.kind === 'summon', summon: m.kind === 'summon' ? m.summon.n - 1 : undefined});
  const ms = (m.speed + 5) * 10, l = m.n + (m.n - m.fireDelay) * m.times;
  for (let i = 0; i < l; i++) {
    const k = i < m.n ? i : m.fireDelay + (i - m.fireDelay) % (m.n - m.fireDelay);
    push(ms, {phase: 'fire', fireI: i, fire: k, heroFrame: m.kind === 'normal' && i >= m.fireDelay ? 6 : 5, hidden: m.kind === 'summon', summon: m.kind === 'summon' ? m.summon.n - 1 : undefined});
  }
  for (let i = 0; i < 8; i++) push(BF, {phase: 'post', heroFrame: m.kind === 'summon' ? 0 : 6, post: i});
  hx = HERO_POS[0]; hy = HERO_POS[1];
  push(1000, {phase: 'end'});
  let t = 0; for (const e of T) { e.t = t; t += e.ms; }
  const at = p => T.find(e => e.phase === p)?.t;
  return {list: T, total: t, preT: at('pre'), shiftT: at('shift'), fadeT: at('fade'), summonT: at('summon'), fireT: at('fire'), postT: at('post'), fireMs: ms, fireN: l};
}

// ---------- 状态 ----------
const S = {move: 'yujian', mode: 2, cam: true, speed: 1, bg: 7, loop: true, clock: 0, last: performance.now()};
let hd, TL, centroids = {}, particles = [], rings = [], lastTick = -1, lastClock = 0, SW = null;

// ---------- 精灵缓存（一次性预处理，避免每帧实时模糊造成卡顿） ----------
// c：原图；clean：去掉贴图自带的脚下阴影（增强模式由渲染层画影子）；sil/silBlur：剪影；glow：辉光
const cache = new Map();
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, w); c.height = Math.max(1, h); return c; };
function blurred(src, px) { const c = mk(src.width, src.height), g = c.getContext('2d'); g.filter = `blur(${px}px)`; g.drawImage(src, 0, 0); return c; }
function spr(arc, chunk, frame) {
  const key = `${arc}:${chunk}:${frame}`;
  if (cache.has(key)) return cache.get(key);
  const a = hd.frames.get(key); if (!a) return null;
  const [lw, lh] = a.logicalSize, big = lw * lh > 30000, r = big ? 2 : R;
  const c = mk(lw * r, lh * r), g = c.getContext('2d'); g.scale(r, r);
  if (!hd.draw(g, arc, chunk, frame, 0, 0)) return null;
  const clean = mk(c.width, c.height), cg = clean.getContext('2d'); cg.drawImage(c, 0, 0);
  if (arc === 'abc' || arc === 'f') {
    const im = cg.getImageData(0, 0, c.width, c.height), d = im.data, y0 = Math.floor(c.height * 0.72);
    for (let y = y0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
      const i = (y * c.width + x) * 4, rr = d[i], gg = d[i + 1], b = d[i + 2], al = d[i + 3];
      if (!al) continue;
      const lum = (rr + gg + b) / 3, sat = Math.max(rr, gg, b) - Math.min(rr, gg, b);
      if (lum < 62 && sat < 40 && al < 235) d[i + 3] = 0;   // 低亮度、低饱和、半透明：贴图自带的阴影
    }
    cg.putImageData(im, 0, 0);
  }
  const sil = mk(c.width, c.height), sg = sil.getContext('2d'); sg.drawImage(clean, 0, 0); sg.globalCompositeOperation = 'source-in'; sg.fillStyle = '#000'; sg.fillRect(0, 0, sil.width, sil.height);
  const o = {c, clean, sil, silBlur: blurred(sil, 1.5 * r), glow: arc === 'fire' || arc === 'data' || (arc === 'f' && chunk === 17) ? blurred(c, 3 * r) : null, lw, lh, r};
  cache.set(key, o); return o;
}
// 特效帧的“亮度重心”：2.5D 增强模式的动态光源跟着它走（相对于脚底锚点，单位为原版像素）
function centroid(arc, chunk, frame) {
  const s = spr(arc, chunk, frame); if (!s) return null;
  const d = s.c.getContext('2d').getImageData(0, 0, s.c.width, s.c.height).data;
  let W = 0, X = 0, Y = 0;
  for (let y = 0; y < s.c.height; y += 3) for (let x = 0; x < s.c.width; x += 3) {
    const i = (y * s.c.width + x) * 4, w = d[i + 3] / 255 * (d[i] + d[i + 1] + d[i + 2]) / 765;
    if (w > 0.15) { W += w; X += x * w; Y += y * w; }
  }
  if (!W) return {x: 0, y: -40, w: 0};
  return {x: X / W / s.r - s.lw / 2, y: Y / W / s.r - s.lh, w: W};
}

// ---------- 绘制工具 ----------
const scratch = mk(1, 1), sx = scratch.getContext('2d');
let X0 = 0, Y0 = 0;
function prep(s) { if (scratch.width < s.c.width || scratch.height < s.c.height) { scratch.width = Math.max(scratch.width, s.c.width); scratch.height = Math.max(scratch.height, s.c.height); } sx.globalCompositeOperation = 'source-over'; sx.clearRect(0, 0, scratch.width, scratch.height); sx.drawImage(s.clean, 0, 0); sx.globalCompositeOperation = 'source-in'; }
const blit = s => { ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(scratch, 0, 0, s.c.width, s.c.height, X0, Y0, s.lw, s.lh); ctx.restore(); };
function drawSpr(s, x, y, alpha = 1, img = 'c') { if (!s || !s[img]) return; ctx.globalAlpha = alpha; ctx.drawImage(s[img], x - s.lw / 2, y - s.lh, s.lw, s.lh); ctx.globalAlpha = 1; }
// 投影：把剪影“放倒”在地面上。每升高 1 像素，影子沿 (vx,vy) 平移；vy<0 表示往远处倒
function drawShadow(s, x, y, vx, vy, alpha) {
  if (!s || alpha <= 0.01) return;
  ctx.save(); ctx.globalAlpha = Math.min(1, alpha); ctx.transform(1, 0, -vx, -vy, x, y);
  ctx.drawImage(s.silBlur, -s.lw / 2, -s.lh, s.lw, s.lh); ctx.restore();
}
function drawLit(s, x, y, light, k) {
  if (!s || k <= 0.02) return;
  prep(s); X0 = x - s.lw / 2; Y0 = y - s.lh;
  const cx = s.c.width / 2, cy = s.c.height * 0.55;
  const dx = light.x - x, dy = light.y - (y - s.lh * 0.55), n = Math.hypot(dx, dy) || 1;
  const gr = sx.createLinearGradient(cx + dx / n * cx, cy + dy / n * cy, cx - dx / n * cx, cy - dy / n * cy);
  const [r, g, b] = light.color, q = Math.min(1, k);
  gr.addColorStop(0, `rgba(${r},${g},${b},${q})`); gr.addColorStop(0.55, `rgba(${r},${g},${b},${q * 0.25})`); gr.addColorStop(1, 'rgba(0,0,0,0)');
  sx.fillStyle = gr; sx.fillRect(0, 0, s.c.width, s.c.height); blit(s);
}
function flash(s, x, y, k) { if (!s || k <= 0.02) return; prep(s); X0 = x - s.lw / 2; Y0 = y - s.lh; sx.fillStyle = `rgba(255,255,255,${Math.min(1, k)})`; sx.fillRect(0, 0, s.c.width, s.c.height); blit(s); }
function groundLight(x, gy, h, color, radius, k) {
  if (k <= 0.01) return;
  const r = radius * (1 + h / 120), a = k / (1 + h / 70);
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(x, gy); ctx.scale(1, 0.42);
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, r); const [cr, cg, cb] = color;
  g.addColorStop(0, `rgba(${cr},${cg},${cb},${0.55 * a})`); g.addColorStop(0.4, `rgba(${cr},${cg},${cb},${0.22 * a})`); g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.fillRect(-r, -r, r * 2, r * 2); ctx.restore();
}
function airGlow(x, y, color, r, k) {
  if (k <= 0.01) return;
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  const g = ctx.createRadialGradient(x, y, 0, x, y, r); const [cr, cg, cb] = color;
  g.addColorStop(0, `rgba(${cr},${cg},${cb},${0.35 * Math.min(1, k)})`); g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2); ctx.restore();
}
function magicCircle(x, y, r, rot, color, k) {
  if (k <= 0.01) return;
  const [cr, cg, cb] = color;
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(x, y); ctx.scale(1, 0.4);
  ctx.strokeStyle = `rgba(${cr},${cg},${cb},${0.85 * k})`; ctx.shadowColor = `rgba(${cr},${cg},${cb},${k})`; ctx.shadowBlur = 6;
  ctx.lineWidth = 1.1; ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.stroke();
  ctx.lineWidth = 0.6; ctx.beginPath(); ctx.arc(0, 0, r * 0.78, 0, Math.PI * 2); ctx.stroke();
  ctx.rotate(rot);
  for (let i = 0; i < 24; i++) { const a = i / 24 * Math.PI * 2, l = i % 3 ? 0.06 : 0.14; ctx.beginPath(); ctx.moveTo(Math.cos(a) * r * 0.8, Math.sin(a) * r * 0.8); ctx.lineTo(Math.cos(a) * r * (0.8 + l), Math.sin(a) * r * (0.8 + l)); ctx.stroke(); }
  ctx.rotate(-rot * 2.2); ctx.beginPath();
  for (let i = 0; i <= 6; i++) { const a = i / 6 * Math.PI * 4; ctx[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r * 0.7, Math.sin(a) * r * 0.7); }
  ctx.stroke(); ctx.restore();
}

// ---------- 立体重演：编排（状态只由时间决定，可慢放、可回看） ----------
const ease = k => k < 0 ? 0 : k > 1 ? 1 : k * k * (3 - 2 * k);
const clamp01 = k => k < 0 ? 0 : k > 1 ? 1 : k;
const lerp = (a, b, k) => a + (b - a) * k;
const rnd = (i, k = 0) => { const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
const persp = (gy, h) => Math.max(0.7, Math.min(1.9, 1 + (gy - 130) / 220 + h / 260));   // 越近（越靠下、越高）越大
const HX = HERO_POS[0] - 10, HY = HERO_POS[1] - 4;   // 后撤之后的站位

// 剑从主角身边升起、绕竖轴旋转（御剑术、万剑诀共用的蓄力）
function riseSword(t, tl, top = 78) {
  const k = ease((t - tl.preT) / (tl.fireT - tl.preT));
  return {id: 'rise', gx: lerp(HX + 2, HX - 4, k), gy: HY + 2, h: lerp(16, top, k), ang: Math.PI, spin: Math.cos((t - tl.preT) / 70), a: clamp01((t - tl.preT) / 120), size: 1.9};
}
const PLANS = {
  // 御剑术：只有一柄飞剑。升起 → 掠向镜头 → 绕到敌人身后（被敌人挡住）→ 从不同方向四次穿刺 → 飞回主角
  yujian(t, tl) {
    const [ex, ey] = ENEMIES[TARGET], tF = tl.fireT, out = {swords: []};
    if (t >= tl.preT && t < tF) { out.swords.push({...riseSword(t, tl), id: 'fly'}); return out; }
    const B = 14;   // 敌人身体高度
    const W = [   // [地面x, 地面y, 高度, 时刻]；命中点在原版第 13–25 帧之间
      [HX - 4, HY, 78, 0], [210, 200, 110, 250], [ex - 38, ey - 22, 34, 520], [ex + 40, ey + 25, 60, 650],
      [ex, ey, B, 700, 0.6], [ex - 45, ey - 20, 40, 760], [ex - 20, ey - 28, 60, 820],
      [ex, ey, B, 880, 0.6], [ex - 35, ey + 30, 30, 940], [ex + 10, ey + 40, 95, 1020],
      [ex, ey, B, 1080, 0.6], [ex + 40, ey - 25, 50, 1140], [ex + 5, ey, 125, 1200],
      [ex, ey + 2, 8, 1265, 0.95], [ex + 30, ey + 20, 80, 1340], [HX, HY - 2, 50, tl.postT - tF + 320]];
    const rel = t - tF; if (rel < 0 || rel > W[W.length - 1][3] + 150) return out;
    let i = 0; while (i < W.length - 2 && rel > W[i + 1][3]) i++;
    const P = k => W[Math.max(0, Math.min(W.length - 1, k))];
    const u = clamp01((rel - W[i][3]) / (W[i + 1][3] - W[i][3]));
    const cr = (q, c) => { const p0 = P(i - 1)[c], p1 = P(i)[c], p2 = P(i + 1)[c], p3 = P(i + 2)[c];
      return 0.5 * (2 * p1 + (-p0 + p2) * q + (2 * p0 - 5 * p1 + 4 * p2 - p3) * q * q + (-p0 + 3 * p1 - 3 * p2 + p3) * q * q * q); };
    const g = [0, 1, 2].map(c => cr(u, c)), g2 = [0, 1, 2].map(c => cr(Math.min(1, u + 0.04), c)), g0 = [0, 1, 2].map(c => cr(Math.max(0, u - 0.04), c));
    const dx = g2[0] - g0[0], dy = (g2[1] - g2[2]) - (g0[1] - g0[2]);
    const a = rel > W[W.length - 1][3] ? 1 - (rel - W[W.length - 1][3]) / 150 : 1;
    out.swords.push({id: 'fly', gx: g[0], gy: g[1], h: Math.max(0, g[2]), ang: Math.atan2(-dx, dy), spin: 1, a, size: 1.7, light: 1, trail: 8});
    for (const w of W) if (w[4]) out.swords.push({id: 'hit' + w[3], gx: w[0], gy: w[1], h: -50, a: 0, size: 0, ang: 0, spin: 1, land: tF + w[3], hit: w[4]});   // 只用来触发命中
    return out;
  },
  // 万剑诀：剑冲天 → 敌阵上空浮现 6×6 剑阵（远排小而虚）→ 第 16 帧起成片落下 → 地上留下剑痕
  wanjian(t, tl) {
    const tF = tl.fireT, ms = tl.fireMs, tS = tF + 16 * ms, out = {swords: [], scars: []};
    if (t >= tl.preT && t < tF) out.swords.push(riseSword(t, tl));
    else if (t >= tF && t < tF + 260) { const k = (t - tF) / 260; out.swords.push({id: 'big', gx: HX - 4, gy: HY, h: lerp(78, 320, k * k), ang: Math.PI, spin: 1, a: 1 - k * 0.3, size: 1.9, light: 1}); }
    if (t >= tF + 200) for (let i = 0; i < 36; i++) {
      const row = Math.floor(i / 6), col = i % 6;
      const gx = 28 + col * 32 + (row % 2) * 14 + (rnd(i) - 0.5) * 10, gy = 82 + row * 13 + (rnd(i, 1) - 0.5) * 5;
      const h0 = gy - 20 + rnd(i, 2) * 14, app = tF + 200 + (row * 6 + col) * 9;
      const L = tS + 20 + rnd(i, 3) * (tl.postT - tS - 120), F = L - 150;
      let h, a; const ang = 0;
      if (t < app) continue;
      if (t < F) { h = h0 + 10 * (1 - ease((t - app) / 220)) + Math.sin(t / 110 + i) * 1.2; a = ease((t - app) / 180); }
      else if (t < L) { const e = (t - F) / 150; h = h0 * (1 - e * e); a = 1; }
      else { h = -4; a = 1 - ease((t - L - 300) / 300); out.scars.push({x: gx, y: gy, i}); if (a <= 0) continue; }
      out.swords.push({id: 'w' + i, gx, gy, h, ang, spin: 1, a, size: 1.0, land: L, hit: 0.35, group: 1});
    }
    return out;
  },
  // 剑神（整齐版）：剑从剑圣胸口涌出 → 在他身后排成一道整齐的扇形剑屏 → 一起转向敌人 → 齐射；
  // 随后剑沿 5 条平行的“剑道”按固定节拍一柄接一柄飞出（同速、同角度、无随机抖动），
  // 剑道分布在不同纵深：最远一条在敌人身后，中间三条穿过三只敌人，最近一条从镜头前掠过。
  jianshen(t, tl) {
    const tF = tl.fireT, out = {swords: [], beam: 0, flash: 0};
    out.beam = 0.5 * clamp01((t - tl.fadeT) / 500) * (1 - clamp01((t - tF - 300) / 500));
    const LANES = [74, 100, 112, 140, 182];                  // 剑道的地面 y（远 → 近）
    const BX = 236, BY = 165, BH = 58;                        // 剑圣胸口
    const SX = 300, EX = -60, H0 = 70, H1 = 16, LIFE = 560;   // 剑道起点、终点、起落高度、飞行时长
    const fl = [EX - SX, -(H1 - H0)], ANG = Math.atan2(-fl[0], fl[1]);
    const dirAng = (dx, dy) => Math.atan2(-dx, dy);
    const lanePos = (L, k) => [lerp(SX, EX, k), LANES[L], lerp(H0, H1, k)];
    const hitMarks = (id, L, t0) => ENEMIES.forEach(([ex, ey], j) => {
      if (Math.abs(LANES[L] - ey) > 14) return;
      const kc = (ex - SX) / (EX - SX);
      out.swords.push({id: `h${id}_${j}`, gx: ex, gy: ey, h: -50, a: 0, size: 0, ang: 0, spin: 1, land: t0 + kc * LIFE, hit: 0.31});
    });
    // 1. 剑屏：20 柄剑等距排成扇形，同时转向、分 4 批齐射，每批落到对应剑道
    const N1 = 20;
    for (let i = 0; i < N1; i++) {
      const L = i % 5, batch = Math.floor(i / 5);
      const a0 = Math.PI * (0.12 + 0.76 * i / (N1 - 1));     // 扇形角度（从右到左）
      const px = BX + 14 + Math.cos(a0) * 70, ph = BH + 12 + Math.sin(a0) * 58, pgy = BY - 6;
      const tE = tF - 420 + i * 12, tL = tF + 120 + batch * 110, life = 640;
      if (t < tE || t > tL + life) continue;
      let gx, gy, h, ang, a;
      if (t < tL) {
        const k = clamp01((t - tE) / 260), e = 1 - (1 - k) ** 3;
        gx = lerp(BX, px, e); gy = lerp(BY, pgy, e); h = lerp(BH, ph, e);
        const r = ease((t - (tF - 60)) / 200);              // 所有剑同一时刻一起转向
        const o = [px - BX, -(ph - BH)], n = Math.hypot(...o) || 1, f = Math.hypot(...fl);
        ang = dirAng(lerp(o[0] / n, fl[0] / f, r), lerp(o[1] / n, fl[1] / f, r));
        a = Math.min(1, k * 4);
      } else {
        const k = (t - tL) / life, e = k ** 1.4;
        const [ex, egy, eh] = lanePos(L, 1);
        gx = lerp(px, ex, e); gy = lerp(pgy, egy, e); h = lerp(ph, eh, e); ang = ANG; a = Math.min(1, (1 - k) * 6);
        if (i % 2 === 0) hitMarks('w' + i, L, tL);
      }
      out.swords.push({id: 'j' + i, gx, gy, h, ang, spin: 1, a, size: 1, glowK: 0.22, trail: 3, group: 1});
    }
    // 2. 剑流：5 条剑道，每条每 70ms 一柄，错开半拍；整齐、同速
    const T0 = tF + 520, DUR = 1180, STEP = 70;
    for (let L = 0; L < 5; L++) for (let q = 0; q * STEP < DUR; q++) {
      const t0 = T0 + q * STEP + (L % 2) * STEP / 2, k = (t - t0) / LIFE;
      if (k < 0 || k > 1) continue;
      const [gx, gy, h] = lanePos(L, k);
      const a = Math.min(1, k * 8, (1 - k) * 8) * (L === 0 ? 0.6 : 1);
      out.swords.push({id: `s${L}_${q}`, gx, gy, h, ang: ANG, spin: 1, a, size: 1, far: L === 0, glowK: L === 4 ? 0.3 : 0.2, trail: L === 4 ? 4 : 3, group: 1});
      if (q % 3 === 0) hitMarks(`s${L}_${q}`, L, t0);
    }
    // 收尾：三只敌人各一次重命中
    ENEMIES.forEach(([ex, ey], j) => out.swords.push({id: 'fin' + j, gx: ex, gy: ey, h: -50, a: 0, size: 0, ang: 0, spin: 1, land: tF + 1700 + j * 40, hit: 0.9}));
    out.flash = t >= tF + 1700 ? Math.max(0, 1 - (t - tF - 1700) / 220) * 0.35 : 0;
    return out;
  },
};
function plan(t) { return S.mode === 2 ? PLANS[S.move](t, TL) : {swords: []}; }
const SWORD_SCALE = 0.82;   // 用户 2026-12-04：剑再小一点
function swordLen(s) { return SW.L * SWORD_SCALE * s.size * persp(s.gy, Math.max(0, s.h)); }
// 写实长剑贴图（中式直剑）：剑首 → 缠绳剑柄 → 铜剑格 → 带中脊的双刃剑身 → 剑尖（朝下）
function makeSwordTex(H) {
  const P = 14, L = H - P * 2, W = Math.round(L * 0.14) + P * 2, c = mk(W, H), g = c.getContext('2d'), cx = W / 2;
  const Y = k => P + k * L;                                   // 沿剑长的比例 → 像素
  const pom = [0, 0.03], grip = [0.03, 0.2], guard = [0.2, 0.226], tipK = 0.9;
  const bw0 = L * 0.021, bw1 = L * 0.017;                       // 剑身半宽：根部 → 近尖
  const bronze = (y0, y1) => { const gr = g.createLinearGradient(cx - L * 0.09, 0, cx + L * 0.09, 0); gr.addColorStop(0, '#f1cf86'); gr.addColorStop(0.35, '#c79a48'); gr.addColorStop(0.7, '#8a5f22'); gr.addColorStop(1, '#5a3b12'); return gr; };
  // 剑身：左右两个斜面，中脊分开
  const blade = side => {
    g.beginPath(); g.moveTo(cx, Y(guard[1])); g.lineTo(cx + side * bw0, Y(guard[1])); g.lineTo(cx + side * bw1, Y(tipK)); g.lineTo(cx, Y(1)); g.closePath();
  };
  let gr = g.createLinearGradient(0, Y(guard[1]), 0, Y(1)); gr.addColorStop(0, '#dfe6ec'); gr.addColorStop(0.5, '#f4f7fa'); gr.addColorStop(1, '#cfd8e0');
  blade(-1); g.fillStyle = gr; g.fill();
  gr = g.createLinearGradient(0, Y(guard[1]), 0, Y(1)); gr.addColorStop(0, '#8e98a3'); gr.addColorStop(0.45, '#aab4be'); gr.addColorStop(1, '#7f8994');
  blade(1); g.fillStyle = gr; g.fill();
  // 打磨的纵向细纹
  for (const side of [-1, 1]) { g.save(); blade(side); g.clip(); for (let i = 0; i < 16; i++) { const x = cx + side * (i / 16) * bw0; g.strokeStyle = `rgba(${side < 0 ? '255,255,255' : '40,48,58'},${0.05 + 0.05 * Math.random()})`; g.lineWidth = 1; g.beginPath(); g.moveTo(x, Y(guard[1])); g.lineTo(x * 0.98 + cx * 0.02, Y(1)); g.stroke(); } g.restore(); }
  // 中脊：一道暗线 + 一侧高光
  g.strokeStyle = 'rgba(70,80,92,0.8)'; g.lineWidth = Math.max(1, L * 0.003); g.beginPath(); g.moveTo(cx, Y(guard[1])); g.lineTo(cx, Y(1) - 2); g.stroke();
  g.strokeStyle = 'rgba(255,255,255,0.9)'; g.lineWidth = Math.max(1, L * 0.0025); g.beginPath(); g.moveTo(cx - L * 0.004, Y(guard[1])); g.lineTo(cx - L * 0.0015, Y(1) - 4); g.stroke();
  // 刃口：两侧细亮边
  for (const side of [-1, 1]) { g.strokeStyle = side < 0 ? 'rgba(255,255,255,0.95)' : 'rgba(225,235,245,0.8)'; g.lineWidth = Math.max(1, L * 0.0028); g.beginPath(); g.moveTo(cx + side * (bw0 - 0.6), Y(guard[1]) + 2); g.lineTo(cx + side * (bw1 - 0.6), Y(tipK)); g.lineTo(cx, Y(1)); g.stroke(); }
  // 剑格：两翼略向下弯
  g.beginPath(); g.moveTo(cx - L * 0.0386, Y(guard[0]) + L * 0.012); g.quadraticCurveTo(cx - L * 0.03, Y(guard[0]) - L * 0.004, cx, Y(guard[0]));
  g.quadraticCurveTo(cx + L * 0.03, Y(guard[0]) - L * 0.004, cx + L * 0.0386, Y(guard[0]) + L * 0.012); g.lineTo(cx + L * 0.054, Y(guard[1]) + L * 0.006);
  g.quadraticCurveTo(cx, Y(guard[1]) - L * 0.006, cx - L * 0.054, Y(guard[1]) + L * 0.006); g.closePath(); g.fillStyle = bronze(); g.fill();
  g.strokeStyle = 'rgba(60,36,10,0.9)'; g.lineWidth = Math.max(1, L * 0.003); g.stroke();
  g.strokeStyle = 'rgba(255,240,200,0.7)'; g.lineWidth = 1; g.beginPath(); g.moveTo(cx - L * 0.038, Y(guard[0]) + L * 0.006); g.quadraticCurveTo(cx, Y(guard[0]) - L * 0.002, cx + L * 0.038, Y(guard[0]) + L * 0.006); g.stroke();
  // 剑柄：深色缠绳，菱形缠绕纹
  const gw = L * 0.015;
  g.save(); g.beginPath(); g.rect(cx - gw, Y(grip[0]), gw * 2, Y(grip[1]) - Y(grip[0])); g.clip();
  gr = g.createLinearGradient(cx - gw, 0, cx + gw, 0); gr.addColorStop(0, '#4a3826'); gr.addColorStop(0.4, '#2c2017'); gr.addColorStop(1, '#120c08'); g.fillStyle = gr; g.fillRect(cx - gw, Y(grip[0]), gw * 2, Y(grip[1]) - Y(grip[0]));
  const stp = L * 0.018; g.lineWidth = Math.max(1, L * 0.0035);
  for (let y = Y(grip[0]) - gw * 2; y < Y(grip[1]) + gw * 2; y += stp) {
    g.strokeStyle = 'rgba(150,110,70,0.65)'; g.beginPath(); g.moveTo(cx - gw, y); g.lineTo(cx + gw, y + gw * 1.2); g.stroke();
    g.strokeStyle = 'rgba(20,12,6,0.7)'; g.beginPath(); g.moveTo(cx + gw, y); g.lineTo(cx - gw, y + gw * 1.2); g.stroke();
  }
  g.restore();
  // 剑首
  g.beginPath(); g.ellipse(cx, Y(pom[0]) + L * 0.016, L * 0.024, L * 0.016, 0, 0, Math.PI * 2); g.fillStyle = bronze(); g.fill(); g.strokeStyle = 'rgba(60,36,10,0.9)'; g.lineWidth = Math.max(1, L * 0.003); g.stroke();
  // 外轮廓淡暗边：在亮背景上也能看清剑形
  const o = mk(W, H), og = o.getContext('2d'); og.filter = 'blur(1.5px)'; og.drawImage(c, 0, 0); og.filter = 'none'; og.globalCompositeOperation = 'source-in'; og.fillStyle = 'rgba(20,26,34,0.55)'; og.fillRect(0, 0, W, H);
  const out = mk(W, H), ot = out.getContext('2d'); ot.drawImage(o, 0, 0); ot.drawImage(c, 0, 0);
  return out;
}
function drawSword(s, par, trail) {
  const len = swordLen(s), wid = len * SW.ar, x = s.gx + par(s.gy), y = s.gy - s.h;
  const far = s.far || (persp(s.gy, Math.max(0, s.h)) < 0.95 && s.size <= 1.05);
  ctx.save(); ctx.translate(x, y); ctx.rotate(s.ang); ctx.scale(Math.max(0.12, Math.abs(s.spin)), 1);
  ctx.globalAlpha = s.a * (far ? 0.8 : 1);
  ctx.drawImage(far ? SW.blur : SW.tex, -wid / 2, -len / 2, wid, len);
  ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = s.a * (s.glowK ?? (s.size > 1.5 ? 0.7 : 0.45));
  ctx.drawImage(SW.glow, -wid, -len * 0.75, wid * 2, len * 1.5);
  ctx.restore();
  for (const q of trail) {
    const ql = swordLen(q);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = q.a * q.fade * (s.rain ? 0.4 : 0.24);   // 拖影调淡，让剑身本身更清楚
    ctx.translate(q.gx + par(q.gy), q.gy - q.h); ctx.rotate(q.ang); ctx.drawImage(SW.glow, -ql * SW.ar, -ql * 0.6, ql * SW.ar * 2, ql * 1.2); ctx.restore();
  }
}
// 剑的影子：与人物影子同一个太阳方向（每升高 1 像素，影子偏移 (0.5, −0.28)），竖直的剑投出一道斜向的细影
const SUN = [0.5, -0.28], SUN_ANG = Math.atan2(-SUN[0], SUN[1]), SUN_LEN = Math.hypot(...SUN);
function drawSwordShadow(s, par) {
  if (s.h < -1 || s.a <= 0 || s.far) return;
  const h = Math.max(0, s.h), len = swordLen(s), wid = len * SW.ar;
  const vert = Math.abs(Math.cos(s.ang));          // 剑越竖，影子越接近太阳方向的细长条；越平，影子越接近剑本身的形状
  ctx.save(); ctx.globalAlpha = s.a * 0.5 / (1 + h / 45);
  ctx.translate(s.gx + par(s.gy) + h * SUN[0], s.gy + h * SUN[1]);
  ctx.rotate(lerp(s.ang, SUN_ANG, vert));
  const L2 = len * lerp(1, SUN_LEN, vert);
  ctx.drawImage(SW.sil, -wid, -L2 / 2, wid * 2, L2); ctx.restore();
}
// 镜头：只平移、轻推，不转角度
function camera(t, tl) {
  const m = MOVES[S.move], foc = m.kind === 'normal' ? ENEMIES[TARGET] : m.kind === 'field' ? [110, 118] : [150, 128];
  let x = lerp(0, -5, ease((t - tl.preT + 200) / 400));
  if (tl.fadeT !== undefined) x = lerp(x, -8, ease((t - tl.fadeT) / 500));
  x = lerp(x, 8, ease((t - tl.fireT) / 450));
  let z = lerp(1, m.kind === 'summon' ? 1.05 : 1.07, ease((t - tl.fireT - 350) / 400));
  const back = ease((t - tl.postT) / 500); x = lerp(x, 0, back); z = lerp(z, 1, back);
  const k = ease((t - tl.fireT) / 450);
  return [x, z, lerp(HX, foc[0], k), lerp(HY - 20, foc[1] - 20, k)];
}
const bgCache = new Map();
function bgCanvas(n) {
  if (bgCache.has(n)) return bgCache.get(n);
  const c = mk(320 * 4, 200 * 4), g = c.getContext('2d'); g.scale(4, 4);
  if (!hd.draw(g, 'fbp', n, 0, 0, 0)) return null;
  bgCache.set(n, c); return c;
}

// ---------- 主循环 ----------
let fps = 0, fpsN = 0, fpsT = 0, cost = 0;
function render(now, manual = false) {
  const tStart = performance.now();
  fpsN++; if (now - fpsT > 1000) { fps = fpsN; fpsN = 0; fpsT = now; }
  const dt = Math.max(0, Math.min(50, now - S.last)); S.last = now; S.clock += dt * S.speed;   // dt 钳到 0：调试逐帧推进后 now 可能早于 S.last
  if (S.clock >= TL.total) { if (S.loop) restart(); else S.clock = TL.total - 1; }
  const T = TL.list; let idx = T.findIndex(e => S.clock < e.t + e.ms); if (idx < 0) idx = T.length - 1;
  const ev = T[idx], u = (S.clock - ev.t) / ev.ms;
  const m = MOVES[S.move], fx = m.fx, enh = S.mode >= 1, re = S.mode === 2;
  const at = m.kind === 'normal' ? [ENEMIES[TARGET][0] + m.offset[0], ENEMIES[TARGET][1] + m.offset[1]] : m.at;
  const [hx, hy] = ev.hero;

  // 命中：2.5D 增强按原版帧；立体重演按每柄剑落地的时刻
  if (idx !== lastTick) {
    if (S.mode === 1) for (let k = lastTick + 1; k <= idx; k++) {
      const e = T[k]; if (e.fireI === undefined || !m.impacts.includes(e.fireI)) continue;
      const tgt = m.kind === 'normal' ? ENEMIES[TARGET] : ENEMIES[e.fireI % 3];
      impact(tgt[0], tgt[1], fx);
    }
    lastTick = idx;
  }
  const P = plan(S.clock);
  if (re) for (const s of P.swords) if (s.land && s.land > lastClock && s.land <= S.clock) impact(s.gx, s.gy, fx, !s.giant, s.hit);
  lastClock = S.clock;

  const preK = ev.phase === 'pre' ? Math.min(1, ((ev.preI ?? 9) + u) / 4) : ev.phase === 'cast' ? 1 : 0;
  const fireK = ev.phase === 'fire' ? 1 : ev.phase === 'post' ? 1 - (ev.post + u) / 8 : 0;
  const sumK = ['shift', 'fade', 'summon'].includes(ev.phase) ? 1 : 0;
  const dark = Math.max(preK * 0.75, fireK, sumK * 0.9) * (re ? 0.38 : 0.42);

  // 镜头与视差
  const [camX, zoom, fcx, fcy] = re && S.cam ? camera(S.clock, TL) : [0, 1, 160, 100];
  const par = y => camX * (0.25 + 0.75 * y / 200);
  const Z = zoom * (re && S.cam ? 1.05 : 1), scale = canvas.width / 320;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, canvas.width, canvas.height);
  let shake = 0; for (const r of rings) shake = Math.max(shake, r.shake * Math.max(0, 1 - r.age / 160));
  const shx = enh ? (Math.random() * 2 - 1) * shake : 0, shy = enh ? (Math.random() * 2 - 1) * shake * 0.6 : 0;
  const cx0 = re && S.cam ? fcx : 160, cy0 = re && S.cam ? fcy : 100;
  ctx.setTransform(scale * Z, 0, 0, scale * Z, (cx0 * (1 - Z) + shx) * scale, (cy0 * (1 - Z) + shy) * scale);

  // 1 背景（立体重演：按横条视差，越靠下越近、移动越多）
  const bc = re && S.cam ? bgCanvas(S.bg) : null;
  if (bc) for (let y = 0; y < 200; y += 2) ctx.drawImage(bc, 0, y * 4, 1280, 9, par(y + 1), y, 320, 2.25);
  else hd.draw(ctx, 'fbp', S.bg, 0, 0, 0);
  if (!enh && ev.shift) { ctx.fillStyle = `rgba(255,255,255,${ev.shift * 0.03})`; ctx.fillRect(0, 0, 320, 200); }
  if (enh && dark > 0) { ctx.fillStyle = `rgba(4,8,20,${dark})`; ctx.fillRect(-20, -20, 360, 240); }
  // 剑痕（万剑诀：原版 wKeepEffect=0xFFFF，最后一帧印在背景上；这里用地面裂痕表示）
  if (P.scars) for (const c of P.scars) {
    ctx.save(); ctx.translate(c.x + par(c.y), c.y); ctx.scale(1, 0.4); ctx.strokeStyle = 'rgba(20,14,10,0.55)'; ctx.lineWidth = 1.2;
    for (let k = 0; k < 4; k++) { const a = rnd(c.i, k + 9) * Math.PI * 2; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * (4 + rnd(c.i, k) * 6), Math.sin(a) * (4 + rnd(c.i, k) * 6)); ctx.stroke(); }
    ctx.restore();
  }

  // 光源
  const lights = [];
  if (enh && preK > 0) lights.push({x: hx + par(hy), y: hy - 28, gy: hy, h: 28, color: fx.circle, r: 70, k: preK * 0.9});
  const sm = m.summon, saintOn = ev.summon !== undefined && (ev.phase !== 'fade' || u > 0.6);
  if (enh && sm && (sumK || ev.hidden)) lights.push({x: sm.at[0] + par(sm.at[1]), y: sm.at[1] - 50, gy: sm.at[1], h: 50, color: fx.circle, r: 90, k: 0.8});
  let cen = null;
  if (S.mode === 1 && ev.fire !== undefined) {
    cen = centroids[`${m.fire}:${ev.fire}`];
    if (cen && cen.w > 0) lights.push({x: at[0] + cen.x, y: at[1] + cen.y, gy: m.kind === 'normal' ? at[1] + 2 : Math.min(160, at[1] + cen.y + 40), h: m.kind === 'normal' ? Math.max(0, -cen.y) : 40, color: fx.light, r: fx.r, k: Math.min(1, cen.w / centroids[m.fire] * 2.2)});
  }
  if (re) {
    for (const s of P.swords) if (s.light && s.a > 0) lights.push({x: s.gx + par(s.gy), y: s.gy - Math.max(0, s.h), gy: s.gy, h: Math.max(0, s.h), color: fx.light, r: fx.r * (s.giant ? 1.4 : 1), k: s.a * s.light});
    const air = P.swords.filter(s => s.group && s.h > 0 && s.a > 0.3);
    if (air.length) { const mm = k => air.reduce((a, s) => a + s[k], 0) / air.length; lights.push({x: mm('gx') + par(mm('gy')), y: mm('gy') - mm('h'), gy: mm('gy'), h: mm('h'), color: fx.light, r: fx.r, k: Math.min(m.kind === 'summon' ? 0.55 : 1, air.length / 8)}); }
  }
  for (const r of rings) if (r.age < 160) lights.push({x: r.x + par(r.y), y: r.y - 10, gy: r.y, h: 6, color: fx.spark, r: 80 * Math.max(0.6, r.k ?? 1), k: (1 - r.age / 160) * Math.min(1, r.k ?? 1)});

  // 2 地面层
  if (enh) {
    for (const L of lights) groundLight(L.x, L.gy, L.h, L.color, L.r, L.k);
    if (preK > 0 || (fireK > 0 && m.kind !== 'summon')) magicCircle(hx + par(hy), hy, 6 + 20 * Math.min(1, preK + fireK), S.clock / 600, fx.circle, Math.max(preK, fireK * 0.5));
    if (sm && (sumK || ev.hidden)) magicCircle(sm.at[0] + par(sm.at[1]), sm.at[1], 34, S.clock / 900, fx.circle, 0.8);
    for (const r of rings) {
      const k = Math.min(1, r.k ?? 1), a = (1 - r.age / 420) * k; if (a <= 0) continue;
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(r.x + par(r.y), r.y); ctx.scale(1, 0.38);
      ctx.strokeStyle = `rgba(${fx.spark.join(',')},${0.8 * a})`; ctx.lineWidth = 2.2 * a + 0.4; ctx.shadowColor = `rgb(${fx.spark.join(',')})`; ctx.shadowBlur = 8;
      ctx.beginPath(); ctx.arc(0, 0, 6 + r.age / 420 * 46 * (r.k ?? 1) * (r.k > 1 ? 2.2 : 1), 0, Math.PI * 2); ctx.stroke(); ctx.restore();
    }
  }

  // 3 影子
  const actors = [];
  if (!ev.hidden) actors.push({s: spr('f', 0, ev.heroFrame), x: hx + par(hy), y: hy, hero: true});
  if (sm && saintOn) actors.push({s: spr('f', sm.chunk, ev.summon), x: sm.at[0] + par(sm.at[1]), y: sm.at[1], saint: true, a: ev.phase === 'fade' ? (u - 0.6) / 0.4 : 1});
  ENEMIES.forEach(([x, y], i) => {
    const near = rings.filter(r => r.age < 70 && Math.hypot(r.x - x, (r.y - y) * 2) < (r.k > 1 ? 160 : 34));
    const hitK = Math.max(0, ...near.map(r => (1 - r.age / 70) * Math.min(1, r.k ?? 1)));
    const kb = near.length ? -2 : 0;
    actors.push({s: spr('abc', ENEMY_SPRITE, Math.floor(S.clock / 150 + i) % 4), x: x + kb + par(y), y: y + kb / 2, hit: hitK});
  });
  if (enh) {
    const sunA = 0.32 * (1 - dark * 1.4);
    for (const a of actors) {
      drawShadow(a.s, a.x, a.y, 0.5, -0.28, sunA * (a.a ?? 1));
      for (const L of lights) {
        const dx = a.x - L.x, dy = (a.y - L.gy) * 2, d = Math.hypot(dx, dy) || 1;
        const k = L.k * (L.r * L.r) / (L.r * L.r + d * d * 0.6); if (k < 0.05) continue;
        const len = Math.min(1.6, 26 / (L.h + 12));
        drawShadow(a.s, a.x, a.y, dx / d * len, dy / d * len * 0.5, Math.min(0.6, 0.5 * k) * (a.a ?? 1));
      }
    }
    if (cen && cen.w > 0 && m.kind === 'normal') drawShadow(spr('fire', m.fire, ev.fire), at[0], at[1], 0.3, -0.12, 0.33);
    for (const s of P.swords) drawSwordShadow(s, par);
    for (const p of particles) { ctx.fillStyle = `rgba(0,0,0,${0.25 * p.life})`; ctx.beginPath(); ctx.ellipse(p.x + par(p.gy) + p.z * 0.3, p.gy - p.z * 0.12, 1.2, 0.5, 0, 0, Math.PI * 2); ctx.fill(); }
  }
  // 光柱（剑神召唤）：画在人物后面，也照亮地面
  if (enh && sm) { const bk = re ? P.beam : (sumK ? 0.7 : ev.hidden ? 0.35 : 0); if (bk > 0) beam(sm.at[0] + par(sm.at[1]), sm.at[1], bk, fx.circle); }

  // 4 人物、飞剑、粒子按地面 y 排序：剑落在敌人前面就挡住敌人，落在后面就被敌人挡住
  const items = actors.map(a => ({y: a.y, draw() {
    const al = Math.max(0, Math.min(1, a.a ?? 1));
    if (a.saint && enh && a.s?.glow) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; drawSpr(a.s, a.x, a.y, 0.55 * al, 'glow'); ctx.restore(); }
    drawSpr(a.s, a.x, a.y, al, enh ? 'clean' : 'c');
    if (enh) {
      // 每个人身上的总受光设上限，避免多盏灯叠加把人照成白剪影
      const ks = lights.map(L => { const d = Math.hypot(a.x - L.x, (a.y - L.gy) * 2); return 0.55 * L.k * (L.r * L.r) / (L.r * L.r + d * d * 0.5); });
      const sum = ks.reduce((x, y) => x + y, 0), cap = a.saint ? 0.3 : 0.5, f = sum > cap ? cap / sum : 1;
      lights.forEach((L, i) => drawLit(a.s, a.x, a.y, L, al * ks[i] * f));
      flash(a.s, a.x, a.y, (a.hit || 0) * 0.4);
    }
  }}));
  const trailCache = new Map();   // 拖影：同一时刻的编排只算一次，按 id 查找
  const planAt = dtm => { if (!trailCache.has(dtm)) { const mp = new Map(); for (const o of plan(S.clock - dtm).swords) mp.set(o.id, o); trailCache.set(dtm, mp); } return trailCache.get(dtm); };
  for (const s of P.swords) {
    if (!s.size) continue;
    const n = s.trail ?? 4, stp = s.trail ? 10 : 16;
    const trail = s.h > 0 ? Array.from({length: n}, (_, j) => j + 1).map(j => { const q = planAt(j * stp).get(s.id); return q && Math.hypot(q.gx - s.gx, (q.gy - q.h) - (s.gy - s.h)) > 1.5 && {...q, fade: 1 - j / (n + 1)}; }).filter(Boolean) : [];
    items.push({y: s.giant && s.h > 20 ? 999 : s.gy + (s.h < 0 ? 0.5 : 0), draw: () => drawSword(s, par, trail)});
  }

  if (enh) for (const p of particles) items.push({y: p.gy, draw() {
    const x = p.x + par(p.gy);
    ctx.save(); ctx.globalCompositeOperation = p.dust ? 'source-over' : 'lighter';
    ctx.strokeStyle = p.dust ? `rgba(120,100,78,${0.55 * p.life})` : `rgba(${fx.spark.join(',')},${p.life})`; ctx.lineWidth = p.dust ? 1.6 : 0.8; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x, p.gy - p.z); ctx.lineTo(x - p.vx * 0.025, p.gy - p.z + p.vz * 0.025 - p.vy * 0.025); ctx.stroke(); ctx.restore();
  }});
  items.sort((a, b) => a.y - b.y).forEach(i => i.draw());
  if (ev.preFx !== undefined) { const s = spr('data', 10, ev.preFx); drawSpr(s, hx + par(hy), hy); if (enh && s) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; drawSpr(s, hx + par(hy), hy, 0.6, 'glow'); ctx.restore(); } }

  // 5 原版招式帧（立体重演模式下由上面的飞剑代替）
  if (!re && ev.fire !== undefined) {
    const s = spr('fire', m.fire, ev.fire);
    drawSpr(s, at[0], at[1]);
    if (enh && s) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; drawSpr(s, at[0], at[1], 0.8, 'glow'); ctx.restore(); }
  }
  if (enh) for (const L of lights) airGlow(L.x, L.y, L.color, 26 + L.h * 0.15, L.k * 0.8);
  if (P.flash) { ctx.fillStyle = `rgba(255,248,230,${0.45 * P.flash})`; ctx.fillRect(-20, -20, 360, 240); }

  const step = dt * S.speed;
  for (const p of particles) {
    p.x += p.vx * step / 1000; p.gy += p.vy * step / 1000; p.z += p.vz * step / 1000; p.vz -= 420 * step / 1000;
    if (p.z < 0) { p.z = 0; p.vz = -p.vz * 0.35; p.vx *= 0.6; p.vy *= 0.6; }
    p.life -= step / (p.dust ? 900 : 700);
  }
  particles = particles.filter(p => p.life > 0);
  for (const r of rings) r.age += step;
  rings = rings.filter(r => r.age < 420);

  const names = {idle: '待机', step: '后撤', pre: '蓄力', shift: '召唤变色', fade: '召唤过场', summon: '剑圣现身', cast: '出招', fire: '招式', post: '收招', end: '结束'};
  $('#info').textContent = `${m.name}　原版：特效 fire:${m.fire}，${TL.fireN} 帧 × ${TL.fireMs}ms${m.summon ? `，召唤 f:${m.summon.chunk} ${m.summon.n} 帧 × ${m.summon.ms}ms` : ''}（时长与命中时段不变）\n` +
    `阶段 ${names[ev.phase]}` + (ev.fireI !== undefined ? `　第 ${ev.fireI + 1}/${TL.fireN} 帧` : '') + `　${['原版', '2.5D 增强', '立体重演'][S.mode]}　${S.speed}×　${fps} fps`;
  cost = cost * 0.9 + (performance.now() - tStart) * 0.1;
  if (!manual) requestAnimationFrame(render);
}
function beam(x, gy, k, color) {
  const [r, g, b] = color;
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  const gr = ctx.createLinearGradient(x - 26, 0, x + 26, 0);
  gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(0.5, `rgba(${r},${g},${b},${0.42 * k})`); gr.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = gr; ctx.fillRect(x - 26, -20, 52, gy + 20);
  const g2 = ctx.createLinearGradient(x - 9, 0, x + 9, 0);
  g2.addColorStop(0, 'rgba(0,0,0,0)'); g2.addColorStop(0.5, `rgba(255,255,255,${0.35 * k})`); g2.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g2; ctx.fillRect(x - 9, -20, 18, gy + 20);
  ctx.restore();
  groundLight(x, gy, 0, color, 70, k);
}
function impact(x, y, fx, small = false, k = 1) {
  if (k < 0.3) {   // 剑雨落地：只溅几点火花，不出冲击环、不震屏、不让敌人闪白
    for (let i = 0; i < 3; i++) { const a = Math.random() * Math.PI * 2, v = 20 + Math.random() * 40; particles.push({x, gy: y, z: 2, vx: Math.cos(a) * v, vy: Math.sin(a) * v * 0.5, vz: 40 + Math.random() * 60, life: 0.7}); }
    return;
  }
  rings.push({x: x + (small ? 0 : (Math.random() - 0.5) * 8), y: y + (small ? 0 : (Math.random() - 0.5) * 3), age: 0, shake: fx.shake * Math.min(1.6, k), k: small || k !== 1 ? k : undefined});
  const n = k > 1 ? 50 : small ? 6 : 14;
  for (let i = 0; i < n; i++) {
    const a = Math.random() * Math.PI * 2, v = (30 + Math.random() * 70) * (k > 1 ? 1.8 : 1);
    particles.push({x, gy: y, z: 4 + Math.random() * (small ? 6 : 18), vx: Math.cos(a) * v, vy: Math.sin(a) * v * 0.5, vz: 60 + Math.random() * 110, life: 1});
  }
  if (small || k > 1) for (let i = 0; i < (k > 1 ? 30 : 5); i++) { const a = Math.random() * Math.PI * 2, v = (10 + Math.random() * 25) * (k > 1 ? 3 : 1); particles.push({x, gy: y, z: 1, vx: Math.cos(a) * v, vy: Math.sin(a) * v * 0.5, vz: 30 + Math.random() * 40, life: 1, dust: true}); }
  if (particles.length > 500) particles.splice(0, particles.length - 500);
}

// ---------- 画布尺寸：保持原版 16:10，不拉伸 ----------
function resize() {
  const dpr = Math.min(2, devicePixelRatio || 1), W = innerWidth, H = innerHeight;
  const w = Math.min(W, H * 1.6), h = w / 1.6;
  canvas.style.width = w + 'px'; canvas.style.height = h + 'px';
  canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
}
addEventListener('resize', resize);

// ---------- 按钮 ----------
function bind(sel, attr, fn) {
  document.querySelectorAll(`${sel} button`).forEach(b => b.onclick = () => {
    document.querySelectorAll(`${sel} button`).forEach(x => x.classList.toggle('on', x === b)); fn(b.dataset[attr]);
  });
}
function restart() { S.clock = 0; lastClock = 0; particles = []; rings = []; lastTick = -1; }
bind('#modes', 'mode', v => { S.mode = +v; restart(); });
bind('#speeds', 'speed', v => S.speed = +v);
bind('#bgs', 'bg', async v => { await hd.preloadChunk('fbp', +v); bgCanvas(+v); S.bg = +v; });
bind('#moves', 'move', v => { S.move = v; TL = buildTimeline(MOVES[v]); restart(); });
$('#replay').onclick = restart;
$('#loop').onclick = e => { S.loop = !S.loop; e.target.classList.toggle('on', S.loop); if (S.loop && S.clock >= TL.total - 1) restart(); };
$('#cam').onclick = e => { S.cam = !S.cam; e.target.classList.toggle('on', S.cam); };

// ---------- 载入 ----------
(async () => {
  hd = await new HDAssets().load();
  await Promise.all([['fbp', 7], ['fbp', 12], ['fbp', 8], ['fbp', 11], ['abc', ENEMY_SPRITE], ['f', 0], ['f', 17], ['fire', 5], ['fire', 21], ['fire', 52], ['data', 10]].map(([a, c]) => hd.preloadChunk(a, c)));
  for (const m of Object.values(MOVES)) {
    let max = 0;
    for (let i = 0; i < m.n; i++) { const c = centroid('fire', m.fire, i); centroids[`${m.fire}:${i}`] = c; if (c) max = Math.max(max, c.w); }
    centroids[m.fire] = max || 1;
  }
  for (let i = 0; i < 10; i++) spr('data', 10, PRE_FX + i);
  for (let i = 0; i <= 10; i++) spr('f', 0, i);
  for (let i = 0; i < 5; i++) spr('f', 17, i);
  for (let i = 0; i < 4; i++) spr('abc', ENEMY_SPRITE, i);
  { // 剑贴图：渲染层程序生成的写实中式直剑（竖直、剑尖朝下）。长度沿用原版 fire:5 第 0 帧里剑的长度
    const f = spr('fire', 5, 0), d = f.c.getContext('2d').getImageData(0, 0, f.c.width, f.c.height).data;
    let y0 = 1e9, y1 = -1;
    for (let y = 0; y < f.c.height; y++) for (let x = 0; x < f.c.width; x++) if (d[(y * f.c.width + x) * 4 + 3] > 40) { y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const tex = makeSwordTex(512), P = 14;
    const sil = mk(tex.width, tex.height), sg = sil.getContext('2d'); sg.filter = 'blur(5px)'; sg.drawImage(tex, 0, 0); sg.filter = 'none'; sg.globalCompositeOperation = 'source-in'; sg.fillStyle = '#000'; sg.fillRect(0, 0, sil.width, sil.height);
    const glow = blurred(tex, 9), gg = glow.getContext('2d'); gg.globalCompositeOperation = 'source-atop'; gg.fillStyle = 'rgba(150,195,255,0.55)'; gg.fillRect(0, 0, glow.width, glow.height);
    const Lorig = (y1 - y0 + 1) / f.r;                         // 原版剑长（原版像素）
    SW = {tex, blur: blurred(tex, 4), glow, sil, L: Lorig * tex.height / (tex.height - P * 2), ar: tex.width / tex.height};
  }

  for (const n of [7, 12, 8, 11]) bgCanvas(n);
  TL = buildTimeline(MOVES[S.move]);
  resize(); $('#loading').remove();
  window.__battle = {S, get cost() { return cost; }, get timeline() { return TL; }, centroids, setMove(v) { S.move = v; TL = buildTimeline(MOVES[v]); restart(); },
    // 调试：从头逐帧推进到时刻 t 并定格（页面在后台时浏览器不刷新，用它截图）
    get SW() { return SW; },
    seek(t) { restart(); const sp = S.speed; S.speed = 1; S.loop = false; while (S.clock < t) render(S.last + 16, true); S.speed = 0; return S.clock; }};
  requestAnimationFrame(t => { S.last = t; render(t); });
})().catch(e => { $('#loading').textContent = '载入失败：' + e.message; console.error(e); });
