# Native render/audio bridge contract (version 1)

Install the callback on the Emscripten Module before starting `EMSCRIPTEN_main`:

```js
Module.palHDFrame = packet => presenter.present(packet);
```

`Module._PAL_HD_Enable(0/1)` disables/enables observation only. Native draw functions still execute. `Module._PAL_HD_ScreenHash()` returns an unsigned FNV-1a hash of the native screen's visible pixel bytes, excluding pitch padding. `Module.palHDLatest` retains the latest observation for inspection.

Packet fields: `version, frame, tick, scene, viewport:{x,y}, direction, layer, inBattle, screen, events, surfaces, resources, palette, overflow`. `frame` counts presentation callbacks; `tick` is original `gpGlobals->dwFrameNum`. Surface IDs are opaque monotonically increasing numbers, not native addresses. Surface dimensions and all draw coordinates are original game pixel units.

`surfaces` contains initial and final snapshots `{id,width,height,pitch,depth,palette,clip:[x,y,w,h],initial,pixels}`. Initial snapshots are captured before first observed drawing; final snapshots reflect the native state at presentation. `pixels` is a copied Uint8Array, `depth` is bits per pixel. The game screen is indexed 8-bit. Temporary SDL conversion/output surfaces can be 32-bit and are not suitable for interpreting as palette indices. They are not the game's screen; use `packet.screen`. Palette is 256 RGBA entries with alpha 255.

`resources` carries newly decoded immutable reference records `{key,archive,chunk,frame,width,height,pixels,alpha}`. IDs are lower-case `archive:chunk:frame`, matching the asset catalog; e.g. `mgo:0:0` or `data:9:0`. Unknown ownership is explicitly `archive:'unknown'` and native pointer keyed, never guessed. Native original output remains authoritative for these cases.

Events are ordered:

- `rle`: archive/chunk/frame, surface, x/y, width/height, indexed pixels + alpha, palette, shadow, colorShift, mono and color, clip.
- `fbp`: same basic image fields, original 320x200 indexed background.
- `glyph`: original decoded Unicode charCode, font8, x/y/width/height/color, and `patch` with the complete original font mask from an isolated native scratch probe (`exactMask:true`, including already-same-color target pixels). Unicode fonts can be substituted without changing original layout or text timing.
- `sync`: source snapshot immediately before an SDL copy. Reconcile direct native writes before propagating a cached surface.
- `blit`: source/surface IDs, sourceRect, destination x/y/width/height, actual destination clip.
- `fill`: original rectangle, color index, surface and actual clip.
- `palette`: original palette update; it is not a replacement bitmap.
- `free`: release the identified native surface.
- `map-start` / `map-end`: original PAL_MapBlitToSurface boundaries with map ID, surface, layer, viewport, width and height.
- `battle-background`: complete original battle background rebuild, observed at the PAL_ApplyWave boundary before fighters and effects. Contains source/surface IDs, original color shift and wave amplitude, plus detached source/result snapshots. The presenter copies the HD background completely and recovers the original circular row offsets from native pixels. This clears generated effect pixels outside the old pixel-art alpha; diff-only repair cannot do that.

Native RLE functions clip against surface bounds, independently of SDL clip_rect. Shadow and tint semantics must follow the original indexed palette arithmetic. Replay into an 8-bit mirror and separate HD surfaces; compare the mirror with sync/final snapshots and repair only differing regions. This catches uninstrumented direct pixel writes (memcpy, RNG animation and transitions) without treating a final screen dump plus sprite overlay as correct occlusion.

Original game code is not edited: linker `--wrap` observes MKF loads/decompression, SpriteGetFrame, RLE/FBP/glyph drawing, SDL_UpperBlit/FillRect/FreeSurface, the battle PAL_ApplyWave boundary and VIDEO palette/presentation. SDL conversion/scaled output internals and static RNG routines are not all individually emitted; native sync/final snapshots provide exact fallback. This is an explicit limitation, not a claim that every internal pixel write has a semantic asset ID.

Observer exceptions are caught at the JS callback boundary. Rendering arrays are detached copies of original memory, not writable views into game state. Resource data is cached and reused across events; consumers must treat it as immutable.

## Optional texture preparation

The product presenter supplies `palHDNeedsChunk(archiveEnum, chunk)` and async `palHDPrepareChunk(archiveEnum, chunk)`. After an original MKF read/decompression succeeds, the wrapper may await an independent replacement texture at that same resource boundary. It never substitutes or mutates the returned native bytes. Without these callbacks the path stays synchronous. This permits bounded lazy-loading of character atlases and map regions instead of decoding the whole game's art at startup. Loading time can differ; gameplay coordinates, script commands, collision data, animation indices and combat rules do not change. Presentation-only first-use loading and cache eviction must be included in browser regression checks.

## Audio

```js
Module.palHDAudio = {
  music: (id, loop, fadeSeconds) => audio.playMusic(id, loop, fadeSeconds),
  sound: id => audio.playSound(id), // strict true only if already playing
  musicEnabled: on => {}, // optional native user preference notification
  soundEnabled: on => {},
  volume: (music0to1, sfx0to1) => {}
};
// Supply this to the audio player's ownership callback:
Module._PAL_HD_MusicOwned(owned ? 1 : 0);
```

Every music request restores the native BGM channel and starts the native request before invoking the asynchronous HD callback. Only successful decoded HD playback may claim ownership. Ownership suppresses only native BGM, not sound effects. Native music menu preferences remain separately tracked. Missing/failed assets therefore keep native audio. Sound callbacks return synchronously: only strict true suppresses that one original sound, so a cache miss can prefetch without causing a delayed double play. Native disabled sound does not request an HD sound. Audio hooks do not change script timing or IDs.

Read-only diagnostic state: call `Module._PAL_HD_ReadState()`, then read `Module.palNativeState`. It exposes no setters. The separate QA artifact is documented in `../qa-regression.md`; it is not the product bridge.
