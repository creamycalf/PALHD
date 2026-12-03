// Keep a tap visible long enough for the native input loop to sample it.
export function attachTouchInput(buttons, sendKey, {
  minPressMs = 120, now = () => performance.now(), schedule = setTimeout, cancel = clearTimeout
} = {}) {
  const pointers = new Map();
  const keys = new Map();

  function release(key) {
    const state = keys.get(key);
    cancel(state.timer);
    keys.delete(key);
    sendKey(key, false);
  }

  function hold(key) {
    const existing = keys.get(key);
    if (existing) {
      cancel(existing.timer);
      return existing;
    }
    const state = {since: now(), pointers: new Set(), timer: null, pulseUntil: -Infinity};
    keys.set(key, state);
    sendKey(key, true);
    return state;
  }

  function scheduleRelease(key, state, aborted = false) {
    if (state.pointers.size) return;
    const deadline = aborted ? state.pulseUntil : Math.max(state.since + minPressMs, state.pulseUntil);
    const remaining = deadline - now();
    if (remaining <= 0) release(key);
    else state.timer = schedule(() => release(key), remaining);
  }

  function endPointer(pointerId, aborted = false) {
    const key = pointers.get(pointerId);
    if (!key) return;
    pointers.delete(pointerId);
    const state = keys.get(key);
    state.pointers.delete(pointerId);
    scheduleRelease(key, state, aborted);
  }

  for (const button of buttons) {
    const key = button.dataset.key;
    button.onpointerdown = event => {
      if (event.button !== 0) return;
      event.preventDefault();
      endPointer(event.pointerId, true);
      button.setPointerCapture(event.pointerId);
      hold(key).pointers.add(event.pointerId);
      pointers.set(event.pointerId, key);
    };
    button.onpointerup = event => endPointer(event.pointerId);
    button.onpointercancel = button.onlostpointercapture = event => endPointer(event.pointerId, true);
  }

  return {
    pulse(key) {
      const state = hold(key);
      state.pulseUntil = now() + minPressMs;
      scheduleRelease(key, state);
    },
    releaseAll() {
      pointers.clear();
      for (const key of keys.keys()) release(key);
    }
  };
}
