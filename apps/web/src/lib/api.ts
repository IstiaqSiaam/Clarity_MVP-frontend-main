const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

let accessToken: string | null =
  typeof window !== 'undefined' ? localStorage.getItem('accessToken') : null;

export function setAccessToken(token: string) {
  accessToken = token;
  if (typeof window !== 'undefined') localStorage.setItem('accessToken', token);
}

export function clearAccessToken() {
  accessToken = null;
  if (typeof window !== 'undefined') localStorage.removeItem('accessToken');
}

async function parseResponse(res: Response) {
  const text = await res.text();
  try {
    return text ? JSON.parse(text) : null;
  } catch {
    return text;
  }
}

function extractErrorMessage(body: any): string | undefined {
  if (!body) return undefined;

  if (typeof body === 'string') return body;

  if (typeof body === 'object') {
    const detail = (body as Record<string, unknown>).detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) =>
          typeof item === 'object' && item !== null
            ? (item as Record<string, unknown>).msg ?? JSON.stringify(item)
            : item
        )
        .filter(Boolean)
        .join('; ');
      if (messages) return messages;
    }

    const message = (body as Record<string, unknown>).message;
    if (typeof message === 'string') return message;
  }

  try {
    return JSON.stringify(body);
  } catch {
    return undefined;
  }
}

async function request(path: string, init: RequestInit = {}) {
  const url = path.startsWith('http') ? path : `${API_BASE}${path}`;
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((init.headers as Record<string, string>) || {}),
  };
  if (accessToken) headers['Authorization'] = `Bearer ${accessToken}`;

  let res: Response;
  try {
    res = await fetch(url, { ...init, headers, credentials: 'include' });
  } catch (error) {
    const message =
      error instanceof TypeError && error.message === 'Failed to fetch'
        ? 'Unable to reach the server. Please check your network connection or try again shortly.'
        : 'Network request failed. Please try again.';
    const err: any = new Error(message);
    err.cause = error;
    throw err;
  }

  if (res.status === 401) {
    clearAccessToken();
    if (typeof window !== 'undefined') window.location.href = '/auth/login';
    const body = await parseResponse(res);
    throw new Error(extractErrorMessage(body) || 'Unauthorized');
  }

  const body = await parseResponse(res);
  if (!res.ok) {
    const msg = extractErrorMessage(body);
    const err: any = new Error(msg || `Request failed: ${res.status}`);
    err.status = res.status;
    err.body = body;
    throw err;
  }

  return body;
}

const api = {
  get: (path: string, init?: RequestInit) => request(path, { ...init, method: 'GET' }),
  post: (path: string, body?: any, init?: RequestInit) =>
    request(path, { ...init, method: 'POST', body: JSON.stringify(body) }),
  put: (path: string, body?: any, init?: RequestInit) =>
    request(path, { ...init, method: 'PUT', body: JSON.stringify(body) }),
  patch: (path: string, body?: any, init?: RequestInit) =>
    request(path, { ...init, method: 'PATCH', body: JSON.stringify(body) }),
  delete: (path: string, init?: RequestInit) => request(path, { ...init, method: 'DELETE' }),
};

export default api;
