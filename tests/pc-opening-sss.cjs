// Read-only original SSS/DATA evidence; run after pc-opening-trace.cjs.
const fs=require('node:fs'),crypto=require('node:crypto');
const dir=process.env.PAL_TRACE_DIR||'qa/pc-remaster-stage1/trace',sss=fs.readFileSync('resources/pal98-runtime/sss.mkf'),data=fs.readFileSync('resources/pal98-runtime/data.mkf');
const chunk=(b,i)=>b.subarray(b.readUInt32LE(i*4),b.readUInt32LE(i*4+4)),words=b=>Array.from({length:b.length/2},(_,i)=>b.readUInt16LE(i*2));
const events=chunk(sss,0),scenes=chunk(sss,1),scripts=chunk(sss,4),roles=chunk(data,3),targets=[],changes=[];
for(let i=0;i<events.length/32;i++){let w=words(events.subarray(i*32,i*32+32));if([193,627,628].includes(w[8]))targets.push({id:i+1,words:w});}
for(let i=0;i<scripts.length/8;i++){let w=words(scripts.subarray(i*8,i*8+8));if(w[0]===0x65&&w[1]===0)changes.push({index:i,words:w});}
const rows=[];for(const [start,end]of [[4,19],[3545,3734]])for(let i=start;i<=end;i++)rows.push({index:i,hexIndex:i.toString(16),words:words(scripts.subarray(i*8,i*8+8))});
const result={sha256:{sss:crypto.createHash('sha256').update(sss).digest('hex'),data:crypto.createHash('sha256').update(data).digest('hex')},targets,changes,scenes:[1,2].map(i=>({scene:i,words:words(scenes.subarray((i-1)*8,i*8))})),scripts:rows,initialRoles:{avatar:words(roles.subarray(0,12)),battleSprite:words(roles.subarray(12,24)),sceneSprite:words(roles.subarray(24,36))}};
fs.writeFileSync(dir+'/sss-opening.json',JSON.stringify(result,null,2));
const r=JSON.parse(fs.readFileSync(dir+'/runtime.json')),m=JSON.parse(fs.readFileSync('resources/pal98-catalog/mgo/manifest.json')),sequence=[];let last='';for(const row of r.rows){let k=row.draws.map(d=>`${d.chunk}:${d.frame}`).join(',');if(k!==last){sequence.push({elapsedMs:Math.round(row.time-r.rows[0].time),scene:row.scene,frame:row.frame,draws:row.draws});last=k;}}
fs.writeFileSync(dir+'/sequence-and-anchors.json',JSON.stringify({sourceGeometry:m.assets.filter(a=>[2,193,627,628].includes(a.chunk)),sequence},null,2));
console.log('Saved original script, source hashes, all role0 sprite assignments, runtime sequence and source anchors.');
