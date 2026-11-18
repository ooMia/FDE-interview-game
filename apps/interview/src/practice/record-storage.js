/** Preserve unreadable local records until the user explicitly imports a valid replacement. */
export function createRecordStorage(getStorage, key, decode) {
  if (
    typeof getStorage !== "function" ||
    typeof key !== "string" ||
    !key ||
    typeof decode !== "function"
  )
    throw new TypeError("기록 저장소 설정을 확인해 주세요.");
  let unreadable = false,
    originalRaw = null;
  function serialize(value) {
    const raw = JSON.stringify(value);
    if (typeof raw !== "string") throw new TypeError("저장할 기록 형식을 확인해 주세요.");
    return raw;
  }
  function protectedError() {
    const error = new Error(
      "읽을 수 없는 기존 기록을 보호하고 있습니다. 원본을 내보내거나 확인한 기록을 직접 가져와 주세요.",
    );
    error.code = "protected_record";
    return error;
  }
  return Object.freeze({
    load(fallback) {
      if (unreadable) return fallback;
      try {
        const raw = getStorage().getItem(key);
        if (raw === null) {
          originalRaw = null;
          return fallback;
        }
        if (typeof raw !== "string") throw new TypeError("저장된 기록을 읽지 못했습니다.");
        originalRaw = raw;
        return decode(raw);
      } catch {
        unreadable = true;
        return fallback;
      }
    },
    save(value) {
      if (unreadable) throw protectedError();
      const raw = serialize(value);
      getStorage().setItem(key, raw);
      originalRaw = raw;
    },
    replace(value) {
      const raw = serialize(value);
      decode(raw);
      getStorage().setItem(key, raw);
      originalRaw = raw;
      unreadable = false;
    },
    original() {
      return originalRaw;
    },
    get blocked() {
      return unreadable;
    },
  });
}
