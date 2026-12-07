export const SESSION_KEY = "foundrping_session_id";
export const SESSION_REGEX = /^[A-Za-z0-9_.-]{6,64}$/;

export function generateStrongSessionId(): string {
  const c = typeof globalThis !== "undefined" ? globalThis.crypto : undefined;
  if (c && typeof c.getRandomValues === "function") {
    const bytes = new Uint8Array(16);
    c.getRandomValues(bytes);
    const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
    return `fp_${hex}`;
  }
  if (c && typeof c.randomUUID === "function") {
    return `fp_${c.randomUUID().replace(/-/g, "")}`;
  }
  throw new Error(
    "Cryptographically secure random generator (Web Crypto API) is unavailable in this environment."
  );
}

export function getSessionId(): string {
  let id = localStorage.getItem(SESSION_KEY);
  if (!id || !SESSION_REGEX.test(id) || id.includes("..")) {
    id = generateStrongSessionId();
    localStorage.setItem(SESSION_KEY, id);
  }
  return id;
}

export function rotateSessionId(): string {
  const next = generateStrongSessionId();
  localStorage.setItem(SESSION_KEY, next);
  return next;
}
