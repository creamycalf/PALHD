// World coordinates use the decoded New PAL maps at their native pixel size.
// Navigation and the scene interactions below are authored for this local trial.
const poly=(...p)=>p;
const rect=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h]];
const door=(id,name,x,y,to,spawn)=>({id,name,x,y,to,spawn,type:'door'});
const npc=(id,name,x,y,sprite,lines)=>({id,name,x,y,sprite,lines,type:'npc'});
const room=(id,name,map,entry,back,spawn,floor,blocks=[])=>({id,name,map,w:640,h:480,spawn:entry,outdoor:false,floors:[floor],blocks,doors:[door('exit','返回',...entry,back,spawn)],npcs:[],props:[]});
const bedroomFloor=poly([80,240],[270,135],[550,240],[440,320],[225,350],[170,410],[125,385],[180,330]);
export const scenes={
 town:{id:'town',name:'余杭镇',subtitle:'江南清晨 · 客栈街',map:7,w:1920,h:1440,outdoor:true,spawn:[1040,570],
 floors:[poly([60,740],[370,610],[390,450],[750,295],[900,270],[1320,460],[1580,520],[1770,630],[1880,820],[1830,1160],[1390,1250],[990,1370],[600,1240],[280,1150],[125,920])],
 blocks:[poly([810,120],[1400,270],[1325,520],[1175,570],[900,465]),poly([450,330],[730,385],[770,490],[630,565],[465,490]),poly([1080,615],[1300,595],[1440,735],[1355,860],[1080,760]),poly([450,895],[650,730],[800,805],[760,965],[600,1055],[460,1005]),poly([755,1010],[975,865],[1090,950],[1070,1080],[860,1180],[775,1120]),poly([1515,895],[1650,840],[1850,945],[1845,1070],[1700,1110],[1520,1025]),rect(737,591,55,52),poly([1030,1140],[1200,1040],[1250,1160],[1160,1290])],
 doors:[door('inn','云来客栈',1040,505,'inn',[205,530]),door('house','民居',1210,815,'house',[230,355]),door('doctor','洪大夫家',1660,1050,'doctor',[660,540]),door('shop','杂货铺',1030,1115,'shop',[390,530]),door('harbor','海边码头 →',1810,780,'harbor',[140,740]),door('west','村口',110,785,'west',[440,370])],
 npcs:[npc('child','王小虎',880,760,427,['逍遥哥！今天海边来了好大的船。','我想，总有一天，我也要出海看看。']),npc('neighbor','邻家大娘',1380,940,409,['婶婶方才还在找你呢，快回客栈瞧瞧。']),npc('scholar','书生',680,665,0,['江南好，风景旧曾谙。','有时走遍天下，最想念的，还是故乡这一缕炊烟。'])],props:[]},
 inn:{id:'inn',name:'云来客栈',subtitle:'大堂与二楼回廊',map:1,w:960,h:720,outdoor:false,spawn:[205,530],
 floors:[poly([30,440],[235,330],[380,305],[555,363],[620,335],[952,505],[500,690],[125,552]),poly([505,366],[580,342],[454,151],[394,176]),poly([8,242],[460,108],[950,310],[944,353],[450,159],[8,285])],
 blocks:[poly([110,447],[180,410],[180,380],[302,422],[300,470],[140,515]),poly([520,416],[565,390],[650,420],[634,465],[575,480]),poly([478,526],[542,490],[620,527],[605,572],[540,590]),poly([683,499],[754,465],[820,505],[800,550],[735,565])],
 doors:[door('exit','余杭镇',175,551,'town',[1035,550]),door('bedroom','逍遥的房间',572,160,'bedroom',[195,342]),door('guest1','客房 · 东',736,225,'guest1',[200,340]),door('guest2','客房 · 西',905,298,'guest2',[200,340]),door('kitchen','厨房',244,337,'kitchen',[485,360]),door('storeroom','柴房',619,353,'storeroom',[195,340]),door('guest3','楼下客房',774,423,'guest3',[195,340])],
 npcs:[npc('aunt','李大娘',337,403,410,['臭小子，总算肯回来了！别只顾着在外头闲逛。','楼上是你的房间，厨房在柜台后面。客人来了，可得勤快些。','忙完了再去码头走走。记得早些回来，别又忘了时辰！'])],props:[],
 occluders:[{y:480,p:poly([520,395],[582,378],[650,405],[650,466],[575,480],[520,450])},{y:590,p:poly([478,505],[548,475],[620,512],[620,572],[540,590],[478,557])},{y:565,p:poly([683,480],[755,453],[820,489],[820,543],[735,565],[683,525])}]},
 bedroom:room('bedroom','逍遥的房间',0,[168,380],'inn',[570,177],bedroomFloor,[poly([255,145],[350,98],[455,155],[445,210],[318,170]),poly([266,278],[320,248],[366,273],[366,326],[310,310])]),
 guest1:room('guest1','客栈 · 东厢客房',2,[168,380],'inn',[736,245],bedroomFloor,[poly([385,185],[435,152],[558,210],[505,245],[410,218]),poly([269,285],[319,254],[363,278],[365,330],[310,310])]),
 guest2:room('guest2','客栈 · 西厢客房',3,[168,380],'inn',[895,315],bedroomFloor,[poly([385,115],[430,90],[550,145],[500,180],[410,150]),poly([268,290],[319,257],[363,281],[365,332],[310,315])]),
 guest3:room('guest3','客栈 · 楼下客房',4,[168,380],'inn',[755,445],bedroomFloor,[poly([385,175],[440,145],[555,210],[495,247],[410,215])]),
 storeroom:room('storeroom','客栈 · 柴房',5,[168,380],'inn',[620,379],poly([100,245],[260,175],[490,270],[205,370],[175,408],[130,385],[170,340])),
 kitchen:room('kitchen','客栈 · 厨房',6,[500,405],'inn',[260,365],poly([75,160],[220,95],[580,255],[510,325],[490,400],[530,410],[500,440],[450,405],[370,365],[100,260])),
 house:room('house','余杭 · 民居',8,[178,399],'town',[1210,855],poly([170,340],[290,250],[455,315],[460,385],[360,438],[240,382],[180,420],[135,400]),[poly([280,355],[337,320],[430,365],[407,407],[350,421])]),
 doctor:{id:'doctor',name:'洪大夫家',subtitle:'余杭民居',map:9,w:960,h:720,outdoor:false,spawn:[660,540],floors:[poly([405,452],[560,325],[673,383],[735,520],[750,566],[632,610],[570,550],[515,555])],blocks:[],doors:[door('exit','余杭镇',665,575,'town',[1655,1090])],npcs:[npc('doctor','洪大夫',581,432,0,['出门在外，衣食起居都要照顾好自己。','若是受了风寒，可别逞强。'])],props:[]},
 shop:{id:'shop',name:'余杭 · 杂货铺',subtitle:'街坊人家',map:10,w:960,h:720,outdoor:false,spawn:[390,530],floors:[poly([300,470],[430,380],[655,496],[650,570],[560,625],[430,560],[380,600],[315,575])],blocks:[poly([490,555],[560,516],[658,550],[635,600],[550,620])],doors:[door('exit','余杭镇',375,575,'town',[1020,1150])],npcs:[npc('shopkeeper','店家',460,458,596,['锅碗瓢盆，针头线脑，小店都有。','今日且随意看看，街坊邻里的，不必客气。'])],props:[]},
 west:room('west','村口人家',14,[450,400],'town',[180,785],poly([160,270],[330,180],[530,290],[470,335],[490,400],[450,420],[395,380],[260,345])),
 harbor:{id:'harbor',name:'余杭码头',subtitle:'海风与市声',map:'harbor-0',w:1920,h:1200,outdoor:true,spawn:[140,740],
 floors:[poly([20,690],[180,550],[400,470],[580,350],[640,295],[1000,350],[1240,360],[1450,420],[1530,440],[1470,500],[1320,530],[1170,600],[850,690],[620,775],[790,930],[880,1000],[575,1120],[260,1120],[130,960],[100,820])],
 blocks:[poly([145,240],[350,200],[540,355],[535,455],[350,500],[160,395]),poly([630,135],[835,110],[970,240],[975,345],[810,395],[635,290]),poly([290,810],[465,775],[700,920],[680,1045],[520,1080],[290,960]),rect(375,550,125,55),rect(555,490,180,55),rect(745,450,105,45),rect(740,600,140,65),rect(945,575,105,45),rect(580,690,120,40)],
 doors:[door('town','← 余杭镇',100,748,'town',[1750,800]),door('fisherhome','渔家',718,310,'fisherhome',[225,350]),door('workshop','作坊',480,480,'workshop',[225,350]),door('home','海边人家',407,996,'seahome',[450,360])],
 npcs:[npc('fisher','渔夫',1330,455,797,['今日风平浪静，是个出海的好日子。','从这里望出去，海的那头还有许多地方。']),npc('seller','鱼嫂',910,495,330,['新鲜的鱼，刚从海里捞上来的！']),npc('boy','王小虎',1150,450,427,['你看，那边就是渡口。','以后有机会，咱们一起出趟远门吧！'])],props:[]},
 fisherhome:room('fisherhome','海边 · 渔家',12,[180,398],'harbor',[725,365],poly([140,315],[300,220],[475,335],[355,430],[220,385],[180,420],[135,400])),
 workshop:room('workshop','海边 · 作坊',13,[180,398],'harbor',[505,500],poly([140,315],[300,220],[475,335],[355,430],[220,385],[180,420],[135,400])),
 seahome:room('seahome','海边人家',14,[450,400],'harbor',[410,1030],poly([160,270],[330,180],[530,290],[470,335],[490,400],[450,420],[395,380],[260,345]))
};
scenes.bedroom.props=[{id:'bed',type:'prop',name:'小憩片刻',x:302,y:219,lines:['窗外鸡鸣，楼下人声。又是余杭镇平常的一天。']},{id:'sword',type:'prop',name:'木剑',x:242,y:285,lines:['木剑虽轻，心里的江湖却很大。']}];
scenes.kitchen.props=[{id:'stove',type:'prop',name:'灶台',x:160,y:170,lines:['灶火正旺，饭菜的香气已经飘进了客栈大堂。']}];
scenes.storeroom.props=[{id:'wood',type:'prop',name:'柴堆',x:270,y:265,lines:['劈好的木柴堆得齐齐整整。看来今天不用再挨婶婶的骂了。']}];

export function inside(x,y,polygon){let c=false;for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){const [ax,ay]=polygon[i],[bx,by]=polygon[j];if((ay>y)!==(by>y)&&x<(bx-ax)*(y-ay)/(by-ay)+ax)c=!c;}return c;}
export function passable(s,x,y){return s.floors.some(p=>inside(x,y,p))&&!s.blocks.some(p=>inside(x,y,p));}
export function clearSegment(s,a,b){const n=Math.max(1,Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/2));for(let i=0;i<=n;i++)if(!passable(s,a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n))return false;return true;}
export const STEP=10;
export function buildGrid(s){const cols=Math.ceil(s.w/STEP),rows=Math.ceil(s.h/STEP),data=new Uint8Array(cols*rows);for(let y=0;y<rows;y++)for(let x=0;x<cols;x++)data[y*cols+x]=passable(s,x*STEP,y*STEP)?1:0;return {cols,rows,data};}
function nearest(g,x,y){let best=-1,dist=Infinity;for(let i=0;i<g.data.length;i++){if(!g.data[i])continue;const d=(i%g.cols*STEP-x)**2+(Math.floor(i/g.cols)*STEP-y)**2;if(d<dist){dist=d;best=i;}}return best;}
export function findPath(s,from,to){const g=s.grid??=buildGrid(s);const start=nearest(g,...from),goal=nearest(g,...to);if(start<0||goal<0)return [];const parent=new Int32Array(g.data.length).fill(-1),queue=[start];parent[start]=start;let head=0;
 while(head<queue.length){const u=queue[head++];if(u===goal)break;const x=u%g.cols,y=Math.floor(u/g.cols);for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]]){const nx=x+dx,ny=y+dy,v=ny*g.cols+nx;if(nx<0||ny<0||nx>=g.cols||ny>=g.rows||!g.data[v]||parent[v]!==-1)continue;if(dx&&dy&&(!g.data[y*g.cols+nx]||!g.data[ny*g.cols+x]))continue;if(!clearSegment(s,[x*STEP,y*STEP],[nx*STEP,ny*STEP]))continue;parent[v]=u;queue.push(v);}}
 if(parent[goal]<0)return [];const result=[];for(let p=goal;p!==start;p=parent[p])result.push([p%g.cols*STEP,Math.floor(p/g.cols)*STEP]);result.push([start%g.cols*STEP,Math.floor(start/g.cols)*STEP]);return result.reverse();}
