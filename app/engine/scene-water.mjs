// Display-only water masks. The generated originals and native map data stay
// intact. Every patch samples one water texture in world coordinates, avoiding
// rectangular color changes where independently generated map regions overlap.
const textures=new Map();
async function texture(url){
 if(!textures.has(url))textures.set(url,fetch('/resources/pal98-hd/'+url).then(r=>{if(!r.ok)throw Error(url);return r.blob();}).then(createImageBitmap));
 return textures.get(url);
}
export async function unifySceneWater(bitmap,segment){
 const setting=segment.waterSurface;if(!setting)return bitmap;
 const water=await texture(setting.image),c=document.createElement('canvas');c.width=bitmap.width;c.height=bitmap.height;
 const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(bitmap,0,0);
 const source=ctx.getImageData(0,0,c.width,c.height),mask=ctx.createImageData(c.width,c.height);
 for(let i=0;i<source.data.length;i+=4){
  const r=source.data[i],g=source.data[i+1],b=source.data[i+2],a=source.data[i+3];
  // Cyan water only: stone, grass, flowers and black void do not qualify.
  const strength=Math.min((g-r*1.5-3)/8,(b-r*1.5-3)/8,(b-g*.65)/8,(175-Math.max(r,g,b))/20);
  mask.data[i]=mask.data[i+1]=mask.data[i+2]=255;mask.data[i+3]=Math.round(a*Math.max(0,Math.min(1,strength)));
 }
 const layer=document.createElement('canvas');layer.width=c.width;layer.height=c.height;const w=layer.getContext('2d');
 const [sx,sy,sw,sh]=setting.crop,[periodX,periodY]=setting.period??[864,864];
 w.scale(c.width/segment.width,c.height/segment.height);
 for(let y=Math.floor(segment.y/periodY)*periodY;y<segment.y+segment.height;y+=periodY)
  for(let x=Math.floor(segment.x/periodX)*periodX;x<segment.x+segment.width;x+=periodX)
   w.drawImage(water,sx,sy,sw,sh,x-segment.x,y-segment.y,periodX,periodY);
 w.setTransform(1,0,0,1,0,0);
 const alpha=document.createElement('canvas');alpha.width=c.width;alpha.height=c.height;alpha.getContext('2d').putImageData(mask,0,0);
 w.globalCompositeOperation='destination-in';w.drawImage(alpha,0,0);ctx.drawImage(layer,0,0);
 const result=await createImageBitmap(c);bitmap.close();return result;
}
