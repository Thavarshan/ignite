import { describe, expect, it } from "vitest";

import { contentSecurityPolicy, securityHeaders } from "@/lib/security-headers";

const production = { apiUrl: "https://api.example.com/v1/", production: true };

function header(name: string, options = production): string | undefined {
  return securityHeaders(options).find((item) => item.key === name)?.value;
}

describe("contentSecurityPolicy", () => {
  it("allows only the API origin to be called", () => {
    const policy = contentSecurityPolicy(production);

    expect(policy).toContain("connect-src 'self' https://api.example.com;");
    expect(policy).not.toContain("api.example.com/v1");
  });

  it("forbids framing, plugins and foreign base or form targets", () => {
    const policy = contentSecurityPolicy(production);

    expect(policy).toContain("frame-ancestors 'none'");
    expect(policy).toContain("object-src 'none'");
    expect(policy).toContain("base-uri 'self'");
    expect(policy).toContain("form-action 'self'");
    expect(policy).toContain("default-src 'self'");
  });

  it("keeps eval and websockets out of production", () => {
    const policy = contentSecurityPolicy(production);

    expect(policy).not.toContain("unsafe-eval");
    expect(policy).not.toContain("ws:");
    expect(policy).toContain("upgrade-insecure-requests");
  });

  it("permits eval and websockets for the dev server only", () => {
    const policy = contentSecurityPolicy({ ...production, production: false });

    expect(policy).toContain("'unsafe-eval'");
    expect(policy).toContain("ws:");
    expect(policy).not.toContain("upgrade-insecure-requests");
  });

  it("falls back to same-origin when the API URL is invalid", () => {
    const policy = contentSecurityPolicy({ apiUrl: "nope", production: true });

    expect(policy).toContain("connect-src 'self';");
  });
});

describe("securityHeaders", () => {
  it("sets the standard hardening headers", () => {
    expect(header("X-Content-Type-Options")).toBe("nosniff");
    expect(header("X-Frame-Options")).toBe("DENY");
    expect(header("Referrer-Policy")).toBe("strict-origin-when-cross-origin");
    expect(header("Permissions-Policy")).toContain("camera=()");
    expect(header("Content-Security-Policy")).toBeDefined();
  });

  it("sends HSTS only in production", () => {
    expect(header("Strict-Transport-Security")).toContain("max-age=");
    expect(
      header("Strict-Transport-Security", { ...production, production: false }),
    ).toBeUndefined();
  });
});
