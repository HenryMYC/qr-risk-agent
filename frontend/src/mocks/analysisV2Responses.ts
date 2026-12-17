import examples from '../../../contracts/examples.json';
import type { AnalysisResponseV2 } from '../types/analysis';
import type { ErrorResponse } from '../types/api';

// JSON imports widen literal strings. The backend parses and round-trips every
// example with the production models in test_shared_contract.py.
export const analysisV2Mocks = examples.payloads as Record<
  keyof typeof examples.payloads,
  AnalysisResponseV2
>;
export const analysisV2ContextMocks = examples.context as Record<
  keyof typeof examples.context,
  AnalysisResponseV2
>;
export const analysisV2ErrorMocks = examples.errors as Record<
  keyof typeof examples.errors,
  ErrorResponse
>;

export type AnalysisV2MockName = keyof typeof analysisV2Mocks;
