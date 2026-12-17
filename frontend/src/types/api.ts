import type { components } from './qr.generated';

type Schemas = components['schemas'];
export type RiskLevel = Schemas['RiskLevel'];
export type BinaryPrediction = Schemas['Assessment']['binary_prediction'];
export type ErrorDetail = Schemas['ErrorDetailV2'];
export type ErrorCode = ErrorDetail['code'];
export type ErrorResponse = Schemas['ErrorResponseV2'];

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

export interface HealthResponse {
  status: 'ok';
  agent_mode: 'mock' | 'real';
}
