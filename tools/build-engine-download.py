"""Resumable parallel byte-range download of the pinned official Windows SDK.
No unverified mirrors; each response must confirm the requested Content-Range.
"""
from pathlib import Path
import urllib.request,concurrent.futures,os,time,hashlib
ROOT=Path(__file__).resolve().parents[1]
URL='https://storage.googleapis.com/webassembly/emscripten-releases-builds/win/aaa43392544d695232b70eda706d751f18980c2a/wasm-binaries.zip'
SIZE=641817859;CHUNK=8*1024*1024
OUT=ROOT/'vendor/emsdk-main/downloads/aaa43392544d695232b70eda706d751f18980c2a-wasm-binaries.zip'
PARTS=ROOT/'vendor/emsdk-main/downloads/sdk-parts';PARTS.mkdir(parents=True,exist_ok=True)
def part(i):
    a=i*CHUNK;b=min(SIZE,(i+1)*CHUNK)-1;p=PARTS/f'{i:03d}.part'
    if p.exists() and p.stat().st_size==b-a+1:return p
    for retry in range(4):
        try:
            request=urllib.request.Request(URL,headers={'Range':f'bytes={a}-{b}'})
            with urllib.request.urlopen(request,timeout=120) as r:
                if r.status!=206 or r.headers.get('Content-Range')!=f'bytes {a}-{b}/{SIZE}':raise ValueError('server did not honor exact byte range')
                with p.open('wb') as f:
                    while block:=r.read(1024*1024):f.write(block)
            if p.stat().st_size!=b-a+1:raise ValueError('incomplete range')
            print('downloaded',i,flush=True);return p
        except Exception:
            if retry==3:raise
            time.sleep(1+retry)
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:parts=list(pool.map(part,range((SIZE+CHUNK-1)//CHUNK)))
with OUT.open('wb') as target:
    for p in parts:
        with p.open('rb') as source:
            while block:=source.read(1024*1024):target.write(block)
assert OUT.stat().st_size==SIZE
print('SDK zip complete',SIZE,hashlib.sha256(OUT.read_bytes()).hexdigest(),flush=True)
