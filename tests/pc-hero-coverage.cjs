// Read-only index of all original script assignments to the lead role.
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const source = 'resources/pal98-runtime/';
const dir = 'qa/pc-remaster-stage1/';
const sss = fs.readFileSync(source + 'sss.mkf');
const data = fs.readFileSync(source + 'data.mkf');
const messages = fs.readFileSync(source + 'm.msg');
const catalog = JSON.parse(fs.readFileSync('resources/pal98-catalog/mgo/manifest.json', 'utf8'));
const portraits = JSON.parse(fs.readFileSync('resources/pal98-catalog/rgm/manifest.json', 'utf8'));
const fight = JSON.parse(fs.readFileSync('resources/pal98-catalog/f/manifest.json', 'utf8'));
const registry = JSON.parse(fs.readFileSync('resources/pal98-hd/manifest.json', 'utf8'));
const chunk = (archive, index) => archive.subarray(archive.readUInt32LE(index*4), archive.readUInt32LE((index+1)*4));
const events = chunk(sss, 0);
const scenes = chunk(sss, 1);
const offsets = chunk(sss, 3);
const scripts = chunk(sss, 4);
const words = (buffer, at, count) => Array.from({length:count}, (_, i)=>buffer.readUInt16LE(at+i*2));
const script = i => words(scripts, i*8, 4);
const decoder = new TextDecoder('gb18030');
const message = i => decoder.decode(messages.subarray(offsets.readUInt32LE(i*4), offsets.readUInt32LE(i*4+4)));
const indexed = [];
for (let i=1; i<scripts.length/8; i++) {
  const row = script(i);
  if(row[0]!==0x65 || row[1]!==0) continue;
  const context = [];
  const neighbors = [];
  for(let j=Math.max(1,i-24); j<Math.min(i+27,scripts.length/8); j++){
    const cmd=script(j);
    neighbors.push({script:j,words:cmd});
    if(cmd[0]===0xffff && cmd[1]+1<offsets.length/4) context.push({script:j,message:cmd[1],text:message(cmd[1])});
  }
  indexed.push({script:i,chunk:row[2],words:row,dialogue:context,neighbors});
}
const groups = [...new Set(indexed.map(row=>row.chunk))].sort((a,b)=>a-b).map(id=>{
  const group=catalog.assets.find(row=>row.chunk===id);
  const assignments=indexed.filter(row=>row.chunk===id).map(row=>row.script);
  const eventAppearances=[];
  for(let i=0; i<events.length/32; i++){
    const row=words(events,i*32,16);
    if(row[8]!==id) continue;
    let scene=1;
    while(scene<scenes.length/8 && scenes.readUInt16LE(scene*8+6)<=i)scene++;
    eventAppearances.push({event:i+1,scene,map:scenes.readUInt16LE((scene-1)*8),x:row[1],y:row[2],trigger:row[4],auto:row[5],frames:row[9],initialFrame:row[11]});
  }
  return {chunk:id,assignments,appearance:group?.atlas,sourceSHA256:group?.sourceSHA256,
    frameCount:group?.frames.length??0,frames:group?.frames.map(row=>({...row,registered:registry.assets[row.id]?.image??null})),
    eventAppearances};
});
const hash = buffer => createHash('sha256').update(buffer).digest('hex');
const hero = {role:0,portrait:chunk(data,3).readUInt16LE(0),battleSprite:chunk(data,3).readUInt16LE(12),sceneSprite:chunk(data,3).readUInt16LE(24)};
hero.portraitFrames = portraits.assets.find(row=>row.chunk===hero.portrait)?.frames.length;
hero.battleFrames = fight.assets.find(row=>row.chunk===hero.battleSprite)?.frames.length;
const classification = JSON.parse(fs.readFileSync(dir+'hero-role-classification.json','utf8'));
for(const group of groups) group.assessment=classification[String(group.chunk)]??{scope:'unresolved'};
const result={sha256:{sss:hash(sss),data:hash(data),messages:hash(messages)},hero,indexed,groups,
  caveat:'A scene sprite assignment to role 0 proves resource use. It does not prove an actor change, costume change, or narrative path.'};
fs.writeFileSync(dir+'hero-coverage.json',JSON.stringify(result,null,2)+'\n');
console.log(groups.map(g=>[g.chunk,g.frameCount,g.frames?.filter(f=>f.registered).length,g.assignments.join(','),g.assessment.scope].join('\t')).join('\n'));

