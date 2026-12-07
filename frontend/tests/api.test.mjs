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

const { api } = require("/tmp/fp-fe-test/api.js");
const sessionMod = require("/tmp/fp-fe-test/session.js");

test("api.confirmProfile attaches X-Session-Id and JSON Content-Type", async () => {
  installMockStorage();
  const captured = [];
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    captured.push({ url, init });
    return {
      ok: true,
      json: async () => ({ name: "Test Student" }),
    };
  };
  try {
    const res = await api.confirmProfile({
      name: "Test Student",
      college: null,
      degree: null,
      grad_year: 2027,
      skills: ["Python"],
      interests: [],
      target_roles: [],
      projects: [],
      past_experience: [],
      preferred_cities: [],
      raw_summary: null,
      persist_opt_in: false,
    });
    assert.equal(res.name, "Test Student");
    assert.equal(captured.length, 1);
    assert.equal(captured[0].url, "/api/profile/confirm");
    const hdrs = captured[0].init.headers;
    assert.match(hdrs.get("X-Session-Id"), sessionMod.SESSION_REGEX);
    assert.equal(hdrs.get("Content-Type"), "application/json");
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("api surfaces FastAPI error detail and avoids Content-Type override on FormData", async () => {
  installMockStorage();
  const captured = [];
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    captured.push({ url, init });
    return {
      ok: false,
      status: 400,
      statusText: "Bad Request",
      json: async () => ({ detail: "Invalid PDF file header." }),
    };
  };
  try {
    const fd = new FormData();
    fd.append("file", new Blob(["fake"]), "fake.pdf");
    await assert.rejects(
      () => api.parseCVFile(new File(["fake"], "fake.pdf", { type: "application/pdf" })),
      /Invalid PDF file header\./
    );
    const hdrs = captured[0].init.headers;
    assert.equal(hdrs.has("Content-Type"), false);
    assert.match(hdrs.get("X-Session-Id"), sessionMod.SESSION_REGEX);
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("api.listFounders omits empty/false query params and serializes active filters", async () => {
  installMockStorage();
  let seenUrl = "";
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url) => {
    seenUrl = url;
    return { ok: true, json: async () => ({ total: 0, has_profile: false, items: [] }) };
  };
  try {
    await api.listFounders({
      q: "signoz",
      sector: "",
      include_unverified: false,
      limit: 250,
    });
    assert.equal(seenUrl, "/api/founders?q=signoz&limit=250");
  } finally {
    globalThis.fetch = origFetch;
  }
});
