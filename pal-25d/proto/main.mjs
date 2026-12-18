// v6 固定视角 2.5D 整体演示：余杭城镇（map1）、客栈大厅（map10）、逍遥房间（map12）。
// 只读引用正式资源，不修改任何正式文件。NPC 走动仅为演示行为，并非原剧情脚本；正式接入时人物位置一律来自原引擎。
import {HDAssets} from '/app/hd-assets.mjs';
import {VS, FS} from './shaders.mjs';
import {findCanopy, createFx} from './fx.mjs';

// ---------- 场景配置（?scene=town|inn|room） ----------
// 灯：[x, 落地线y, 离地高度z, 半径]，颜色 [r,g,b, 是否画光晕]。第 0 盏为“手提灯笼”，跟随主角。
const SCENES = {
  town: {map: 1, title: '余杭城镇', indoor: false, start: [1216, 928], npcs: [13, 19, 20, 21, 24, 26], sunT: 0.75, zoom: 1.7,
    lights: [[[1238, 916, 64, 160], [1.0, 0.55, 0.25, 1]], [[1290, 938, 62, 160], [1.0, 0.55, 0.25, 1]], [[1184, 1696, 30, 150], [1.0, 0.6, 0.3, 1]],
      [[1000, 1180, 28, 140], [1.0, 0.6, 0.3, 1]], [[1520, 1180, 28, 140], [1.0, 0.6, 0.3, 1]], [[1360, 1020, 90, 300], [0.30, 0.38, 0.62, 0]]]},
  inn: {map: 10, title: '客栈大厅', indoor: true, start: [1200, 1640], npcs: [19, 24, 13], sunT: 0.2, zoom: 1.4, stairs: true,
    lights: [[[1180, 1604, 72, 175], [1.0, 0.62, 0.32, 1]], [[1352, 1644, 72, 175], [1.0, 0.62, 0.32, 1]], [[1240, 1704, 72, 175], [1.0, 0.62, 0.32, 1]],
      [[968, 1606, 62, 160], [1.0, 0.58, 0.28, 1]], [[1192, 1468, 70, 170], [1.0, 0.6, 0.3, 1]], [[1220, 1560, 140, 420], [0.55, 0.42, 0.32, 0]]]},
  room: {map: 12, title: '逍遥房间', indoor: true, start: [1280, 320], npcs: [], sunT: 0.82, zoom: 1.0,
    // 右后墙落地线 y = 277 + 0.5(x-1384)（按高清图量取；原地图后墙高度为 0，没有几何数据），两组窗棂
    windows: {wall: [1384, 277, 0.5], list: [[1384, 1417, 10, 54], [1472, 1502, 22, 60]], dir: [0.55, -0.6, 0.58]},
    lights: [[[1470, 318, 34, 150], [1.0, 0.62, 0.30, 1]], [[1296, 268, 30, 140], [1.0, 0.6, 0.3, 1]], [[1300, 330, 110, 320], [0.5, 0.4, 0.32, 0]]]},
};
// 水景：码头（湖海流动）与仙灵岛崖壁瀑布（演示：原版此处并无瀑布，位置按高清图崖面手工量取）
SCENES.harbor = {map: 2, title: '余杭码头', indoor: false, start: [1040, 1360], npcs: [19, 24, 26], sunT: 0.7, zoom: 1.7, water: {flow: [7, 2.5]},
  lights: [[[930, 1330, 40, 150], [1.0, 0.6, 0.3, 1]], [[1090, 1400, 40, 150], [1.0, 0.6, 0.3, 1]], [[760, 1500, 40, 150], [1.0, 0.6, 0.3, 1]], [[1000, 1300, 90, 320], [0.30, 0.38, 0.62, 0]]]};
SCENES.cliff = {map: 7, title: '仙灵岛·瀑布演示', indoor: false, start: [1232, 1232], npcs: [], sunT: 0.6, zoom: 1.4, water: {flow: [4, 6]},
  waterfall: [1182, 1204, 1094, 1200], lights: [[[1250, 1240, 30, 150], [1.0, 0.6, 0.3, 1]], [[1200, 1200, 90, 320], [0.30, 0.38, 0.62, 0]]]};
// 迷宫路面对比（2026-12-05）：同一张地图四个版本切换（原版 / 高清原稿 / 掰正 / 掰正+补路），人物按原版碰撞走
SCENES.maze40 = {map: 40, title: '隐龙窟·路面对比', indoor: true, start: [1880, 1880], npcs: [], sunT: 0.5, zoom: 1.4,
  variants: ['orig', 'drafts', 'aligned', 'fixed', 'locked', 'sr', 'sr2'], lights: [[[1500, 1500, 120, 700], [0.45, 0.42, 0.38, 0]]]};
// 正式数据核对（2026-12-05）：直接按 manifest 里启用的超分块载入，和游戏一样
SCENES.maze40m = {map: 40, title: '隐龙窟·正式超分块', indoor: true, start: [1392, 1520], npcs: [], sunT: 0.5, zoom: 1.4, free: true, lights: [[[1500, 1500, 120, 700], [0.45, 0.42, 0.38, 0]]]};
SCENES.maze76m = {map: 76, title: '血池迷宫·正式超分块', indoor: true, start: [1024, 1024], npcs: [], sunT: 0.5, zoom: 1.4, free: true, lights: [[[1024, 1024, 120, 900], [0.6, 0.35, 0.3, 0]]]};
const sceneId = SCENES[new URLSearchParams(location.search).get('scene')] ? new URLSearchParams(location.search).get('scene') : 'town';
const SC = SCENES[sceneId];
const MAP_ID = SC.map, SCALE = 2, STEP_MS = 100, NPC_STEP_MS = 190;
const WALK = [1, 0, 2, 0];   // 原引擎 scene.c:663 的步态：迈左脚、站、迈右脚、站（不是 0,1,2 循环）
const MAXS = 8, SLOT_W = 40, SLOT_H = 64, HS = 3;
const $ = s => document.querySelector(s);
const canvas = $('#view');
const gl = canvas.getContext('webgl2', {antialias: false, preserveDrawingBuffer: true});
if (!gl) { $('#loading').textContent = '此设备不支持 WebGL2'; throw Error('WebGL2 required'); }

// ---------- 原版移动与碰撞 ----------
const DIRS = [[-16, 8], [-16, -8], [16, -8], [16, 8]];
const KEY = {ArrowDown: 0, s: 0, ArrowLeft: 1, a: 1, ArrowUp: 2, w: 2, ArrowRight: 3, d: 3};
function mapCell(wx, wy) {
  let x = Math.floor(wx / 32), y = Math.floor(wy / 16), h = 0; const xr = wx % 32, yr = wy % 16;
  if (xr + yr * 2 >= 16) { if (xr + yr * 2 >= 48) { x++; y++; } else if (32 - xr + yr * 2 < 16) x++; else if (32 - xr + yr * 2 < 48) h = 1; else y++; }
  return [x, y, h];
}
let collision;
// 原引擎 scene.c PAL_CheckObstacleWithRange：离地图边 5 列（左右）、7 行（上）以内不可走（下边界原代码写成 2048，等于不限）
const inRange = (x, y) => { const bx = Math.floor(x / 32), by = Math.floor(y / 16); return !(bx < 5 || bx >= 64 - 5 - 1 || by < 7 || by >= 2048 - 7 - 1); };
const walkable = (x, y) => { if (!inRange(x, y)) return false; const [cx, cy, ch] = mapCell(x, y); return cx >= 0 && cy >= 0 && cx < 64 && cy < 128 && !collision[cy * 2 + ch][cx]; };

// ---------- 载入 ----------
const loadImage = src => new Promise((ok, bad) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => bad(Error('载入失败 ' + src)); im.src = src; });
async function variantCanvas(v) {
  const c = document.createElement('canvas'); c.width = c.height = 2048 * SCALE;
  const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height);
  if (v === 'orig') { const im = await loadImage(`/resources/pal98-reference/map-${MAP_ID}-composite-full.png`); g.imageSmoothingEnabled = false; g.drawImage(im, 16, 32, 2048, 2048, 0, 0, c.width, c.height); }
  else g.drawImage(await loadImage(`../data/maze/map${MAP_ID}-${v}.jpg`), 0, 0, c.width, c.height);
  return c;
}
async function composeColor() {
  if (SC.variants) return {canvas: await variantCanvas('drafts'), regions: []};
  const man = await fetch('/resources/pal98-hd/scenes/manifest.json').then(r => r.json());
  const regions = man.segments.filter(r => r.map === MAP_ID && r.active !== false);
  const c = document.createElement('canvas'); c.width = c.height = 2048 * SCALE;
  const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height);
  for (const r of regions) {
    const im = await loadImage('/resources/pal98-hd/' + r.image);
    const dw = Math.round(r.width * SCALE), dh = Math.round(r.height * SCALE), f = (r.feather || 0) * SCALE;
    const t = document.createElement('canvas'); t.width = dw; t.height = dh;
    const tg = t.getContext('2d'); tg.imageSmoothingQuality = 'high'; tg.drawImage(im, 0, 0, dw, dh);
    if (f > 0) {
      tg.globalCompositeOperation = 'destination-in';
      for (const [x0, y0, x1, y1, len] of [[0, 0, dw, 0, dw], [dw, 0, 0, 0, dw], [0, 0, 0, dh, dh], [0, dh, 0, 0, dh]]) {
        const gr = tg.createLinearGradient(x0, y0, x1, y1);
        gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(Math.min(1, f / len), 'rgba(0,0,0,1)'); gr.addColorStop(1, 'rgba(0,0,0,1)');
        tg.fillStyle = gr; tg.fillRect(0, 0, dw, dh);
      }
    }
    g.drawImage(t, Math.round(r.x * SCALE), Math.round(r.y * SCALE));
  }
  return {canvas: c, regions};
}
// 树叶遮罩（1024²，每像素 2 逻辑像素）：物体像素、离地 >16、偏绿，再模糊一次 → 平滑，供整树摆动与树影摆动使用
function foliageMask(depthData, colorCanvas) {
  const N = 1024, cc = document.createElement('canvas'); cc.width = cc.height = N;
  const cg = cc.getContext('2d', {willReadFrequently: true}); cg.drawImage(colorCanvas, 0, 0, N, N);
  const cd = cg.getImageData(0, 0, N, N).data, m = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const di = ((y * 2) * 2048 + x * 2) * 4; if (depthData[di + 2] < 128) continue;
    const z = depthData[di] * 256 + depthData[di + 1] - y * 2; if (z < 16) continue;
    const ci = (y * N + x) * 4, r = cd[ci], g = cd[ci + 1], b = cd[ci + 2];
    m[y * N + x] = Math.min(1, Math.max(0, (g - Math.max(r, b) - 4) / 14));
  }
  const out = new Uint8Array(N * N * 4);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    let s = 0, n = 0;
    for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const xx = x + dx, yy = y + dy; if (xx >= 0 && yy >= 0 && xx < N && yy < N) { s += m[yy * N + xx]; n++; } }
    const v = Math.round(Math.min(1, (s / n) * 1.6) * 255), o = (y * N + x) * 4; out[o] = v; out[o + 3] = 255;
  }
  return out;
}
// 水域遮罩（2048²）：原版合成图中偏蓝的水体、排除物体像素；R=软边（半径2），G=宽模糊（半径12，用于离岸距离/白沫）
async function waterMask(depthData) {
  const im = await loadImage(`/resources/pal98-reference/map-${MAP_ID}-composite-full.png`);
  const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
  const g = c.getContext('2d', {willReadFrequently: true}); g.drawImage(im, 0, 0);
  const src = g.getImageData(0, 0, c.width, c.height).data, N = 2048, mask = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const sx = x + 16, sy = y + 32; if (sx >= c.width || sy >= c.height) continue;
    const i = (sy * c.width + sx) * 4, R = src[i], G = src[i + 1], B = src[i + 2];
    if (B > R + 25 && B > G + 5 && depthData[(y * N + x) * 4 + 2] < 128) mask[y * N + x] = 1;
  }
  const blur = (a, rad) => { const t = new Float32Array(N * N), o = new Float32Array(N * N);
    for (let y = 0; y < N; y++) { let s = 0; for (let x = -rad; x < N; x++) { if (x + rad < N) s += a[y * N + x + rad]; if (x - rad - 1 >= 0) s -= a[y * N + x - rad - 1]; if (x >= 0) t[y * N + x] = s / (2 * rad + 1); } }
    for (let x = 0; x < N; x++) { let s = 0; for (let y = -rad; y < N; y++) { if (y + rad < N) s += t[(y + rad) * N + x]; if (y - rad - 1 >= 0) s -= t[(y - rad - 1) * N + x]; if (y >= 0) o[y * N + x] = s / (2 * rad + 1); } }
    return o; };
  const soft = blur(mask, 2), wide = blur(blur(mask, 6), 6), out = new Uint8Array(N * N * 4);
  for (let i = 0; i < N * N; i++) { out[i * 4] = Math.round(soft[i] * 255); out[i * 4 + 1] = Math.round(wide[i] * 255); out[i * 4 + 3] = 255; }
  return out;
}
function texture(src, {nearest = false, premul = false} = {}) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, premul);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
  const f = nearest ? gl.NEAREST : gl.LINEAR;
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, f); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
function rawTexture(w, h, data, nearest) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, data);
  const f = nearest ? gl.NEAREST : gl.LINEAR;
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, f); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
function program() {
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); return s; };
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
  return p;
}

// ---------- 状态 ----------
const state = {mode: 1, zoom: SC.zoom, sunT: SC.sunT, dof: true, sway: !SC.indoor, clouds: !SC.indoor, npc: true, fx: true, lantern: false, collision: false, perf: false};
// ?hero=3 灵儿、?hero=7 月如（默认 2 李逍遥），用于实走核对主角新帧
const hero = {chunk: +(new URLSearchParams(location.search).get('hero') || 2), slot: 0, pos: [...SC.start], prev: [...SC.start], dir: 0, phase: 0, stepAt: 0};
const npcs = [];
let held = null, cam = null, blockedSteps = 0, steps = 0, depthData = null, bounds = [0, 0, 2048, 2048];
// 原版楼梯：事件脚本（inn-stairs.json，SSS.MKF 事件 47/48 已验证）。触发 |dx|+2|dy|<16，锁输入逐步位移，不查碰撞
let stairs = [], stairRun = null, stairArmed = true, stairUses = 0;
let rng = 20261203; const rand = () => ((rng = (rng * 1103515245 + 12345) >>> 0) / 4294967296);
const LIGHTS = [[[0, 0, 30, 170], [1.0, 0.72, 0.38, 0]], ...SC.lights];

// 占位：同时保留起点格与终点格，避免走路途中互相叠在一起
const near = (a, x, y) => Math.abs(a[0] - x) < 24 && Math.abs(a[1] - y) < 12;
const occupiedBy = (x, y, self) => [hero, ...(state.npc ? npcs : [])].some(o => o !== self && (near(o.pos, x, y) || near(o.prev, x, y)));
// 脚下是“物体格”（木桶、桌椅等占格）的位置——演示 NPC 不去，避免与小物件叠在一起
let waterData = null;  // 水域遮罩（演示 NPC 不进水；主角仍按原碰撞）
const onProp = (x, y) => { const i = (y * 2048 + x) * 4; return (depthData && depthData[i + 2] >= 128 && depthData[i] * 256 + depthData[i + 1] > y + 2) || (waterData && waterData[i] > 100); };
function nearestWalkable([x0, y0]) {
  for (let r = 0; r < 400; r += 8) for (let dy = -r; dy <= r; dy += 8) for (let dx = -2 * r; dx <= 2 * r; dx += 16) {
    const x = Math.round((x0 + dx) / 16) * 16, y = Math.round((y0 + dy) / 8) * 8;
    if (((x / 16) + (y / 8)) % 2) continue;
    if (walkable(x, y) && !onProp(x, y)) return [x, y];
  }
  return [x0, y0];
}
function spawnNpcs() {
  const cands = [];
  for (let y = hero.pos[1] - 200; y <= hero.pos[1] + 200; y += 8)
    for (let x = hero.pos[0] - 320; x <= hero.pos[0] + 320; x += 16) {
      if (((x / 16) + (y / 8)) % 2) continue;
      if (Math.hypot(x - hero.pos[0], (y - hero.pos[1]) * 2) < 70) continue;
      if (x < bounds[0] || y < bounds[1] || x > bounds[2] || y > bounds[3]) continue;
      if (walkable(x, y) && !onProp(x, y)) cands.push([x, y]);
    }
  for (const chunk of SC.npcs) {
    for (let k = 0; k < 200 && cands.length; k++) {
      const [x, y] = cands[Math.floor(rand() * cands.length)];
      if (npcs.some(n => Math.hypot(n.pos[0] - x, (n.pos[1] - y) * 2) < 90)) continue;
      npcs.push({chunk, slot: npcs.length + 1, pos: [x, y], prev: [x, y], home: [x, y], dir: Math.floor(rand() * 4), phase: 0, stepAt: 0, run: 0, wait: rand() * 2000});
      break;
    }
  }
}
function npcTick(n, now) {
  if (now - n.stepAt < NPC_STEP_MS) return;
  n.prev = [...n.pos];
  if (n.wait > 0) { n.wait -= NPC_STEP_MS; n.stepAt = now; n.phase = 0; return; }
  if (n.run <= 0) { n.dir = Math.floor(rand() * 4); n.run = 2 + Math.floor(rand() * 7); if (rand() < 0.3) { n.wait = 600 + rand() * 2200; return; } }
  const [dx, dy] = DIRS[n.dir], nx = n.pos[0] + dx, ny = n.pos[1] + dy;
  n.stepAt = now;
  const far = Math.hypot(nx - n.home[0], (ny - n.home[1]) * 2) > (SC.indoor ? 160 : 220);
  if (!walkable(nx, ny) || onProp(nx, ny) || occupiedBy(nx, ny, n) || far) { n.run = 0; n.phase = 0; return; }
  n.pos = [nx, ny]; n.phase = n.phase % 4 + 1; n.run--;
}

async function main() {
  document.title = '仙剑 2.5D · ' + SC.title;
  document.querySelectorAll('#scenes button').forEach(b => b.classList.toggle('on', b.dataset.scene === sceneId));
  const assets = await new HDAssets().load();
  await Promise.all([2, ...SC.npcs].map(c => assets.preloadChunk('mgo', c)));
  collision = await fetch(`/resources/pal98-reference/map-${MAP_ID}-collision.json`).then(r => r.json());
  const [{canvas: colorCanvas, regions}, depthImg, depthSImg] = await Promise.all([
    composeColor(), loadImage(`../data/map${MAP_ID}-depth.png`), loadImage(`../data/map${MAP_ID}-depth-smooth.png`)]);
  if (gl.getParameter(gl.MAX_TEXTURE_SIZE) < 2048 * SCALE) throw Error('设备最大贴图尺寸不足');
  const canopy = findCanopy(depthImg, colorCanvas); depthData = canopy.depth;
  if (SC.stairs) stairs = (await fetch('/resources/pal98-reference/inn-stairs.json').then(r => r.json())).stairs;
  // 镜头边界：室内限制在主角所在的那张房间高清图内，不露黑边
  const home = regions.find(r => SC.start[0] >= r.x && SC.start[0] <= r.x + r.width && SC.start[1] >= r.y && SC.start[1] <= r.y + r.height);
  if (SC.indoor && home) bounds = [home.x, home.y, home.x + home.width, home.y + home.height];
  hero.pos = nearestWalkable(SC.start); hero.prev = [...hero.pos];
  spawnNpcs();
  const prog = program(); gl.useProgram(prog);
  const U = new Proxy({}, {get: (o, k) => o[k] ??= gl.getUniformLocation(prog, k)});
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

  const texColor = texture(colorCanvas);
  if (SC.variants) {   // 版本切换：重新上传颜色贴图（深度、碰撞都来自原版，不变）
    const box = $('#variants'); box.hidden = false; const cache = {drafts: colorCanvas};
    const pick = async v => { cache[v] ??= await variantCanvas(v); gl.bindTexture(gl.TEXTURE_2D, texColor); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cache[v]); state.variant = v; box.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === v)); };
    box.querySelectorAll('button').forEach(b => b.onclick = () => pick(b.dataset.v));
    addEventListener('keydown', e => { const i = '1234567'.indexOf(e.key); if (i >= 0) pick(SC.variants[i]); });
    state.pickVariant = pick; pick('sr');
  }
  const texDepth = texture(depthImg, {nearest: true});
  const texDepthS = texture(depthSImg, {nearest: true});
  const texFol = rawTexture(1024, 1024, foliageMask(depthData, colorCanvas), false);
  waterData = SC.water ? await waterMask(depthData) : null;
  const texWater = rawTexture(2048, 2048, waterData || new Uint8Array(2048 * 2048 * 4), false);
  if (waterData) { npcs.length = 0; spawnNpcs(); }   // 有了水域遮罩后重新放置 NPC，避免出生在水里
  const coll = new Uint8Array(64 * 256 * 4);
  collision.forEach((row, y) => row.forEach((b, x) => { coll[(y * 64 + x) * 4] = b ? 255 : 0; coll[(y * 64 + x) * 4 + 3] = 255; }));
  const texColl = rawTexture(64, 256, coll, true);

  const atlas = document.createElement('canvas'); atlas.width = SLOT_W * HS * MAXS; atlas.height = SLOT_H * HS;
  const ag = atlas.getContext('2d');
  const texSpr = texture(atlas, {premul: true});
  const slotKey = [];
  function drawSlot(o) {
    let frame = o.dir * 3 + (o.phase ? WALK[(o.phase - 1) % 4] : 0); const key = o.chunk + ':' + frame;
    if (slotKey[o.slot] === key) return false;
    const a = assets.frames.get(`mgo:${o.chunk}:${frame}`); if (!a) return false;
    const [lw, lh] = a.logicalSize, [ax, ay] = a.anchor ?? [lw / 2, lh];
    ag.setTransform(1, 0, 0, 1, 0, 0); ag.clearRect(o.slot * SLOT_W * HS, 0, SLOT_W * HS, SLOT_H * HS);
    ag.setTransform(HS, 0, 0, HS, o.slot * SLOT_W * HS, 0);
    if (!assets.draw(ag, 'mgo', o.chunk, frame, 20 - ax, 60 - (ay - 4), lw, lh)) return false;
    slotKey[o.slot] = key; return true;
  }

  const fxCanvas = $('#fx'); const fx = createFx(fxCanvas, canopy, SC.indoor);
  let lastNow = performance.now(), sunVec = [0, -1, 1], fxState = null;
  setInterval(() => { const now = performance.now(), dt = Math.min(0.1, (now - lastNow) / 1000); lastNow = now; if (fxState) fx.update(dt, fxState); }, 33);
  $('#loading').remove();
  let frames = 0, fpsT = performance.now();
  function stairTick(now) {
    if (stairRun) {
      if (now - hero.stepAt < STEP_MS) return true;
      const st = stairRun.stair.steps[stairRun.i++];
      hero.prev = [...hero.pos]; hero.stepAt = now; hero.dir = stairRun.dir;
      hero.pos = [hero.pos[0] + st.dx, hero.pos[1] + st.dy]; hero.phase = hero.phase % 4 + 1;
      if (stairRun.i >= stairRun.stair.steps.length) { stairRun = null; stairArmed = false; stairUses++; }
      return true;
    }
    const hit = stairs.find(s => Math.abs(hero.pos[0] - s.eventWorld[0]) + 2 * Math.abs(hero.pos[1] - s.eventWorld[1]) < 16);
    if (!hit) { stairArmed = true; return false; }
    if (!stairArmed || now - hero.stepAt < STEP_MS) return false;
    // 原脚本方向编号：0 下 1 左 2 上 3 右 → 演示用斜向四方向：上楼(左上)=1，下楼(右下)=3
    stairRun = {stair: hit, i: 0, dir: hit.totalDelta[0] < 0 ? 1 : 3};
    return true;
  }
  function heroStep(now) {
    if (stairTick(now)) return;
    if (held === null || now - hero.stepAt < STEP_MS) return;
    hero.dir = held; const [dx, dy] = DIRS[held], nx = hero.pos[0] + dx, ny = hero.pos[1] + dy;
    hero.prev = [...hero.pos]; hero.stepAt = now;
    if (walkable(nx, ny) && !occupiedBy(nx, ny, hero)) { hero.pos = [nx, ny]; hero.phase = hero.phase % 4 + 1; steps++; } else { blockedSteps++; hero.phase = 0; }
  }
  setInterval(() => { const now = performance.now(); heroStep(now); if (held === null && now - hero.stepAt > STEP_MS * 1.5) { hero.phase = 0; hero.prev = [...hero.pos]; } if (state.npc) npcs.forEach(n => npcTick(n, now)); }, 16);

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, state.perf ? 0.75 : 1.5);
    const w = Math.round(canvas.clientWidth * dpr), h = Math.round(canvas.clientHeight * dpr);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    if (fxCanvas.width !== w || fxCanvas.height !== h) { fxCanvas.width = w; fxCanvas.height = h; }
  }
  const lerpPos = (o, now, ms) => { const t = Math.min(1, (now - o.stepAt) / ms); return [o.prev[0] + (o.pos[0] - o.prev[0]) * t, o.prev[1] + (o.pos[1] - o.prev[1]) * t]; };

  function frame(now) {
    resize();
    const actors = [hero, ...(state.npc ? npcs : [])];
    let dirty = false; for (const o of actors) dirty = drawSlot(o) || dirty;
    if (dirty) { gl.bindTexture(gl.TEXTURE_2D, texSpr); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, atlas); }
    const rp = lerpPos(hero, now, STEP_MS);
    const aspect = canvas.width / canvas.height;
    const bw = bounds[2] - bounds[0], bh = bounds[3] - bounds[1];
    let viewH = (aspect < 1.4 ? 300 : 250) * state.zoom; viewH = Math.min(viewH, 2000, 2000 / aspect, bh, bw / aspect);
    const viewW = viewH * aspect;
    const target = [rp[0] - viewW / 2, rp[1] - 25 - viewH / 2];
    cam = cam ? [cam[0] + (target[0] - cam[0]) * 0.15, cam[1] + (target[1] - cam[1]) * 0.15] : target;
    // 迷宫对比：和原版一样，人物始终在画面中间（地图边上露黑边），不夹住镜头
    if (!SC.variants && !SC.free) cam = [Math.max(bounds[0], Math.min(bounds[2] - viewW, cam[0])), Math.max(bounds[1], Math.min(bounds[3] - viewH, cam[1]))];

    gl.viewport(0, 0, canvas.width, canvas.height);
    [[texColor, 'uColor'], [texDepth, 'uDepth'], [texSpr, 'uSprTex'], [texColl, 'uColl'], [texDepthS, 'uDepthS'], [texFol, 'uFol'], [texWater, 'uWater']].forEach(([t, n], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(U[n], i); });
    gl.uniform2f(U.uCam, cam[0], cam[1]); gl.uniform2f(U.uView, viewW, viewH); gl.uniform2f(U.uSlot, SLOT_W, SLOT_H);
    gl.uniform1f(U.uSlots, MAXS);
    gl.uniform1i(U.uMode, state.mode);
    gl.uniform1f(U.uIndoor, SC.indoor ? 1 : 0);
    gl.uniform1f(U.uHasWater, SC.water ? 1 : 0); gl.uniform2fv(U.uFlow, SC.water ? SC.water.flow : [0, 0]);
    gl.uniform1f(U.uHasWF, SC.waterfall ? 1 : 0); gl.uniform4fv(U.uWF, SC.waterfall || [0, 0, 0, 1]);
    { const W = SC.windows; gl.uniform4f(U.uWall, W ? W.wall[0] : 0, W ? W.wall[1] : 0, W ? W.wall[2] : 0, W ? W.list.length : 0);
      const wl = new Float32Array(16); (W ? W.list : []).forEach((v, i) => wl.set(v, i * 4)); gl.uniform4fv(U.uWin, wl);
      gl.uniform3fv(U.uWinDir, W ? (() => { const d = W.dir, n = Math.hypot(...d); return d.map(v => v / n); })() : [0, 0, 1]); }
    gl.uniform1f(U.uZoom, state.zoom);
    gl.uniform1f(U.uShadowSteps, state.perf ? 14 : 30);
    gl.uniform1f(U.uSamples, state.perf ? 1 : 2);
    gl.uniform1f(U.uDof, state.dof && !state.perf ? 1 : 0);
    gl.uniform1f(U.uSway, state.sway ? 1 : 0);
    gl.uniform1f(U.uClouds, state.clouds && !SC.indoor ? 1 : 0);
    gl.uniform1f(U.uLantern, state.lantern ? 1 : 0);
    gl.uniform1f(U.uShowColl, state.collision ? 1 : 0);
    gl.uniform1f(U.uTime, now / 1000);
    { // 室外：太阳在北侧（西北→东北）；室内：同一方向当作窗光，影子更淡
      const tt = state.sunT, az = (-160 + 140 * tt) * Math.PI / 180;
      const el = (SC.indoor ? 64 + 10 * Math.sin(Math.PI * tt) : 24 + 30 * Math.sin(Math.PI * tt)) * Math.PI / 180; // 室内：高处窗户的柔光，影子短
      sunVec = [Math.cos(el) * Math.cos(az), Math.cos(el) * Math.sin(az), Math.sin(el)];
      gl.uniform3f(U.uSun, ...sunVec);
      const warm = 1 - Math.sin(Math.PI * tt);
      if (SC.indoor) gl.uniform3f(U.uSunCol, 1.0, 0.97, 0.92);
      else gl.uniform3f(U.uSunCol, 1.03 + 0.06 * warm, 1.01 - 0.05 * warm, 0.97 - 0.14 * warm);
    }
    const spr = actors.map(o => { const p = o === hero ? rp : lerpPos(o, now, NPC_STEP_MS); return [p[0], p[1], o.slot, 0]; }).sort((a, b) => a[1] - b[1]);
    gl.uniform1i(U.uSprCount, spr.length);
    gl.uniform4fv(U.uSpr, new Float32Array([...spr.flat(), ...new Array((MAXS - spr.length) * 4).fill(0)]));
    const lights = LIGHTS.map(([p, c], i) => {
      if (i === 0) return [[rp[0] + 8, rp[1] + 2, 30, state.lantern ? 170 : 0], c];
      const flick = 1 + Math.sin(now / 90 + i * 7) * 0.04 + Math.sin(now / 37 + i) * 0.03;
      return [p, [...c.slice(0, 3).map(v => v * flick), c[3]]];
    }).slice(0, 8);
    gl.uniform1i(U.uLightCount, lights.length);
    gl.uniform4fv(U.uLightPos, lights.flatMap(l => l[0]));
    gl.uniform4fv(U.uLightCol, lights.flatMap(l => l[1]));
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    // 浮尘也撒在窗光光柱里：由窗洞中心沿窗光方向落到地面，取中点作为浮尘区域
    const W = SC.windows, beamSpots = !W ? [] : W.list.map(([xa, xb, z0, z1]) => {
      const n = Math.hypot(...W.dir), L = W.dir.map(v => v / n), X = (xa + xb) / 2, zm = (z0 + z1) / 2, b = W.wall[1] + W.wall[2] * (X - W.wall[0]);
      const t = zm * 1.15 / L[2] / 2; return [X - L[0] * t, b - L[1] * t / 2, zm / 2, 200]; });
    fxState = {view: {x: cam[0], y: cam[1], w: viewW, h: viewH}, sun: sunVec, mode: state.fx ? state.mode : 0, hero: rp, perf: state.perf, leaves: true, lights: [...lights.slice(1).map(l => l[0]), ...beamSpots, ...beamSpots], waterfall: SC.waterfall || null};
    fx.draw(fxState);

    frames++;
    if (now - fpsT > 1000) { $('#stats').textContent = `${SC.title} · ${Math.round(frames * 1000 / (now - fpsT))} FPS · ${canvas.width}×${canvas.height} · 位置 ${hero.pos.join(',')}`; frames = 0; fpsT = now; }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  // ---------- 输入 ----------
  addEventListener('keydown', e => { const d = KEY[e.key]; if (d !== undefined) { held = d; e.preventDefault(); } });
  addEventListener('keyup', e => { if (KEY[e.key] === held) held = null; });
  for (const b of document.querySelectorAll('#pad button')) {
    const d = +b.dataset.dir;
    b.addEventListener('pointerdown', e => { held = d; b.classList.add('held'); b.setPointerCapture(e.pointerId); e.preventDefault(); });
    const up = () => { if (held === d) held = null; b.classList.remove('held'); };
    b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up); b.addEventListener('lostpointercapture', up);
  }
  const setZoom = z => { state.zoom = Math.max(1, Math.min(3, z)); document.querySelectorAll('#zooms button').forEach(x => x.classList.toggle('on', Math.abs(+x.dataset.z - state.zoom) < 0.05)); };
  setZoom(state.zoom);
  for (const b of document.querySelectorAll('#zooms button')) b.onclick = () => setZoom(+b.dataset.z);
  canvas.addEventListener('wheel', e => { setZoom(state.zoom * (e.deltaY > 0 ? 1.1 : 1 / 1.1)); e.preventDefault(); }, {passive: false});
  const touches = new Map(); let pinch0 = null;
  canvas.addEventListener('pointerdown', e => { touches.set(e.pointerId, [e.clientX, e.clientY]); if (touches.size === 2) { const [a, b] = [...touches.values()]; pinch0 = [Math.hypot(a[0] - b[0], a[1] - b[1]), state.zoom]; } });
  canvas.addEventListener('pointermove', e => { if (!touches.has(e.pointerId)) return; touches.set(e.pointerId, [e.clientX, e.clientY]); if (touches.size === 2 && pinch0) { const [a, b] = [...touches.values()]; setZoom(pinch0[1] * pinch0[0] / Math.max(10, Math.hypot(a[0] - b[0], a[1] - b[1]))); } });
  const lift = e => { touches.delete(e.pointerId); if (touches.size < 2) pinch0 = null; };
  canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift);
  $('#sun').value = state.sunT; $('#sun').oninput = e => { state.sunT = +e.target.value; };
  for (const b of document.querySelectorAll('#modes button')) b.onclick = () => { state.mode = +b.dataset.mode; document.querySelectorAll('#modes button').forEach(x => x.classList.toggle('on', x === b)); };
  for (const b of document.querySelectorAll('#toggles button')) { b.classList.toggle('on', !!state[b.dataset.t]); b.onclick = () => { state[b.dataset.t] = !state[b.dataset.t]; b.classList.toggle('on', state[b.dataset.t]); }; }

  window.pal25d = {
    state, scene: sceneId, get pos() { return [...hero.pos]; }, get stats() { return {steps, blockedSteps, stairUses, onStair: !!stairRun, npcs: npcs.map(n => ({chunk: n.chunk, pos: n.pos, walkable: walkable(...n.pos), onProp: onProp(...n.pos)}))}; },
    setMode(m) { document.querySelector(`#modes button[data-mode="${m}"]`).click(); },
    setZoom, setSun(t) { state.sunT = t; $('#sun').value = t; },
    walk(d, n) { return new Promise(res => { held = d; setTimeout(() => { held = null; res([...hero.pos]); }, n * STEP_MS + 20); }); },
    teleport(x, y) { if (!walkable(x, y)) return false; hero.pos = [x, y]; hero.prev = [x, y]; cam = null; return true; },
    walkable, onProp, fx,
  };
}
main().catch(e => { console.error(e); const l = $('#loading'); if (l) l.textContent = '出错：' + e.message; });
