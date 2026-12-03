from pathlib import Path
p=Path('app/experiments/yuhang-3d-town/town.mjs');s=p.read_text(encoding='utf-8')
s=s.replace("const houses=[{s:[1304,928],w:11,d:7},{s:[896,944],w:7,d:6},{s:[1336,1248],w:10,d:6},{s:[912,1440],w:9,d:6},{s:[1224,1552],w:10,d:6},{s:[1560,1664],w:10,d:6}];", "const houses=[];")
start=s.index('houses.forEach(house);');end=s.index('const sceneBuffer=',start)
s=s[:start]+'''// One reconstructed inn occupies its original footprint, not six guessed boxes.
const innOrigin=[944,576],innFloor=[[200,265],[420,365],[525,310],[305,210]],lift=65/19.5959179423;
const innVertex=(p,h=0)=>{const[x,z]=world(p[0]+944,p[1]+576);return[x,h,z]};
const a=innVertex(innFloor[0]),b=innVertex(innFloor[1]),c=innVertex(innFloor[2]),d=innVertex(innFloor[3]);
const up=v=>[v[0],lift,v[2]],A=up(a),B=up(b),C=up(c),D=up(d);
// Closed walls, two roof slopes, and gable ends are genuine world-space solids.
quad(a,b,B,A,rgb('ac8a62'));quad(b,c,C,B,rgb('96754f'));quad(c,d,D,C,rgb('96754f'));quad(d,a,A,D,rgb('ac8a62'));
const ridge1=[(A[0]+D[0])/2,lift+2.4,(A[2]+D[2])/2],ridge2=[(B[0]+C[0])/2,lift+2.4,(B[2]+C[2])/2];
quad(A,B,ridge2,ridge1,rgb('777b6c'));quad(D,ridge1,ridge2,C,rgb('686c5f'));tri(B,C,ridge2,rgb('866143'));tri(A,ridge1,D,rgb('866143'));
houses.push({x:(a[0]+c[0])/2,z:(a[2]+c[2])/2,w:Math.abs(a[0]-c[0]),d:Math.abs(a[2]-c[2])});
const innStart=groundVertexCount,innEnd=verts.length/9;
for(const s of [[1022,706],[1500,1025]])tree(s,1.05);
''' +s[end:]
s=s.replace('pos=[1040,1240]','pos=[1216,928]').replace('pitch=Math.atan(1/Math.sqrt(2)),zoom=17','pitch=Math.PI/6,zoom=12')
s=s.replace('x>=300&&x<=1900&&y>=650&&y<=1840','x>=960&&x<=1600&&y>=600&&y<=1072')
loc=s.index('let pos=')
new='''// Compose the actual active map1 art in final registry order, preserving world coordinates.
const floor=document.createElement('canvas');floor.width=4096;floor.height=4096;const fg=floor.getContext('2d');fg.scale(2,2);
const manifest=await fetch('/resources/pal98-hd/scenes/manifest.json').then(r=>r.json());
const sourceRecords=[];for(const seg of manifest.segments.filter(e=>e.map===1&&e.active)){const im=await new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=reject;i.src='/resources/pal98-hd/'+seg.image;});fg.drawImage(im,seg.x,seg.y,seg.width,seg.height);sourceRecords.push({image:seg.image,world:[seg.x,seg.y,seg.width,seg.height],source:[im.width,im.height]});}
const originalArt=document.createElement('canvas');originalArt.width=4096;originalArt.height=4096;originalArt.getContext('2d').drawImage(floor,0,0);
// Remove only the reconstructed inn and two tree projections from the floor.
function erase(mask,sample){fg.save();fg.beginPath();mask.forEach(([x,y],i)=>fg[i?'lineTo':'moveTo'](x+944,y+576));fg.closePath();fg.clip();const patch=document.createElement('canvas');patch.width=sample[2]*2;patch.height=sample[3]*2;patch.getContext('2d').drawImage(originalArt,(sample[0]+944)*2,(sample[1]+576)*2,sample[2]*2,sample[3]*2,0,0,patch.width,patch.height);fg.fillStyle=fg.createPattern(patch,'repeat');fg.fillRect(944,576,672,512);fg.restore();}
erase([[245,115],[335,120],[550,230],[525,240],[525,310],[420,365],[200,265],[200,200],[175,185]],[130,90,30,25]);
erase([[25,40],[36,5],[97,3],[121,30],[117,71],[88,91],[86,125],[78,131],[72,91],[41,78]],[130,90,30,25]);
erase([[505,348],[520,322],[550,310],[588,319],[607,342],[604,371],[574,399],[565,441],[556,451],[549,441],[550,401],[523,385]],[470,400,25,25]);
function artTexture(im){const tx=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tx);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);for(const[p,v]of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,p,v);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);return tx;}
const floorTexture=artTexture(floor),innTexture=artTexture(originalArt);
const artProg=program('attribute vec3 p;uniform mat4 vp;uniform float projected;varying vec2 uv;void main(){gl_Position=vp*vec4(p,1.);float x=16.*(p.x-p.z+70.);float y=8.*(p.x+p.z+150.)-projected*p.y*19.59591794;uv=vec2(x/2048.,1.-y/2048.);}', 'precision mediump float;uniform sampler2D tex;varying vec2 uv;void main(){gl_FragColor=texture2D(tex,uv);}');
function drawArt(vp,tex,start,count,projected){gl.useProgram(artProg);gl.uniformMatrix4fv(gl.getUniformLocation(artProg,'vp'),false,vp);gl.uniform1f(gl.getUniformLocation(artProg,'projected'),projected);gl.bindBuffer(gl.ARRAY_BUFFER,sceneBuffer);const a=gl.getAttribLocation(artProg,'p');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,3,gl.FLOAT,false,36,0);gl.bindTexture(gl.TEXTURE_2D,tex);gl.drawArrays(gl.TRIANGLES,start,count);}
'''
s=s[:loc]+new+s[loc:]
s=s.replace('gl.drawArrays(gl.TRIANGLES,0,groundVertexCount);castShadows(vp);bindScene();gl.uniformMatrix4fv(vpLoc,false,vp);gl.drawArrays(gl.TRIANGLES,groundVertexCount,vertexCount-groundVertexCount);','drawArt(vp,floorTexture,0,groundVertexCount,0);castShadows(vp);drawArt(vp,innTexture,innStart,innEnd-innStart,1);bindScene();gl.uniformMatrix4fv(vpLoc,false,vp);gl.drawArrays(gl.TRIANGLES,innEnd,vertexCount-innEnd);')
s=s.replace('cameraControls:false,viewport:','cameraControls:false,terrain:"active official map1 textures in world coordinates",sourceRecords,reconstructed:["inn","far-tree","near-tree"],viewport:')
p.write_text(s,encoding='utf-8')
