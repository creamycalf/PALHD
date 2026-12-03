#ifndef PAL_MENU_OBSERVER_H
#define PAL_MENU_OBSERVER_H
int PAL_HD_MenuBegin(const char *kind);
void PAL_HD_MenuContext(const char *kind);
void PAL_HD_MenuReset(int id,int selected,int columns,int pageSize,int flags,int mp);
void PAL_HD_MenuRow(int id,int index,int value,int word,int enabled,int x,int y,int amount,int bitmap,int mp,int price,const WCHAR *description);
void PAL_HD_MenuPublish(int id);
void PAL_HD_MenuEnd(int id);
void PAL_HD_MenuRead(int id,LPCMENUITEM items,int count,int selected);
void PAL_HD_MenuInventory(int id,int count,int selected,int flags,int columns,int pageSize);
void PAL_HD_MenuStatus(int id,int selected);
void PAL_HD_MenuTarget(int id,int selected,int item,int equip);
void PAL_HD_MenuAction(int id,int index,const char *text,const char *key,int enabled);
#endif
