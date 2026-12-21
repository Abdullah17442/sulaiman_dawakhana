import { afterEach, describe, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
});

describe("next.config", () => {
  it("sends security headers on every page", async () => {
    vi.stubEnv("VERCEL", "");
    vi.stubEnv("NEXT_PUBLIC_USE_MOCK_API", "true");
    vi.resetModules();
    const { default: nextConfig } = await import("./next.config");
    const rules = (await nextConfig.headers?.()) ?? [];
    const everyPage = rules.find((rule) => rule.source === "/:path*");
    const headers = Object.fromEntries((everyPage?.headers ?? []).map(({ key, value }) => [key, value]));

    expect(headers).toMatchObject({
      "X-Content-Type-Options": "nosniff",
      "X-Frame-Options": "DENY",
      "Referrer-Policy": "strict-origin-when-cross-origin",
    });
    expect(nextConfig.poweredByHeader).toBe(false);
  });

  it("stops a Vercel build whose API settings would not work", async () => {
    vi.stubEnv("VERCEL", "1");
    vi.stubEnv("NEXT_PUBLIC_USE_MOCK_API", "false");
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "");

    await expect(import("./next.config")).rejects.toThrow(/Set NEXT_PUBLIC_API_BASE_URL/);
  });
});
