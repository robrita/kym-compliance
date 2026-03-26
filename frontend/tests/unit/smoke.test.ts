import { describe, expect, it, vi, beforeAll } from "vitest";
import { apiFetch } from "../../src/services/api-client";
import { captureClientError } from "../../src/services/telemetry-client";
import { GlobalErrorBoundary } from "../../src/components/global-error-boundary";

beforeAll(() => {
  // Stub sessionStorage for Node environment (used by dev-auth-context)
  if (typeof globalThis.sessionStorage === "undefined") {
    const store: Record<string, string> = {};
    globalThis.sessionStorage = {
      getItem: (key: string) => store[key] ?? null,
      setItem: (key: string, value: string) => { store[key] = value; },
      removeItem: (key: string) => { delete store[key]; },
      clear: () => { for (const k in store) delete store[k]; },
      get length() { return Object.keys(store).length; },
      key: (index: number) => Object.keys(store)[index] ?? null,
    };
  }
});

describe("frontend smoke", () => {
  it("runs vitest successfully", () => {
    expect(true).toBe(true);
  });

  it("captures network failures in apiFetch", async () => {
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => undefined);
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("network down")));

    await expect(apiFetch("/health")).rejects.toThrow("network down");
    expect(consoleSpy).toHaveBeenCalledWith(
      "client.telemetry",
      expect.objectContaining({ kind: "network" }),
    );

    warnSpy.mockRestore();
    consoleSpy.mockRestore();
  });

  it("captures API failures in apiFetch", async () => {
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => undefined);
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: "boom" }), {
          status: 500,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ status: "accepted" }), {
          status: 202,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch("/health")).rejects.toThrow("boom");
    expect(consoleSpy).toHaveBeenCalledWith(
      "client.telemetry",
      expect.objectContaining({ kind: "api" }),
    );

    warnSpy.mockRestore();
    consoleSpy.mockRestore();
  });

  it("captures manual client telemetry events", () => {
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ status: "accepted" }), {
        status: 202,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    captureClientError({
      kind: "runtime",
      message: "test error",
    });

    expect(consoleSpy).toHaveBeenCalledWith(
      "client.telemetry",
      expect.objectContaining({ kind: "runtime", message: "test error" }),
    );

    consoleSpy.mockRestore();
  });

  it("exposes error boundary fallback state", () => {
    expect(GlobalErrorBoundary.getDerivedStateFromError()).toEqual({ hasError: true });
  });
});
