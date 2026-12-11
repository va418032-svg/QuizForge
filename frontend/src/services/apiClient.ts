const BASE = import.meta.env.VITE_API_URL ?? '/api';

export class ApiError extends Error {
  status: number;
  detail: unknown;
  problems: string[];

  constructor(
    message: string,
    status: number,
    detail: unknown = null,
    problems: string[] = []
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
    this.problems = problems;
  }
}

export async function request<T = unknown>(
  path: string,
  init?: RequestInit
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(BASE + path, {
      headers: { 'Content-Type': 'application/json' },
      ...init,
    });
  } catch {
    throw new ApiError(
      'Нет связи с сервером. Проверьте, что backend и frontend запущены.',
      0
    );
  }

  const text = await response.text();
  let body: any = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    if (response.ok) {
      throw new ApiError('Сервер вернул ответ в неизвестном формате.', response.status);
    }
  }

  if (!response.ok) {
    const detail = body?.detail;
    const message =
      (typeof detail === 'string' && detail) ||
      (detail && typeof detail === 'object' && detail.message) ||
      (response.status >= 500
        ? 'Сервер не смог выполнить запрос. Повторите попытку.'
        : 'Сервер отклонил запрос.');
    const problems =
      detail && typeof detail === 'object' && Array.isArray(detail.problems)
        ? detail.problems.map(String)
        : [];
    throw new ApiError(message, response.status, detail, problems);
  }

  return body as T;
}
