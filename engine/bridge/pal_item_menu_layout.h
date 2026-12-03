#ifndef PAL_ITEM_MENU_LAYOUT_H
#define PAL_ITEM_MENU_LAYOUT_H

static inline int PAL_ItemDescriptionExtraLines(void)
{
   const int configuredLines = gConfig.ScreenLayout.ExtraItemDescLines;
   // Leave space above the party HUD for the three-line PAL98 descriptions.
   return gpGlobals->fInBattle ? max(3, configuredLines) : configuredLines;
}

#endif
