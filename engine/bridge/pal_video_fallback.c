/* GPL-3.0. Platform rendering fallback; no game logic or data is changed. */
#include <SDL.h>
#include <emscripten.h>

SDL_Renderer *__real_SDL_CreateRenderer(SDL_Window *, int, Uint32);
SDL_Renderer *__wrap_SDL_CreateRenderer(SDL_Window *window, int index, Uint32 flags)
{
    SDL_Renderer *renderer = __real_SDL_CreateRenderer(window, index, flags);
    if (!renderer && (flags & SDL_RENDERER_ACCELERATED)) {
        SDL_ClearError();
        renderer = __real_SDL_CreateRenderer(window, -1, SDL_RENDERER_SOFTWARE);
        if (renderer) EM_ASM({ Module.palSoftwareRenderer = true; });
    }
    return renderer;
}
