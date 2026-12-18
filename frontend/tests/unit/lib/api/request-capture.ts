export interface CapturedRequest {
  method: string;
  path: string;
  query: Record<string, string>;
  headers: Record<string, string>;
  body: unknown;
}

/**
 * Reads an incoming request so a test can assert on what the client sent.
 */
export async function capture(request: Request): Promise<CapturedRequest> {
  const url = new URL(request.url);
  const text = await request.text();
  return {
    method: request.method,
    path: url.pathname,
    query: Object.fromEntries(url.searchParams),
    headers: Object.fromEntries(request.headers),
    body: text ? (JSON.parse(text) as unknown) : undefined,
  };
}
