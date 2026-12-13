import type { BinaryPrediction, ErrorResponse, RiskLevel } from './api';

export type PayloadType =
  | 'web_url'
  | 'payment'
  | 'wechat_contact_card'
  | 'app_deep_link'
  | 'plain_text'
  | 'wifi'
  | 'unknown';

export type ClassificationConfidence = 'high' | 'medium' | 'low';
export type ContextExtractionStatus = 'success' | 'empty' | 'unavailable';
export type ContextSource = 'ocr' | 'mock' | 'none';
export type ContextAssessmentStatus = 'match' | 'mismatch' | 'not_assessed';
export type EvidenceSeverity = 'info' | 'low' | 'medium' | 'high' | 'unknown';
export type ToolRunStatus = 'success' | 'timeout' | 'failed' | 'skipped' | 'unavailable';
export type CacheScope = 'none' | 'tool_observation' | 'final_result';

export interface WebUrlDetails {
  normalized_url: string;
  final_url: string | null;
}

export interface PaymentDetails {
  action: 'payment';
  payment_kind: string | null;
}

export interface WechatContactCardDetails {
  action: 'add_contact';
}

export interface AppDeepLinkDetails {
  host: string | null;
  path: string | null;
  action_hint: string | null;
}

export interface PlainTextDetails {
  text_length: number;
}

export interface WifiDetails {
  ssid: string | null;
  security: string | null;
  hidden: boolean | null;
  password_present: boolean;
}

export interface UnknownDetails {
  length: number;
  structure_hint: string | null;
}

interface PayloadViewBase<TType extends PayloadType, TDetails> {
  payload_type: TType;
  platform: string | null;
  scheme: string | null;
  display_content: string;
  classification_confidence: ClassificationConfidence;
  details: TDetails;
}

export type PayloadView =
  | PayloadViewBase<'web_url', WebUrlDetails>
  | PayloadViewBase<'payment', PaymentDetails>
  | PayloadViewBase<'wechat_contact_card', WechatContactCardDetails>
  | PayloadViewBase<'app_deep_link', AppDeepLinkDetails>
  | PayloadViewBase<'plain_text', PlainTextDetails>
  | PayloadViewBase<'wifi', WifiDetails>
  | PayloadViewBase<'unknown', UnknownDetails>;

export interface ImageContext {
  ocr_text: string;
  extraction_status: ContextExtractionStatus;
  source: ContextSource;
}

export interface ContextAssessment {
  status: ContextAssessmentStatus;
  image_claim: string | null;
  decoded_action: string;
  reason: string | null;
}

export interface EvidenceItem {
  source: string;
  code: string;
  severity: EvidenceSeverity;
  description: string;
}

export interface Assessment {
  risk_level: RiskLevel;
  risk_score: number | null;
  binary_prediction: BinaryPrediction;
  summary: string;
  recommendation: string;
  context_assessment: ContextAssessment;
  evidence: EvidenceItem[];
}

export interface ToolRun {
  tool_name: string;
  status: ToolRunStatus;
  duration_ms: number;
  evidence_count: number;
  error_code: string | null;
}

export interface AnalysisMeta {
  cache_hit: boolean;
  cache_scope: CacheScope;
  total_duration_ms: number;
  analysis_version: string;
}

export interface AnalysisResponseV2 {
  success: true;
  analysis_id: string;
  payload: PayloadView;
  image_context: ImageContext;
  assessment: Assessment;
  tool_runs: ToolRun[];
  meta: AnalysisMeta;
}

export type AnalysisApiResponseV2 = AnalysisResponseV2 | ErrorResponse;

export interface WebUrlViewDetails {
  normalizedUrl: string;
  finalUrl: string | null;
}

export interface PaymentViewDetails {
  action: 'payment';
  paymentKind: string | null;
}

export interface WechatContactCardViewDetails {
  action: 'add_contact';
}

export interface AppDeepLinkViewDetails {
  host: string | null;
  path: string | null;
  actionHint: string | null;
}

export interface PlainTextViewDetails {
  textLength: number;
}

export interface WifiViewDetails {
  ssid: string | null;
  security: string | null;
  hidden: boolean | null;
  passwordPresent: boolean;
}

export interface UnknownViewDetails {
  length: number;
  structureHint: string | null;
}

interface PayloadViewModelBase<TType extends PayloadType, TDetails> {
  type: TType;
  platform: string | null;
  scheme: string | null;
  displayContent: string;
  classificationConfidence: ClassificationConfidence;
  details: TDetails;
}

export type PayloadViewModel =
  | PayloadViewModelBase<'web_url', WebUrlViewDetails>
  | PayloadViewModelBase<'payment', PaymentViewDetails>
  | PayloadViewModelBase<'wechat_contact_card', WechatContactCardViewDetails>
  | PayloadViewModelBase<'app_deep_link', AppDeepLinkViewDetails>
  | PayloadViewModelBase<'plain_text', PlainTextViewDetails>
  | PayloadViewModelBase<'wifi', WifiViewDetails>
  | PayloadViewModelBase<'unknown', UnknownViewDetails>;

export interface AnalysisViewModel {
  analysisId: string;
  payload: PayloadViewModel;
  imageContext: {
    ocrText: string;
    extractionStatus: ContextExtractionStatus;
    source: ContextSource;
    isAvailable: boolean;
  };
  assessment: {
    riskLevel: RiskLevel;
    riskScore: number | null;
    binaryPrediction: BinaryPrediction;
    summary: string;
    recommendation: string;
    context: {
      status: ContextAssessmentStatus;
      imageClaim: string | null;
      decodedAction: string;
      reason: string | null;
      hasMismatch: boolean;
    };
    evidence: Array<{
      source: string;
      code: string;
      severity: EvidenceSeverity;
      description: string;
    }>;
  };
  toolRuns: Array<{
    toolName: string;
    status: ToolRunStatus;
    durationMs: number;
    evidenceCount: number;
    errorCode: string | null;
  }>;
  meta: {
    cacheHit: boolean;
    cacheScope: CacheScope;
    totalDurationMs: number;
    analysisVersion: string;
  };
}
