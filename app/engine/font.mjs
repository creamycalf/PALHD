/** High-resolution glyphs, original character positions/advances and timing. */
// The APK's simplified message file contains these legacy private codes.
// Its bundled traditional file proves the intended glyph at the same message
// IDs (7782, 12726, 12861). Only display changes; native text bytes are intact.
export const LEGACY_GLYPHS=new Map([[0xe47e,'对'],[0xe4c7,'，'],[0xe4c9,'。']]);
// Native ui.h reserves these text colors for inactive menu entries. Keep
// their warm hue and selected distinction readable on the dark jade panels.
const MENU_INK=new Map([[0x18,'#bb9389'],[0x1c,'#f4b69a']]);
export class HDGlyphs {
  constructor() { this.ready=false; this.family='PALHDSerif'; }
  async load() {
    const font=new FontFace(this.family,'url(/resources/pal98-hd/fonts/NotoSerifSC.ttf)',{weight:'200 900'});
    await font.load();document.fonts.add(font);this.ready=true;return this;
  }
  draw(context,event,palette) {
    const code=event.charCode;
    // Unidentified private glyphs retain the native rendering, never tofu.
    if(!this.ready||!code||(code>=0xe000&&code<=0xf8ff&&!LEGACY_GLYPHS.has(code)))return false;
    const stride=palette.length>=1024?4:3,pi=(event.color??0)*stride;
    const width=event.width||(event.font8||code<256?8:16);
    const height=event.font8?8:(event.height||16);
    context.save();
    context.beginPath();context.rect(event.x,event.y,width,height);context.clip();
    context.font=`600 ${height}px ${this.family}`;
    context.textBaseline='alphabetic';context.textAlign='left';
    context.fillStyle=event.ink??MENU_INK.get(event.color)??`rgb(${palette[pi]} ${palette[pi+1]} ${palette[pi+2]})`;
    context.fillText(LEGACY_GLYPHS.get(code)??String.fromCodePoint(code),event.x,event.y+height*.88,width);
    context.restore();return true;
  }
}
