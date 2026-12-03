import fs from 'node:fs/promises';
export async function connect(){
 const pages=await (await fetch('http://127.0.0.1:9227/json/list')).json();const page=pages.find(p=>p.url.startsWith('https://appassets.androidplatform.net/'));
 if(!page)throw Error('PAL98 QA WebView is not open');const socket=new WebSocket(page.webSocketDebuggerUrl),pending=new Map();let id=0;
 socket.onmessage=e=>{const m=JSON.parse(e.data);const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result);}};
 await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
 const command=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;const timer=setTimeout(()=>{pending.delete(n);reject(Error('CDP timeout: '+method));},30000);pending.set(n,{resolve,reject,timer});socket.send(JSON.stringify({id:n,method,params}));});
 const evaluate=async expression=>{const r=await command('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;};
 const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const wait=async(expression,timeout=60000)=>{const until=Date.now()+timeout;while(Date.now()<until){if(await evaluate(expression))return;await delay(400);}throw Error('Condition timed out: '+expression);};
 const tap=async selector=>{const p=await evaluate(`(()=>{const r=document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);await command('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{...p,id:1}]});await command('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await delay(700);};
 const screenshot=async path=>{const r=await command('Page.captureScreenshot',{format:'png'});await fs.writeFile(path,Buffer.from(r.data,'base64'));};
 return {command,evaluate,delay,wait,tap,screenshot,close:()=>socket.close()};
}
