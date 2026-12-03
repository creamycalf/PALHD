from pathlib import Path
p=Path('app/experiments/yuhang-3d-town/town.mjs');s=p.read_text(encoding='utf-8')
s=s.replace('}sprite(vp);frames++','}actorShadow(vp);sprite(vp);frames++')
s=s.replace('window.townTest={', '''const contactBuffer=gl.createBuffer();
function actorShadow(vp){const[x,z]=world(...pos),v=[];for(let i=0;i<24;i++){const a=i*Math.PI/12,b=(i+1)*Math.PI/12;v.push(x,0,z,x+Math.cos(a)*.6,0,z+Math.sin(a)*.4,x+Math.cos(b)*.6,0,z+Math.sin(b)*.4);}gl.useProgram(shadowProg);gl.uniformMatrix4fv(gl.getUniformLocation(shadowProg,'vp'),false,vp);gl.bindBuffer(gl.ARRAY_BUFFER,contactBuffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.DYNAMIC_DRAW);const a=gl.getAttribLocation(shadowProg,'p');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,3,gl.FLOAT,false,12,0);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.drawArrays(gl.TRIANGLES,0,v.length/3);gl.disable(gl.BLEND);}
window.townTest={''')
p.write_text(s,encoding='utf-8')
