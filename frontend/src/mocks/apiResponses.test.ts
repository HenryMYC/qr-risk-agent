import { describe, expect, it } from 'vitest';
import { mockResponses } from './apiResponses';

describe('frontend Mock API responses', () => {
  it('contains the four required risk states with the frozen success fields', () => {
    for (const response of [
      mockResponses.low,
      mockResponses.medium,
      mockResponses.high,
      mockResponses.unknown,
    ]) {
      expect(response.success).toBe(true);
      expect(response.analysis_id).toEqual(expect.any(String));
      expect(response.input_url).toEqual(expect.any(String));
      expect(['low', 'medium', 'high', 'unknown']).toContain(response.risk_level);
      expect(response.risk_score).toBeGreaterThanOrEqual(0);
      expect(response.risk_score).toBeLessThanOrEqual(100);
      expect(response.summary).toEqual(expect.any(String));
      expect(response.evidence).toEqual(expect.any(Array));
      expect(response.recommendation).toEqual(expect.any(String));
    }
  });

  it('keeps Unknown distinct from a benign prediction', () => {
    expect(mockResponses.unknown.risk_level).toBe('unknown');
    expect(mockResponses.unknown.binary_prediction).toBeNull();
  });

  it('contains the required structured error scenarios', () => {
    expect(mockResponses.invalidUrl.error.code).toBe('INVALID_URL');
    expect(mockResponses.qrNotFound.error.code).toBe('QR_NOT_FOUND');
    expect(mockResponses.unsupportedFileType.error.code).toBe('UNSUPPORTED_FILE_TYPE');
    expect(mockResponses.timeout.error.code).toBe('AGENT_TIMEOUT');
    expect(mockResponses.timeout.error.retryable).toBe(true);
  });
});
