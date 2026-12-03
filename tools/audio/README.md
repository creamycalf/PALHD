# 原编号音频升级管线

输入始终为用户现有 `resources/pal98`，不修改原文件。输出位于 `resources/pal98-hd/audio/`。

## 处理范围

- 86首原MIDI，001–087缺029。使用FluidSynth 2.6.2和GeneralUser GS 2.0.3真实采样乐器重新演奏，不改变音符、时值、速度、乐器选择指令或曲号。输出48kHz立体声Vorbis。属于采样音源重配版本，不是AI新作曲，也不保证与原Windows合成器音色完全一致。
- 505个SOUNDS.MKF槽中363个非空WAV、142个空槽。完整保留零基槽号。原WAV逐字节保存；处理版本仅做15Hz高通、8bit输入的3dB保守静态降噪、最多+3dB固定增益、削波保护，无裁剪、变速或变调。不声称恢复原录音没有的细节，也不把提高采样率称作新录制高清音效。
- 音乐响度分析后采用固定增益，目标约-18 LUFS、真峰值留1.8dB余量；不进行动态压缩。原乐曲内部强弱关系保留。

运行：`python tools/audio/build_audio.py --kind all --workers 4`。需要带numpy的Python、本机ffmpeg，以及vendor/audio的FluidSynth与SF2。脚本可重入，已经完成且存在元数据的项目会复用。

## 编号和循环

SDLPAL `midi.c MIDI_Play(iNumRIX)`按`Musics/%03d.mid`读取。同曲号输出`music/NNN.ogg`。`script.c`操作码0x43的operand0是音乐号，operand1!=1表示循环；0x45设置战斗音乐。音效0x47直接使用SOUNDS.MKF块号，不能压缩掉142个空槽。

本次扫描SSS全部0x43/0x45，没有029引用；但原引擎硬编码和其他版本仍可能触发它，所以播放器对29和任何未覆盖ID返回false，让原引擎继续播放，不错配、不静音。

`music-manifest.json`的loopStart=0，loopEnd来自原MIDI所有轨道结束tick与tempo映射，播放器按引擎传来的loop参数决定是否循环。文件还保留采样音源的释放/混响尾音供不循环曲目播放；循环不得包含渲染器补的尾部等待时间。循环起止与尾音接缝仍需在游戏中听审，不宣称每首已人工听审。

运行时循环专用buffer保持原MIDI周期（四舍五入到48kHz采样点），仅首尾各4ms线性归零，避免端点跳变产生啪声；不改变音符时序、不扩展循环长度，非循环文件的释放尾音保持。`loop-audit.json`记录处理前端点跳变筛查，`player-verification.json`记录实际WebAudio周期和操作验收。

## 接入接口

`app/audio/pal-audio.mjs`导出`createPalAudio`，先`await init()`载入清单，再在真实用户手势中`await unlock()`。

- `await playMusic(id, loop, fadeSeconds)`仅在解码并启动成功后返回true。`onMusicOwnership(owned,{id})`告知主包装器是否可以静音原BGM；未知曲号、未解锁、加载失败时保留原声。新请求会让过时请求失效。
- `playSound(id)`同步返回是否已播放。首次缓存未命中时只预取并返回false，本次仍播放原声，避免解码完成后重复播放。可先`await prepareSound(id)`预热。
- `prepareMusic`、`stopMusic`、`setVolume`、`dispose`可用于设置和卸载。模块不直接改变任何原游戏状态或全局音频开关。
- 相同ID/loop重复请求会再次通知`onMusicOwnership(true)`，确保原引擎本次恢复的原BGM通道立即重新受抑制，不重启高清曲目。
- 解码缓存按LRU限制：BGM最多3条/96MiB，SFX最多96条/16MiB，循环buffer最多2条/64MiB；条数和容量任一超限即淘汰。活动AudioBufferSource独立持有正在播放的buffer，不因缓存淘汰中断。超大单曲仍可播放，但不留缓存。`cacheState`可观察缓存容量，`cacheLimits`支持受限设备调整；这些数字不包含当前播放及正在解码的临时buffer。

音效接管必须按本次事件返回值决定，不能因为一条音效已加载就关闭整个原音效通道。CD音轨等非MIDI曲号未由此管线覆盖，必须回退。

## 来源和许可

- FluidSynth官方：[release v2.6.2](https://github.com/FluidSynth/fluidsynth/releases/tag/v2.6.2)，LGPL，完整许可在`vendor/audio/FLUIDSYNTH-LICENSE`。
- GeneralUser GS作者S. Christian Collins：[作者说明](https://github.com/mrbumpy409/GeneralUser-GS/blob/main/documentation/README.md)、[许可](https://github.com/mrbumpy409/GeneralUser-GS/blob/main/documentation/LICENSE.txt)。作者许可允许用于音乐创作与软件项目；其许可同时说明部分早期样本来源记录不完整。保留完整原文，不能把它改称全部样本CC0。
- SF2 SHA256：`9575028c7a1f589f5770fccc8cff2734566af40cd26ed836944e9a5152688cfe`。工具、音源、许可下载URL和哈希在`vendor/audio/sources.json`。
- 原MIDI/WAV来自用户提供的游戏文件，不因采用开放工具而改变其原版权状态。

原/新对照：音效清单每项同时提供`original-sfx/NNN.wav`与`sfx/NNN.ogg`；音乐清单同时提供原始`original-midi/NNN.mid`和新渲染`music/NNN.ogg`。MIDI是乐谱数据，原音色取决于原引擎合成器；不伪造一个“唯一原版录音”作为对照。
