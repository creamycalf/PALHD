#ifndef PAL_HD_DIALOG_OBSERVER_H
#define PAL_HD_DIALOG_OBSERVER_H
#include "main.h"
void PAL_HD_DialogBegin(int location,int face,int rng);
void PAL_HD_DialogName(LPCWSTR text);
void PAL_HD_DialogPage(void);
void PAL_HD_DialogClear(void);
void PAL_HD_DialogIcon(int active);
void PAL_HD_DialogLine(void);
void PAL_HD_DialogChar(unsigned code,int color);
void PAL_HD_DialogTextEnd(void);
void PAL_HD_DialogEnd(void);
#endif
