export const ACCEPTED_QR_MIME_TYPES = ['image/png', 'image/jpeg'] as const;
export const DEFAULT_MAX_UPLOAD_BYTES = 5 * 1024 * 1024;

export type InputValidationCode =
  | 'INVALID_URL'
  | 'UNSUPPORTED_FILE_TYPE'
  | 'FILE_TOO_LARGE';

export interface InputValidationResult {
  valid: boolean;
  code?: InputValidationCode;
  message?: string;
}

export interface UploadCandidate {
  type: string;
  size: number;
}

export function validateUrlInput(value: string): InputValidationResult {
  const trimmedValue = value.trim();

  if (!trimmedValue) {
    return {
      valid: false,
      code: 'INVALID_URL',
      message: 'Enter a URL before starting the analysis.',
    };
  }

  try {
    const parsedUrl = new URL(trimmedValue);
    if (!['http:', 'https:'].includes(parsedUrl.protocol) || !parsedUrl.hostname) {
      throw new Error('Unsupported URL');
    }
  } catch {
    return {
      valid: false,
      code: 'INVALID_URL',
      message: 'Enter a valid http:// or https:// URL.',
    };
  }

  return { valid: true };
}

export function validateQrFile(
  file: UploadCandidate | null,
  maxBytes = DEFAULT_MAX_UPLOAD_BYTES,
): InputValidationResult {
  if (!file || !ACCEPTED_QR_MIME_TYPES.includes(file.type as (typeof ACCEPTED_QR_MIME_TYPES)[number])) {
    return {
      valid: false,
      code: 'UNSUPPORTED_FILE_TYPE',
      message: 'Choose a PNG, JPG, or JPEG QR code image.',
    };
  }

  if (file.size > maxBytes) {
    return {
      valid: false,
      code: 'FILE_TOO_LARGE',
      message: 'The image is too large. Choose an image smaller than 5 MB.',
    };
  }

  return { valid: true };
}
