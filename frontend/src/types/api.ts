export type RiskLevel = 'low' | 'medium' | 'high' | 'unknown';

export type BinaryPrediction = 0 | 1 | null;

export type ErrorCode =
  | 'INVALID_URL'
  | 'UNSUPPORTED_FILE_TYPE'
  | 'FILE_TOO_LARGE'
  | 'QR_NOT_FOUND'
  | 'AGENT_TIMEOUT'
  | 'AGENT_INVALID_OUTPUT'
  | 'AGENT_UNAVAILABLE'
  | 'INTERNAL_ERROR';

export interface AnalyzeUrlRequest {
  url: string;
  source: 'manual_input';
}

export interface AnalysisResult {
  success: true;
  analysis_id: string;
  input_url: string;
  final_url: string | null;
  binary_prediction: BinaryPrediction;
  risk_level: RiskLevel;
  risk_score: number;
  summary: string;
  evidence: Array<Record<string, unknown>>;
  recommendation: string;
}

export interface ErrorDetail {
  code: ErrorCode;
  message: string;
  retryable: boolean;
}

export interface ErrorResponse {
  success: false;
  error: ErrorDetail;
}

export interface HealthResponse {
  status: 'ok';
  agent_mode: 'mock' | 'real';
}
