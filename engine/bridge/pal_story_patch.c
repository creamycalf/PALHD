/* 剧情补丁层运行时（只在高清 bridge 构建里编译）。设计见 pal-25d/docs/DESIGN_剧情补丁层_2026-12-10.md
 * 原版 sss.mkf / m.msg 不改：脚本读进内存后追加新脚本并打挂钩，对话读完后追加新对话。
 * 数据部分（STORY_* 数组）由 tools/patch-story.py 从 engine/bridge/story/*.pss 生成，拼在本文件前面。 */
#include <emscripten.h>
/* 菜单观察层（engine/bridge/pal_menu_observer.c）；故事补丁在构建时被拷到别处，头文件找不到，直接声明用到的几个 */
int PAL_HD_MenuBegin(const char *kind);
void PAL_HD_MenuReset(int id,int selected,int columns,int pageSize,int flags,int mp);
void PAL_HD_MenuPublish(int id);
void PAL_HD_MenuEnd(int id);
void PAL_HD_MenuAction(int id,int index,const char *text,const char *key,int enabled);

static int story_scripts_ok = 0;

void PAL_StoryPatchScripts(void)
{
   int i;
   LPSCRIPTENTRY p;
   if (gpGlobals->g.nScriptEntry != STORY_BASE_SCRIPT)
   {
      UTIL_LogOutput(LOGLEVEL_WARNING, "story patch skipped: script count %d != %d\n", gpGlobals->g.nScriptEntry, STORY_BASE_SCRIPT);
      return;
   }
   for (i = 0; i < STORY_HOOK_COUNT; i++)
   {
      const SCRIPTENTRY *o = &STORY_HOOKS[i].orig, *m = &gpGlobals->g.lprgScriptEntry[STORY_HOOKS[i].addr];
      if (memcmp(o, m, sizeof(SCRIPTENTRY)) != 0)
      {
         UTIL_LogOutput(LOGLEVEL_WARNING, "story patch skipped: hook %04X differs\n", STORY_HOOKS[i].addr);
         return;
      }
   }
   p = (LPSCRIPTENTRY)realloc(gpGlobals->g.lprgScriptEntry, (STORY_BASE_SCRIPT + STORY_SCRIPT_COUNT) * sizeof(SCRIPTENTRY));
   if (p == NULL) return;
   gpGlobals->g.lprgScriptEntry = p;
   memcpy(p + STORY_BASE_SCRIPT, STORY_SCRIPTS, STORY_SCRIPT_COUNT * sizeof(SCRIPTENTRY));
   for (i = 0; i < STORY_HOOK_COUNT; i++) p[STORY_HOOKS[i].addr] = STORY_HOOKS[i].repl;
   gpGlobals->g.nScriptEntry = STORY_BASE_SCRIPT + STORY_SCRIPT_COUNT;
   story_scripts_ok = 1;
   UTIL_LogOutput(LOGLEVEL_INFO, "story patch: %d scripts, %d hooks\n", STORY_SCRIPT_COUNT, STORY_HOOK_COUNT);
   EM_ASM({ Module.palStoryScripts = $0; Module.palStoryHooks = $1; }, STORY_SCRIPT_COUNT, STORY_HOOK_COUNT);
}

void PAL_StoryPatchText(LPWSTR **lpMsgBuf, int *nMsgs)
{
   int i;
   LPWSTR *p;
   if (*nMsgs != STORY_BASE_MSG)
   {
      UTIL_LogOutput(LOGLEVEL_WARNING, "story text skipped: msgs %d != %d\n", *nMsgs, STORY_BASE_MSG);
      return;
   }
   p = (LPWSTR *)realloc(*lpMsgBuf, (STORY_BASE_MSG + STORY_MSG_COUNT) * sizeof(LPWSTR));
   if (p == NULL) return;
   for (i = 0; i < STORY_MSG_COUNT; i++) p[STORY_BASE_MSG + i] = (LPWSTR)STORY_MSGS[i];
   *lpMsgBuf = p;
   *nMsgs = STORY_BASE_MSG + STORY_MSG_COUNT;
   EM_ASM({ Module.palStoryMsgs = $0; }, STORY_MSG_COUNT);
}

/* 新道具（item 指令）：名字写进词表，对象项在每次 PAL_InitGameData（新游戏 / 读档）后补写。
 * 编号在原版对象表 565 项之后、MAX_OBJECTS 之内，原版数据不改。 */
static LPWSTR *s_story_words = NULL;   /* 词条表，终战换名用 */
static int s_story_nwords = 0;
static void PAL_StoryBossRestore(void);
void PAL_StoryPatchWords(LPWSTR *words, int n)
{
   int i;
   s_story_words = words; s_story_nwords = n;
   for (i = 0; i < STORY_ITEM_COUNT; i++)
      if (STORY_ITEMS[i].name && STORY_ITEMS[i].id < n) words[STORY_ITEMS[i].id] = (LPWSTR)STORY_ITEMS[i].name;
}

void PAL_StoryPatchObjects(void)
{
   int i;
   PAL_StoryBossRestore();             /* 终战输了读档：先把临时换掉的八头蛇换回来 */
   if (!story_scripts_ok) return;
   for (i = 0; i < STORY_ITEM_COUNT; i++)
   {
      OBJECT_ITEM *o;
      if (!STORY_ITEMS[i].name || STORY_ITEMS[i].id >= MAX_OBJECTS) continue;
      o = &gpGlobals->g.rgObject[STORY_ITEMS[i].id].item;
      memset(o, 0, sizeof(*o));
      o->wBitmap = STORY_ITEMS[i].bitmap;
      o->wScriptDesc = STORY_ITEMS[i].desc;
      o->wFlags = STORY_ITEMS[i].flags;
   }
}

#ifdef PAL_HD_QA
/* QA：下一帧直接执行一段脚本，用来单测新剧情。正式版不导出。 */
static int qa_story_script = -1;
EMSCRIPTEN_KEEPALIVE int PAL_HD_QA_RunScript(int addr)
{
   if (!gpGlobals || addr <= 0 || addr >= gpGlobals->g.nScriptEntry) return 0;
   qa_story_script = addr;
   return 1;
}
void PAL_Story_QAFrame(void)
{
   if (qa_story_script >= 0)
   {
      int a = qa_story_script;
      qa_story_script = -1;
      PAL_RunTriggerScript((WORD)a, 0xFFFF);
      EM_ASM({ Module.palQAScriptDone = true; });
   }
}
#endif

/* 自定义小人（编号 >= 0x800）：数据来自 .pss 的 sprite 指令（裁自原版 mgo 像素），其余照原版从 mgo.mkf 读。 */
static const STORYSPRITE *PAL_StoryFindSprite(UINT n)
{
   int i;
   for (i = 0; i < STORY_SPRITE_COUNT; i++)
      if (STORY_SPRITES[i].data && STORY_SPRITES[i].id == n) return &STORY_SPRITES[i];
   return NULL;
}

INT PAL_StorySpriteSize(UINT n, FILE *fp)
{
   const STORYSPRITE *s = PAL_StoryFindSprite(n);
   return s ? s->len : PAL_MKFGetDecompressedSize(n, fp);
}

INT PAL_StorySpriteLoad(LPBYTE buf, UINT l, UINT n, FILE *fp)
{
   const STORYSPRITE *s = PAL_StoryFindSprite(n);
   if (!s) return PAL_MKFDecompressChunk(buf, l, n, fp);
   if ((UINT)s->len > l) return -1;
   memcpy(buf, s->data, s->len);
   return s->len;
}

/* 剧情下雨（指令 00F3 n：n=0 停，1..4 雨量）。画在原版 320x200 画面上，用当前调色板里最接近灰蓝的颜色。
 * 场景每帧重画时画一层雨；对话等按键时每 0.1 秒擦掉上一层雨（只擦仍是雨色的点，不碰对话框）再画新的一层。 */
#define RAIN_MAX 4000
static int s_rain;
static unsigned s_rain_t;
static int s_rain_n;
static WORD s_rain_pos[RAIN_MAX];
static BYTE s_rain_old[RAIN_MAX];
static BYTE s_rain_col;
static int s_rain_colkey = -1;
static BYTE s_rain_snap[320 * 200];

void PAL_StorySetRain(int n) { s_rain = n; s_rain_n = 0; }

static void PAL_StoryRainDraw(void)
{
   BYTE *px = (BYTE *)gpScreen->pixels;
   int pitch = gpScreen->pitch, i, k, key = gpGlobals->wNumPalette * 2 + (gpGlobals->fNightPalette ? 1 : 0);
   if (key != s_rain_colkey)
   {
      SDL_Color *pal = PAL_GetPalette(gpGlobals->wNumPalette, gpGlobals->fNightPalette);
      int best = 1 << 30;
      for (i = 1; i < 0xF0; i++)
      {
         int dr = pal[i].r - 150, dg = pal[i].g - 165, db = pal[i].b - 185, d = dr * dr + dg * dg + db * db;
         if (d < best) { best = d; s_rain_col = (BYTE)i; }
      }
      s_rain_colkey = key;
   }
   s_rain_t++;
   s_rain_n = 0;
   for (i = 0; i < s_rain * 70; i++)
   {
      unsigned h = (unsigned)(i + 1) * 2654435761u;
      int sp = 9 + (h >> 7) % 6, len = 5 + (h >> 20) % 5;
      int y = (int)(((h >> 11) % 240 + s_rain_t * sp) % 240) - 20;
      int x = (int)(((h % 400) + 400 * 8 - (s_rain_t * sp) / 3 % 400) % 400) - 40;
      for (k = 0; k < len; k++)
      {
         int X = x - k / 3, Y = y - k;
         if (X < 0 || X >= 320 || Y < 0 || Y >= 200 || s_rain_n >= RAIN_MAX) continue;
         s_rain_pos[s_rain_n] = (WORD)(Y * 320 + X);
         s_rain_old[s_rain_n++] = px[Y * pitch + X];
         px[Y * pitch + X] = s_rain_col;
      }
   }
}

void PAL_StoryRainScene(void)
{
   if (s_rain && gpScreen->format->BitsPerPixel == 8) PAL_StoryRainDraw();
}

void PAL_StoryRainBegin(void)
{
   BYTE *px; int y, i, pitch;
   if (!s_rain || gpScreen->format->BitsPerPixel != 8) return;
   px = (BYTE *)gpScreen->pixels; pitch = gpScreen->pitch;
   for (y = 0; y < 200; y++) memcpy(s_rain_snap + y * 320, px + y * pitch, 320);
   for (i = s_rain_n - 1; i >= 0; i--)
      if (s_rain_snap[s_rain_pos[i]] == s_rain_col) s_rain_snap[s_rain_pos[i]] = s_rain_old[i];
   s_rain_n = 0;
}

void PAL_StoryRainTick(void)
{
   BYTE *px; int y, pitch;
   if (!s_rain || gpScreen->format->BitsPerPixel != 8) return;
   px = (BYTE *)gpScreen->pixels; pitch = gpScreen->pitch;
   for (y = 0; y < 200; y++) memcpy(px + y * pitch, s_rain_snap + y * 320, 320);
   PAL_StoryRainDraw();
   /* 画的是快照之上的新雨，旧值应取快照而不是上一层 */
   VIDEO_UpdateScreen(NULL);
}

/* 闪电（指令 00F4 n）：整板调亮一瞬再复原，闪 n 次，不改画面内容。 */
void PAL_StoryLightning(int n)
{
   SDL_Color pal[256], br[256];
   int i, k;
   memcpy(pal, PAL_GetPalette(gpGlobals->wNumPalette, gpGlobals->fNightPalette), sizeof(pal));
   for (i = 0; i < 256; i++)
   {
      br[i] = pal[i];
      br[i].r = pal[i].r + (255 - pal[i].r) * 3 / 5;
      br[i].g = pal[i].g + (255 - pal[i].g) * 3 / 5;
      br[i].b = pal[i].b + (255 - pal[i].b) * 2 / 3;
   }
   if (n < 1) n = 1;
   for (k = 0; k < n; k++)
   {
      VIDEO_SetPalette(br);
      UTIL_Delay(k == n - 1 ? 90 : 50);
      VIDEO_SetPalette(pal);
      UTIL_Delay(70);
   }
}

/* 白光（指令 00F5 dir steps）：dir=0 调色板渐变到纯白（画面整屏炸白），dir=1 从纯白渐回当前调色板。
 * 白屏期间可以换人、重画，画面仍是白的。 */
void PAL_StoryWhite(int dir, int steps)
{
   SDL_Color pal[256], cur[256];
   int i, k;
   memcpy(pal, PAL_GetPalette(gpGlobals->wNumPalette, gpGlobals->fNightPalette), sizeof(pal));
   if (steps < 1) steps = 1;
   for (k = 1; k <= steps; k++)
   {
      int a = dir == 0 ? k : steps - k;
      for (i = 0; i < 256; i++)
      {
         cur[i] = pal[i];
         cur[i].r = pal[i].r + (255 - pal[i].r) * a / steps;
         cur[i].g = pal[i].g + (255 - pal[i].g) * a / steps;
         cur[i].b = pal[i].b + (255 - pal[i].b) * a / steps;
      }
      VIDEO_SetPalette(cur);
      UTIL_Delay(dir == 0 ? 25 : 45);
   }
}

/* 剧情补丁层 00ED/00EE：在原版 RNG 过场动画上叠画一个地图小人（2026-12-15 用户：拜月跳池原版动画里加入林月如，有动作）。
 * RNG 每帧是在上一帧画面上打补丁，直接画在屏幕上会留下残影，所以开了叠画时 RNG 先画在一张干净的底稿上，
 * 每帧把底稿拷到屏幕再画小人。小人位置按关键帧（RNG 帧号、屏幕脚底坐标、朝向）线性插值，两关键帧位置不同就是在走（换走路帧）。 */
INT PAL_StoryRngBlitRaw(const uint8_t *rng, int len, SDL_Surface *s);
static SDL_Surface *s_ov_canvas;
static LPSPRITE s_ov_spr;
static int s_ov_n, s_ov_kf[24][4];

VOID PAL_StoryRngOverlay(WORD spr)
{
   if (s_ov_spr) { free(s_ov_spr); s_ov_spr = NULL; }
   if (s_ov_canvas) { VIDEO_FreeSurface(s_ov_canvas); s_ov_canvas = NULL; }
   s_ov_n = 0;
   if (spr)
   {
      INT l = PAL_StorySpriteSize(spr, gpGlobals->f.fpMGO);
      if (l <= 0) return;
      s_ov_spr = (LPSPRITE)UTIL_malloc(l);
      if (PAL_StorySpriteLoad((LPBYTE)s_ov_spr, l, spr, gpGlobals->f.fpMGO) <= 0) { free(s_ov_spr); s_ov_spr = NULL; return; }
      s_ov_canvas = VIDEO_CreateCompatibleSurface(gpScreen);
      VIDEO_CopyEntireSurface(gpScreen, s_ov_canvas);
   }
}

VOID PAL_StoryRngKey(WORD fr, WORD x, WORD y)
{
   if (s_ov_n < 24) { s_ov_kf[s_ov_n][0] = fr & 0x0FFF; s_ov_kf[s_ov_n][1] = (SHORT)x; s_ov_kf[s_ov_n][2] = (SHORT)y; s_ov_kf[s_ov_n][3] = fr >> 12; s_ov_n++; }
}

INT PAL_StoryRngBlit(const uint8_t *rng, int len, int frame)
{
   int r, i, x, y, dir, g, moving;
   LPCBITMAPRLE f;
   if (!s_ov_spr || !s_ov_canvas) return PAL_StoryRngBlitRaw(rng, len, gpScreen);
   r = PAL_StoryRngBlitRaw(rng, len, s_ov_canvas);
   VIDEO_CopyEntireSurface(s_ov_canvas, gpScreen);
   if (s_ov_n < 1 || frame < s_ov_kf[0][0] || frame > s_ov_kf[s_ov_n - 1][0]) return r;
   for (i = 0; i < s_ov_n - 1 && frame > s_ov_kf[i + 1][0]; i++) ;
   if (i < s_ov_n - 1 && s_ov_kf[i + 1][0] > s_ov_kf[i][0])
   {
      int a = frame - s_ov_kf[i][0], b = s_ov_kf[i + 1][0] - s_ov_kf[i][0];
      x = s_ov_kf[i][1] + (s_ov_kf[i + 1][1] - s_ov_kf[i][1]) * a / b;
      y = s_ov_kf[i][2] + (s_ov_kf[i + 1][2] - s_ov_kf[i][2]) * a / b;
      moving = (s_ov_kf[i + 1][1] != s_ov_kf[i][1] || s_ov_kf[i + 1][2] != s_ov_kf[i][2]);
   }
   else { x = s_ov_kf[i][1]; y = s_ov_kf[i][2]; moving = 0; }
   dir = s_ov_kf[i][3];
   g = moving ? (((frame / 2) & 1) ? 1 : 2) : 0;
   f = PAL_SpriteGetFrame(s_ov_spr, dir * 3 + g);
   if (f) PAL_RLEBlitToSurface(f, gpScreen, PAL_XY(x - PAL_RLEGetWidth(f) / 2, y - PAL_RLEGetHeight(f)));
   return r;
}

/* ===================== 剧情补丁层 00EC：炼蛊（新仙剑式）===================== */
/* 用户 2026-12-15："新仙剑里面拿到紫金葫芦之后，炼蛊系统，我想将那个移植过来"、"也可以，你就弄吧"（加炼蛊笔记）。
   炼蛊皿 → 「炼蛊」先选主料、再选辅料（蛊卵只选一件）查 STORY_RECIPES：有就扣两件给成品并记笔记，没有就"毫无反应"不扣；
   「炼蛊笔记」列出炼成过的配方。笔记存在对象表 575–598 项的数据区（每项 7 个字，随存档保存，新游戏清零），
   每条 1 个字：(主料-0x30)<<8 | (辅料-0x30，单炼为 0xFF)，0＝空。 */
#define GU_NOTE_FIRST 575
#define GU_NOTE_MAX   ((598 - GU_NOTE_FIRST + 1) * 7)
static WORD *gu_note(int i) { return &gpGlobals->g.rgObject[GU_NOTE_FIRST + i / 7].rgwData[i % 7]; }

static int gu_find(WORD a, WORD b)
{
   int i;
   for (i = 0; i < STORY_RECIPE_COUNT; i++)
      if (STORY_RECIPES[i][0] == a && STORY_RECIPES[i][1] == b) return i;
   return -1;
}

static void gu_record(WORD a, WORD b)
{
   WORD v = (WORD)(((a - 0x30) << 8) | (b ? (b - 0x30) & 0xFF : 0xFF));
   int i;
   for (i = 0; i < GU_NOTE_MAX; i++)
   {
      if (*gu_note(i) == v) return;
      if (*gu_note(i) == 0) { *gu_note(i) = v; return; }
   }
}

static void gu_say(LPCWSTR s)
{
   PAL_StartDialogWithOffset(kDialogCenterWindow, 0, 0, FALSE, 0, -10);
   PAL_ShowDialogText(s);
}

static LPCWSTR s_gu_hint;
static WCHAR s_gu_msg[48];      /* 2026-12-16 炼蛊结果不再弹原版对话框（高清菜单下会露出原版绿框），改写进下一次挑料的提示栏 */
static WORD s_gu_main;            /* 正在挑辅料时＝主料；挑主料时 0 */
static WCHAR s_gu_prev[96];
static int gu_known(WORD a, WORD b)
{
   WORD v = (WORD)(((a - 0x30) << 8) | (b ? (b - 0x30) & 0xFF : 0xFF));
   int i;
   for (i = 0; i < GU_NOTE_MAX && *gu_note(i); i++) if (*gu_note(i) == v) return 1;
   return 0;
}
/* 2026-12-16 炼蛊挑料预览（用户 2026-12-15 点头"提前看到炼出什么"；失败配方不记，2026-12-16"失败的配方不记录了"）：
   只显示笔记里炼成过的配方结果，没炼过的写"没炼过"，不提前泄露配方。给菜单观察层的说明区用。 */
const WCHAR *PAL_Story_GuHint(void) { return s_gu_hint; }
const WCHAR *PAL_Story_GuPreview(WORD v)
{
   int k;
   if (!s_gu_hint) return NULL;
   if (s_gu_main == 0)
   {
      k = gu_find(v, 0);
      if (k >= 0 && gu_known(v, 0)) { PAL_swprintf(s_gu_prev, 96, L"炼过：单炼得%ls", PAL_GetWord(STORY_RECIPES[k][2])); return s_gu_prev; }
      for (k = 0; k < STORY_RECIPE_COUNT; k++)
         if (STORY_RECIPES[k][1] && (STORY_RECIPES[k][0] == v || STORY_RECIPES[k][1] == v) && gu_known(STORY_RECIPES[k][0], STORY_RECIPES[k][1]))
         { PAL_swprintf(s_gu_prev, 96, L"炼过：%ls＋%ls → %ls", PAL_GetWord(STORY_RECIPES[k][0]), PAL_GetWord(STORY_RECIPES[k][1]), PAL_GetWord(STORY_RECIPES[k][2])); return s_gu_prev; }
      return L"没用它炼过";
   }
   k = gu_find(s_gu_main, v);
   if (k < 0) k = gu_find(v, s_gu_main);
   if (k >= 0 && gu_known(STORY_RECIPES[k][0], STORY_RECIPES[k][1]))
   { PAL_swprintf(s_gu_prev, 96, L"炼过：%ls＋%ls → %ls", PAL_GetWord(s_gu_main), PAL_GetWord(v), PAL_GetWord(STORY_RECIPES[k][2])); return s_gu_prev; }
   return L"没这样炼过";
}
static VOID gu_hint_cb(WORD w)
{
   (void)w;
   PAL_MakeScene();
   if (s_gu_hint)
   {
      int len = PAL_TextWidth(s_gu_hint);
      PAL_CreateSingleLineBox(PAL_XY(150, 156), (len + 15) / 16, FALSE);
      PAL_DrawText(s_gu_hint, PAL_XY(158, 166), MENUITEM_COLOR, TRUE, FALSE, FALSE);
   }
}

static DWORD gu_key(void)
{
   PAL_ClearKeyState();
   for (;;)
   {
      PAL_ProcessEvent();
      if (g_InputState.dwKeyPress) return g_InputState.dwKeyPress;
      UTIL_Delay(10);
   }
}

static WORD gu_pick(LPCWSTR hint)
{
   WORD w;
   static WCHAR full[112];
   if (s_gu_msg[0]) { PAL_swprintf(full, 112, L"%ls　%ls", s_gu_msg, hint); hint = full; s_gu_msg[0] = 0; }
   s_gu_hint = hint;
   w = PAL_ItemSelectMenu(gu_hint_cb, 0xFFFF);
   s_gu_hint = NULL;
   return w;
}

/* 按配方第 k 条炼一次：材料够就扣、给成品、记笔记、提示「炼成ＸＸ」，返回 1；不够提示「材料不够」返回 0 */
static int gu_do(int k)
{
   WCHAR msg[64];
   WORD a = STORY_RECIPES[k][0], b = STORY_RECIPES[k][1], c = STORY_RECIPES[k][2];
   if (PAL_GetItemAmount(a) < 1 || (b && PAL_GetItemAmount(b) < (b == a ? 2 : 1)))
   {
      PAL_swprintf(s_gu_msg, 48, L"材料不够");
      return 0;
   }
   PAL_AddItemToInventory(a, -1);
   if (b) PAL_AddItemToInventory(b, -1);
   PAL_AddItemToInventory(c, 1);
   gu_record(a, b);
   PAL_swprintf(msg, 64, L"炼成%ls", PAL_GetWord(c));
   PAL_swprintf(s_gu_msg, 48, L"%ls", msg);
   return 1;
}

static int gu_can(int k)
{
   WORD a = STORY_RECIPES[k][0], b = STORY_RECIPES[k][1];
   return PAL_GetItemAmount(a) >= 1 && (!b || PAL_GetItemAmount(b) >= (b == a ? 2 : 1));
}

static void gu_brew(void)
{
   WCHAR hint[64];
   WORD a, b = 0;
   int k;
   for (;;)
   {
      s_gu_main = 0;
      a = gu_pick(L"选择主料");
      if (a == 0) return;
      if (PAL_GetItemAmount(a) < 1) continue;            /* 身上装备的不算 */
      k = gu_find(a, 0);
      if (k < 0)
      {
         PAL_swprintf(hint, 64, L"%ls＋？", PAL_GetWord(a));
         s_gu_main = a;
         b = gu_pick(hint);
         s_gu_main = 0;
         if (b == 0) continue;
         k = gu_find(a, b);
         if (k < 0) k = gu_find(b, a);
         if (k < 0)
         {
            PAL_swprintf(s_gu_msg, 48, L"毫无反应");
            continue;
         }
      }
      gu_do(k);
   }
}

/* 炼蛊笔记：列出炼成过的配方；材料齐的白字、不齐的灰字；选中一条按确认就直接按这条炼（用户 2026-12-15："点击后，如果物品存在，可以直接炼，显示成功炼成啥即可"） */
static void gu_notebook(void)
{
   int n = 0, top = 0, cur = 0, i, j;
   int list[GU_NOTE_MAX];
   WCHAR line[96];
   DWORD key;
   const int rows = 8;
   for (i = 0; i < GU_NOTE_MAX; i++)
   {
      WORD v = *gu_note(i), a, b;
      int k;
      if (v == 0) break;
      a = (v >> 8) + 0x30; b = (v & 0xFF) == 0xFF ? 0 : (v & 0xFF) + 0x30;
      k = gu_find(a, b);
      if (k >= 0) list[n++] = k;                       /* 以后改了配方表，失效的旧记录不显示 */
   }
   int hd = PAL_HD_MenuBegin("gu-note");             /* 2026-12-16 高清菜单：笔记也发给网页画 */
   PAL_ClearKeyState();
   for (;;)
   {
      PAL_HD_MenuReset(hd, n ? cur : -1, 1, rows, 0, -1);
      for (j = 0; j < n; j++)
      {
         int k = list[j];
         WORD a = STORY_RECIPES[k][0], b = STORY_RECIPES[k][1], c = STORY_RECIPES[k][2];
         if (b) PAL_swprintf(line, 96, L"%ls ＋ %ls → %ls", PAL_GetWord(a), PAL_GetWord(b), PAL_GetWord(c));
         else   PAL_swprintf(line, 96, L"%ls → %ls", PAL_GetWord(a), PAL_GetWord(c));
         EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(!s)return;let a=[];for(let i=0;i<96;i++){const c=HEAPU32[($2>>2)+i];if(!c)break;a.push(c);}
          s.title='炼蛊笔记';s.items.push({index:$1,value:$1,text:String.fromCodePoint(...a),enabled:!!$3,bitmap:$4,description:$3?'材料齐全，回车照这条炼':'材料不够'});},hd,j,line,gu_can(k),gpGlobals->g.rgObject[c].item.wBitmap);
      }
      EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(s){let a=[];for(let i=0;i<48;i++){const c=HEAPU32[($2>>2)+i];if(!c)break;a.push(c);}s.title='炼蛊笔记'+(a.length?'　'+String.fromCodePoint(...a):'');s.empty=$1?'':'还没有炼成过东西，先去「炼蛊」里试';}},hd,n,s_gu_msg);
      PAL_HD_MenuPublish(hd);
      PAL_MakeScene();
      PAL_CreateBoxWithShadow(PAL_XY(2, 0), rows - 1, 17, 1, FALSE, 0);
      if (n == 0)
         PAL_DrawText(L"还没有炼成过东西．．", PAL_XY(16, 12), MENUITEM_COLOR, TRUE, FALSE, FALSE);
      for (j = 0; j < rows && top + j < n; j++)
      {
         int k = list[top + j];
         WORD a = STORY_RECIPES[k][0], b = STORY_RECIPES[k][1], c = STORY_RECIPES[k][2];
         BYTE col = top + j == cur ? (gu_can(k) ? MENUITEM_COLOR_SELECTED : MENUITEM_COLOR_SELECTED_INACTIVE)
                                   : (gu_can(k) ? MENUITEM_COLOR : MENUITEM_COLOR_INACTIVE);
         if (b) PAL_swprintf(line, 96, L"%ls ＋ %ls → %ls", PAL_GetWord(a), PAL_GetWord(b), PAL_GetWord(c));
         else   PAL_swprintf(line, 96, L"%ls → %ls", PAL_GetWord(a), PAL_GetWord(c));
         PAL_DrawText(line, PAL_XY(16, 12 + j * 18), col, TRUE, FALSE, FALSE);
      }
      PAL_CreateSingleLineBox(PAL_XY(4, 156), 9, FALSE);
      PAL_DrawText(s_gu_msg[0] ? s_gu_msg : (n ? L"确认：照这条炼" : L"先在炼蛊里试出配方"), PAL_XY(14, 166), DESCTEXT_COLOR, TRUE, FALSE, FALSE);
      if (n > rows)
      {
         PAL_swprintf(line, 96, L"%d／%d", top / rows + 1, (n + rows - 1) / rows);
         PAL_CreateSingleLineBox(PAL_XY(230, 156), 3, FALSE);
         PAL_DrawText(line, PAL_XY(244, 166), MENUITEM_COLOR, TRUE, FALSE, FALSE);
      }
      VIDEO_UpdateScreen(NULL);
      PAL_ProcessEvent();
      key = g_InputState.dwKeyPress;
      if (!key) { UTIL_Delay(40); continue; }
      PAL_ClearKeyState();
      if (key & kKeyMenu) { PAL_HD_MenuEnd(hd); return; }
      if (n == 0) { if (key & kKeySearch) { PAL_HD_MenuEnd(hd); return; } continue; }
      s_gu_msg[0] = 0;
      if (key & kKeySearch) { gu_do(list[cur]); PAL_ClearKeyState(); continue; }
      if (key & kKeyDown) cur = cur + 1 < n ? cur + 1 : cur;
      if (key & kKeyUp) cur = cur > 0 ? cur - 1 : 0;
      if (key & (kKeyRight | kKeyPgDn)) cur = cur + rows < n ? cur + rows : n - 1;
      if (key & (kKeyLeft | kKeyPgUp)) cur = cur - rows > 0 ? cur - rows : 0;
      top = cur / rows * rows;
   }
}

/* 物品菜单：身上有紫金葫芦时，原版「装备 / 使用」下面多出「炼蛊」「炼蛊笔记」（用户 2026-12-15）。返回 1＝已处理 */
int PAL_StoryInventoryMenu(void)
{
   static int cur = 0;
   const WCHAR *lab[4];
   int i;
   DWORD key;
   if (STORY_RECIPE_COUNT == 0 || PAL_GetItemAmount(0x10E) < 1) return 0;
   lab[0] = PAL_GetWord(INVMENU_LABEL_EQUIP); lab[1] = PAL_GetWord(INVMENU_LABEL_USE);
   lab[2] = L"炼蛊"; lab[3] = L"炼蛊笔记";
   PAL_CreateBox(PAL_XY(30, 60), 3, 3, 0, FALSE);
   PAL_ClearKeyState();
   int hd = PAL_HD_MenuBegin("menu");                /* 2026-12-16 高清菜单：四项也发给网页画（水墨小框） */
   for (;;)
   {
      PAL_HD_MenuReset(hd, cur, 1, 4, 0, -1);
      PAL_HD_MenuAction(hd, 0, "装备", NULL, 1); PAL_HD_MenuAction(hd, 1, "使用", NULL, 1);
      PAL_HD_MenuAction(hd, 2, "炼蛊", NULL, 1); PAL_HD_MenuAction(hd, 3, "炼蛊笔记", NULL, 1);
      EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(s)s.title='物品';},hd);
      PAL_HD_MenuPublish(hd);
      for (i = 0; i < 4; i++)
         PAL_DrawText(lab[i], PAL_XY(43, 73 + 18 * i), i == cur ? MENUITEM_COLOR_SELECTED : MENUITEM_COLOR, TRUE, FALSE, FALSE);
      VIDEO_UpdateScreen(NULL);
      PAL_ProcessEvent();
      key = g_InputState.dwKeyPress;
      if (!key) { UTIL_Delay(40); continue; }
      PAL_ClearKeyState();
      if (key & kKeyMenu) { PAL_HD_MenuEnd(hd); return 1; }
      if (key & kKeyDown) cur = (cur + 1) % 4;
      if (key & kKeyUp) cur = (cur + 3) % 4;
      if (key & kKeySearch)
      {
         for (i = 0; i < 4; i++) PAL_DrawText(lab[i], PAL_XY(43, 73 + 18 * i), i == cur ? MENUITEM_COLOR_CONFIRMED : MENUITEM_COLOR, TRUE, FALSE, FALSE);
         VIDEO_UpdateScreen(NULL);
         PAL_HD_MenuEnd(hd);
         if (cur == 0) PAL_GameEquipItem();
         else if (cur == 1) PAL_GameUseItem();
         else if (cur == 2) gu_brew();
         else gu_notebook();
         return 1;
      }
   }
}

VOID PAL_StoryAlchemy(VOID)
{
   static const WCHAR *const items[2] = { L"炼蛊", L"炼蛊笔记" };
   int cur = 0, i;
   DWORD key;
   int hd = PAL_HD_MenuBegin("menu");
   PAL_ClearKeyState();
   for (;;)
   {
      PAL_HD_MenuReset(hd, cur, 1, 2, 0, -1);
      PAL_HD_MenuAction(hd, 0, "炼蛊", NULL, 1); PAL_HD_MenuAction(hd, 1, "炼蛊笔记", NULL, 1);
      EM_ASM({const s=Module.palMenuStack?.find(s=>s.id===$0);if(s)s.title='紫金葫芦';},hd);
      PAL_HD_MenuPublish(hd);
      PAL_MakeScene();
      PAL_CreateBox(PAL_XY(120, 70), 1, 3, 0, FALSE);
      for (i = 0; i < 2; i++)   /* 选中项用原版菜单的闪色，所以要一直重画 */
         PAL_DrawText(items[i], PAL_XY(136, 79 + 18 * i), i == cur ? MENUITEM_COLOR_SELECTED : MENUITEM_COLOR, TRUE, FALSE, FALSE);
      VIDEO_UpdateScreen(NULL);
      PAL_ProcessEvent();
      key = g_InputState.dwKeyPress;
      if (!key) { UTIL_Delay(40); continue; }
      PAL_ClearKeyState();
      if (key & kKeyMenu) break;
      if (key & (kKeyUp | kKeyDown)) cur ^= 1;
      if (key & kKeySearch)
      {
         if (cur == 0) gu_brew(); else gu_notebook();
      }
   }
   PAL_HD_MenuEnd(hd);
   PAL_ClearKeyState();
   PAL_MakeScene();
   VIDEO_UpdateScreen(NULL);
}

/* ===================== 剧情补丁层 00EB：终战「拜月·水魔兽」===================== */
/* 用户 2026-12-15："最后一战……应该是拜月与水魔兽的合体，数值应该比拜月还要高……你先按你的想法弄一个"。
   ⑦ 的战斗借原版敌队 0x13B（八头蛇 0x223）。八头蛇在原版 08355/0838C 另有正式战斗，所以只在终战前临时换掉名字、数值、出招脚本，
   打完（00EB 0）或读档/新游戏（PAL_StoryPatchObjects）换回。数值对照拜月教主（括号内）：设计见 DESIGN_终战拜月水魔兽与菜单技能讨论_2026-12-15.md */
#define BOSS_OBJ 0x223
static int s_boss_on = 0;
static ENEMY s_boss_saved;
static WORD s_boss_ready_saved;
static LPWSTR s_boss_name_saved;
static void PAL_StoryBossRestore(void)
{
   if (!s_boss_on) return;
   gpGlobals->g.lprgEnemy[gpGlobals->g.rgObject[BOSS_OBJ].enemy.wEnemyID] = s_boss_saved;
   gpGlobals->g.rgObject[BOSS_OBJ].enemy.wScriptOnReady = s_boss_ready_saved;
   if (s_story_words && BOSS_OBJ < s_story_nwords) s_story_words[BOSS_OBJ] = s_boss_name_saved;
   s_boss_on = 0;
}
VOID PAL_StoryBoss(WORD on, WORD ready, WORD ev)
{
   ENEMY *e;
   if (!on) { PAL_StoryBossRestore(); return; }
   if (on == 2)
   {
      /* 用户 2026-12-15 同意：加一招吸血回体力（体现魔神兽"不死之身"）。在出招脚本里调用（00EB 0002 回复量），
         ev＝出招的敌人；回到满血为止，满血时什么也不做；屏幕显示一行字和回复的数字（黄字，同原版加血）。 */
      WORD maxhp, cur, add;
      int x, y;
      if (!s_boss_on || ev > g_Battle.wMaxEnemyIndex || g_Battle.rgEnemy[ev].wObjectID != BOSS_OBJ) return;
      maxhp = gpGlobals->g.lprgEnemy[gpGlobals->g.rgObject[BOSS_OBJ].enemy.wEnemyID].wHealth;
      cur = g_Battle.rgEnemy[ev].e.wHealth;
      if (cur == 0 || cur >= maxhp) return;
      add = (WORD)((maxhp - cur < ready) ? (maxhp - cur) : ready);
      g_Battle.rgEnemy[ev].e.wHealth = cur + add;
      PAL_BattleUIShowText(L"魔神兽吞噬精血！", 1000);
      x = PAL_X(g_Battle.rgEnemy[ev].pos) - 9;
      y = PAL_Y(g_Battle.rgEnemy[ev].pos) - 115;
      if (y < 10) y = 10;
      PAL_BattleUIShowNum(add, PAL_XY(x, y), kNumColorYellow);
      return;
   }
   if (s_boss_on) return;
   e = &gpGlobals->g.lprgEnemy[gpGlobals->g.rgObject[BOSS_OBJ].enemy.wEnemyID];
   s_boss_saved = *e;
   s_boss_ready_saved = gpGlobals->g.rgObject[BOSS_OBJ].enemy.wScriptOnReady;
   e->wHealth = 32000;          /* 22220；不能超过 32767：fight.c 用 (SHORT)wHealth<=0 判死，33330 会被当成负数、开战即死（2026-12-15 实测） */
   e->wLevel = 55;              /* 50 */
   e->wExp = 40000;             /* 30000 */
   e->wCash = 0;
   e->wMagic = 0x17E;           /* 默认招：魔掌天下（拜月龙爪）；实际出招看 ready 脚本 */
   e->wAttackStrength = 45;     /* 35 */
   e->wMagicStrength = 30;      /* 0 */
   e->wDefense = 20;            /* 0 */
   e->wDexterity = 30;          /* 0 */
   e->wPoisonResistance = 10;   /* 5；10＝免疫 */
   e->wElemResistance[0] = 7;   /* 风 */
   e->wElemResistance[1] = 7;   /* 雷 */
   e->wElemResistance[2] = 10;  /* 水：免疫 */
   e->wElemResistance[3] = 4;   /* 火：水魔兽怕火 */
   e->wElemResistance[4] = 7;   /* 土 */
   e->wPhysicalResistance = 5;  /* 4 */
   e->wDualMove = 2;            /* 同拜月：一回合两动 */
   gpGlobals->g.rgObject[BOSS_OBJ].enemy.wScriptOnReady = ready;
   if (s_story_words && BOSS_OBJ < s_story_nwords)
   {
      s_boss_name_saved = s_story_words[BOSS_OBJ];
      s_story_words[BOSS_OBJ] = (LPWSTR)L"魔神兽";    /* 用户 2026-12-15：改名魔神兽（原版拜月一直这么叫它，08A96） */
   }
   s_boss_on = 1;
}

/* QA 专用（00EC 0001）：往炼蛊笔记里填 20 条（配方表里隔几条取一条），测翻页用；正式剧情不用 */
VOID PAL_StoryGuFill(VOID)
{
   int i;
   for (i = 0; i < 20 && i * 29 < STORY_RECIPE_COUNT; i++)
      gu_record(STORY_RECIPES[i * 29][0], STORY_RECIPES[i * 29][1]);
}

/* QA 调试：读终战敌人当前体力（story_test 用 BOSSLOG=1 每步打印）；不在战斗里返回 -1 */
EMSCRIPTEN_KEEPALIVE int PAL_StoryBossHP(void)
{
   int i;
   if (!gpGlobals->fInBattle) return -1;
   for (i = 0; i <= g_Battle.wMaxEnemyIndex; i++)
      if (g_Battle.rgEnemy[i].wObjectID != 0) return g_Battle.rgEnemy[i].e.wHealth;
   return -2;
}

/* 2026-12-16 金手指「炼蛊材料各 ×10」：配方表里出现的每种材料加 10 件（不含成品） */
void PAL_Story_CheatGu(void)
{
   WORD seen[128]; int n = 0, k, j, m;
   for (k = 0; k < STORY_RECIPE_COUNT; k++)
      for (m = 0; m < 2; m++)
      {
         WORD v = STORY_RECIPES[k][m];
         if (!v) continue;
         for (j = 0; j < n && seen[j] != v; j++) ;
         if (j < n || n >= 128) continue;
         seen[n++] = v;
         PAL_AddItemToInventory(v, 10);
      }
}
