import { http, HttpResponse, type HttpHandler, type JsonBodyType } from "msw";

const API_URL = "http://api.test";

/**
 * Returns the absolute API URL for a path such as `/v1/me`.
 */
export function apiUrl(path: string): string {
  return `${API_URL}${path}`;
}

/**
 * Builds an MSW handler that answers a GET request with a JSON body.
 */
export function getJson(
  path: string,
  body: JsonBodyType,
  status = 200,
): HttpHandler {
  return http.get(apiUrl(path), () => HttpResponse.json(body, { status }));
}

/**
 * Builds an MSW handler for a request method and path that answers with a
 * JSON body.
 */
export function jsonHandler(
  method: "get" | "post" | "put" | "delete",
  path: string,
  body: JsonBodyType | undefined,
  status = 200,
): HttpHandler {
  return http[method](apiUrl(path), () =>
    body === undefined
      ? new HttpResponse(null, { status })
      : HttpResponse.json(body, { status }),
  );
}

/**
 * Builds the error body the API returns for a failed request.
 */
export function errorBody(
  code: string,
  message: string,
  errors?: Record<string, string[]>,
): { code: string; message: string; errors?: Record<string, string[]> } {
  return errors ? { code, message, errors } : { code, message };
}
