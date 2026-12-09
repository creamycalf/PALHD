"""逍遥神剑两段掉血（用户 2026-12-06 要求“拆分成两次掉血”）：只改构建目录里的 fight.c 副本，engine/sdlpal 原文件不动。
对象 347（逍遥神剑，见 pal-25d/tools/mod_xiaoyao.py）打全体时：总伤害照原公式算一次，先扣 40% 并显示数字，
停 9 帧（约 360ms，正好是三把巨剑刺入的时间），再扣剩下 60%，由原来的显示流程显示第二个数字。总伤害不变。"""
def patch_split_damage(sources,src,build):
    out=build/'split-damage';out.mkdir(exist_ok=True)
    original=next(p for p in sources if p.name=='fight.c')
    s=original.read_text(encoding='utf-8')
    anchor='''               PAL_BattleShowPlayerOffMagicAnim(wPlayerIndex, wObject, sTarget, FALSE);
            }

            gpGlobals->g.rgObject[wObject].magic.wScriptOnSuccess =
               PAL_RunTriggerScript(gpGlobals->g.rgObject[wObject].magic.wScriptOnSuccess, (WORD)sTarget);
'''
    if s.count(anchor)!=1:raise RuntimeError('split-damage anchor changed')
    i=s.index(anchor)+len(anchor)
    loop='''                  for (i = 0; i <= g_Battle.wMaxEnemyIndex; i++)
                  {
                     if (g_Battle.rgEnemy[i].wObjectID == 0)
                     {
                        continue;
                     }

                     str = PAL_GetPlayerMagicStrength(wPlayerRole);
                     def = g_Battle.rgEnemy[i].e.wDefense;
                     def += (g_Battle.rgEnemy[i].e.wLevel + 6) * 4;

                     sDamage = PAL_CalcMagicDamage(str, def,
                        g_Battle.rgEnemy[i].e.wElemResistance, g_Battle.rgEnemy[i].e.wPoisonResistance, 1, wObject);

                     if (sDamage <= 0)
                     {
                        sDamage = 1;
                     }

                     g_Battle.rgEnemy[i].e.wHealth -= sDamage;
                  }
'''
    j=s.index(loop,i)
    if j-i>2000:raise RuntimeError('split-damage loop not right after anchor')
    new='''                  if (wObject == 347)
                  {
                     /* PAL HD：逍遥神剑两段掉血（万剑 40% → 三巨剑 60%），总伤害不变 */
                     SHORT rgsRest[MAX_ENEMIES_IN_TEAM] = {0};
                     for (i = 0; i <= g_Battle.wMaxEnemyIndex; i++)
                     {
                        SHORT sFirst;
                        if (g_Battle.rgEnemy[i].wObjectID == 0)
                        {
                           continue;
                        }
                        str = PAL_GetPlayerMagicStrength(wPlayerRole);
                        def = g_Battle.rgEnemy[i].e.wDefense;
                        def += (g_Battle.rgEnemy[i].e.wLevel + 6) * 4;
                        sDamage = PAL_CalcMagicDamage(str, def,
                           g_Battle.rgEnemy[i].e.wElemResistance, g_Battle.rgEnemy[i].e.wPoisonResistance, 1, wObject);
                        if (sDamage <= 0)
                        {
                           sDamage = 1;
                        }
                        sFirst = sDamage * 2 / 5;
                        if (sFirst < 1) sFirst = 1;
                        if (sFirst > sDamage) sFirst = sDamage;
                        rgsRest[i] = sDamage - sFirst;
                        g_Battle.rgEnemy[i].e.wHealth -= sFirst;
                     }
                     PAL_BattleDisplayStatChange();
                     PAL_BattleBackupStat();
                     PAL_BattleDelay(9, 0, TRUE);
                     for (i = 0; i <= g_Battle.wMaxEnemyIndex; i++)
                     {
                        if (g_Battle.rgEnemy[i].wObjectID != 0)
                        {
                           g_Battle.rgEnemy[i].e.wHealth -= rgsRest[i];
                        }
                     }
                  }
                  else
                  {
'''+loop+'''                  }
'''
    s=s[:j]+new+s[j+len(loop):]
    staged=out/'fight.c';staged.write_text(s,encoding='utf-8',newline='\n')
    return [staged if p==original else p for p in sources]
