import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);

function installMockStorage(initial = {}) {
  const store = new Map(Object.entries(initial));
  globalThis.localStorage = {
    getItem(k) {
      return store.has(k) ? store.get(k) : null;
    },
    setItem(k, v) {
      store.set(k, String(v));
    },
    removeItem(k) {
      store.delete(k);
    },
  };
  return store;
}

const sessionMod = require("/tmp/fp-fe-test/session.js");

test("generates strong unpredictable fp_ hex IDs with Web Crypto", () => {
  const a = sessionMod.generateStrongSessionId();
  const b = sessionMod.generateStrongSessionId();
  assert.match(a, /^fp_[a-f0-9]{32}$/);
  assert.match(b, /^fp_[a-f0-9]{32}$/);
  assert.notEqual(a, b);
});

test("persists valid session ID and rejects invalid/traversal localStorage values", () => {
  const store = installMockStorage();
  const first = sessionMod.getSessionId();
  assert.equal(sessionMod.getSessionId(), first);
  assert.equal(store.get(sessionMod.SESSION_KEY), first);

  // Tampered or malformed values in localStorage must be replaced cleanly
  store.set(sessionMod.SESSION_KEY, "../admin");
  const replaced = sessionMod.getSessionId();
  assert.notEqual(replaced, "../admin");
  assert.match(replaced, sessionMod.SESSION_REGEX);

  store.set(sessionMod.SESSION_KEY, "ab");
  const replacedShort = sessionMod.getSessionId();
  assert.match(replacedShort, /^fp_[a-f0-9]{32}$/);
});

test("rotateSessionId replaces persisted session ID with a fresh token", () => {
  const store = installMockStorage();
  const initial = sessionMod.getSessionId();
  const rotated = sessionMod.rotateSessionId();
  assert.notEqual(rotated, initial);
  assert.equal(sessionMod.getSessionId(), rotated);
  assert.equal(store.get(sessionMod.SESSION_KEY), rotated);
});

test("uses randomUUID fallback when getRandomValues is absent and fails safely if Web Crypto is unavailable", () => {
  const origDesc = Object.getOwnPropertyDescriptor(globalThis, "crypto");
  try {
    Object.defineProperty(globalThis, "crypto", {
      configurable: true,
      value: { randomUUID: () => "12345678-1234-4234-8234-123456789abc" },
    });
    const uuidId = sessionMod.generateStrongSessionId();
    assert.equal(uuidId, "fp_12345678123442348234123456789abc");

    Object.defineProperty(globalThis, "crypto", {
      configurable: true,
      value: undefined,
    });
    assert.throws(() => sessionMod.generateStrongSessionId(), /Cryptographically secure random generator/);
  } finally {
    if (origDesc) Object.defineProperty(globalThis, "crypto", origDesc);
  }
});
