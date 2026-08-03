import { describe, expect, it } from 'vitest';
import {
  DEFAULT_MAX_UPLOAD_BYTES,
  validateQrFile,
} from './inputValidation';

describe('frontend input validation foundation', () => {
  it('FE-T02: rejects a missing QR image', () => {
    expect(validateQrFile(null)).toEqual({
      valid: false,
      code: 'UNSUPPORTED_FILE_TYPE',
      message: 'Choose a PNG, JPG, or JPEG QR code image.',
    });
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
