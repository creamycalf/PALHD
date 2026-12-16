// 行动 → 编排风格（2026-12-06，设计 pal-25d/docs/DESIGN_全部攻击演出编排_2026-12-06.md）。
// 时序来自 battle-fx-acts-data.mjs（原版数据生成）；这里只写“看起来像什么”。
export {MAGIC_T,THROWN,COOP} from './battle-fx-acts-data.mjs';
const C={wind:[190,240,210],thunder:[170,200,255],ice:[170,225,255],fire:[255,150,70],earth:[215,170,110],poison:[140,235,110],holy:[255,225,150],gold:[255,215,120],blood:[255,90,90],wine:[255,200,120]};
// 投掷：武器按形状区分；灵符、蛊、暗器各有投掷物
const W=(kind,tint,scale=1)=>({style:'weapon',kind,tint,scale,tpl:'slash',color:[235,240,255]});
export const THROW_STYLE={
  66:{style:'tianshi',tpl:'talisman',color:C.gold},
  67:{style:'fu',tpl:'wind',color:C.wind},68:{style:'fu',tpl:'thunder',color:C.thunder},69:{style:'fu',tpl:'ice',color:C.ice},
  70:{style:'fu',tpl:'fire',color:C.fire},71:{style:'fu',tpl:'earth',color:C.earth},
  115:{style:'jar',jar:'hive',tpl:'bees',color:[240,210,90]},
  133:{style:'jar',jar:'pouch',tpl:'poison',color:[230,110,80]},157:{style:'jar',jar:'pouch',tpl:'poison',color:C.poison},
  142:{style:'jar',jar:'pot',tpl:'ice',color:C.ice},143:{style:'jar',jar:'pot',tpl:'fire',color:C.fire},146:{style:'jar',jar:'pot',tpl:'fire',color:[255,120,60],big:1},
  156:{style:'jar',jar:'orb',tpl:'fire',color:[255,170,80],big:1},162:{style:'jar',jar:'orb',tpl:'slash',color:C.blood},
  163:{style:'whip',tpl:'slash',color:[230,200,160]},164:{style:'whip',tpl:'slash',color:[220,220,235],seg:1},165:{style:'whip',tpl:'slash',color:[255,215,90]},
  166:W('sword',[170,120,70]),167:W('dao',null,0.8),168:W('sword',null),169:W('dao',null,1.25),170:W('sword',[255,200,230]),171:W('sword',null,1.1),
  172:W('dao',[220,60,50]),173:W('sword',[200,235,255]),174:W('dao',null),175:W('sword',[70,70,90],1.15),176:W('dao',[255,170,200]),177:W('dao',[200,230,255]),
  178:W('sword',[150,230,200]),179:W('dao',null,1.2),180:W('dao',[255,150,60]),181:W('sword',[255,215,120],1.1),182:W('sword',[255,220,240]),183:W('sword',[255,215,120]),
  184:W('sword',[150,200,255],1.15),185:W('dao',[200,255,170]),186:W('sword',[200,220,255],1.15),187:W('dao',[120,140,255],1.25),188:W('dao',[200,150,255],1.25),
  189:W('sword',[255,200,120],1.2),190:W('sword',[240,240,255],1.15),191:W('sword',[255,255,255],1.2),
  192:W('staff',[90,200,120]),193:W('staff',[200,200,180]),194:W('staff',[150,110,220]),
};
// 主角法术：按法术对象号。没写的按特效号走 battle-fx-moves.mjs 的元素模板（已按元素加强）
export const MAGIC_STYLE={
  349:{style:'tianshi',tpl:'talisman',color:C.gold},
  344:{style:'coins',tpl:'coin',color:[255,220,130]},394:{style:'coins',tpl:'coin',color:[255,220,130],many:1},
  337:{style:'qi',tpl:'slash',color:[210,200,255]},340:{style:'qi',tpl:'slash',color:[255,215,170],single:1},341:{style:'qi',tpl:'slash',color:[220,205,255]},
  342:{style:'dragon',tpl:'slash',color:[200,225,255]},
  352:{style:'swarm',tpl:'poison',color:C.poison},372:{style:'swarm',tpl:'poison',color:C.poison},354:{style:'swarm',tpl:'poison',color:[200,240,120],ants:1},
  355:{style:'petals',tpl:'holy',color:[255,190,220]},
  // 2026-12-06 第二轮（用户：月如做成六脉神剑式激光；灵葫咒葫芦吸敌人；天剑增强；酒神金身喝酒砸地；炎杀咒、爆炸蛊重做）
  348:{style:'tianjian',tpl:'sky',color:[255,225,150]},
  384:{style:'gourd',tpl:'talisman',color:[255,210,120]},
  340:{style:'laser',tpl:'laser',color:[255,215,140],single:1},341:{style:'laser',tpl:'laser',color:[205,180,255]},337:{tpl:'laser',color:[160,230,255]},
  342:{style:'sweep',tpl:'laser',color:[120,190,255]},
  329:{style:'hellfire',tpl:'fire',color:[255,90,40]},374:{style:'gubomb',tpl:'fire',color:[255,120,50]},
  370:{style:'winegod',tpl:'wine',color:[255,200,110]},
};
// 合击：角色号 → 发起人的合击。全队连线汇聚，再放原招
export const COOP_STYLE={0:{style:'swordwave',tpl:'slash',color:[190,225,255]},1:{plain:1,tpl:'fire',color:C.fire},2:{style:'laser',tpl:'laser',color:[205,180,255]},3:{plain:1,tpl:'fire',color:[255,120,60]},4:{plain:1,tpl:'holy',color:[255,190,220]}};   // 第六轮：0 逍遥剑波，2 月如竖直剑气，其余原版
// 召唤神：精灵 f 档（= 召唤号 + 10）。剑神 f:17 已单独编排；天剑剑仙 f:11 第二轮起也加降临（用户要求增强）
export const GODS={10:{name:'武神',plain:1,tpl:'holy',color:C.holy},11:{name:'剑仙',tpl:'sky',color:[255,225,150]},12:{name:'雪妖',plain:1,tpl:'ice',color:C.ice},13:{name:'山神',plain:1,tpl:'earth',color:C.earth},14:{name:'风神',plain:1,tpl:'wind',color:C.wind},
  15:{name:'酒神',tpl:'wine',color:C.wine,gold:1,drink:1},16:{name:'雷神',tpl:'thunder',color:C.thunder},18:{name:'火神',plain:1,tpl:'fire',color:C.fire}};

// 第六轮（2026-12-07 用户审图后）：“原版 + 质感命中”（plain）——原版特效照常，只在命中处加小亮光、元素色火花、轻震；无地面光、乌云、贴图、降临
// 灵儿除雷系外全部；阿奴除乾坤一掷外全部；所有符咒（天师符法、五灵符法、天师符、五灵符）
export const PLAIN_MAGIC=new Set([312,313,314,315,321,322,323,324,325,326,327,328,329,330,331,332,333,334,335,336,351,
  352,353,354,355,371,372,373,374,375,376,389, 349,364,365,366,367,368]);
export const PLAIN_THROW=new Set([66,67,68,69,70,71]);
