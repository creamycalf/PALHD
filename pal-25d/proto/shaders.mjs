// v6 单 pass 全屏着色器：固定视角，不旋转。立体感来源：轮廓投影、人物统一受光与投影、
// 整树随风摆动（树影同步）、云影/云层（室外）、点光源（夜晚/室内）。
export const VS = `#version 300 es
in vec2 p; out vec2 vUV;
void main(){ vUV = p*0.5+0.5; vUV.y = 1.0-vUV.y; gl_Position = vec4(p,0.,1.); }`;

export const FS = `#version 300 es
precision highp float;
uniform sampler2D uColor, uDepth, uDepthS, uSprTex, uColl, uFol;
uniform vec2 uCam, uView, uSlot;
uniform int uMode;                      // 0 原2D, 1 白天, 2 夜晚
uniform float uTime, uDof, uSway, uShowColl, uLantern, uShadowSteps, uZoom, uClouds, uSamples, uSlots, uIndoor;
uniform vec3 uSun, uSunCol;
uniform int uSprCount;
uniform vec4 uSpr[8];                   // 按脚底 y 升序：footX, footY, 图集格号, 0
uniform int uLightCount;
uniform vec4 uLightPos[8];              // x, 落地线y, 离地高度z, 半径
uniform vec4 uLightCol[8];              // rgb, a=是否画光晕
uniform vec4 uWall;                     // 窗户所在墙：x0, 落地线b0, 斜率, 窗户数
uniform vec4 uWin[4];                   // 每扇窗：xa, xb, 离地 z0, z1
uniform vec3 uWinDir;                   // 指向窗外光源
uniform sampler2D uWater;               // 水域遮罩：R=软边水面，G=更宽的模糊（离岸距离）
uniform vec2 uFlow;                     // 水流方向/速度（逻辑像素/秒）
uniform float uHasWater;
uniform vec4 uWF;                       // 瀑布：x0, x1, 上沿y, 下沿y（屏幕/世界坐标）
uniform float uHasWF;
in vec2 vUV; out vec4 o;
const float MAP = 2048.0;
const float ZS = 1.15;
const vec2 WIND = vec2(0.010, 0.004);

vec3 depthAt(vec2 w){
  vec4 d = texture(uDepth, w / MAP);
  float b = floor(d.r*255.0+0.5)*256.0 + floor(d.g*255.0+0.5);
  float obj = step(0.5, d.b);
  return vec3(b, obj, obj * max(b - w.y, 0.0));
}
float smoothBase(vec2 w){ vec4 d = texture(uDepthS, w / MAP); return (floor(d.r*255.0+0.5)*256.0 + floor(d.g*255.0+0.5))/4.0; }
vec3 colorAt(vec2 w){ return texture(uColor, w / MAP).rgb; }
vec3 colorBlur(vec2 w, float r){
  if (r < 0.15) return colorAt(w);
  vec3 c = colorAt(w)*0.2;
  c += (colorAt(w+vec2(r,0.)) + colorAt(w-vec2(r,0.)) + colorAt(w+vec2(0.,r)) + colorAt(w-vec2(0.,r)))*0.12;
  c += (colorAt(w+vec2(r,r)*0.7) + colorAt(w-vec2(r,r)*0.7) + colorAt(w+vec2(r,-r)*0.7) + colorAt(w-vec2(r,-r)*0.7))*0.08;
  return c;
}
float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float v=0., a=.5; for(int i=0;i<4;i++){ v+=a*vnoise(p); p=p*2.03+17.1; a*=.5; } return v; }
float cloudAt(vec2 g){ vec2 p = g*0.0032 - WIND*uTime*9.0; p += 0.6*vec2(fbm(p*0.7+3.1), fbm(p*0.7-1.7)); return smoothstep(0.50, 0.74, fbm(p)); }
vec3 to3(vec2 s, float base, float z){ return vec3(s.x, base*2.0, z*ZS); }

// ---------- 树：平滑树叶遮罩 + 整体柔性摆动 ----------
float folAt(vec2 p){ return texture(uFol, p / MAP).r; }
// 偏移只随“平滑高度”和地图位置缓慢变化，整片树冠作为一个整体摆动，不出现横向错条
vec2 windOff(vec2 p){
  float z = max(smoothBase(p) - p.y, 0.0);
  float h = clamp(z/90.0, 0.0, 1.3), k = h*h;
  float wave = sin(uTime*1.05 - p.x*0.010 + p.y*0.004)*0.6 + sin(uTime*2.1 - p.x*0.021)*0.22 + 0.3;
  return vec2(wave*4.0*k, sin(uTime*1.5 - p.x*0.012)*0.6*k);
}
vec2 swaySource(vec2 w){            // 反推“风吹之前”的位置；只有树叶才挪
  vec2 s2 = w - windOff(w);
  for (int i=0;i<2;i++) s2 = w - folAt(s2)*windOff(s2);
  return s2;
}

// ---------- 人物精灵 ----------
vec4 sprSample(int i, vec2 w){
  vec4 S = uSpr[i];
  vec2 t = (w - vec2(S.x - uSlot.x*0.5, S.y - uSlot.y + 4.0)) / uSlot;
  if (any(lessThan(t, vec2(0.))) || any(greaterThan(t, vec2(1.)))) return vec4(0.);
  return texture(uSprTex, vec2((S.z + t.x)/uSlots, t.y));
}
float sprBlock(vec3 P, vec3 D, float tMax){
  float occ = 0.0;
  for (int i=0;i<8;i++){
    if (i>=uSprCount) break;
    vec4 S = uSpr[i];
    if (abs(D.y) < 1e-4) continue;
    float t = (S.y*2.0 - P.y) / D.y;
    if (t <= 0.5 || t > tMax) continue;
    vec3 H = P + D*t;
    vec2 w = vec2(H.x, S.y - H.z/ZS);
    if (abs(w.x - S.x) > uSlot.x*0.5 || H.z < 0.0) continue;
    float a = sprSample(i, w).a*0.5 + (sprSample(i, w+vec2(1.,0.)).a + sprSample(i, w-vec2(1.,0.)).a)*0.25;
    occ = max(occ, a);
  }
  return occ;
}

// 是否按地面处理：v6 起由烘焙阶段用原版“物件格 vs 相邻地面格”逐像素比对得到精确物体遮罩，这里直接用遮罩
bool groundLike(vec2 s, vec3 d){ return d.y < 0.5; }

// ---------- 按画面轮廓的投影（树叶处随风偏移，树影与树冠同步） ----------
float cardShadow(vec2 g, float h0, float ownBase, bool lowRecv){
  vec3 P = vec3(g.x, g.y*2.0, h0*ZS);
  float stepH = 170.0 / uShadowSteps;
  for (int i=1;i<=40;i++){
    if (float(i) > uShadowSteps) break;
    float h = h0 + float(i)*stepH;
    vec3 Q = P + uSun * ((h - h0)*ZS / uSun.z);
    float gy = Q.y*0.5;
    vec2 q = vec2(Q.x, gy - h);
    if (uSway > 0.5) { float f = folAt(q); if (f > 0.05) q -= f*windOff(q); }
    vec3 d = depthAt(q);
    if (d.y > 0.5){
      float dd = d.x - gy;
      if (dd >= -1.5 && dd <= 20.0 && (d.x < ownBase - 3.0 || lowRecv)) return 1.0;
    }
  }
  return 0.0;
}
float cardShadowSoft(vec2 g, float h0, float ownBase, bool lowRecv){
  if (uSamples < 1.5) return cardShadow(g, h0, ownBase, lowRecv);
  return (cardShadow(g + vec2(-0.8, 0.0), h0, ownBase, lowRecv) + cardShadow(g + vec2(0.8, 0.4), h0, ownBase, lowRecv)) * 0.5;
}
float cloudShade(vec3 P){
  if (uClouds < 0.5) return 0.0;
  vec3 C = P + uSun * ((520.0*ZS - P.z) / uSun.z);
  return cloudAt(vec2(C.x, C.y*0.5));
}
// 窗光：从点 P 沿窗光方向与墙面求交，交点在窗洞内则被照亮（带窗格的软边光斑）
float windowLit(vec3 P){
  if (uWall.w < 0.5) return 0.0;
  vec3 L = uWinDir;
  float den = L.y*0.5 - uWall.z*L.x;
  if (abs(den) < 1e-4) return 0.0;
  float t = (uWall.y + uWall.z*(P.x - uWall.x) - P.y*0.5) / den;
  if (t <= 0.0) return 0.0;
  float X = P.x + t*L.x, Z = (P.z + t*L.z)/ZS;
  float lit = 0.0;
  for (int i=0;i<4;i++){
    if (float(i) >= uWall.w) break;
    vec4 W = uWin[i];
    float a = smoothstep(W.x, W.x+2.5, X) * smoothstep(W.y, W.y-2.5, X) * smoothstep(W.z, W.z+2.5, Z) * smoothstep(W.w, W.w-2.5, Z);
    float mullion = 0.75 + 0.25*smoothstep(0.15, 0.35, abs(fract((X - W.x)/8.0) - 0.5));   // 窗棂细条
    lit = max(lit, a*mullion);
  }
  return lit;
}
float windowBeam(vec2 w){            // 沿视线采 8 个高度点，累计落在光束里的比例
  if (uWall.w < 0.5) return 0.0;
  float acc = 0.0;
  for (int k=1;k<=8;k++){ float h = float(k)*8.0; acc += windowLit(vec3(w.x, (w.y + h)*2.0, h*ZS)); }
  return acc / 8.0;
}
// 接触阴影：地面紧贴物体落地线处加深（桌腿、床脚、书架底、木桶底）
float contactAO(vec2 s){
  float ao = 0.0;
  for (int i=0;i<3;i++){
    vec2 o = (i==0) ? vec2(0.,-3.) : ((i==1) ? vec2(-4.,-2.) : vec2(4.,-2.));
    vec3 q = depthAt(s + o);
    if (q.y > 0.5 && q.z > 4.0 && abs(q.x - s.y) < 5.0) ao += 1.0;
  }
  return ao / 3.0;
}
// ---------- 水面：流动波纹、折射、天光、高光闪点、岸边白沫 ----------
vec3 waterShade(vec2 s, vec3 col, float wm, float shore, out float glint){
  vec2 q = s*0.055;
  vec2 f1 = uFlow*uTime*0.055, f2 = vec2(-uFlow.y, uFlow.x)*uTime*0.03;
  float n1 = fbm(q + f1), n2 = fbm(q*1.9 - f2 + 7.3);
  float nx = (fbm(q + f1 + vec2(0.12,0.)) - n1) + (fbm(q*1.9 - f2 + 7.3 + vec2(0.12,0.)) - n2)*0.6;
  float ny = (fbm(q + f1 + vec2(0.,0.12)) - n1) + (fbm(q*1.9 - f2 + 7.3 + vec2(0.,0.12)) - n2)*0.6;
  vec2 off = vec2(nx, ny)*22.0;
  vec3 under = (texture(uWater, (s+off)/MAP).r > 0.5) ? colorAt(s + off) : col;   // 只在水里折射，不把岸上的东西扭进来
  vec3 c = under * (0.9 + 0.22*(n1*0.7 + n2*0.3));
  vec3 sky = (uMode==2) ? vec3(0.10,0.13,0.22) : vec3(0.70,0.82,0.95);
  c = mix(c, sky, 0.10 + 0.10*smoothstep(0.4, 0.8, n2));
  vec3 Nw = normalize(vec3(nx*5.0, ny*5.0, 1.0));
  // 高光闪点：只在波峰、且集中在大尺度的“亮带”里，避免满屏碎点
  float bandMask = smoothstep(0.55, 0.75, fbm(s*0.008 + uFlow*uTime*0.01));
  glint = (uMode==1) ? pow(clamp(dot(Nw, normalize(uSun + vec3(0.,0.,1.))), 0.0, 1.0), 260.0) * 1.2 * bandMask * smoothstep(0.5, 0.7, n1) : 0.0;
  // 岸边白沫：离岸越近越多，环带向外推
  float edge = clamp(1.0 - shore, 0.0, 1.0);
  float band = smoothstep(0.55, 0.95, sin(edge*26.0 - uTime*1.6 + n1*4.0)*0.5 + 0.5) * smoothstep(0.05, 0.6, edge) * (1.0 - smoothstep(0.85, 1.0, edge));
  float foam = clamp(band*0.5 + smoothstep(0.8, 1.0, edge)*0.25*(0.6 + 0.4*n2), 0.0, 1.0);
  c = mix(c, vec3(0.90,0.95,1.0), foam*0.35);
  return mix(col, c, wm);
}
// ---------- 瀑布：崖面上高速下落的条纹水流 + 底部水沫 ----------
vec4 waterfall(vec2 w, out float wet){
  wet = 0.0;
  if (uHasWF < 0.5) return vec4(0.);
  float cx = (uWF.x + uWF.y)*0.5, hw = (uWF.y - uWF.x)*0.5, H = uWF.w - uWF.z;
  float u = (w.x - cx)/hw;
  float top = uWF.z + u*u*2.5;                                 // 上缘随崖顶微弯
  float v = (w.y - top)/(uWF.w - top);
  // 周围岩壁被水打湿变暗（瀑布两侧 1.8 倍宽、崖面高度范围内，越靠近越湿）
  if (v > -0.05 && v < 1.05) wet = smoothstep(1.9, 1.0, abs(u)) * 0.55;
  vec4 o = vec4(0.);
  if (v > -0.04 && v < 1.0){
    float spread = 1.0 + v*0.35;                               // 越往下越散开
    float rag = (fbm(vec2(w.y*0.09 - uTime*2.2, sign(u)*3.1)) - 0.5)*0.45;   // 两侧参差、随水流抖动
    float edgeA = smoothstep(1.0, 0.62, abs(u)/spread + rag);
    float streak = fbm(vec2(w.x*0.45, w.y*0.06 - uTime*3.4))*0.7 + fbm(vec2(w.x*0.95 + 3.0, w.y*0.12 - uTime*4.8))*0.5;
    float a = edgeA * clamp(0.38 + streak*0.62, 0.0, 1.0);     // 半透明：隐约透出后面的岩石
    vec3 c = mix(vec3(0.52,0.66,0.76), vec3(0.96,0.99,1.0), smoothstep(0.42, 0.95, streak));
    float lip = smoothstep(0.06, -0.02, v);                    // 上缘亮唇
    c = mix(c, vec3(1.0), lip*0.75); a = max(a, lip*edgeA*0.9);
    o = vec4(c, a*0.9);
  }
  // 底部：更宽的水沫池 + 向外扩散的水纹
  vec2 e = vec2((w.x - cx)/(hw*3.0), (w.y - uWF.w)/7.0);
  float r = length(e);
  float ring = smoothstep(0.08, 0.0, abs(fract(r*3.0 - uTime*0.9) - 0.5) - 0.38) * smoothstep(1.0, 0.4, r);
  float pool = smoothstep(1.0, 0.25, r) * (0.55 + 0.45*fbm(w*0.25 + vec2(0., uTime*2.2)));
  float pa = clamp(pool*0.85 + ring*0.35, 0.0, 1.0);
  if (pa > 0.01) o = vec4(mix(o.rgb, vec3(0.95,0.98,1.0), pa), max(o.a, pa));
  return o;
}
ivec3 mapCell(vec2 w){
  float x=floor(w.x/32.), y=floor(w.y/16.), h=0.; float xr=mod(floor(w.x),32.), yr=mod(floor(w.y),16.);
  if (xr+yr*2.>=16.){ if (xr+yr*2.>=48.){x++;y++;} else if (32.-xr+yr*2.<16.) x++; else if (32.-xr+yr*2.<48.) h=1.; else y++; }
  return ivec3(x,y,h);
}
vec3 pointLights(vec3 P, vec3 N, bool shadows){
  vec3 acc = vec3(0.);
  for (int i=0;i<8;i++){
    if (i>=uLightCount) break;
    vec4 L = uLightPos[i];
    if (L.w <= 0.) continue;
    vec3 dv = to3(L.xy, L.y, L.z) - P; float dist = length(dv);
    float att = pow(clamp(1.0 - dist/L.w, 0., 1.), 2.0);
    if (att<=0.) continue;
    float ndl = max(dot(N, dv/dist)*0.5+0.5, 0.);
    float sh = (shadows && !(i==0 && uLantern>0.5)) ? sprBlock(P, dv/dist, dist-2.0) : 0.0;
    acc += uLightCol[i].rgb * att * ndl * (1.0 - sh*0.9);
  }
  return acc;
}

void main(){
  vec2 w = uCam + vUV*uView;
  vec2 s = w;
  vec3 d = depthAt(s);
  float fol = 0.0;
  if (uMode!=0 && uSway>0.5){
    vec2 s2 = swaySource(w); float f2 = folAt(s2);
    vec3 d2 = depthAt(s2);
    // 采到树叶才挪；或当前就是树叶而采到的是地面（迎风侧露出草地）。绝不把房屋/栅栏挪进来
    if (f2 > 0.35 || (folAt(w) > 0.35 && d2.y < 0.5)) { s = s2; d = d2; fol = f2; }
  }
  float edge = smoothstep(0.18, 0.5, abs(vUV.y-0.5)) + 0.5*smoothstep(0.3,0.5,abs(vUV.x-0.5));
  vec3 col = (uMode==0) ? colorAt(s) : colorBlur(s, uDof*edge*1.4*uZoom);
  if (fol > 0.0) col *= 1.0 + fol*0.05*sin(uTime*3.0 + s.x*0.05 + s.y*0.03);   // 低频的叶面明暗起伏
  float glint = 0.0;
  if (uMode != 0 && uHasWater > 0.5 && d.y < 0.5){
    vec4 wt = texture(uWater, s / MAP);
    if (wt.r > 0.01) col = waterShade(s, col, wt.r, wt.g, glint);
  }
  float wet = 0.0;
  vec4 wf = (uMode != 0) ? waterfall(w, wet) : vec4(0.);
  col *= 1.0 - wet*0.45;                                       // 被水打湿的岩壁
  if (wf.a > 0.0) col = mix(col, wf.rgb, wf.a);

  bool gl = groundLike(s, d) || d.z < 5.0;   // 物体贴地边缘（原版轮廓略大于高清图）按地面打光
  float sb = smoothBase(s); float zs = max(sb - s.y, 0.0);
  vec3 P = to3(s, sb, zs);
  float g = (smoothBase(s+vec2(3.,0.)) - smoothBase(s-vec2(3.,0.)))/6.0;
  vec2 nh = normalize(vec2(-clamp(g*2.0,-1.,1.), 1.0));
  vec3 N = normalize(mix(vec3(0.,0.,1.), vec3(nh*0.85, 0.45), smoothstep(1.0, 10.0, zs)));
  float l0 = dot(colorAt(s), vec3(.3,.59,.11));
  N = normalize(N + vec3(-(dot(colorAt(s+vec2(1.,0.)), vec3(.3,.59,.11)) - l0), -(dot(colorAt(s+vec2(0.,1.)), vec3(.3,.59,.11)) - l0), 0.)*1.4);

  vec3 outc;
  if (uMode==0){
    outc = col;
  } else if (uMode==1){
    float elev = clamp(uSun.z*1.6, 0.3, 1.0);
    vec3 up1 = depthAt(s - vec2(0.,3.)), up2 = depthAt(s - vec2(0.,10.));
    bool wallLike = d.y < 0.5 && ((up1.y>0.5 && up1.x > s.y + 14.0) || (up2.y>0.5 && up2.x > s.y + 14.0));
    float cs;
    if (wallLike) cs = 0.0;
    else if (gl) cs = cardShadowSoft(vec2(s.x, (d.y>0.5) ? max(s.y, d.x - 2.0) : s.y), 0.0, 1e5, true);   // 地面（含“像地面”的格子）
    else cs = cardShadowSoft(vec2(s.x, d.x), d.z, d.x, d.z < 8.0) * 0.85;                               // 物体：接收更靠后物体的投影
    float ss = sprBlock(P, uSun, 500.0);
    float cl = cloudShade(P);
    float shadowK = (uIndoor > 0.5) ? 0.38 : 0.72;
    float sh = clamp(max(cs*shadowK, ss*0.6)*elev, 0., 0.8);
    float facing = gl ? 0.0 : dot(N, uSun)*0.16*smoothstep(6.0, 20.0, zs);
    vec3 sun = mix(uSunCol, vec3(0.50,0.57,0.76), sh);
    sun = mix(sun, sun*vec3(0.66,0.70,0.84), cl*0.9);
    outc = col * (1.0 + facing*(1.0-cl)) * sun;
    if (uIndoor > 0.5) {
      outc *= (uWall.w > 0.5) ? 0.74 : 0.86;                                 // 室内整体压暗，窗光更突出
      outc += col * pointLights(P, N, false) * 0.3;
      float wl = windowLit(P) * (1.0 - sprBlock(P, uWinDir, 600.0)*0.85);    // 人物挡住窗光 → 光斑里有人影
      outc += col * wl * vec3(1.0, 0.82, 0.55) * 0.95;
      outc += vec3(1.0, 0.86, 0.62) * windowBeam(w) * 0.34;
    }
  } else {
    vec3 amb = (uIndoor > 0.5) ? vec3(0.16,0.15,0.20) : vec3(0.13,0.16,0.27);
    outc = col * (amb + vec3(0.03)*N.z + pointLights(P, N, true)*1.9);
    if (uIndoor > 0.5) {                                                     // 夜晚窗户进来的冷色月光
      float wl = windowLit(P) * (1.0 - sprBlock(P, uWinDir, 600.0)*0.85);
      outc += col * wl * vec3(0.35, 0.48, 0.8) * 0.45 + vec3(0.25, 0.35, 0.6) * windowBeam(w) * 0.07;
    }
  }

  // 脚底接触阴影
  float ct = 0.0;
  for (int i=0;i<8;i++){ if (i>=uSprCount) break;
    vec2 e = (w - uSpr[i].xy - vec2(0.,1.))/vec2(9.,3.6);
    ct = max(ct, smoothstep(1.0, 0.3, length(e)));
  }
  if (gl) outc *= 1.0 - ct*0.32;
  if (uMode != 0 && gl) outc *= 1.0 - contactAO(s) * 0.22;
  if (glint > 0.0) outc += vec3(1.0, 0.97, 0.88) * glint * (1.0 - cloudShade(P)*0.8);   // 水面阳光闪点（被云遮住时减弱）

  // 人物/NPC：按脚底 y 从后往前叠；遮挡规则同原引擎，但“像地面”的格子不挡人（避免一块草地切掉人物的腿）
  for (int i=0;i<8;i++){
    if (i>=uSprCount) break;
    vec4 S = uSpr[i];
    vec4 sp = sprSample(i, w);
    if (sp.a <= 0.003) continue;
    if (d.y>0.5 && d.x >= S.y + 1.0 && d.z > 0.5 && !gl) continue;
    vec3 hc = sp.rgb / sp.a;
    float zh = clamp(S.y - w.y, 0.0, 70.0);
    if (uMode==1){
      float inShade = cardShadow(vec2(w.x, S.y), zh, 1e5, false);
      float cl = cloudShade(vec3(w.x, S.y*2.0, zh*ZS));
      float tx = clamp((w.x - S.x)/12.0, -1., 1.);
      float side = 1.0 + 0.10*uSun.x*tx + 0.05*uSun.z;
      vec3 sun = mix(uSunCol, vec3(0.55,0.62,0.80), inShade*0.65*clamp(uSun.z*1.6,0.3,1.));
      sun = mix(sun, sun*vec3(0.78,0.82,0.9), cl*0.8);
      hc *= sun * side;
      if (uIndoor > 0.5) hc += sp.rgb/sp.a * pointLights(to3(w, S.y, zh), normalize(vec3(0.,1.,0.35)), false) * 0.35;
    } else if (uMode==2){
      vec3 Ph = to3(w, S.y, zh);
      hc *= vec3(0.15,0.18,0.30) + pointLights(Ph, normalize(vec3(0.,1.,0.35)), false)*1.9;
    }
    outc = mix(outc, hc, sp.a);
  }

  if (uMode==2 || (uMode==1 && uIndoor > 0.5)){
    float k = (uMode==2) ? 1.0 : 0.35;
    for (int i=0;i<8;i++){
      if (i>=uLightCount) break;
      vec4 L = uLightPos[i]; if (uLightCol[i].a < 0.5 || L.w <= 0.) continue;
      float r = length(w - vec2(L.x, L.y - L.z));
      outc += uLightCol[i].rgb * (exp(-r*r/18.0)*0.9 + exp(-r*r/420.0)*0.18) * k;
    }
  }
  if (uMode!=0 && uClouds>0.5 && uIndoor < 0.5){
    vec2 center = uCam + uView*0.5;
    vec2 cp = w + center*0.45 + vec2(0., -520.0);
    float c1 = cloudAt(cp*0.5), c2 = cloudAt(cp*1.05 + vec2(37.0, -11.0) + WIND*uTime*30.0);
    float c = smoothstep(0.05, 1.0, c1*0.7 + c2*0.4) * smoothstep(1.0, 2.0, uZoom);
    float lit = clamp(cloudAt(cp*0.5 + vec2(0., 6.)) - c1 + 0.5, 0.0, 1.0);
    float nearHero = smoothstep(25.0, 110.0, length(w - center));
    vec3 cc = (uMode==1) ? mix(vec3(0.86,0.88,0.92), vec3(1.0,0.99,0.96), lit) : vec3(0.22,0.25,0.36);
    outc = mix(outc, cc, c * 0.26 * nearHero);
  }
  if (uShowColl>0.5){
    ivec3 c = mapCell(w);
    if (c.x>=0 && c.y>=0 && c.x<64 && c.y<128){
      float b = texelFetch(uColl, ivec2(c.x, c.y*2+c.z), 0).r;
      outc = mix(outc, vec3(0.9,0.15,0.1), b*0.35);
    }
  }
  if (uMode!=0){ vec2 v = vUV-0.5; outc *= 1.0 - dot(v,v)*0.45; outc += (hash(gl_FragCoord.xy)-0.5)/255.0; }
  o = vec4(outc, 1.0);
}`;
