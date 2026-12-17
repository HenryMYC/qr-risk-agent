import { describe, expect, it } from 'vitest';
import {
  analysisV2ContextMocks,
  analysisV2Mocks,
} from '../mocks/analysisV2Responses';
import { normalizeAnalysisResponse } from './analysisAdapter';

describe('Iteration 2 analysis response adapter', () => {
  it.each([
    ['web_url', analysisV2Mocks.webUrl],
    ['payment', analysisV2Mocks.payment],
    ['wechat_contact_card', analysisV2Mocks.wechatContactCard],
    ['app_deep_link', analysisV2Mocks.appDeepLink],
    ['plain_text', analysisV2Mocks.plainText],
    ['wifi', analysisV2Mocks.wifi],
    ['unknown', analysisV2Mocks.unknown],
  ] as const)(
    'I2-FE-T01 / CON-T14: normalizes the %s canonical response',
    (payloadType, response) => {
      const viewModel = normalizeAnalysisResponse(response);

      expect(viewModel.payload.type).toBe(payloadType);
      expect(viewModel.analysisId).toBe(response.analysis_id);
      expect(viewModel.payload.displayContent).toBe(response.payload.display_content);
      expect(viewModel.assessment.summary).toBe(response.assessment.summary);
      expect(viewModel.assessment.recommendation).toBe(response.assessment.recommendation);
      expect(viewModel.meta.analysisVersion).toBe('i2-v1');
    },
  );

  it('I2-FE-T02: maps each type-specific details object in one place', () => {
    expect(normalizeAnalysisResponse(analysisV2Mocks.webUrl).payload).toMatchObject({
      type: 'web_url',
      details: {
        normalizedUrl: 'https://www.monash.edu/',
        finalUrl: 'https://www.monash.edu/',
      },
    });
    expect(normalizeAnalysisResponse(analysisV2Mocks.payment).payload).toMatchObject({
      type: 'payment',
      details: { action: 'payment', paymentKind: null },
    });
    expect(normalizeAnalysisResponse(analysisV2Mocks.wechatContactCard).payload).toMatchObject({
      type: 'wechat_contact_card',
      details: { action: 'add_contact' },
    });
    expect(normalizeAnalysisResponse(analysisV2Mocks.appDeepLink).payload).toMatchObject({
      type: 'app_deep_link',
      details: { host: 'product', path: '/123', actionHint: 'open product' },
    });
    expect(normalizeAnalysisResponse(analysisV2Mocks.plainText).payload).toMatchObject({
      type: 'plain_text',
      details: { textLength: 26 },
    });
    expect(normalizeAnalysisResponse(analysisV2Mocks.wifi).payload).toMatchObject({
      type: 'wifi',
      details: {
        ssid: 'DemoConference',
        security: 'WPA',
        hidden: false,
        passwordPresent: true,
      },
    });
    expect(normalizeAnalysisResponse(analysisV2Mocks.unknown).payload).toMatchObject({
      type: 'unknown',
      details: {
        length: 22,
        structureHint: 'unsupported proprietary URI scheme',
      },
    });
  });

  it('I2-FE-T03: preserves nullable non-web risk and prediction values', () => {
    const viewModel = normalizeAnalysisResponse(analysisV2Mocks.payment);

    expect(viewModel.assessment.riskLevel).toBe('unknown');
    expect(viewModel.assessment.riskScore).toBeNull();
    expect(viewModel.assessment.binaryPrediction).toBeNull();
  });

  it('I2-FE-T04: derives context mismatch only from the public API contract', () => {
    const mismatch = normalizeAnalysisResponse(
      analysisV2ContextMocks.monashPaymentMismatch,
    );
    const match = normalizeAnalysisResponse(analysisV2Mocks.webUrl);
    const unavailable = normalizeAnalysisResponse(
      analysisV2ContextMocks.contextUnavailable,
    );

    expect(mismatch.assessment.context).toMatchObject({
      status: 'mismatch',
      imageClaim: 'view enrolment information',
      decodedAction: 'initiate a WeChat payment workflow',
      hasMismatch: true,
    });
    expect(match.assessment.context.hasMismatch).toBe(false);
    expect(unavailable.imageContext.isAvailable).toBe(false);
    expect(unavailable.assessment.context).toMatchObject({
      status: 'not_assessed',
      hasMismatch: false,
    });
  });

  it('I2-FE-T05: normalizes evidence and tool execution tracking separately', () => {
    const viewModel = normalizeAnalysisResponse(
      analysisV2ContextMocks.monashPaymentMismatch,
    );

    expect(viewModel.assessment.evidence).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          code: 'context_payload_mismatch',
          severity: 'high',
        }),
      ]),
    );
    expect(viewModel.toolRuns).toEqual([
      expect.objectContaining({ toolName: 'safe_browsing', status: 'skipped' }),
      expect.objectContaining({ toolName: 'sandbox', status: 'skipped' }),
    ]);
  });
});

describe('Shared payment contract', () => {
  it.each([
    [analysisV2Mocks.payment, 'not_assessed', 'unknown', null],
    [analysisV2ContextMocks.monashPaymentMismatch, 'mismatch', 'high', 85],
    [analysisV2ContextMocks.paymentUnavailable, 'not_assessed', 'unknown', null],
  ] as const)('maps $image_context.extraction_status without inventing a binary verdict',
    (response, status, riskLevel, riskScore) => {
      const result = normalizeAnalysisResponse(response);
      expect(result.payload.type).toBe('payment');
      expect(result.assessment).toMatchObject({
        riskLevel, riskScore, binaryPrediction: null,
        context: { status, hasMismatch: status === 'mismatch' },
      });
    },
  );
});
