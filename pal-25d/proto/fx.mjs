// v6 环境动态层：室外——飘落树叶（带地面影子，按原地图深度遮挡）、夜间萤火虫；室内——灯光附近的浮尘。
// 叠在 WebGL 画布上方的 2D 画布，镜头换算与主画面一致；不改动地面画面。
// 树叶出生点由原地图深度 + 高清图颜色自动找出（树冠像素），无需手工标注。
const ZS = 1.15;
const rnd = (a, b) => a + Math.random() * (b - a);

export function findCanopy(depthImg, colorCanvas) {
  const dc = document.createElement('canvas'); dc.width = dc.height = 2048;
  const dg = dc.getContext('2d', {willReadFrequently: true}); dg.drawImage(depthImg, 0, 0);
  const dd = dg.getImageData(0, 0, 2048, 2048).data;
  const cc = document.createElement('canvas'); cc.width = cc.height = 512;
  const cg = cc.getContext('2d', {willReadFrequently: true}); cg.drawImage(colorCanvas, 0, 0, 512, 512);
  const cd = cg.getImageData(0, 0, 512, 512).data;
  const pts = [];
  for (let y = 0; y < 2048; y += 6) for (let x = 0; x < 2048; x += 6) {
    const i = (y * 2048 + x) * 4;
    if (dd[i + 2] < 128) continue;
    const base = dd[i] * 256 + dd[i + 1], z = base - y;
    if (z < 35) continue;
    const ci = ((y >> 2) * 512 + (x >> 2)) * 4, r = cd[ci], g = cd[ci + 1], b = cd[ci + 2];
    if (g > r + 6 && g > b + 10) pts.push({x, base, z, r, g, b});
  }
  return {pts, depth: dd};
}

export function createFx(canvas, {pts: canopy, depth}, indoor = false) {
  const ctx = canvas.getContext('2d');
  const leaves = [], flies = [], dust = [], mist = [];
  let spawnAcc = 0, t = 0;
  // 出生点按 64x64 格分组：单棵树和大片树林生成落叶的机会相同
  const buckets = new Map();
  for (const c of canopy) { const k = (c.x >> 6) + ',' + ((c.base - c.z) >> 6); if (!buckets.has(k)) buckets.set(k, []); buckets.get(k).push(c); }
  const bucketList = [...buckets.values()].map(list => ({list, x: list[0].x, y: list[0].base - list[0].z}));
  // 原地图深度遮挡：屏幕点 (x,y) 上若有落地线比 groundY 更靠前的物体（屋檐等），则被挡住
  const covered = (x, y, groundY) => {
    const ix = x | 0, iy = y | 0; if (ix < 0 || iy < 0 || ix >= 2048 || iy >= 2048) return false;
    const i = (iy * 2048 + ix) * 4; if (depth[i + 2] < 128) return false;
    return depth[i] * 256 + depth[i + 1] > groundY + 1;
  };

  function spawnLeaf(view) {
    const vis = bucketList.filter(b => b.x > view.x - 60 && b.x < view.x + view.w + 60 && b.y > view.y - 80 && b.y < view.y + view.h + 20);
    if (!vis.length) return;
    const bl = vis[Math.floor(Math.random() * vis.length)].list, c = bl[Math.floor(Math.random() * bl.length)];
    const kind = Math.random();
    const col = kind < 0.3 ? [rnd(225, 250), rnd(170, 205), rnd(50, 80)]        // 黄叶
      : kind < 0.5 ? [rnd(215, 240), rnd(110, 140), rnd(40, 60)]                 // 橙红叶
      : [Math.min(255, c.r * 1.35 + 25), Math.min(255, c.g * 1.4 + 30), Math.min(255, c.b * 1.1 + 10)]; // 亮绿叶
    leaves.push({x: c.x + rnd(-6, 6), gy: c.base + rnd(-4, 6), z: c.z - rnd(0, Math.min(25, c.z - 10)),
      vz: -rnd(7, 13), ph: rnd(0, 6.28), spin: rnd(-3, 3), size: rnd(2.8, 4.2), col, landed: -1});
  }

  function update(dt, s) {
    t += dt;
    const gust = 1 + 0.6 * Math.sin(t * 0.37) + 0.3 * Math.sin(t * 1.3);
    const wind = [12 * gust, 4 * gust];
    if (indoor) { // 浮尘：在各盏灯附近缓慢漂浮、明灭
      const L = s.lights.filter(l => l[3] > 0 && l[3] < 260);
      while (L.length && dust.length < (s.perf ? 30 : 70)) { const l = L[Math.floor(Math.random() * L.length)]; dust.push({x: l[0] + rnd(-60, 60), gy: l[1] + rnd(-30, 30), z: rnd(10, l[2] + 30), ph: rnd(0, 6.28), life: rnd(4, 9), age: 0}); }
      for (let i = dust.length - 1; i >= 0; i--) { const D = dust[i]; D.age += dt; D.x += Math.sin(t * 0.4 + D.ph) * 3 * dt; D.z += (Math.cos(t * 0.3 + D.ph) * 2 - 0.6) * dt; if (D.age > D.life || D.z < 2) dust.splice(i, 1); }
      return;
    }
    if (s.leaves && canopy.length) {
      spawnAcc += dt * (s.perf ? 3 : 7);
      while (spawnAcc > 1) { spawnAcc--; if (leaves.length < (s.perf ? 50 : 120)) spawnLeaf(s.view); }
    }
    for (let i = leaves.length - 1; i >= 0; i--) {
      const L = leaves[i];
      if (L.landed < 0) {
        L.x += (wind[0] + Math.sin(t * 2.2 + L.ph) * 12) * dt;
        L.gy += (wind[1] * 0.5 + Math.cos(t * 1.7 + L.ph) * 3) * dt;
        L.z += L.vz * dt * (0.65 + 0.35 * Math.sin(t * 3 + L.ph));
        if (L.z <= 0) { L.z = 0; L.landed = t; }
      } else if (t - L.landed > 4) leaves.splice(i, 1);
    }
    // 瀑布：底部水雾（缓慢上升、飘散）与水花（向外抛落）
    if (s.waterfall) {
      const [x0, x1, , bot] = s.waterfall;
      for (let k = 0; k < (s.perf ? 2 : 5); k++) if (mist.length < (s.perf ? 60 : 140)) {
        const spray = Math.random() < 0.4;
        mist.push({x: rnd(x0 - 3, x1 + 3), gy: bot + rnd(-2, 3), z: rnd(0, 4), vx: rnd(-10, 10) * (spray ? 2 : 0.5), vz: spray ? rnd(18, 34) : rnd(4, 10),
          r: spray ? rnd(0.5, 0.9) : rnd(2, 4.5), spray, age: 0, life: spray ? rnd(0.5, 0.9) : rnd(2, 3.5)});
      }
      for (let i = mist.length - 1; i >= 0; i--) { const M = mist[i]; M.age += dt; M.x += (M.vx + wind[0] * 0.3) * dt; M.z += M.vz * dt; if (M.spray) M.vz -= 70 * dt; else M.r += dt * 1.5; if (M.age > M.life || M.z < 0) mist.splice(i, 1); }
    } else mist.length = 0;
    // 萤火虫（夜晚）
    if (s.mode === 2 && s.leaves) {
      while (flies.length < (s.perf ? 12 : 26)) flies.push({x: s.hero[0] + rnd(-170, 170), gy: s.hero[1] + rnd(-90, 90), z: rnd(4, 28), ph: rnd(0, 6.28), vx: rnd(-6, 6), vy: rnd(-3, 3)});
      for (const F of flies) {
        F.x += (F.vx + Math.sin(t * 0.9 + F.ph) * 8) * dt; F.gy += (F.vy + Math.cos(t * 0.7 + F.ph) * 4) * dt;
        F.z = Math.max(3, F.z + Math.sin(t * 1.3 + F.ph) * 6 * dt);
        if (Math.abs(F.x - s.hero[0]) > 220 || Math.abs(F.gy - s.hero[1]) > 130) { F.x = s.hero[0] + rnd(-170, 170); F.gy = s.hero[1] + rnd(-90, 90); }
      }
    } else flies.length = 0;
  }

  // 从空中一点投到地面的影子位置（与着色器同一太阳方向）
  const shadowAt = (x, gy, z, sun) => { const zt = z * ZS / Math.max(sun[2], 0.15); return [x - sun[0] * zt, gy - sun[1] * zt / 2]; };

  function draw(s) {
    const k = canvas.width / s.view.w;
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (s.mode === 0) return;
    ctx.setTransform(k, 0, 0, k, -s.view.x * k, -s.view.y * k);
    const day = s.mode === 1;
    if (indoor) {
      ctx.globalCompositeOperation = 'lighter';
      for (const D of dust) {
        if (covered(D.x, D.gy - D.z, D.gy)) continue;
        const a = Math.sin(Math.PI * D.age / D.life) * (0.55 + 0.45 * Math.sin(t * 2 + D.ph)) * (day ? 0.55 : 0.8);
        ctx.fillStyle = day ? `rgba(255,240,210,${a * 0.6})` : `rgba(255,200,130,${a * 0.7})`;
        ctx.beginPath(); ctx.arc(D.x, D.gy - D.z, 0.55, 0, 6.283); ctx.fill();
      }
      ctx.globalCompositeOperation = 'source-over';
      return;
    }
    if (day) { // 叶影（地面层）；落到屋顶/墙后的影子不画
      ctx.fillStyle = 'rgba(20,28,45,0.22)';
      for (const L of leaves) {
        if (L.landed >= 0) continue;
        const [sx, sy] = shadowAt(L.x, L.gy, L.z, s.sun);
        if (covered(sx, sy, sy)) continue;
        ctx.beginPath(); ctx.ellipse(sx, sy, L.size * 0.8, L.size * 0.4, 0, 0, 6.283); ctx.fill();
      }
    }
    for (const M of mist) { // 瀑布水雾、水花
      const a = (1 - M.age / M.life) * (M.spray ? 0.85 : 0.22) * (day ? 1 : 0.5);
      ctx.fillStyle = `rgba(240,248,255,${a})`; ctx.beginPath(); ctx.arc(M.x, M.gy - M.z, M.r, 0, 6.283); ctx.fill();
    }
    for (const L of leaves) { // 树叶：被屋檐等前方物体挡住时不画；落在屋顶位置的也不画
      if (covered(L.x, L.gy - L.z, L.gy)) continue;
      const fade = L.landed >= 0 ? Math.max(0, 1 - (t - L.landed) / 4) : 1;
      const dim = day ? 1 : 0.3;
      ctx.save(); ctx.translate(L.x, L.gy - L.z); ctx.rotate(L.spin * t + L.ph);
      ctx.scale(1, L.landed >= 0 ? 0.5 : 0.35 + 0.65 * Math.abs(Math.sin(t * 4 + L.ph)));
      ctx.fillStyle = `rgba(${L.col[0] * dim | 0},${L.col[1] * dim | 0},${L.col[2] * dim | 0},${0.95 * fade})`;
      ctx.beginPath(); ctx.moveTo(-L.size, 0); ctx.quadraticCurveTo(0, -L.size * 0.75, L.size, 0); ctx.quadraticCurveTo(0, L.size * 0.75, -L.size, 0); ctx.fill();
      ctx.strokeStyle = `rgba(${L.col[0] * dim * 0.55 | 0},${L.col[1] * dim * 0.55 | 0},${L.col[2] * dim * 0.5 | 0},${0.6 * fade})`; ctx.lineWidth = 0.35;
      ctx.beginPath(); ctx.moveTo(-L.size * 0.9, 0); ctx.lineTo(L.size * 0.9, 0); ctx.stroke();
      ctx.restore();
    }
    if (!day && flies.length) { // 萤火虫
      ctx.globalCompositeOperation = 'lighter';
      for (const F of flies) {
        const a = Math.max(0, Math.sin(t * 2.1 + F.ph)) ** 2;
        if (a < 0.02 || covered(F.x, F.gy - F.z, F.gy)) continue;
        const x = F.x, y = F.gy - F.z, g = ctx.createRadialGradient(x, y, 0, x, y, 6);
        g.addColorStop(0, `rgba(230,255,150,${0.9 * a})`); g.addColorStop(0.25, `rgba(170,240,90,${0.35 * a})`); g.addColorStop(1, 'rgba(120,200,60,0)');
        ctx.fillStyle = g; ctx.fillRect(x - 6, y - 6, 12, 12);
      }
      ctx.globalCompositeOperation = 'source-over';
    }
  }
  return {update, draw, get counts() { return {leaves: leaves.length, flies: flies.length, dust: dust.length, mist: mist.length, canopy: canopy.length, trees: bucketList.length}; }};
}
