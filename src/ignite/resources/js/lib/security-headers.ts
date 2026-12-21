export interface SecurityHeader {
  key: string;
  value: string;
}

interface SecurityHeaderOptions {
  apiUrl: string;
  production: boolean;
}

function origin(url: string): string {
  try {
    return new URL(url).origin;
  } catch {
    return "";
  }
}

/**
 * Build the Content-Security-Policy for the app. Scripts and styles need
 * `'unsafe-inline'` because the SPA shell and component libraries use
 * inline styles; without a nonce pipeline that is the tightest workable
 * policy.
 * `connect-src` is limited to the API origin the browser calls.
 */
export function contentSecurityPolicy({
  apiUrl,
  production,
}: SecurityHeaderOptions): string {
  const apiOrigin = origin(apiUrl);
  const scripts = ["'self'", "'unsafe-inline'"];
  if (!production) {
    scripts.push("'unsafe-eval'");
  }
  const connect = ["'self'", ...(apiOrigin ? [apiOrigin] : [])];
  if (!production) {
    connect.push("ws:", "wss:");
  }
  const directives = [
    "default-src 'self'",
    `script-src ${scripts.join(" ")}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self' data:",
    `connect-src ${connect.join(" ")}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ];
  if (production) {
    directives.push("upgrade-insecure-requests");
  }
  return directives.join("; ");
}

/**
 * Return every security header to send with each response. HSTS is added
 * in production only, so local HTTP development is unaffected.
 */
export function securityHeaders(
  options: SecurityHeaderOptions,
): SecurityHeader[] {
  const headers: SecurityHeader[] = [
    { key: "Content-Security-Policy", value: contentSecurityPolicy(options) },
    { key: "X-Content-Type-Options", value: "nosniff" },
    { key: "X-Frame-Options", value: "DENY" },
    { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
    {
      key: "Permissions-Policy",
      value: "camera=(), microphone=(), geolocation=(), payment=()",
    },
  ];
  if (options.production) {
    headers.push({
      key: "Strict-Transport-Security",
      value: "max-age=63072000; includeSubDomains",
    });
  }
  return headers;
}
