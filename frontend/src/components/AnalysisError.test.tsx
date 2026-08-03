import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { mockResponses } from '../mocks/apiResponses';
import { getUserFacingErrorMessage } from '../services/errorPresentation';
import { AnalysisError } from './AnalysisError';

describe('AnalysisError', () => {
  it('FE-T09: maps an Agent timeout to a readable retryable message', () => {
    const onRetry = vi.fn();
    render(<AnalysisError error={mockResponses.timeout.error} onRetry={onRetry} />);

    expect(screen.getByRole('alert')).toHaveTextContent(getUserFacingErrorMessage('AGENT_TIMEOUT'));
    expect(screen.getByRole('alert')).not.toHaveTextContent(mockResponses.timeout.error.message);
    fireEvent.click(screen.getByRole('button', { name: 'Retry analysis' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('does not offer Retry for a non-retryable QR error', () => {
    render(<AnalysisError error={mockResponses.qrNotFound.error} onRetry={vi.fn()} />);

    expect(screen.getByRole('alert')).toHaveTextContent(getUserFacingErrorMessage('QR_NOT_FOUND'));
    expect(screen.queryByRole('button', { name: 'Retry analysis' })).not.toBeInTheDocument();
  });
});
