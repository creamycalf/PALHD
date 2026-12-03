/** Mobile play requires landscape; native Android also locks its activity. */
export function attachLandscapePolicy({releaseInput}){
  const gate=document.createElement('div');gate.id='landscape-gate';gate.setAttribute('role','dialog');gate.setAttribute('aria-label','请横屏游玩');
  gate.innerHTML='<div class="rotate-device" aria-hidden="true">↻</div><h2>请横屏游玩</h2><p>旋转手机，开启仙剑旅程</p><button type="button">进入横屏</button>';
  document.body.append(gate);
  const mobile=matchMedia('(any-pointer: coarse)'),portrait=matchMedia('(orientation: portrait)');
  async function request(){
    if(!mobile.matches)return;
    try{if(!document.fullscreenElement&&!window.PALAndroid)await document.documentElement.requestFullscreen?.();}catch{}
    try{await screen.orientation?.lock?.('landscape');}catch{}
  }
  function update(){
    const blocked=mobile.matches&&portrait.matches;gate.hidden=!blocked;
    document.body.classList.toggle('landscape-required',blocked);
    document.querySelector('main').inert=blocked;
    document.querySelector('.touch-controls').inert=blocked||!document.querySelector('#settings').hidden;
    if(blocked)releaseInput();
  }
  gate.querySelector('button').onclick=request;mobile.addEventListener('change',update);portrait.addEventListener('change',update);update();
  return {request};
}
