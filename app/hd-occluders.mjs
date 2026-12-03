/** Foreground silhouettes traced against the current generated v1 images.
 * Coordinates are native scene pixels, not the PNG's 1612x976 / 1604x981 pixels.
 * Each object consists of separate opaque parts; spaces between table legs stay
 * transparent. Clip each polygon and sample the SAME full HD image at (0,0).
 * These are display masks only. Never feed them into original map collision.
 * Calibration images: qa/occlusion-review/{bedroom,inn}-grid.png.
 */
const object=(id,depthLine,polygons)=>({id,depthLine,polygons});
const translate=(polygons,dx,dy)=>polygons.map(p=>p.map(([x,y])=>[x+dx,y+dy]));
// Rails are separate strips/posts, never a solid quadrilateral: the spaces
// between balusters must show the player. Clear old masks part-by-part here.
function railing(id,a,b,height,posts){
 const [ax,ay]=a,[bx,by]=b,parts=[[[ax,ay],[bx,by],[bx,by+3],[ax,ay+3]],[[ax,ay+height-3],[bx,by+height-3],[bx,by+height],[ax,ay+height]]];
 for(let i=0;i<=posts;i++){const x=ax+(bx-ax)*i/posts,y=ay+(by-ay)*i/posts;parts.push([[x-1.3,y-3],[x+1.3,y-2],[x+1.3,y+height],[x-1.3,y+height+1]]);}
 return {...object(id,[[ax,ay+height],[bx,by+height]],parts),clearPerPart:true};
}

// First dining table, around native (390,300). Separate tabletop, legs, seats.
const tableParts=[
 [[352,287],[389,268],[426,287],[426,291],[389,313],[352,292]],
 [[354,293],[358,295],[358,307],[354,305]],
 [[387,312],[392,312],[392,328],[387,330]],
 [[421,294],[426,292],[426,309],[421,313]],
 [[336,296],[352,288],[354,292],[338,301]],
 [[337,300],[340,301],[340,310],[337,309]],
 [[341,299],[344,299],[344,312],[341,313]],
 [[346,305],[352,302],[385,320],[385,324],[381,326],[346,309]],
 [[347,310],[350,311],[350,320],[347,319]],
 [[351,312],[354,314],[354,318],[351,319]],
 [[379,325],[383,325],[383,335],[379,336]],
 [[384,324],[387,322],[387,333],[384,334]],
 [[394,320],[432,301],[436,304],[436,308],[398,328],[394,324]],
 [[395,325],[399,327],[399,335],[395,334]],
 [[431,309],[435,307],[435,316],[431,318]],
 [[427,290],[430,289],[434,292],[434,302],[431,304],[431,294]],
 [[424,283],[434,288],[434,292],[425,288]]
];

export const HD_OCCLUDERS={
 'scene1-doctor-door':[
  // The shortened drying table leaves the original entry strip as flat paving.
  {id:'doctor-entry-clear',depthLine:[[176,210],[228,210]],polygons:[],
   clearPolygons:[[[177,115],[224,140],[234,187],[195,212],[177,187]]]}
 ],
 'yuhang-inn-exterior':[
  // The HD opening now covers the original entrance trigger/arrival strip.
  // Clear the obsolete narrow native doorway mask only inside that opening.
  {id:'door-native-mask-clear',depthLine:[[286,350],[380,350]],polygons:[],
   clearPolygons:[[[289,249],[383,284],[383,346],[289,311]]]}
 ],
 'character15-pre-119-nw':[
  // v2 bridge floor replaces the former high foreground railing. Its old
  // native post mask must not clip an actor now standing on visible floor.
  {...railing('garden-bridge-front',[0,996],[459,784],18,9),
   clearPolygons:[[[-16,928],[460,690],[480,848],[0,1088]]]}
 ],
 'character15-pre-25-ne':[
  {...railing('lotus-exit-bridge-front',[848,533],[1056,429],22,5),
   clearPolygons:[[[790,460],[1056,327],[1056,500],[790,633]]]}
 ],
 'character15-pre-9-west':[
  // The original incense burner stays in place. Fallen attendants behind it
  // must be covered by its HD rim/body instead of lying across its front.
  {...object('incense-burner',[[346,444],[385,444]],[
   [[349,412],[357,408],[367,407],[378,410],[383,416],[382,425],[378,434],[373,439],[359,439],[352,434],[349,424]],
   [[348,414],[345,413],[345,418],[350,424],[352,423],[348,419]],
   [[381,413],[385,411],[386,415],[383,420],[380,422],[380,419],[383,416],[383,414]],
   [[352,432],[356,435],[353,446],[350,445]],
   [[373,433],[377,432],[379,443],[376,446],[373,441]]
  ]),clearPolygons:[[[343,405],[388,405],[388,450],[343,450]]]},
  // Trace the HD front wall, including its narrow doorway lintel. The old
  // native mask rose above this wall and clipped boots over visible floor.
  {...object('front-wall-east',[[348,625],[656,768]],[
   [[348,591],[656,724],[656,768],[348,625]]
  ]),clearPolygons:[[[340,526],[664,688],[664,775],[340,622]]]},
  {...object('open-floor-behind-low-wall',[[245,574],[348,625]],[]),
   clearPolygons:[[[240,482],[354,539],[354,580],[240,523]]]}
 ],
 'character14-island-path-ne':[
  {...object('open-road',[[0,0],[736,0]],[]),
   clearPolygons:[[[0,528],[360,348],[360,424],[0,620]]]}
 ],
 'character14-island-path-mid':[
  // v2 restores the original route's lower road edge. Remove the old tall
  // grass mask inside this dirt strip, while retaining the cliff silhouette.
  {...object('open-road',[[0,0],[736,0]],[]),
   clearPolygons:[[[0,528],[736,160],[736,226],[0,594]]]}
 ],
 'character14-island-path-sw':[
  // Original low grass foreground crosses the HD road and fragments boots.
  // Clear only the open road strip; retain the lower stone wall and pillars.
  {...object('open-road',[[0,0],[736,0]],[]),
   clearPolygons:[[[0,550],[736,182],[736,252],[0,620]]]}
 ],
 'character12-market-north':[
  // Fish stall: retain the opening between canopy and counter. Coordinates
  // trace market-north-v1 (1460x1078) into its native 736x544 rectangle.
  {...object('fish-stall',[[443,442],[476,455],[539,423]],[
   [[443,390],[504,356],[539,375],[477,409],[443,394]],
   [[443,420],[504,389],[539,407],[539,423],[476,455],[443,439]],
   [[443,394],[446,396],[446,423],[443,422]],
   [[474,408],[477,409],[477,440],[474,440]],
   [[536,377],[539,375],[539,407],[536,409]]
  ]),clearPolygons:[[[440,351],[543,351],[543,459],[440,459]]]}
 ],
 'character12-temple19':[
  {...object('temple-front-left',[[0,263],[128,322]],[
   [[0,197],[128,266],[128,322],[0,263]]
  ]),clearPolygons:[[[0,174],[138,243],[138,332],[0,273]]]},
  {...object('temple-front-right',[[160,348],[304,407],[688,218]],[
   [[160,295],[304,345],[688,161],[688,218],[304,407],[160,348]]
  ]),clearPolygons:[[[148,262],[304,314],[688,133],[688,228],[304,417],[148,358]]]}
 ],
 'character12-inn-guest2':[
  // Traced against guest2-v1 (1632x964), converted to its 528x312 world box.
  // Keep separate legs so the space below the tabletop remains transparent.
  object('tea-table',[[202,198],[239,215],[277,196]],[
   [[202,171],[239,154],[277,171],[277,181],[239,197],[202,181]],
   [[202,181],[206,183],[206,202],[202,200]],
   [[237,195],[241,195],[241,215],[237,215]],
   [[272,183],[277,181],[277,200],[272,203]]
  ])
 ],
 bedroom:[
  object('long-bookshelf',[[174,250],[273,208]],[
   // Lower outline follows already visible wood; short shelf/front wall hide
   // the remainder. No quadrilateral spanning the open aisle is used.
   [[174,202],[250,151],[272.5,159.5],[272.5,197],[258,205],[258,244],[174,202]]
  ]),
  object('short-bookshelf',[[257,253],[320,220]],[
   [[257,202],[296,177],[320,184],[320,220],[280,243],[257,231]]
  ]),
  object('front-left-wall',[[130,234],[272,305]],[
   [[130,182],[142,181],[272,246],[272,305],[130,234]]
  ]),
  object('front-right-wall',[[272,305],[497,197]],[
   [[272,246],[485,139],[497,144],[497,197],[272,305]]
  ]),
  object('left-door-wall',[[16,177],[97,215]],[
   [[16,126],[96,164],[110,159],[110,207],[97,215],[16,177]]
  ]),
  {...object('bed',[[208,103],[268,131],[302,114]],[
   [[208,79],[239,66],[242,67],[242,72],[301,96],[301,115],[268,131],[208,102]]
  ]), behindPoses:['mgo:193:11','mgo:193:10','mgo:193:1']},
  object('right-writing-desk',[[357,171],[408,195],[454,172]],[
   [[356,149],[394,130],[454,158],[414,180],[356,154]],
   [[358,155],[361,157],[361,174],[358,173]],
   [[410,178],[414,178],[414,195],[410,194]],
   [[448,163],[452,161],[452,176],[448,178]],
   // Books, vase and flower stems rise above the table surface.
   [[375,141],[375,123],[381,119],[384,121],[388,119],[389,139],[383,144]],
   [[396,147],[399,145],[399,141],[397,139],[397,134],[399,133],[400,135],[400,140],[402,144],[402,147]],
   [[426,145],[425,148],[426,153],[431,153],[433,150],[432,146],[430,145],[430,137],[429,132],[427,127],[429,137],[428,145]]
  ]),
  object('writing-chair',[[337,184],[350,194],[363,187]],[
   [[337,159],[341,160],[341,177],[337,175]],
   [[348,164],[351,165],[351,183],[348,182]],
   [[338,160],[350,165],[350,167],[338,162]],
   [[338,172],[350,178],[350,180],[338,175]],
   [[338,179],[350,174],[363,181],[363,184],[350,191],[338,184]],
   [[338,184],[341,185],[341,190],[338,189]],
   [[349,189],[352,189],[352,196],[349,196]],
   [[360,184],[363,183],[363,190],[360,192]]
  ]),
  object('flower-cabinet',[[160,113],[177,122],[190,116]],[
   [[160,96],[173,89],[189,98],[189,115],[178,122],[160,113]],
   [[171,86],[169,89],[170,94],[174,96],[178,93],[177,88],[175,86],[175,81],[173,81]],
   [[173,83],[166,81],[162,77],[166,75],[158,73],[163,71],[168,72],[167,67],[171,68],[174,72],[178,66],[181,68],[180,73],[188,71],[188,75],[181,78],[185,81],[178,83]]
  ])
 ],
 inn:[
  object('counter-rear',[[161,314],[258,360]],[
   [[161,282],[170,276],[258,318],[258,344],[245,350],[161,310]]
  ]),
  object('counter-front',[[146,418],[274,354]],[
   [[146,368],[257,317],[274,321],[274,354],[185,399],[146,378]]
  ]),
  object('table-center',[[336,327],[437,327]],tableParts),
  object('table-right',[[510,367],[611,367]],translate(tableParts,174,40)),
  object('table-bottom',[[396,438],[497,438]],translate(tableParts,60,111)),
  railing('balcony-left-railing',[43,252],[354,94],17,11),
  railing('balcony-right-railing',[402,72],[816,280],19,15),
  railing('stairs-front-railing',[354,96],[449,192],25,5)
 ]
};

/** Object is between camera and player when the foot is above its baseline.
 * A polygon clip also limits coverage in X; no global Y-only full-image cover.
 * Return the depth at the player's X so caller can sort selected objects.
 */
export function occluderDepth(object,x){const line=object.depthLine;let a=line[0],b=line[1];for(let i=1;i<line.length-1&&x>line[i][0];i++){a=line[i];b=line[i+1];}const [ax,ay]=a,[bx,by]=b;return ay+(by-ay)*(x-ax)/(bx-ax);}
export function hdOccludersAt(scene,x,y,pose){
 // A scripted pose can be above an object even when its floor anchor is behind it.
 return (HD_OCCLUDERS[scene]??[])
  .filter(object=>y<occluderDepth(object,x)&&!object.behindPoses?.includes(pose))
  .sort((a,b)=>occluderDepth(a,x)-occluderDepth(b,x));
}
