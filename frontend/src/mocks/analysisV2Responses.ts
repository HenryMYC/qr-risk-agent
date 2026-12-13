import type {
  AnalysisMeta,
  AnalysisResponseV2,
  Assessment,
  ImageContext,
  PayloadView,
  ToolRun,
} from '../types/analysis';
import type { ErrorResponse } from '../types/api';

const EMPTY_CONTEXT = {
  ocr_text: '',
  extraction_status: 'empty',
  source: 'ocr',
} satisfies ImageContext;

const DEFAULT_META = {
  cache_hit: false,
  cache_scope: 'none',
  total_duration_ms: 120,
  analysis_version: 'i2-v1',
} satisfies AnalysisMeta;

interface ResponseOptions {
  imageContext?: ImageContext;
  toolRuns?: ToolRun[];
  meta?: AnalysisMeta;
}

function createResponse<const TPayload extends PayloadView>(
  analysisId: string,
  payload: TPayload,
  assessment: Assessment,
  options: ResponseOptions = {},
): AnalysisResponseV2 & { payload: TPayload } {
  return {
    success: true,
    analysis_id: analysisId,
    payload,
    image_context: options.imageContext ?? EMPTY_CONTEXT,
    assessment,
    tool_runs: options.toolRuns ?? [],
    meta: options.meta ?? DEFAULT_META,
  };
}

export const analysisV2Mocks = {
  webUrl: createResponse(
    '00000000-0000-4000-8000-000000000001',
    {
      payload_type: 'web_url',
      platform: 'generic',
      scheme: 'https',
      display_content: 'https://www.monash.edu/',
      classification_confidence: 'high',
      details: {
        normalized_url: 'https://www.monash.edu/',
        final_url: 'https://www.monash.edu/',
      },
    },
    {
      risk_level: 'low',
      risk_score: 8,
      binary_prediction: 0,
      summary: 'No strong malicious indicators were detected.',
      recommendation:
        'Continue with normal caution and verify the domain before entering sensitive information.',
      context_assessment: {
        status: 'match',
        image_claim: 'visit the official Monash website',
        decoded_action: 'open https://www.monash.edu/',
        reason: 'The image claim and decoded web destination are consistent.',
      },
      evidence: [],
    },
    {
      imageContext: {
        ocr_text: 'Monash University - Visit our website',
        extraction_status: 'success',
        source: 'ocr',
      },
      toolRuns: [
        {
          tool_name: 'inspect_url_structure',
          status: 'success',
          duration_ms: 8,
          evidence_count: 0,
          error_code: null,
        },
      ],
    },
  ),

  payment: createResponse(
    '00000000-0000-4000-8000-000000000002',
    {
      payload_type: 'payment',
      platform: 'wechat',
      scheme: 'weixin',
      display_content: 'weixin://wxpay/[REDACTED]',
      classification_confidence: 'high',
      details: {
        action: 'payment',
        payment_kind: null,
      },
    },
    {
      risk_level: 'unknown',
      risk_score: null,
      binary_prediction: null,
      summary: 'A WeChat payment workflow was detected.',
      recommendation: 'Verify the recipient and amount inside the official app before proceeding.',
      context_assessment: {
        status: 'not_assessed',
        image_claim: null,
        decoded_action: 'initiate a WeChat payment workflow',
        reason: null,
      },
      evidence: [
        {
          source: 'qr_payload',
          code: 'payment_qr_detected',
          severity: 'info',
          description: 'The decoded QR payload represents a payment workflow.',
        },
      ],
    },
  ),

  wechatContactCard: createResponse(
    '00000000-0000-4000-8000-000000000003',
    {
      payload_type: 'wechat_contact_card',
      platform: 'wechat',
      scheme: 'https',
      display_content: 'https://u.wechat.com/[REDACTED]',
      classification_confidence: 'high',
      details: { action: 'add_contact' },
    },
    {
      risk_level: 'unknown',
      risk_score: null,
      binary_prediction: null,
      summary: 'A WeChat contact or social action was detected.',
      recommendation:
        'Verify the person or organisation through an independent channel before sharing information or making payments.',
      context_assessment: {
        status: 'not_assessed',
        image_claim: null,
        decoded_action: 'open a WeChat contact or add-contact workflow',
        reason: null,
      },
      evidence: [],
    },
  ),

  appDeepLink: createResponse(
    '00000000-0000-4000-8000-000000000004',
    {
      payload_type: 'app_deep_link',
      platform: 'demoapp',
      scheme: 'demoapp',
      display_content: 'demoapp://product/123',
      classification_confidence: 'high',
      details: {
        host: 'product',
        path: '/123',
        action_hint: 'open product',
      },
    },
    {
      risk_level: 'unknown',
      risk_score: null,
      binary_prediction: null,
      summary: 'An application deep link was detected.',
      recommendation:
        'Only continue if you trust the source and recognise the intended application action.',
      context_assessment: {
        status: 'not_assessed',
        image_claim: null,
        decoded_action: 'open a specific location in an application',
        reason: null,
      },
      evidence: [],
    },
  ),

  plainText: createResponse(
    '00000000-0000-4000-8000-000000000005',
    {
      payload_type: 'plain_text',
      platform: null,
      scheme: null,
      display_content: 'FIT5238 Workshop - Room H7',
      classification_confidence: 'high',
      details: { text_length: 26 },
    },
    {
      risk_level: 'unknown',
      risk_score: null,
      binary_prediction: null,
      summary: 'The QR contains plain text and does not directly launch an external action.',
      recommendation:
        'Read the content carefully; treat urgent requests for credentials or payment with caution.',
      context_assessment: {
        status: 'not_assessed',
        image_claim: null,
        decoded_action: 'display plain text',
        reason: null,
      },
      evidence: [],
    },
  ),

  wifi: createResponse(
    '00000000-0000-4000-8000-000000000006',
    {
      payload_type: 'wifi',
      platform: 'generic',
      scheme: 'WIFI',
      display_content: 'WIFI:T:WPA;S:DemoConference;P:[REDACTED];;',
      classification_confidence: 'high',
      details: {
        ssid: 'DemoConference',
        security: 'WPA',
        hidden: false,
        password_present: true,
      },
    },
    {
      risk_level: 'unknown',
      risk_score: null,
      binary_prediction: null,
      summary: 'A Wi-Fi configuration QR code was detected.',
      recommendation: 'Confirm the SSID and network source before connecting.',
      context_assessment: {
        status: 'match',
        image_claim: 'connect to conference Wi-Fi',
        decoded_action: 'configure Wi-Fi network DemoConference',
        reason: 'The visible instruction and decoded Wi-Fi action are consistent.',
      },
      evidence: [],
    },
    {
      imageContext: {
        ocr_text: 'Conference Wi-Fi - Scan to connect',
        extraction_status: 'success',
        source: 'ocr',
      },
    },
  ),

  unknown: createResponse(
    '00000000-0000-4000-8000-000000000007',
    {
      payload_type: 'unknown',
      platform: null,
      scheme: 'xyzcorp-v7',
      display_content: 'xyzcorp-v7://A9283/B72',
      classification_confidence: 'high',
      details: {
        length: 22,
        structure_hint: 'unsupported proprietary URI scheme',
      },
    },
    {
      risk_level: 'unknown',
      risk_score: null,
      binary_prediction: null,
      summary: 'The QR code was decoded, but its content type could not be reliably supported.',
      recommendation:
        'Do not execute or open the content unless you trust the source and understand the intended action.',
      context_assessment: {
        status: 'not_assessed',
        image_claim: null,
        decoded_action: 'unknown or proprietary action',
        reason: null,
      },
      evidence: [
        {
          source: 'qr_payload',
          code: 'unsupported_payload',
          severity: 'unknown',
          description: 'The decoded content uses an unsupported proprietary structure.',
        },
      ],
    },
  ),
} as const;

export const analysisV2ContextMocks = {
  monashPaymentMismatch: createResponse(
    '00000000-0000-4000-8000-000000000008',
    {
      payload_type: 'payment',
      platform: 'wechat',
      scheme: 'weixin',
      display_content: 'weixin://wxpay/[REDACTED]',
      classification_confidence: 'high',
      details: {
        action: 'payment',
        payment_kind: null,
      },
    },
    {
      risk_level: 'high',
      risk_score: 85,
      binary_prediction: null,
      summary:
        'The QR code initiates a payment workflow that does not match the enrolment-information claim in the surrounding image.',
      recommendation: 'Do not proceed with the payment. Verify the service through an official Monash channel.',
      context_assessment: {
        status: 'mismatch',
        image_claim: 'view enrolment information',
        decoded_action: 'initiate a WeChat payment workflow',
        reason:
          'The visible instruction presents an information or enrolment action, while the decoded QR initiates payment.',
      },
      evidence: [
        {
          source: 'image_context',
          code: 'context_payload_mismatch',
          severity: 'high',
          description:
            'The surrounding image presents the QR code as enrolment information, but the decoded payload initiates a payment workflow.',
        },
        {
          source: 'qr_payload',
          code: 'payment_qr_detected',
          severity: 'info',
          description: 'A payment workflow was detected in the QR payload.',
        },
      ],
    },
    {
      imageContext: {
        ocr_text: 'Monash University - Scan to view your enrolment information',
        extraction_status: 'success',
        source: 'ocr',
      },
      toolRuns: [
        {
          tool_name: 'safe_browsing',
          status: 'skipped',
          duration_ms: 0,
          evidence_count: 0,
          error_code: null,
        },
        {
          tool_name: 'sandbox',
          status: 'skipped',
          duration_ms: 0,
          evidence_count: 0,
          error_code: null,
        },
      ],
    },
  ),

  contextUnavailable: createResponse(
    '00000000-0000-4000-8000-000000000009',
    analysisV2Mocks.plainText.payload,
    analysisV2Mocks.plainText.assessment,
    {
      imageContext: {
        ocr_text: '',
        extraction_status: 'unavailable',
        source: 'none',
      },
    },
  ),
} as const;

export const analysisV2ErrorMocks = {
  unsupportedFileType: {
    success: false,
    error: {
      code: 'UNSUPPORTED_FILE_TYPE',
      message: 'Only PNG and JPEG images are supported.',
      retryable: false,
    },
  } satisfies ErrorResponse,
  fileTooLarge: {
    success: false,
    error: {
      code: 'FILE_TOO_LARGE',
      message: 'The selected image is larger than 5 MB.',
      retryable: false,
    },
  } satisfies ErrorResponse,
  qrNotFound: {
    success: false,
    error: {
      code: 'QR_NOT_FOUND',
      message: 'No readable QR code was found in the image.',
      retryable: false,
    },
  } satisfies ErrorResponse,
  timeout: {
    success: false,
    error: {
      code: 'AGENT_TIMEOUT',
      message: 'The analysis service did not respond in time.',
      retryable: true,
    },
  } satisfies ErrorResponse,
  unavailable: {
    success: false,
    error: {
      code: 'AGENT_UNAVAILABLE',
      message: 'The analysis service is temporarily unavailable.',
      retryable: true,
    },
  } satisfies ErrorResponse,
} as const;

export type AnalysisV2MockName = keyof typeof analysisV2Mocks;
