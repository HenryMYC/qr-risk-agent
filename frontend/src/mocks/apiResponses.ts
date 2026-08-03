import type { AnalysisResult, ErrorResponse } from '../types/api';

export const mockResponses = {
  low: {
    success: true,
    analysis_id: 'mock-low-001',
    input_url: 'https://www.monash.edu',
    final_url: 'https://www.monash.edu',
    binary_prediction: 0,
    risk_level: 'low',
    risk_score: 8,
    summary: 'No strong malicious indicators were detected.',
    evidence: [],
    recommendation: 'The link appears low risk. Continue to use normal caution.',
  } satisfies AnalysisResult,
  medium: {
    success: true,
    analysis_id: 'mock-medium-001',
    input_url: 'https://example.com/redirect',
    final_url: 'https://example.com/redirect',
    binary_prediction: null,
    risk_level: 'medium',
    risk_score: 52,
    summary: 'Some indicators require additional caution before opening the link.',
    evidence: [],
    recommendation: 'Review the destination carefully and avoid entering sensitive information.',
  } satisfies AnalysisResult,
  high: {
    success: true,
    analysis_id: 'mock-high-001',
    input_url: 'https://suspicious.example.test/login',
    final_url: 'https://suspicious.example.test/login',
    binary_prediction: 1,
    risk_level: 'high',
    risk_score: 86,
    summary: 'Several suspicious indicators were detected in this URL.',
    evidence: [],
    recommendation: 'Do not open this link or enter personal information.',
  } satisfies AnalysisResult,
  unknown: {
    success: true,
    analysis_id: 'mock-unknown-001',
    input_url: 'https://unavailable.example.test',
    final_url: null,
    binary_prediction: null,
    risk_level: 'unknown',
    risk_score: 50,
    summary: 'The available information was not sufficient to determine the risk reliably.',
    evidence: [],
    recommendation: 'Proceed with caution and do not enter sensitive information unless you can verify the destination.',
  } satisfies AnalysisResult,
  invalidUrl: {
    success: false,
    error: {
      code: 'INVALID_URL',
      message: 'The URL must use http or https.',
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
  unsupportedFileType: {
    success: false,
    error: {
      code: 'UNSUPPORTED_FILE_TYPE',
      message: 'Only PNG and JPEG images are supported.',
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
};

export type MockResponseName = keyof typeof mockResponses;
