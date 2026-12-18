"""身法槽（等待式）战斗补丁：只改构建目录里的临时副本，不改 engine/sdlpal 源码快照。

用户 2026-12-04 明确要求把战斗改成身法槽制度：
  “槽值到达后，整体槽的人不在动，等敌人或者主角下完指令并且招数发完后才会动，类似于回合制”。
做法：用 sdlpal 自带的时间充能战斗（ENABLE_REVISIED_BATTLE），再打两类补丁：
  1. 等待：有我方角色在等指令或有动作未执行完时，全场停止充能；下完指令立即出手（不计咏唱时间）。
  2. 经典规则复原：第 2 号状态仍是“定身”（不是减速）；装备身法计入全部装备槽；
     合体技不要求全队槽满；聚宝取值方式按经典版。
详见 pal-25d/docs/DESIGN_身法槽战斗与招式编排提效_2026-12-04.md。
"""
from pathlib import Path
import shutil


def _once(s, a, b, where):
    n = s.count(a)
    if n != 1:
        raise RuntimeError(f'ATB patch boundary changed in {where}: {a[:70]!r} ({n})')
    return s.replace(a, b, 1)


WAIT_GUARD = '''   //
   // ATB wait mode (PAL HD): freeze every gauge while a player waits for a
   // command or has an action that has not finished yet.
   //
   {
      int k;
      for (k = 0; k <= gpGlobals->wMaxPartyMemberIndex; k++)
      {
         WORD r = gpGlobals->rgParty[k].wPlayerRole;
         if (gpGlobals->g.PlayerRoles.rgwHP[r] == 0 && gpGlobals->rgPlayerStatus[r][kStatusPuppet] == 0) continue;
         if (g_Battle.rgPlayer[k].state == kFighterCom || g_Battle.rgPlayer[k].state == kFighterAct) return 0;
      }
   }

'''

PATCHES = {
    'global.h': [
        ('#ifdef PAL_CLASSIC\n   kStatusParalyzed,     // paralyzed\n#else\n   kStatusSlow,          // slower\n#endif',
         '   kStatusParalyzed,     // paralyzed (PAL HD ATB keeps the classic status)'),
        ('#ifndef PAL_CLASSIC\n#define kStatusParalyzed kStatusSleep\n#endif', ''),
    ],
    'fight.c': [
        # 等待：槽满或动作未完成时全场冻结
        ('   if ((g_Battle.UI.state == kBattleUISelectMove &&\n      g_Battle.UI.MenuState != kBattleMenuMain) ||',
         WAIT_GUARD + '   if ((g_Battle.UI.state == kBattleUISelectMove &&\n      g_Battle.UI.MenuState != kBattleMenuMain) ||'),
        # 下完指令立即出手
        ('action.flRemainingTime = wCostMP + 5;', 'action.flRemainingTime = 0; (void)wCostMP;'),
        # 没有减速状态
        ('   else if (g_Battle.rgEnemy[wEnemyIndex].rgwStatus[kStatusSlow] != 0)', '   else if (0)'),
        ('   else if (gpGlobals->rgPlayerStatus[wPlayerRole][kStatusSlow] != 0)', '   else if (0)'),
        ('gpGlobals->rgPlayerStatus[w][kStatusSlow] == 0 &&', 'gpGlobals->rgPlayerStatus[w][kStatusParalyzed] == 0 &&'),
        ('gpGlobals->rgPlayerStatus[wPlayerRole][kStatusSlow] == 0 &&', 'gpGlobals->rgPlayerStatus[wPlayerRole][kStatusParalyzed] == 0 &&'),
        ('gpGlobals->rgPlayerStatus[wPlayerRole][kStatusSlow] > 0))', 'gpGlobals->rgPlayerStatus[wPlayerRole][kStatusParalyzed] > 0))'),
        # 定身的人和睡眠一样跳过行动
        ('         if (gpGlobals->rgPlayerStatus[wPlayerRole][kStatusSleep] > 0)\n         {\n            g_Battle.rgPlayer[i].action.ActionType = kBattleActionPass;',
         '         if (gpGlobals->rgPlayerStatus[wPlayerRole][kStatusSleep] > 0 ||\n            gpGlobals->rgPlayerStatus[wPlayerRole][kStatusParalyzed] > 0)\n         {\n            g_Battle.rgPlayer[i].action.ActionType = kBattleActionPass;'),
        # 上游时间充能模式的编译错误：敌人第二次行动的音效判断引用了经典版才有的行动队列
        ('g_Battle.ActionQueue[g_Battle.iCurAction].fIsSecond && g_Battle.rgEnemy[wEnemyIndex].e.wMagic == 0)',
         'g_Battle.rgEnemy[wEnemyIndex].fFirstMoveDone && g_Battle.rgEnemy[wEnemyIndex].e.wMagic == 0)'),
        # 合体技：不要求全队槽满
        ('            g_Battle.rgPlayer[i].flTimeMeter < 100 ||\n            (g_Battle.rgPlayer[i].state == kFighterAct && i != wPlayerIndex))',
         '            gpGlobals->rgPlayerStatus[w][kStatusParalyzed] > 0)'),
        # 合体技不影响身法槽（用户 2026-12-05 定；2026-12-08 补）：只清发起者自己的槽，队友的槽和充能速度不动
        # （上游是全队清零并给 2 倍充能）
        ('#else\n         g_Battle.rgPlayer[i].flTimeMeter = 0;\n         g_Battle.rgPlayer[i].flTimeSpeedModifier = 2;\n#endif',
         '#else\n         if ((WORD)i == wPlayerIndex)\n         {\n            g_Battle.rgPlayer[i].flTimeMeter = 0;\n            g_Battle.rgPlayer[i].flTimeSpeedModifier = 1.0f;\n         }\n#endif'),
    ],
    'uibattle.c': [
        ('         else if (gpGlobals->rgPlayerStatus[wPlayerRole][kStatusSlow] > 0)', '         else if (0)'),
        ('            g_Battle.rgPlayer[i].flTimeMeter < 100 ||\n            g_Battle.rgPlayer[i].state == kFighterAct)',
         '            gpGlobals->rgPlayerStatus[w][kStatusParalyzed] != 0)'),
        ('      gpGlobals->rgPlayerStatus[w][kStatusSleep] == 0 &&\n      gpGlobals->rgPlayerStatus[w][kStatusConfused] == 0 &&\n      !g_Battle.UI.fAutoAttack',
         '      gpGlobals->rgPlayerStatus[w][kStatusSleep] == 0 &&\n      gpGlobals->rgPlayerStatus[w][kStatusParalyzed] == 0 &&\n      gpGlobals->rgPlayerStatus[w][kStatusConfused] == 0 &&\n      !g_Battle.UI.fAutoAttack'),
        ('         if (gpGlobals->rgPlayerStatus[wPlayerRole][kStatusSleep] != 0 ||\n            gpGlobals->rgPlayerStatus[wPlayerRole][kStatusConfused] != 0 ||\n            gpGlobals->rgPlayerStatus[wPlayerRole][kStatusPuppet] != 0)',
         '         if (gpGlobals->rgPlayerStatus[wPlayerRole][kStatusSleep] != 0 ||\n            gpGlobals->rgPlayerStatus[wPlayerRole][kStatusParalyzed] != 0 ||\n            gpGlobals->rgPlayerStatus[wPlayerRole][kStatusConfused] != 0 ||\n            gpGlobals->rgPlayerStatus[wPlayerRole][kStatusPuppet] != 0)'),
    ],
    'global.c': [
        ('   for (i = 0; i <= MAX_PLAYER_EQUIPMENTS - 1; i++)', '   for (i = 0; i <= MAX_PLAYER_EQUIPMENTS; i++)'),
        # 加速与减速互相抵消的逻辑整段去掉（没有减速状态）
        ('#ifndef PAL_CLASSIC\n   if (wStatusID == kStatusSlow &&', '#if 0\n   if (wStatusID == kStatusSlow &&'),
        ('#ifdef PAL_CLASSIC\n   case kStatusParalyzed:\n#else\n   case kStatusSlow:\n#endif', '   case kStatusParalyzed:'),
        # 战斗速度默认 1 档（引擎里 1 最快、5 最慢；用户 2026-12-09 要更快，见 DESIGN_战斗速度默认值_2026-12-09.md）
        ('   gpGlobals->bBattleSpeed = 2;\n#endif', '   gpGlobals->bBattleSpeed = 1;\n#endif'),
        ('\t\tgpGlobals->bBattleSpeed = 2;', '\t\tgpGlobals->bBattleSpeed = 1;'),
    ],
    'script.c': [
        ('      i = ((pScript->rgwOperand[0] == kStatusSlow) ? 14 : 9);', '      i = 9;'),
        ('#ifdef PAL_CLASSIC\n         i = RandomLong(1, gpGlobals->wCollectValue);', '#if 1\n         i = RandomLong(1, gpGlobals->wCollectValue);'),
    ],
}

# 四人战斗（用户 2026-12-05 定、2026-12-08 要求做好试玩；设计 pal-25d/docs/DESIGN_四人战斗_2026-12-08.md）：
# 上限 3→4；1–3 人站位原样，新增 4 人站位；合击聚拢点加第 4 个；4 人时状态框整排左移放进 320 宽。
BOX_X0 = '((gpGlobals->wMaxPartyMemberIndex >= 3) ? 4 : 45)'
FOUR_PATCHES = {
    'palcommon.h': [
        ('#define     MAX_PLAYERS_IN_PARTY         3', '#define     MAX_PLAYERS_IN_PARTY         4   /* PAL HD 四人战斗 */'),
    ],
    'battle.c': [
        ('g_rgPlayerPos[3][3][2] = {\n   {{240, 170}},                         // one player\n   {{200, 176}, {256, 152}},             // two players\n   {{180, 180}, {234, 170}, {270, 146}}  // three players\n};',
         'g_rgPlayerPos[4][4][2] = {\n   {{240, 170}},                         // one player\n   {{200, 176}, {256, 152}},             // two players\n   {{180, 180}, {234, 170}, {270, 146}}, // three players\n   {{160, 184}, {206, 176}, {246, 162}, {282, 144}}  // four players (PAL HD)\n};'),
    ],
    'fight.c': [
        ('extern WORD g_rgPlayerPos[3][3][2];', 'extern WORD g_rgPlayerPos[4][4][2];'),
        ('WORD     rgwCoopPos[3][2] = {{208, 157}, {234, 170}, {260, 183}};',
         'WORD     rgwCoopPos[4][2] = {{208, 157}, {234, 170}, {260, 183}, {182, 170}};'),
    ],
    'uibattle.c': [
        ('extern WORD g_rgPlayerPos[3][3][2];', 'extern WORD g_rgPlayerPos[4][4][2];\nint PAL_HD_HideBoxMeter(void);'),
        # 2026-12-16 用户："主角框里面的身法条，按理说应该隐藏的"——高清画面右上角已有身法条，状态框里这条不画；原版画面照画
        ('   //\n   // Draw a border for the Time Meter\n   //\n', '   if (!PAL_HD_HideBoxMeter()) {   /* 2026-12-16 高清画面连槽框一起不画 */\n   //\n   // Draw a border for the Time Meter\n   //\n'),
        ('   rect.y += 7;\n   SDL_FillRect(gpScreen, &rect, 0xBD);\n', '   rect.y += 7;\n   SDL_FillRect(gpScreen, &rect, 0xBD);\n   }\n'),
        ('   if (iTimeMeter >= 100)\n   {\n      rect.x = PAL_X(pos) + 33;', '   if (!PAL_HD_HideBoxMeter() && iTimeMeter >= 100)\n   {\n      rect.x = PAL_X(pos) + 33;'),
        ('   else if (iTimeMeter > 0)\n   {\n      rect.x = PAL_X(pos) + 33;', '   else if (!PAL_HD_HideBoxMeter() && iTimeMeter > 0)\n   {\n      rect.x = PAL_X(pos) + 33;'),
        ('PAL_PlayerInfoBox(PAL_XY(91 + 77 * i, 165), wPlayerRole,',
         'PAL_PlayerInfoBox(PAL_XY(((gpGlobals->wMaxPartyMemberIndex >= 3) ? 14 : 91) + 77 * i, 165), wPlayerRole,'),
    ],
    'magicmenu.c': [
        ('      w = 45;\n\n      for (i = 0; i <= gpGlobals->wMaxPartyMemberIndex; i++)\n      {\n         PAL_PlayerInfoBox(',
         '      w = ' + BOX_X0 + ';\n\n      for (i = 0; i <= gpGlobals->wMaxPartyMemberIndex; i++)\n      {\n         PAL_PlayerInfoBox('),
    ],
}

# 试玩入口：把队伍补到李逍遥、赵灵儿、林月如 + 第四人（参数给角色号：3 巫后、4 阿奴）；只在身法槽候选版导出。
# 2026-12-08 用户：阿奴战斗图待重画，先换别的人测试，网页默认第四人改为巫后。
JOIN_FOUR = r'''
/* PAL HD 四人战斗试玩（2026-12-08）：野外调用，把队伍补到 李逍遥/赵灵儿/林月如 + 第四人 fourth（3 巫后、4 阿奴）。
 * 新入队的人用存档里各自现有的等级和数值，不加血不改属性（阵亡的给 1 点血免得一进战斗就倒地）。只在 ATB 候选版里有。 */
EMSCRIPTEN_KEEPALIVE int PAL_HD_ATB_JoinFour(int fourth){
  int want[4]={0,1,2,fourth};
  if(!gpGlobals||gpGlobals->fInBattle||fourth<3||fourth>=MAX_PLAYER_ROLES)return -1;
  for(int k=0;k<4&&gpGlobals->wMaxPartyMemberIndex<MAX_PLAYERS_IN_PARTY-1;k++){
    int r=want[k],have=0;
    for(int i=0;i<=gpGlobals->wMaxPartyMemberIndex;i++)if(gpGlobals->rgParty[i].wPlayerRole==r)have=1;
    if(have)continue;
    int n=++gpGlobals->wMaxPartyMemberIndex;
    gpGlobals->rgParty[n]=gpGlobals->rgParty[n-1];gpGlobals->rgParty[n].wPlayerRole=r;
    gpGlobals->rgTrail[n]=gpGlobals->rgTrail[n-1];
    if(gpGlobals->g.PlayerRoles.rgwHP[r]==0)gpGlobals->g.PlayerRoles.rgwHP[r]=1;
  }
  /* 只置“重载行走图”标志，由主循环下一帧的 PAL_LoadResources 去读（直接在这里读资源会碰到异步读块，JS 同步调用会卡死）。
   * 装备效果读档时已对全部角色算过（PAL_UpdateEquipments 遍历所有角色），不用重算。 */
  PAL_SetLoadFlags(kLoadPlayerSprite);
  return gpGlobals->wMaxPartyMemberIndex+1;
}
/* 补测入口（2026-12-09，只在 QA 构建导出）：战斗中给我方第 who 人或敌人 who-100 加状态；status=99 为中毒（rounds＝毒的物品号）；rounds<0 只读当前剩余回合。 */
EMSCRIPTEN_KEEPALIVE int PAL_HD_ATB_QA_Status(int who,int status,int rounds){
  if(!gpGlobals||!gpGlobals->fInBattle)return -1;
  if(who>=100){int i=who-100;if(status==98&&i<=g_Battle.wMaxEnemyIndex&&g_Battle.rgEnemy[i].wObjectID){g_Battle.rgEnemy[i].e.wHealth=(WORD)rounds;return rounds;}   /* 98：改敌人血量，拖长补测战斗 */
  if(who>=100&&status==97&&who-100<=g_Battle.wMaxEnemyIndex&&g_Battle.rgEnemy[who-100].wObjectID){g_Battle.rgEnemy[who-100].e.wDualMove=(WORD)rounds;return rounds;}   /* 97：改敌人“一回合动两次”标志，测连动 */
  if(i>g_Battle.wMaxEnemyIndex||status<0||status>=kStatusAll||g_Battle.rgEnemy[i].wObjectID==0)return -1;if(rounds>=0)g_Battle.rgEnemy[i].rgwStatus[status]=rounds;return g_Battle.rgEnemy[i].rgwStatus[status];}
  if(who<0||who>gpGlobals->wMaxPartyMemberIndex)return -1;
  WORD r=gpGlobals->rgParty[who].wPlayerRole;
  if(status==99){PAL_AddPoisonForPlayer(r,(WORD)rounds);return 2;}
  if(status<0||status>=kStatusAll)return -1;
  if(rounds<0)return gpGlobals->rgPlayerStatus[r][status];   /* rounds<0：只读不改 */
  PAL_SetPlayerStatus(r,(WORD)status,(WORD)rounds);return gpGlobals->rgPlayerStatus[r][status];
}
'''


def patch_atb_sources(sources, src, build, engine):
    """Stage every top-level sdlpal file, apply PATCHES to the final source of each
    unit (already-staged observer/layout copies included) and return
    (sources, include_dir, staged_files)."""
    stage = build / 'atb-src'
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    for p in list(src.glob('*.c')) + list(src.glob('*.h')) + list(src.glob('*.cpp')):
        (stage / p.name).write_text(p.read_text(encoding='utf-8', errors='surrogateescape'), encoding='utf-8', errors='surrogateescape', newline='\n')
    sources = [stage / p.name if p.parent == src else p for p in sources]
    by_name = {}
    for p in sources:
        by_name[p.name] = p
    for name, reps in PATCHES.items():
        target = stage / name if name.endswith('.h') else by_name[name]
        s = target.read_text(encoding='utf-8', errors='surrogateescape')
        for a, b in reps:
            s = _once(s, a, b, f'{target.parent.name}/{name}')
        target.write_text(s, encoding='utf-8', errors='surrogateescape', newline='\n')
    for name, reps in FOUR_PATCHES.items():
        target = stage / name if name.endswith('.h') else by_name[name]
        s = target.read_text(encoding='utf-8', errors='surrogateescape')
        for a, b in reps:
            s = _once(s, a, b, f'{target.parent.name}/{name}')
        target.write_text(s, encoding='utf-8', errors='surrogateescape', newline='\n')
    # uigame.c 三处菜单状态框起点都是“y = 45;”，4 人时改成 4
    ug = by_name['uigame.c']
    s = ug.read_text(encoding='utf-8', errors='surrogateescape')
    if s.count('y = 45;') != 3:
        raise RuntimeError(f'ATB four-party patch boundary changed in uigame.c: y = 45; ({s.count("y = 45;")})')
    s = s.replace('y = 45;', 'y = ' + BOX_X0 + ';')
    ug.write_text(s, encoding='utf-8', errors='surrogateescape', newline='\n')
    # 桥接层的战斗菜单观察只在经典版里引用 g_Battle.Phase；时间充能版没有这个字段，内联后去掉该条件。
    ui = by_name['uibattle.c']
    s = ui.read_text(encoding='utf-8', errors='surrogateescape')
    if '#include "pal_battle_menu_observer.inc"' in s:
        inc = (engine / 'bridge/pal_battle_menu_observer.inc').read_text(encoding='utf-8')
        inc = _once(inc, '&&g_Battle.Phase!=kBattlePhasePerformAction', '', 'pal_battle_menu_observer.inc')
        # 2026-12-09 补测发现：身法槽版“其他”菜单顺序是 物品/防御/围攻/逃跑/状态（uibattle.c 非经典分支），
        # 高清面板却按经典版顺序写字，选“逃跑”以外的项会对不上。按非经典顺序出字。
        inc = _once(inc, 'int words[]={BATTLEUI_LABEL_AUTO,BATTLEUI_LABEL_INVENTORY,BATTLEUI_LABEL_DEFEND,BATTLEUI_LABEL_FLEE,BATTLEUI_LABEL_STATUS};',
                    'int words[]={BATTLEUI_LABEL_ITEM,BATTLEUI_LABEL_DEFEND,BATTLEUI_LABEL_AUTO,BATTLEUI_LABEL_FLEE,BATTLEUI_LABEL_STATUS};', 'pal_battle_menu_observer.inc')
        s = _once(s, '#include "pal_battle_menu_observer.inc"', inc, 'uibattle.c')
        ui.write_text(s, encoding='utf-8', errors='surrogateescape', newline='\n')
    # 桥接层导出战斗状态时引用了经典版的 g_Battle.Phase；时间充能版改为导出身法槽（meter 0–100+，state 0 等待/1 待指令/2 行动）。
    br = next((p for p in sources if p.name == 'pal_hd_bridge.c'), None)
    if br is not None:
        out = build / 'atb-bridge'
        out.mkdir(exist_ok=True)
        t = br.read_text(encoding='utf-8')
        t = _once(t, 'Module.palNativeState.battle=({phase:$0,result:$1,actor:$2,actorX:$3,actorTop:$4});},g_Battle.Phase,g_Battle.BattleResult,(int)g_Battle.UI.wCurPlayerIndex,hd_actor_x(),hd_actor_top());',
                  'Module.palNativeState.battle=({phase:-1,atb:true,result:$1,actor:$2,actorX:$3,actorTop:$4,players:[]});},0,g_Battle.BattleResult,(int)g_Battle.UI.wCurPlayerIndex,hd_actor_x(),hd_actor_top());'
                  'for(int i=0;i<=gpGlobals->wMaxPartyMemberIndex;i++)EM_ASM({Module.palNativeState.battle.players.push({meter:$0,state:$1});},(int)g_Battle.rgPlayer[i].flTimeMeter,g_Battle.rgPlayer[i].state);', 'pal_hd_bridge.c')
        # 2026-12-16 敌人血量显示：桥接层这行多报了 index/maxHp/x/y/name（见 DESIGN_敌人血量显示），身法槽版在后面再加 meter、sprite
        t = _once(t, 'name:String.fromCodePoint(...a)});},e->wObjectID,e->e.wHealth,e->state,maxHp,PAL_X(e->pos),PAL_Y(e->pos),nm,i);',
                  'name:String.fromCodePoint(...a),meter:$8,sprite:$9});},e->wObjectID,e->e.wHealth,e->state,maxHp,PAL_X(e->pos),PAL_Y(e->pos),nm,i,(int)e->flTimeMeter,e->wObjectID?(int)gpGlobals->g.rgObject[e->wObjectID].enemy.wEnemyID:-1);', 'pal_hd_bridge.c')  # sprite＝abc.mkf 块号，身法条画怪物小图（2026-12-09）  # sprite＝abc.mkf 块号，身法条画怪物小图（2026-12-09）
        # 2026-12-06 起桥接层导出“当前是否合击”用的是经典版才有的 fThisTurnCoop；时间充能版改看当前动作类型。
        t = _once(t, '(g_Battle.fThisTurnCoop?1<<29:0)', '(a->ActionType==kBattleActionCoopMagic?1<<29:0)', 'pal_hd_bridge.c')
        t += JOIN_FOUR
        (out / br.name).write_text(t, encoding='utf-8', newline='\n')
        sources = [out / br.name if p == br else p for p in sources]
    return sources, stage
