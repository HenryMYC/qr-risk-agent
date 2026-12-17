import type { BinaryPrediction, RiskLevel } from './api';
import type { components } from './qr.generated';

// Transport types come from FastAPI. The camelCase UI models below stay local.
type Schemas = components['schemas'];
export type PayloadView = Schemas['PayloadView'];
export type PayloadType = PayloadView['payload_type'];
export type ContextExtractionStatus = Schemas['ExtractionStatus'];
export type ContextSource = Schemas['ImageContextSource'];
export type ClassificationConfidence = Schemas['ClassificationConfidence'];
export type ContextAssessmentStatus = Schemas['ContextAssessmentStatus'];
export type EvidenceSeverity = Schemas['EvidenceSeverity'];
export type ToolRunStatus = Schemas['ToolRunStatus'];
export type CacheScope = Schemas['CacheScope'];
export type WebUrlDetails = Schemas['WebUrlDetails'];
export type PaymentDetails = Schemas['PaymentDetails'];
export type WechatContactCardDetails = Schemas['WechatContactCardDetails'];
export type AppDeepLinkDetails = Schemas['AppDeepLinkDetails'];
export type PlainTextDetails = Schemas['PlainTextDetails'];
export type WifiDetails = Schemas['WifiDetails'];
export type UnknownDetails = Schemas['UnknownDetails'];
export type ImageContext = Schemas['ImageContext'];
export type ContextAssessment = Schemas['ContextAssessment'];
export type EvidenceItem = Schemas['EvidenceItem'];
export type Assessment = Schemas['Assessment'];
export type ToolRun = Schemas['ToolRun'];
export type AnalysisMeta = Schemas['AnalysisMeta'];
export type AnalysisResponseV2 = Schemas['AnalysisResponseV2'];
export type AnalysisApiResponseV2 = AnalysisResponseV2 | Schemas['ErrorResponseV2'];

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
