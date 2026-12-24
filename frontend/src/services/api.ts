const electron = typeof window !== 'undefined' ? window.jarvis : undefined;
const baseUrl = electron?.backendUrl || (import.meta.env.DEV ? '' : 'http://127.0.0.1:8765');

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  if (electron?.token) headers.set('X-JARVIS-Token', electron.token);
  const response = await fetch(`${baseUrl}${path}`, { ...options, headers });
  if (!response.ok) {
    const detail = await response.text();
    let message = detail;
    try {
      message = JSON.parse(detail).detail || detail;
    } catch {
      // The response was plain text.
    }
    throw new ApiError(message || `Request failed (${response.status})`, response.status);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export function backendUrl() {
  return baseUrl;
}

export async function speak(text: string, voice: string): Promise<void> {
  const headers = new Headers();
  if (electron?.token) headers.set('X-JARVIS-Token', electron.token);
  const response = await fetch(`${baseUrl}/api/voice/speak`, {
    method: 'POST',
    headers: { ...Object.fromEntries(headers.entries()), 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, voice }),
  });
  if (!response.ok) throw new ApiError(await response.text(), response.status);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const audio = new Audio(url);
  audio.onended = () => URL.revokeObjectURL(url);
  await audio.play();
}
