import { beforeEach, describe, expect, it, vi } from 'vitest';
import { apiClient, ApiClientError } from './apiClient';
import { mockResponses } from '../mocks/apiResponses';
import { analysisV2Mocks } from '../mocks/analysisV2Responses';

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
    const file = new File(['fake qr image'], 'timeout.png', { type: 'image/png' });

    await expect(apiClient.analyzeQr(file)).rejects.toMatchObject({
      detail: {
        code: 'AGENT_TIMEOUT',
        retryable: true,
      },
      status: 504,
    });
  });

  it('I2-FE-T11: sends the frozen multipart field and returns a normalized V2 result', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(analysisV2Mocks.wifi));
    vi.stubGlobal('fetch', fetchMock);
    const file = new File(['fake qr image'], 'wifi.png', { type: 'image/png' });

    const result = await apiClient.analyzeQrV2(file);

    expect(result.payload).toMatchObject({
      type: 'wifi',
      details: { ssid: 'DemoConference', passwordPresent: true },
    });
    expect(result.assessment.riskScore).toBeNull();
    const requestInit = fetchMock.mock.calls[0][1] as RequestInit;
    expect((requestInit.body as FormData).get('file')).toBe(file);
  });
});
