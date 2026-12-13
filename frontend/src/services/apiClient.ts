import type {
  AnalysisResult,
  ErrorDetail,
  ErrorResponse,
  HealthResponse,
} from '../types/api';
import type { AnalysisResponseV2, AnalysisViewModel } from '../types/analysis';
import { normalizeAnalysisResponse } from './analysisAdapter';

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

function analyzeQrRequest<T>(file: File): Promise<T> {
  const body = new FormData();
  body.append('file', file);

  return request<T>('/api/analyze-qr', {
    method: 'POST',
    body,
  });
}

export const apiClient = {
  health(): Promise<HealthResponse> {
    return request<HealthResponse>('/api/health');
  },

  analyzeQr(file: File): Promise<AnalysisResult> {
    return analyzeQrRequest<AnalysisResult>(file);
  },

  async analyzeQrV2(file: File): Promise<AnalysisViewModel> {
    const response = await analyzeQrRequest<AnalysisResponseV2>(file);
    return normalizeAnalysisResponse(response);
  },
};

export { API_BASE_URL };
