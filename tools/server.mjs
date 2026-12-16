import http from 'node:http';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const mime = {'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.png':'image/png','.svg':'image/svg+xml','.webp':'image/webp','.wasm':'application/wasm','.json':'application/json','.ttf':'font/ttf','.ogg':'audio/ogg','.wav':'audio/wav','.zip':'application/zip'};
http.createServer(async(req,res)=>{
  try {
    const url = new URL(req.url,'http://localhost');
    const relative = decodeURIComponent(url.pathname).replace(/^\/+/, '') || 'index.html';
    // Serve only the app and the explicitly downloaded upstream web runtime.
    if (!['index.html','app/','engine/dist/','vendor/sdlpal-web/','resources/yuhang/','resources/pal98-reference/','resources/pal98-hd/','resources/newpal-preview/','resources/pal98-runtime.zip'].some(p=>relative===p||relative.startsWith(p.endsWith('/')?p:'\0'))) throw Error('not public');
    const target=path.resolve(root,relative);
    if (!target.startsWith(root+path.sep) || relative.split(/[\\/]/).some(p=>p.startsWith('.'))) throw Error('invalid path');
    const body=await fs.readFile(target);
    res.writeHead(200,{'Content-Type':mime[path.extname(target)]||'application/octet-stream','Cache-Control':'no-store'});res.end(body);
  }catch{res.writeHead(404);res.end('Not found');}
}).listen(Number(process.env.PAL_PORT||4173),process.env.PAL_HOST||'127.0.0.1',()=>console.log('PAL: http://127.0.0.1:'+(process.env.PAL_PORT||4173)));
