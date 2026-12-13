import type {
  AnalysisResponseV2,
  AnalysisViewModel,
  PayloadView,
  PayloadViewModel,
} from '../types/analysis';

function assertNever(value: never): never {
  throw new Error(`Unsupported payload type: ${JSON.stringify(value)}`);
}

function normalizePayload(payload: PayloadView): PayloadViewModel {
  const common = {
    platform: payload.platform,
    scheme: payload.scheme,
    displayContent: payload.display_content,
    classificationConfidence: payload.classification_confidence,
  };

  switch (payload.payload_type) {
    case 'web_url':
      return {
        ...common,
        type: payload.payload_type,
        details: {
          normalizedUrl: payload.details.normalized_url,
          finalUrl: payload.details.final_url,
        },
      };
    case 'payment':
      return {
        ...common,
        type: payload.payload_type,
        details: {
          action: payload.details.action,
          paymentKind: payload.details.payment_kind,
        },
      };
    case 'wechat_contact_card':
      return {
        ...common,
        type: payload.payload_type,
        details: { action: payload.details.action },
      };
    case 'app_deep_link':
      return {
        ...common,
        type: payload.payload_type,
        details: {
          host: payload.details.host,
          path: payload.details.path,
          actionHint: payload.details.action_hint,
        },
      };
    case 'plain_text':
      return {
        ...common,
        type: payload.payload_type,
        details: { textLength: payload.details.text_length },
      };
    case 'wifi':
      return {
        ...common,
        type: payload.payload_type,
        details: {
          ssid: payload.details.ssid,
          security: payload.details.security,
          hidden: payload.details.hidden,
          passwordPresent: payload.details.password_present,
        },
      };
    case 'unknown':
      return {
        ...common,
        type: payload.payload_type,
        details: {
          length: payload.details.length,
          structureHint: payload.details.structure_hint,
        },
      };
    default:
      return assertNever(payload);
  }
}

export function normalizeAnalysisResponse(response: AnalysisResponseV2): AnalysisViewModel {
  const context = response.assessment.context_assessment;
  const evidence = response.assessment.evidence.map((item) => ({
    source: item.source,
    code: item.code,
    severity: item.severity,
    description: item.description,
  }));
  const hasMismatchEvidence = evidence.some(
    (item) => item.code === 'context_payload_mismatch',
  );

  return {
    analysisId: response.analysis_id,
    payload: normalizePayload(response.payload),
    imageContext: {
      ocrText: response.image_context.ocr_text,
      extractionStatus: response.image_context.extraction_status,
      source: response.image_context.source,
      isAvailable:
        response.image_context.extraction_status === 'success' &&
        response.image_context.ocr_text.trim().length > 0,
    },
    assessment: {
      riskLevel: response.assessment.risk_level,
      riskScore: response.assessment.risk_score,
      binaryPrediction: response.assessment.binary_prediction,
      summary: response.assessment.summary,
      recommendation: response.assessment.recommendation,
      context: {
        status: context.status,
        imageClaim: context.image_claim,
        decodedAction: context.decoded_action,
        reason: context.reason,
        hasMismatch: context.status === 'mismatch' || hasMismatchEvidence,
      },
      evidence,
    },
    toolRuns: response.tool_runs.map((run) => ({
      toolName: run.tool_name,
      status: run.status,
      durationMs: run.duration_ms,
      evidenceCount: run.evidence_count,
      errorCode: run.error_code,
    })),
    meta: {
      cacheHit: response.meta.cache_hit,
      cacheScope: response.meta.cache_scope,
      totalDurationMs: response.meta.total_duration_ms,
      analysisVersion: response.meta.analysis_version,
    },
  };
}
