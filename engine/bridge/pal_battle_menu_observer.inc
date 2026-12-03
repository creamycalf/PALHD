/* Included only by the staged uibattle translation unit, to observe its
 * private action-validity and misc focus without changing native decisions. */
static void PAL_HD_ObserveBattleMenu(void){
 static int id=0,lastKind=0;int kind=0,selected=0;
 if(!gpGlobals->fAutoBattle&&!g_Battle.UI.fAutoAttack&&g_Battle.Phase!=kBattlePhasePerformAction&&!g_Battle.fEnemyCleared){
  if(g_Battle.UI.state==kBattleUISelectMove){
   if(g_Battle.UI.MenuState==kBattleMenuMain)kind=1;
   else if(g_Battle.UI.MenuState==kBattleMenuMisc)kind=2;
   else if(g_Battle.UI.MenuState==kBattleMenuMiscItemSubMenu)kind=3;
  }else if(g_Battle.UI.state==kBattleUISelectTargetEnemy)kind=4;
  else if(g_Battle.UI.state==kBattleUISelectTargetPlayer)kind=5;
 }
 if(kind!=lastKind){if(id)PAL_HD_MenuEnd(id);id=0;lastKind=kind;}
 if(!kind)return;
 if(!id)id=PAL_HD_MenuBegin(kind>=4?"target":"battle-actions");
 if(kind==1){
  selected=g_Battle.UI.wSelectedAction;PAL_HD_MenuReset(id,selected,1,4,0,-1);
  PAL_HD_MenuAction(id,0,"攻击","ArrowUp",PAL_BattleUIIsActionValid(kBattleUIActionAttack));
  PAL_HD_MenuAction(id,1,"仙术","ArrowLeft",PAL_BattleUIIsActionValid(kBattleUIActionMagic));
  PAL_HD_MenuAction(id,2,"合击","ArrowRight",PAL_BattleUIIsActionValid(kBattleUIActionCoopMagic));
  PAL_HD_MenuAction(id,3,"其他","ArrowDown",PAL_BattleUIIsActionValid(kBattleUIActionMisc));
 }else if(kind==2){
  int words[]={BATTLEUI_LABEL_AUTO,BATTLEUI_LABEL_INVENTORY,BATTLEUI_LABEL_DEFEND,BATTLEUI_LABEL_FLEE,BATTLEUI_LABEL_STATUS};
  PAL_HD_MenuReset(id,g_iCurMiscMenuItem,1,5,0,-1);
  for(int i=0;i<5;i++)PAL_HD_MenuRow(id,i,i,words[i],TRUE,-1,-1,-1,-1,-1,-1,NULL);
 }else if(kind==3){
  PAL_HD_MenuReset(id,g_iCurSubMenuItem,1,2,0,-1);
  PAL_HD_MenuRow(id,0,0,BATTLEUI_LABEL_USEITEM,TRUE,-1,-1,-1,-1,-1,-1,NULL);
  PAL_HD_MenuRow(id,1,1,BATTLEUI_LABEL_THROWITEM,TRUE,-1,-1,-1,-1,-1,-1,NULL);
 }else if(kind==5){PAL_HD_MenuTarget(id,g_Battle.UI.iSelectedIndex,0,0);return;}
 else{
  int count=0,sel=0;for(int i=0;i<=g_Battle.wMaxEnemyIndex;i++)if(g_Battle.rgEnemy[i].wObjectID){if(i==g_Battle.UI.iSelectedIndex)sel=count;count++;}
  PAL_HD_MenuReset(id,sel,1,count,0,-1);count=0;
  for(int i=0;i<=g_Battle.wMaxEnemyIndex;i++)if(g_Battle.rgEnemy[i].wObjectID){int obj=g_Battle.rgEnemy[i].wObjectID;PAL_HD_MenuRow(id,count++,i,obj,TRUE,PAL_X(g_Battle.rgEnemy[i].pos),PAL_Y(g_Battle.rgEnemy[i].pos),-1,-1,-1,-1,NULL);}
 }
 PAL_HD_MenuPublish(id);
}
