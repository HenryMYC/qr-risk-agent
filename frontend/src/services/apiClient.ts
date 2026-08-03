import type {
  AnalysisResult,
  AnalyzeUrlRequest,
  ErrorDetail,
  ErrorResponse,
  HealthResponse,
} from '../types/api';

const DEFAULT_API_BASE_URL = 'http://localhost:8000';
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL).replace(/\/$/, '');

export class ApiClientError extends Error {
  readonly detail: ErrorDetail;
  readonly status: number;

  constructor(detail: ErrorDetail, status: number) {
    super(detail.message);
    this.name = 'ApiClientError';
    this.detail = detail;
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch {
    throw new ApiClientError(
      {
        code: 'AGENT_UNAVAILABLE',
        message: 'The analysis service is unavailable. Please try again later.',
        retryable: true,
      },
      0,
    );
  }

  const payload = (await response.json().catch(() => null)) as T | ErrorResponse | null;
  const isErrorResponse =
    typeof payload === 'object' &&
    payload !== null &&
    'success' in payload &&
    payload.success === false;

  if (!response.ok || isErrorResponse) {
    const errorPayload = payload as ErrorResponse | null;
    const detail: ErrorDetail = errorPayload?.error ?? {
      code: 'INTERNAL_ERROR',
      message: 'The request could not be completed.',
      retryable: response.status >= 500,
    };

    throw new ApiClientError(detail, response.status);
  }

  return payload as T;
}

export const apiClient = {
  health(): Promise<HealthResponse> {
    return request<HealthResponse>('/api/health');
  },

  analyzeUrl(url: string): Promise<AnalysisResult> {
    const body: AnalyzeUrlRequest = {
      url,
      source: 'manual_input',
    };

    return request<AnalysisResult>('/api/analyze-url', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    });
  },

  analyzeQr(file: File): Promise<AnalysisResult> {
    const body = new FormData();
    body.append('file', file);

    return request<AnalysisResult>('/api/analyze-qr', {
      method: 'POST',
      body,
    });
  },
};

export { API_BASE_URL };
