import type { FieldErrors } from "./types";

const DEV_API_BASE_URL = "http://127.0.0.1:8000";

const configuredApiUrl = import.meta.env.VITE_API_URL?.trim() ?? "";

const API_BASE_URL = (
  configuredApiUrl || (import.meta.env.DEV ? DEV_API_BASE_URL : "")
).replace(/\/+$/, "");

export const AUTH_EXPIRED_EVENT = "ignite:auth-expired";

/**
 * Error thrown for a failed API call. Carries the HTTP status, a
 * machine-readable code, and any per-field validation messages.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly errors?: FieldErrors;

  constructor(
    status: number,
    code: string,
    message: string,
    errors?: FieldErrors,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.errors = errors;
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  token?: string | null;
  signal?: AbortSignal;
  headers?: Record<string, string>;
}

type QueryParams = Record<string, string | number | undefined>;

/**
 * Appends params to path as a query string. Entries whose value is undefined
 * are left out.
 */
export function withQuery(path: string, params: QueryParams = {}): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) {
      search.set(key, String(value));
    }
  }
  const query = search.toString();
  return query ? `${path}?${query}` : path;
}

/**
 * Sends a JSON request to the API and returns the parsed response body.
 * Responses that are not successful throw an ApiError.
 */
export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const { method = "GET", body, token, signal, headers: extra } = options;
  const response = await send(`${API_BASE_URL}${path}`, {
    method,
    headers: buildHeaders(extra, token, body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });

  const raw = await response.text();
  const payload: unknown = raw ? parseJson(raw) : undefined;

  if (!response.ok) {
    if (response.status === 401 && token && typeof window !== "undefined") {
      window.dispatchEvent(
        new CustomEvent(AUTH_EXPIRED_EVENT, { detail: { token } }),
      );
    }
    throw errorFromPayload(response.status, response.statusText, payload);
  }

  return payload as T;
}

function buildHeaders(
  extra: Record<string, string> | undefined,
  token: string | null | undefined,
  hasBody: boolean,
): Headers {
  const headers = new Headers({ Accept: "application/json", ...extra });

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (hasBody) {
    headers.set("Content-Type", "application/json");
  }

  return headers;
}

async function send(url: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(url, init);
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ApiError(
      0,
      "network_error",
      "Unable to reach the API. Make sure the server is running and try again.",
    );
  }
}

function parseJson(raw: string): unknown {
  try {
    return JSON.parse(raw) as unknown;
  } catch {
    return undefined;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parseFieldErrors(value: unknown): FieldErrors | undefined {
  if (!isRecord(value)) {
    return undefined;
  }

  const entries = Object.entries(value).flatMap(([field, messages]) => {
    if (!Array.isArray(messages)) {
      return [];
    }
    const strings = messages.filter(
      (message): message is string => typeof message === "string",
    );
    return strings.length > 0 ? [[field, strings] as const] : [];
  });

  return entries.length > 0 ? Object.fromEntries(entries) : undefined;
}

function errorFromPayload(
  status: number,
  statusText: string,
  payload: unknown,
): ApiError {
  const code =
    isRecord(payload) && typeof payload.code === "string"
      ? payload.code
      : "http_error";
  const message =
    isRecord(payload) && typeof payload.message === "string"
      ? payload.message
      : statusText || "Request failed.";
  const errors = isRecord(payload)
    ? parseFieldErrors(payload.errors)
    : undefined;

  return new ApiError(status, code, message, errors);
}
