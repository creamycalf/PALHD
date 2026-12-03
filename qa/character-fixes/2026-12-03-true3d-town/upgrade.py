from pathlib import Path
p=Path('app/experiments/yuhang-3d-town/town.mjs')
s=p.read_text(encoding='utf-8')
s=s.replace('antialias:true,preserveDrawingBuffer:true','antialias:true,preserveDrawingBuffer:true,stencil:true')
s=s.replace('varying vec3 norm;void main(){gl_Position=vp*vec4(p,1.);color=c;norm=n;}', 'varying vec3 norm;varying vec3 wp;void main(){gl_Position=vp*vec4(p,1.);color=c;norm=n;wp=p;}')
s=s.replace("const fs=`precision mediump float;varying vec3 color;varying vec3 norm;void main(){float d=max(0.,dot(normalize(norm),normalize(vec3(-.5,1.,.35))));gl_FragColor=vec4(color*(.48+.52*d),1.);}`;", "const fs=`precision mediump float;varying vec3 color;varying vec3 norm;varying vec3 wp;float hash(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}void main(){float d=max(0.,dot(normalize(norm),normalize(vec3(-.5,1.,.35))));float grain=hash(floor(wp*34.))*.055;float ao=mix(.77,1.,smoothstep(0.,.8,wp.y));gl_FragColor=vec4(color*(.52+.48*d)*ao+grain,1.);}`;")
s=s.replace("function tree(s,size=1)","function oldTree(s,size=1)")
insert='''
// Rounded, interlocking crowns have real depth; no camera-facing foliage planes.
function crown(x,y,z,rx,ry,rz,col){for(let j=0;j<9;j++)for(let i=0;i<16;i++){const at=(a,b)=>[x+Math.sin(a)*Math.cos(b)*rx,y+Math.cos(a)*ry,z+Math.sin(a)*Math.sin(b)*rz],a=j*Math.PI/9,b=(j+1)*Math.PI/9,c=i*Math.PI/8,d=(i+1)*Math.PI/8;quad(at(a,c),at(b,c),at(b,d),at(a,d),col);}}
function tree(s,size=1){const[x,z]=world(...s);box(x,0,z,.5,3.7,.5,rgb('735139'));box(x-.5,2.6,z,.9,.18,.2,rgb('735139'));crown(x,4.3,z,2.1*size,1.8*size,2*size,rgb('54713c'));crown(x-1.1*size,3.6,z+.4,1.5*size,1.4*size,1.5*size,rgb('476635'));crown(x+.9*size,4,z-.5,1.5*size,1.5*size,1.5*size,rgb('638046'));}
'''
s=s.replace('const collision=await',insert+'\nconst collision=await')
s=s.replace('k=.92+((col*17+row*13)%17)/110','k=.98+((col*17+row*13)%17)/800')
s=s.replace('houses.forEach(house);','const groundVertexCount=verts.length/9;\nhouses.forEach(house);\nfor(const h of houses){for(const dz of [-h.d/2,h.d/2])box(h.x,0,h.z+dz,h.w+.25,.24,.22,rgb("77766a"));for(const dx of [-h.w/2,h.w/2])box(h.x+dx,0,h.z,.22,.24,h.d,rgb("77766a"));box(h.x,3.45,h.z,h.w+1.45,.22,h.d+1.4,rgb("4e4638"));}')
s=s.replace('yaw=.85,pitch=.72,zoom=43,orbit=false','yaw=Math.PI/4,pitch=Math.atan(1/Math.sqrt(2)),zoom=17,orbit=false')
s=s.replace('if(orbit)yaw+=.003;','')
s=s.replace('gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);','gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT|gl.STENCIL_BUFFER_BIT);')
s=s.replace('gl.drawArrays(gl.TRIANGLES,0,vertexCount);if(debug)', '''gl.drawArrays(gl.TRIANGLES,0,groundVertexCount);castShadows(vp);bindScene();gl.uniformMatrix4fv(vpLoc,false,vp);gl.drawArrays(gl.TRIANGLES,groundVertexCount,vertexCount-groundVertexCount);if(debug)''')
start=s.index('let drag=null;')
s=s[:start]+'''$('collision').onclick=()=>{debug=!debug;$('collision').classList.toggle('active',debug);};$('reset').onclick=()=>pos=[1040,1240];
const shadowProg=program('attribute vec3 p;uniform mat4 vp;void main(){vec3 q=vec3(p.x+.5*p.y,.018,p.z-.35*p.y);gl_Position=vp*vec4(q,1.);}','precision mediump float;void main(){gl_FragColor=vec4(.12,.17,.12,.35);}');
function castShadows(vp){gl.useProgram(shadowProg);gl.uniformMatrix4fv(gl.getUniformLocation(shadowProg,'vp'),false,vp);gl.bindBuffer(gl.ARRAY_BUFFER,sceneBuffer);const a=gl.getAttribLocation(shadowProg,'p');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,3,gl.FLOAT,false,36,0);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.enable(gl.STENCIL_TEST);gl.stencilFunc(gl.EQUAL,0,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.INCR);gl.drawArrays(gl.TRIANGLES,groundVertexCount,vertexCount-groundVertexCount);gl.disable(gl.STENCIL_TEST);gl.disable(gl.BLEND);}
window.townTest={snapshot:()=>({ready:true,pos:[...pos],yaw,pitch,zoom,fps,blocked,vertexCount,triangleCount:vertexCount/3,groundTiles,depthTest:gl.isEnabled(gl.DEPTH_TEST),modelCount:houses.length,canWalk:canWalk(...pos),floorY:0,fixedCamera:true,shadow:'geometry projected, stencil single coverage',cameraControls:false,viewport:[innerWidth,innerHeight],content:[canvas.clientWidth,canvas.clientHeight],buffer:[canvas.width,canvas.height],dpr:devicePixelRatio}),move,canWalk,mapBlocked,modelBlocked};requestAnimationFrame(render);
'''
p.write_text(s,encoding='utf-8')
p=Path('app/experiments/yuhang-3d-town/index.html');s=p.read_text(encoding='utf-8')
s=s.replace('<button id="orbit">自动绕看</button><button id="home">原俯视方向</button>','<span>固定原版斜俯视角</span>')
s=s.replace('拖动转镜头 · 滚轮缩放 · WASD/方向键走路','镜头固定 · WASD/方向键走路')
s=s.replace('有体积的城镇样板：可看侧面、背面和真实深度遮挡','独立几何样板 · 实体屋檐 / 圆树冠 / 投影 / 深度遮挡 · 尚待用户视觉确认')
p.write_text(s,encoding='utf-8')
