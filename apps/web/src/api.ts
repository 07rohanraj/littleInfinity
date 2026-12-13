import type { components } from "./generated/api-schema";

export type DocumentHit = components["schemas"]["DocumentHit"];
export type DocumentEvidence = components["schemas"]["DocumentEvidence"];
export type DocumentSearchResponse = components["schemas"]["DocumentSearchResponse"];
export type AccountSummary = components["schemas"]["AccountSummary"];
export type AccountListResponse = components["schemas"]["AccountListResponse"];

export class ApiError extends Error {
  constructor(public status: number) { super("request_failed"); }
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...options, credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json", ...options.headers },
  });
  if (!response.ok) throw new ApiError(response.status);
  return response.json() as Promise<T>;
}

export function searchDocuments(account: string, query: string, limit: number, signal: AbortSignal, mode: "literal" | "lexical" = "literal") {
  const params = new URLSearchParams({ account_id: account, q: query, limit: String(limit), mode });
  return request<DocumentSearchResponse>(`/api/v1/documents/search?${params}`, { signal });
}

export function getDocument(account: string, evidenceId: string, signal: AbortSignal, history = false) {
  const params = new URLSearchParams({ account_id: account, history: String(history) });
  return request<DocumentEvidence>(`/api/v1/documents/${encodeURIComponent(evidenceId)}?${params}`, { signal });
}
