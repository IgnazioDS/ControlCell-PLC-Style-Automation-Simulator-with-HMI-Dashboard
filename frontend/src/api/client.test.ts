import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, fetchMeta, fetchState, sendCommand } from "./client";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("envelope handling", () => {
  it("unwraps data from a successful envelope", async () => {
    const meta = { belt_length: 100 };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ success: true, data: meta, error: null })),
    );
    await expect(fetchMeta()).resolves.toEqual(meta);
  });

  it("throws ApiError when the envelope reports failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ success: false, data: null, error: "boom" })),
    );
    await expect(fetchState()).rejects.toThrow("boom");
  });

  it("throws ApiError with a friendly message on network failure", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    await expect(fetchState()).rejects.toBeInstanceOf(ApiError);
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    await expect(fetchState()).rejects.toThrow(/is the backend running/);
  });

  it("throws on malformed (non-JSON) bodies", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("<html>", { status: 200 })));
    await expect(fetchState()).rejects.toThrow(/malformed/);
  });
});

describe("sendCommand", () => {
  it("POSTs the command envelope the backend expects", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse({ success: true, data: { accepted: "START" }, error: null }));
    vi.stubGlobal("fetch", fetchMock);

    await sendCommand("SET_SPEED", { speed: 15 });

    expect(fetchMock).toHaveBeenCalledWith("/api/command", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ type: "SET_SPEED", payload: { speed: 15 } }),
    });
  });

  it("defaults to an empty payload", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse({ success: true, data: { accepted: "START" }, error: null }));
    vi.stubGlobal("fetch", fetchMock);

    await sendCommand("START");

    const body = JSON.parse((fetchMock.mock.calls[0][1] as RequestInit).body as string);
    expect(body).toEqual({ type: "START", payload: {} });
  });

  it("surfaces FastAPI 422 detail strings", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "payload.speed must be a number" }, 422)),
    );
    await expect(sendCommand("SET_SPEED", { speed: "fast" })).rejects.toThrow(
      "payload.speed must be a number",
    );
  });

  it("surfaces pydantic detail arrays", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse({ detail: [{ msg: "field required" }, { msg: "invalid type" }] }, 422),
      ),
    );
    await expect(sendCommand("START")).rejects.toThrow("field required; invalid type");
  });

  it("falls back to an HTTP status message for opaque errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("oops", { status: 500 })));
    await expect(sendCommand("START")).rejects.toThrow(/HTTP 500/);
  });
});
