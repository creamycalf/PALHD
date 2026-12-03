// Independent experiment: image-gradient pseudo normals, not inferred geometry.
export class LightPass {
 constructor(canvas){
  this.canvas=canvas;const gl=this.gl=canvas.getContext('webgl',{alpha:false,antialias:false,preserveDrawingBuffer:true});if(!gl)throw Error('此演示需要 WebGL');this.light=[.35,.72];this.renderer=gl.getParameter(gl.RENDERER);
  const vs=`attribute vec2 p;varying vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0.,1.);}`;
  const fs=`precision mediump float;varying vec2 uv;uniform sampler2D tex;uniform vec2 pixel;uniform vec2 light;uniform float amount;uniform float split;
   float lum(vec2 p){vec3 c=texture2D(tex,p).rgb;return dot(c,vec3(.2126,.7152,.0722));}
   void main(){vec3 base=texture2D(tex,uv).rgb;float a=amount;if(split>0.&&uv.x<split)a=0.;
    vec2 d=pixel*3.;float dx=lum(uv+vec2(d.x,0.))-lum(uv-vec2(d.x,0.));float dy=lum(uv+vec2(0.,d.y))-lum(uv-vec2(0.,d.y));
    vec3 n=normalize(vec3(-dx*2.3,-dy*2.3,1.));vec2 delta=(light-uv)*vec2(1.4,1.);vec3 l=normalize(vec3(delta,.4));
    float local=exp(-dot(delta,delta)*3.5);float diffuse=max(0.,dot(n,l));float relief=clamp((diffuse-l.z)*1.6,-.25,.25);
    vec3 shaded=base*(.84+local*.17+relief)+base*vec3(.13,.065,.012)*local;
    vec3 result=mix(base,shaded,a);if(split>0.&&abs(uv.x-split)<pixel.x*1.5)result=vec3(.9,.74,.45);
    gl_FragColor=vec4(result,1.);}`;
  const shader=(type,src)=>{const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;};
  const program=this.program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,vs));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fs));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);
  const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,-1,1,1,-1,1,1]),gl.STATIC_DRAW);const p=gl.getAttribLocation(program,'p');gl.enableVertexAttribArray(p);gl.vertexAttribPointer(p,2,gl.FLOAT,false,0,0);
  this.texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.texture);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  this.u=Object.fromEntries(['pixel','light','amount','split'].map(n=>[n,gl.getUniformLocation(program,n)]));
 }
 render(source,amount,split){const g=this.gl;if(this.canvas.width!==source.width||this.canvas.height!==source.height){this.canvas.width=source.width;this.canvas.height=source.height;g.viewport(0,0,source.width,source.height);}g.bindTexture(g.TEXTURE_2D,this.texture);g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,source);g.uniform2f(this.u.pixel,1/source.width,1/source.height);g.uniform2fv(this.u.light,this.light);g.uniform1f(this.u.amount,amount);g.uniform1f(this.u.split,split);g.drawArrays(g.TRIANGLES,0,6);}
}
