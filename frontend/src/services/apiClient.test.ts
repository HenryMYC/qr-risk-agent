import { beforeEach, describe, expect, it, vi } from 'vitest';
import { apiClient, ApiClientError } from './apiClient';
import { mockResponses } from '../mocks/apiResponses';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('API client contract foundation', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('FE-T01: sends one URL request with the frozen JSON contract', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(mockResponses.low));
    vi.stubGlobal('fetch', fetchMock);

    await apiClient.analyzeUrl('https://www.monash.edu');

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/analyze-url',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: 'https://www.monash.edu', source: 'manual_input' }),
      }),
    );
  });

  it('FE-T04: sends a QR image in the frozen multipart field', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(mockResponses.low));
    vi.stubGlobal('fetch', fetchMock);
    const file = new File(['fake qr image'], 'sample.png', { type: 'image/png' });

    await apiClient.analyzeQr(file);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const requestInit = fetchMock.mock.calls[0][1] as RequestInit;
    expect(requestInit.method).toBe('POST');
    expect(requestInit.body).toBeInstanceOf(FormData);
    expect((requestInit.body as FormData).get('file')).toBe(file);
  });

  it('FE-T09: preserves a retryable timeout error for the UI layer', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(mockResponses.timeout, 504));
    vi.stubGlobal('fetch', fetchMock);

    await expect(apiClient.analyzeUrl('https://example.com')).rejects.toMatchObject({
      detail: {
        code: 'AGENT_TIMEOUT',
        retryable: true,
      },
      status: 504,
    });
  });
});
