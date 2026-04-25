import { env } from "@/lib/env";

export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: unknown,
  ) {
    super(`API error ${status}`);
  }
}

type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

type Options = {
  method?: Method;
  body?: unknown;
  token?: string;
  /**
   * Cache behavior for GETs in Server Components.
   * - undefined (default): Next.js default — request is cached and dedup'd per render.
   * - "no-store": always fresh, never cached.
   * - "force-cache": cached indefinitely.
   * Mutations (POST/PUT/PATCH/DELETE) always use "no-store" regardless.
   */
  cache?: RequestCache;
  /**
   * Next.js fetch options: revalidate (seconds) and tags (for revalidateTag()).
   * Ignored for non-GET requests.
   */
  next?: { revalidate?: number; tags?: string[] };
};

const isMutation = (method: Method): boolean =>
  method === "POST" || method === "PUT" || method === "PATCH" || method === "DELETE";

export async function apiFetch<T>(path: string, opts: Options = {}): Promise<T> {
  const { method = "GET", body, token, cache, next } = opts;
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const fetchOpts: RequestInit & { next?: { revalidate?: number; tags?: string[] } } = {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  };

  if (isMutation(method)) {
    fetchOpts.cache = "no-store";
  } else {
    if (cache !== undefined) fetchOpts.cache = cache;
    if (next !== undefined) fetchOpts.next = next;
  }

  const res = await fetch(`${env.NEXT_PUBLIC_API_URL}${path}`, fetchOpts);

  if (!res.ok) {
    let detail: unknown = undefined;
    try {
      detail = await res.json();
    } catch {
      detail = await res.text();
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204 || res.headers.get("content-length") === "0") {
    return undefined as T;
  }
  return (await res.json()) as T;
}
