// pal-25d 独立预览/审图服务。开放 pal-25d/ 与只读的正式资源；审图结果只允许写入 plan/review/。不改动 tools/server.mjs。
// 用法：node pal-25d/tools/serve.mjs   原型 http://127.0.0.1:4190/pal-25d/proto/   审图 http://127.0.0.1:4190/pal-25d/review/
// 局域网手机访问：先设置 PAL25D_HOST=0.0.0.0
import http from 'node:http';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const mime = {'.html': 'text/html; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.json': 'application/json; charset=utf-8', '.md': 'text/markdown; charset=utf-8'};
const allow = ['pal-25d/', 'app/hd-assets.mjs', 'resources/pal98-hd/', 'resources/pal98-reference/', 'plan/review/', 'plan/inventory/'];
const port = Number(process.env.PAL25D_PORT || 4190), host = process.env.PAL25D_HOST || '127.0.0.1';
const reviewDir = path.join(root, 'plan', 'review');
const send = (res, code, body, type = 'application/json; charset=utf-8') => { res.writeHead(code, {'Content-Type': type, 'Cache-Control': 'no-store'}); res.end(body); };

async function listJson(dir, re) {
  try { return (await fs.readdir(path.join(root, dir))).filter(f => re.test(f)).map(f => dir + f); } catch { return []; }
}

http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://x');
    // 审图：列出可审的检查结果和已有审图记录
    if (req.method === 'GET' && url.pathname === '/review-index') {
      const [regions, sprites, reviews] = await Promise.all([
        listJson('pal-25d/data/check/', /^map\d+-regions\.json$/), listJson('pal-25d/data/sprites/', /^(mgo|f|abc)-\d+\.json$/), listJson('plan/review/', /\.json$/)]);
      return send(res, 200, JSON.stringify({regions, sprites, reviews}));
    }
    // 审图：保存结果（只允许写 plan/review/<kind>-<id>.json）
    if (req.method === 'POST' && url.pathname === '/review-save') {
      let body = ''; for await (const c of req) { body += c; if (body.length > 200000) throw Error('too large'); }
      const d = JSON.parse(body);
      if (!/^(region|sprite)$/.test(d.kind) || !/^[\w.\-]{1,120}$/.test(String(d.id)) || !/^(pass|rework|skip)$/.test(d.verdict)) return send(res, 400, '{"error":"bad input"}');
      const rec = {kind: d.kind, id: String(d.id), map: d.map ?? null, chunk: d.chunk ?? null, verdict: d.verdict,
        badFrames: Array.isArray(d.badFrames) ? d.badFrames.filter(Number.isInteger).slice(0, 64) : [],
        note: String(d.note || '').slice(0, 2000), source: String(d.source || '').slice(0, 300), reviewedAt: new Date().toISOString()};
      await fs.mkdir(reviewDir, {recursive: true});
      const file = path.join(reviewDir, `${rec.kind}-${rec.id}.json`);
      if (!file.startsWith(reviewDir + path.sep)) return send(res, 400, '{"error":"bad path"}');
      await fs.writeFile(file, JSON.stringify(rec, null, 1), 'utf8');
      return send(res, 200, JSON.stringify({ok: true, file: 'plan/review/' + path.basename(file)}));
    }
    // 用户决定页（2026-12-07）：整份保存到 plan/review/decisions-<日期>.json，读回用于恢复已选项
    if (url.pathname === '/decision') {
      const name = url.searchParams.get('file') || '';
      if (!/^decisions-\d{4}-\d{2}-\d{2}$/.test(name)) return send(res, 400, '{"error":"bad name"}');
      const file = path.join(reviewDir, name + '.json');
      if (req.method === 'GET') { try { return send(res, 200, await fs.readFile(file, 'utf8')); } catch { return send(res, 200, '{"items":{}}'); } }
      if (req.method === 'POST') {
        let body = ''; for await (const c of req) { body += c; if (body.length > 300000) throw Error('too large'); }
        const d = JSON.parse(body), items = {};
        for (const [k, v] of Object.entries(d.items || {})) if (/^[\w.\-]{1,80}$/.test(k)) items[k] = {choice: String(v.choice || '').slice(0, 40), note: String(v.note || '').slice(0, 2000), label: String(v.label || '').slice(0, 200), at: String(v.at || '').slice(0, 40)};
        await fs.mkdir(reviewDir, {recursive: true});
        await fs.writeFile(file, JSON.stringify({savedAt: new Date().toISOString(), items}, null, 1), 'utf8');
        return send(res, 200, JSON.stringify({ok: true, n: Object.keys(items).length}));
      }
    }
    if (req.method !== 'GET') return send(res, 405, '{}');
    const rel = decodeURIComponent(url.pathname).replace(/^\/+/, '') || 'pal-25d/proto/index.html';
    if (!allow.some(p => rel === p || (p.endsWith('/') && rel.startsWith(p)))) throw 0;
    const target = path.resolve(root, rel.endsWith('/') ? rel + 'index.html' : rel);
    if (!target.startsWith(root + path.sep) || rel.split(/[\\/]/).some(p => p.startsWith('.'))) throw 0;
    const body = await fs.readFile(target);
    send(res, 200, body, mime[path.extname(target)] || 'application/octet-stream');
  } catch { send(res, 404, 'Not found', 'text/plain'); }
}).listen(port, host, () => console.log(`pal-25d: http://127.0.0.1:${port}/pal-25d/proto/  审图: http://127.0.0.1:${port}/pal-25d/review/`));
