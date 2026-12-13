import { describe, expect, it } from 'vitest';
import {
  analysisV2ContextMocks,
  analysisV2ErrorMocks,
  analysisV2Mocks,
} from './analysisV2Responses';

describe('Iteration 2 contract-first Mock responses', () => {
  it('I2-FE-T06: includes exactly the seven frozen payload types', () => {
    const payloadTypes = Object.values(analysisV2Mocks).map(
      (response) => response.payload.payload_type,
    );

    expect(new Set(payloadTypes)).toEqual(
      new Set([
        'web_url',
        'payment',
        'wechat_contact_card',
        'app_deep_link',
        'plain_text',
        'wifi',
        'unknown',
      ]),
    );
    expect(payloadTypes).toHaveLength(7);
  });

  it('I2-FE-T07: supplies every required success wrapper field and array', () => {
    for (const response of Object.values(analysisV2Mocks)) {
      expect(response.success).toBe(true);
      expect(response.analysis_id).toEqual(expect.any(String));
      expect(response.payload.display_content).toEqual(expect.any(String));
      expect(response.image_context.ocr_text).toEqual(expect.any(String));
      expect(response.assessment.evidence).toEqual(expect.any(Array));
      expect(response.tool_runs).toEqual(expect.any(Array));
      expect(response.meta).toMatchObject({
        cache_hit: expect.any(Boolean),
        cache_scope: expect.stringMatching(/^(none|tool_observation|final_result)$/),
        total_duration_ms: expect.any(Number),
        analysis_version: expect.any(String),
      });
    }
  });

  it('I2-FE-T08: keeps non-web scores nullable and Unknown distinct from decode failure', () => {
    for (const response of [
      analysisV2Mocks.payment,
      analysisV2Mocks.wechatContactCard,
      analysisV2Mocks.appDeepLink,
      analysisV2Mocks.plainText,
      analysisV2Mocks.wifi,
      analysisV2Mocks.unknown,
    ]) {
      expect(response.assessment.risk_score).toBeNull();
      expect(response.assessment.binary_prediction).toBeNull();
    }

    expect(analysisV2Mocks.unknown.success).toBe(true);
    expect(analysisV2Mocks.unknown.payload.payload_type).toBe('unknown');
    expect(analysisV2ErrorMocks.qrNotFound).toMatchObject({
      success: false,
      error: { code: 'QR_NOT_FOUND', retryable: false },
    });
  });

  it('I2-FE-T09: provides controlled retryable and non-retryable errors', () => {
    expect(analysisV2ErrorMocks.unsupportedFileType.error.retryable).toBe(false);
    expect(analysisV2ErrorMocks.fileTooLarge.error.retryable).toBe(false);
    expect(analysisV2ErrorMocks.qrNotFound.error.retryable).toBe(false);
    expect(analysisV2ErrorMocks.timeout.error.retryable).toBe(true);
    expect(analysisV2ErrorMocks.unavailable.error.retryable).toBe(true);
  });

  it('I2-FE-T10: exposes only redacted payment, contact and Wi-Fi content', () => {
    const publicFixtures = JSON.stringify({
      payment: analysisV2Mocks.payment,
      contact: analysisV2Mocks.wechatContactCard,
      wifi: analysisV2Mocks.wifi,
      mismatch: analysisV2ContextMocks.monashPaymentMismatch,
    });

    expect(publicFixtures).toContain('[REDACTED]');
    expect(publicFixtures).not.toContain('FakePassword123');
    expect(publicFixtures).not.toContain('FIT5238TESTCONTACT');
    expect(publicFixtures).not.toContain('expected_context_match');
  });
});
