import { ApiClientError } from './apiClient';
import type { ErrorCode, ErrorDetail } from '../types/api';

const USER_FACING_MESSAGES: Record<ErrorCode, string> = {
  INVALID_URL: 'The URL could not be analysed. Use a valid http:// or https:// URL.',
  UNSUPPORTED_FILE_TYPE: 'This file type is not supported. Choose a PNG, JPG, or JPEG QR image.',
  FILE_TOO_LARGE: 'This image is too large. Choose an image smaller than 5 MB.',
  QR_NOT_FOUND: 'No QR code was found in this image. Choose a clearer QR image.',
  AGENT_TIMEOUT: 'The analysis took too long to complete. Please try again.',
  AGENT_INVALID_OUTPUT: 'The analysis returned an incomplete result. Please try again.',
  AGENT_UNAVAILABLE: 'The analysis service is temporarily unavailable. Please try again later.',
  INTERNAL_ERROR: 'The analysis could not be completed. Please try again.',
};

export function getUserFacingErrorMessage(code: ErrorCode): string {
  return USER_FACING_MESSAGES[code];
}

export function toErrorDetail(error: unknown): ErrorDetail {
  if (error instanceof ApiClientError) return error.detail;

  return {
    code: 'INTERNAL_ERROR',
    message: USER_FACING_MESSAGES.INTERNAL_ERROR,
    retryable: false,
  };
}
