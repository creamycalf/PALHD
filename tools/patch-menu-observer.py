"""Observation-only patch of already staged build sources; never writes sdlpal."""
from pathlib import Path
def patch_menu_sources(sources,src,build):
 out=build/'menu-observer';out.mkdir(exist_ok=True)
 names=['ui.c','itemmenu.c','magicmenu.c','uigame.c','uibattle.c'];mapped={}
 def once(s,a,b):
  if s.count(a)!=1:raise RuntimeError(f'Menu observation boundary changed: {a[:80]} ({s.count(a)})')
  return s.replace(a,b,1)
 for original in sources:
  if original.name not in names:continue
  s=original.read_text(encoding='utf-8');s=once(s,'#include "main.h"','#include "main.h"\n#include "pal_menu_observer.h"')
  if original.name=='ui.c':
   start=s.index('PAL_ReadMenu(');end=s.index('\nVOID\nPAL_DrawNumber(',start);part=s[start:end]
   part=once(part,'   int               i;','   int hd_menu=PAL_HD_MenuBegin("menu");\n   int               i;')
   part=once(part,'      PAL_ClearKeyState();','      PAL_HD_MenuRead(hd_menu,rgMenuItem,nMenuItem,wCurrentItem);\n      PAL_ClearKeyState();')
   part=once(part,'            return rgMenuItem[wCurrentItem].wValue;','            PAL_HD_MenuEnd(hd_menu);\n            return rgMenuItem[wCurrentItem].wValue;')
   part=once(part,'   return MENUITEM_VALUE_CANCELLED;','   PAL_HD_MenuEnd(hd_menu);\n   return MENUITEM_VALUE_CANCELLED;');s=s[:start]+part+s[end:]
  elif original.name in ['itemmenu.c','magicmenu.c']:
   inventory=original.name=='itemmenu.c';kind='inventory' if inventory else 'magic'
   s=once(s,'#include "pal_menu_observer.h"','#include "pal_menu_observer.h"\nstatic int hd_menu=0;')
   start=s.index('PAL_ItemSelectMenuUpdate(' if inventory else 'PAL_MagicSelectionMenuUpdate(');end=s.index('\nVOID\n',start);part=s[start:end]
   part=once(part,'      return 0;','      PAL_HD_MenuEnd(hd_menu);hd_menu=0;\n      return 0;')
   marker='   //\n   // Redraw the box' if inventory else '   //\n   // Create the box.'
   observe='   if(!hd_menu)hd_menu=PAL_HD_MenuBegin("'+kind+'");\n'
   if inventory:observe+='   PAL_HD_MenuInventory(hd_menu,g_iNumInventory,gpGlobals->iCurInvMenuItem,g_wItemFlags,iItemsPerLine,iPageStep);\n'
   else:observe+='''   PAL_HD_MenuReset(hd_menu,g_iCurrentItem,iItemsPerLine,iItemsPerLine*iLinesPerPage,0,g_wPlayerMP);
   for(int hd_i=0;hd_i<g_iNumMagic;hd_i++){
      WORD hd_v=rgMagicItem[hd_i].wMagic;
      PAL_HD_MenuRow(hd_menu,hd_i,hd_v,hd_v,rgMagicItem[hd_i].fEnabled,-1,-1,-1,-1,rgMagicItem[hd_i].wMP,-1,gpGlobals->lpObjectDesc?PAL_GetObjectDesc(gpGlobals->lpObjectDesc,hd_v):NULL);
   }PAL_HD_MenuPublish(hd_menu);
'''
   part=once(part,marker,observe+marker)
   ret='         return wObject;' if inventory else '         return rgMagicItem[g_iCurrentItem].wMagic;'
   part=once(part,ret,'         PAL_HD_MenuEnd(hd_menu);hd_menu=0;\n'+ret);s=s[:start]+part+s[end:]
   init=s.index('PAL_ItemSelectMenuInit(' if inventory else 'PAL_MagicSelectionMenuInit(')
   boundary=s.index('   int           i, j;' if inventory else '   WORD       w;',init)
   s=s[:boundary]+'   if(hd_menu){PAL_HD_MenuEnd(hd_menu);hd_menu=0;}\n'+s[boundary:]
  elif original.name=='uigame.c':
   marker='      w = PAL_ReadMenu(PAL_BuyMenu_OnItemChange, rgMenuItem, i, w, MENUITEM_COLOR);'
   s=once(s,marker,'      PAL_HD_MenuContext("shop-buy");\n'+marker)
   marker='      w = PAL_ItemSelectMenu(PAL_SellMenu_OnItemChange, kItemFlagSellable);'
   s=once(s,marker,'      PAL_HD_MenuContext("shop-sell");\n'+marker)
   start=s.index('PAL_PlayerStatus(');end=s.index('\nWORD\nPAL_ItemUseMenu(',start);part=s[start:end]
   part=once(part,'   PAL_LARGE BYTE   bufBackground','   int hd_status=PAL_HD_MenuBegin("status");\n   PAL_LARGE BYTE   bufBackground')
   part=once(part,'      PAL_ClearKeyState();','      PAL_HD_MenuStatus(hd_status,iCurrent);\n      PAL_ClearKeyState();')
   pos=part.rfind('\n}')
   part=part[:pos]+'\n   PAL_HD_MenuEnd(hd_status);'+part[pos:];s=s[:start]+part+s[end:]
   start=s.index('PAL_ItemUseMenu(');end=s.index('\nstatic VOID\nPAL_BuyMenu_OnItemChange(',start);part=s[start:end]
   part=once(part,'   BYTE           bColor','   int hd_target=PAL_HD_MenuBegin("target");\n   BYTE           bColor')
   part=once(part,'      PAL_ClearKeyState();','      PAL_HD_MenuTarget(hd_target,sSelectedPlayer,wItemToUse,0);\n      PAL_ClearKeyState();')
   part=part.replace('         return MENUITEM_VALUE_CANCELLED;','         PAL_HD_MenuEnd(hd_target);\n         return MENUITEM_VALUE_CANCELLED;').replace('         return gpGlobals->rgParty[sSelectedPlayer].wPlayerRole;','         PAL_HD_MenuEnd(hd_target);\n         return gpGlobals->rgParty[sSelectedPlayer].wPlayerRole;')
   pos=part.rfind('   return MENUITEM_VALUE_CANCELLED;');part=part[:pos]+'   PAL_HD_MenuEnd(hd_target);\n'+part[pos:];s=s[:start]+part+s[end:]
   start=s.index('PAL_EquipItemMenu(');end=s.index('\nVOID\nPAL_QuitGame(',start);part=s[start:end]
   part=once(part,'   PAL_LARGE BYTE   bufBackground','   int hd_target=PAL_HD_MenuBegin("target");\n   PAL_LARGE BYTE   bufBackground')
   part=once(part,'      PAL_ClearKeyState();','      PAL_HD_MenuTarget(hd_target,iCurrentPlayer,wItem,1);\n      PAL_ClearKeyState();')
   part=part.replace('         return;','         PAL_HD_MenuEnd(hd_target);\n         return;');s=s[:start]+part+s[end:]
   start=s.index('PAL_InGameMagicMenu(');end=s.index('\nstatic VOID\nPAL_InventoryMenu(',start);part=s[start:end]
   part=once(part,'         WORD       wPlayer = 0;','         int hd_target=PAL_HD_MenuBegin("target");\n         WORD       wPlayer = 0;')
   part=once(part,'               PAL_ClearKeyState();','               PAL_HD_MenuTarget(hd_target,wPlayer,wMagic,0);\n               PAL_ClearKeyState();')
   marker='      //\n      // Redraw the player info boxes'
   part=once(part,'         }\n      }\n\n'+marker,'         }\n         PAL_HD_MenuEnd(hd_target);\n      }\n\n'+marker);s=s[:start]+part+s[end:]
  elif original.name=='uibattle.c':
   s=once(s,'VOID\nPAL_BattleUIUpdate(', '#include "pal_battle_menu_observer.inc"\nVOID\nPAL_BattleUIUpdate(')
   s=once(s,'end:\n','end:\n   PAL_HD_ObserveBattleMenu();\n')
  target=out/original.name;target.write_text(s,encoding='utf-8',newline='\n');mapped[original]=target
 return [mapped.get(p,p) for p in sources],list(mapped.values())
