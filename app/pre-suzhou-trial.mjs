export const isPreSuzhouTrial=new URLSearchParams(location.search).get('trial')==='pre-suzhou';
export async function prepareTrial(FS){
  const response=await fetch('/app/trial-saves/pre-suzhou/manifest.json');
  if(!response.ok)throw Error('试玩存档读取失败');
  const manifest=await response.json();
  for(const save of manifest.saves){
    if(FS.analyzePath('/data/'+save.slot+'.rpg').exists)continue;
    const r=await fetch('/app/trial-saves/pre-suzhou/'+save.slot+'.rpg');
    if(!r.ok)throw Error('试玩存档读取失败');
    FS.writeFile('/data/'+save.slot+'.rpg',new Uint8Array(await r.arrayBuffer()));
  }
  const hint=document.createElement('p');hint.style.cssText='font-size:14px;line-height:1.7;max-width:560px;margin:12px auto';
  hint.textContent='从头体验请选择「新的故事」。也可选择「旧的回忆」：①莲池机关后（尚未取药）　②山神庙授剑后　③姥姥诀别后　④客栈决战前　⑤抵达苏州。试玩存档独立保存。';
  document.querySelector('#welcome').append(hint);
  const routeHint=document.createElement('p');
  routeHint.style.cssText=hint.style.cssText;
  routeHint.textContent='第一份预置存档：沿脚下连续石柱路向右上走，前往水月宫取药并完成岛上剧情后，才能请张四送回余杭。返程沿石柱路向左下回莲池入口，再穿过山路到船边；水中的装饰荷叶并非都能通行。第三份预置存档位于再次回岛后的岸边。若已覆盖存档，以当前剧情为准。';
  document.querySelector('#welcome').append(routeHint);
  document.title='余杭—仙灵岛—十里坡 · 剧情试玩';
}
