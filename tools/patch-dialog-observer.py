"""Observe staged text.c only; preserve original dialogue/input/timing logic."""
def patch_dialog_sources(sources,src,build):
    def once(s,a,b):
        if s.count(a)!=1:raise RuntimeError(f'Dialog observer boundary changed: {a[:60]} ({s.count(a)})')
        return s.replace(a,b,1)
    original=next(p for p in sources if p.name=='text.c')
    s=original.read_text(encoding='utf-8')
    s=once(s,'#include "main.h"','#include "main.h"\n#include "pal_dialog_observer.h"')
    start=s.index('\nPAL_StartDialogWithOffset(');end=s.index('\nstatic VOID',start)
    part=s[start:end]
    part=once(part,'   g_TextLib.bIcon = 0;\n   g_TextLib.posIcon = 0;',
       '   PAL_HD_DialogBegin(bDialogLocation,iNumCharFace,fPlayingRNG);\n   g_TextLib.bIcon = 0;\n   g_TextLib.posIcon = 0;')
    s=s[:start]+part+s[end:]
    s=once(s,'            // Update the screen on each draw operation is time-consuming, so disable it if user want to skip',
       '            PAL_HD_DialogChar(text[0],color);\n            // Update the screen on each draw operation is time-consuming, so disable it if user want to skip')
    s=once(s,'      g_TextLib.nCurrentDialogLine = 0;\n      VIDEO_RestoreScreen(gpScreen);',
       '      g_TextLib.nCurrentDialogLine = 0;\n      PAL_HD_DialogPage();\n      VIDEO_RestoreScreen(gpScreen);')
    s=once(s,'         PAL_DrawText(lpszText, g_TextLib.posDialogTitle, FONT_COLOR_CYAN_ALT, TRUE, TRUE, FALSE);',
       '         PAL_HD_DialogName(lpszText);\n         PAL_DrawText(lpszText, g_TextLib.posDialogTitle, FONT_COLOR_CYAN_ALT, TRUE, TRUE, FALSE);')
    s=once(s,'         x = TEXT_DisplayText(lpszText, x, y, FALSE);',
       '         PAL_HD_DialogLine();\n         x = TEXT_DisplayText(lpszText, x, y, FALSE);\n         PAL_HD_DialogTextEnd();')
    start=s.index('PAL_ClearDialog(');end=s.index('\nVOID\nPAL_EndDialog(',start)
    part=s[start:end]
    part=once(part,'   g_TextLib.nCurrentDialogLine = 0;',
       '   g_TextLib.nCurrentDialogLine = 0;\n   PAL_HD_DialogClear();')
    s=s[:start]+part+s[end:]
    start=s.index('\nPAL_EndDialog(')
    part=s[start:];part=once(part,'   PAL_ClearDialog(TRUE);','   PAL_ClearDialog(TRUE);\n   PAL_HD_DialogEnd();');s=s[:start]+part
    s=once(s,'         PAL_RLEBlitToSurface(p, gpScreen, g_TextLib.posIcon);',
       '         PAL_HD_DialogIcon(1);\n         PAL_RLEBlitToSurface(p, gpScreen, g_TextLib.posIcon);\n         PAL_HD_DialogIcon(0);')
    folder=build/'dialog-observer';folder.mkdir(exist_ok=True)
    import shutil
    shutil.copyfile(src.parent/'bridge/pal_dialog_observer.h',folder/'pal_dialog_observer.h')
    staged=folder/'text.c';staged.write_text(s,encoding='utf-8',newline='\n')
    return [staged if p==original else p for p in sources]
