import { describe, expect, it } from 'vitest';
import {
  DEFAULT_MAX_UPLOAD_BYTES,
  validateQrFile,
  validateUrlInput,
} from './inputValidation';

describe('frontend input validation foundation', () => {
  it('FE-T02: rejects an empty URL without creating a request', () => {
    expect(validateUrlInput('')).toEqual({
      valid: false,
      code: 'INVALID_URL',
      message: 'Enter a URL before starting the analysis.',
    });
  });

  it('FE-T03: rejects unsupported URL protocols', () => {
    const result = validateUrlInput('ftp://example.com');

    expect(result.valid).toBe(false);
    expect(result.code).toBe('INVALID_URL');
  });

  it('accepts a valid http or https URL', () => {
    expect(validateUrlInput(' https://example.com/path?q=1 ')).toEqual({ valid: true });
  });

  it('FE-T05: rejects files outside the PNG/JPEG allowlist', () => {
    const result = validateQrFile({ type: 'application/pdf', size: 100 });

    expect(result.valid).toBe(false);
    expect(result.code).toBe('UNSUPPORTED_FILE_TYPE');
  });

  it('rejects files larger than the configured limit', () => {
    const result = validateQrFile({ type: 'image/png', size: DEFAULT_MAX_UPLOAD_BYTES + 1 });

    expect(result.valid).toBe(false);
    expect(result.code).toBe('FILE_TOO_LARGE');
  });

  it('accepts PNG and JPEG files within the configured limit', () => {
    expect(validateQrFile({ type: 'image/png', size: 1024 })).toEqual({ valid: true });
    expect(validateQrFile({ type: 'image/jpeg', size: 1024 })).toEqual({ valid: true });
  });
});
