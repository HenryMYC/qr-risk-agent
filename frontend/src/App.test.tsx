import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import App from './App';
import { mockResponses } from './mocks/apiResponses';
import type { AnalysisClient } from './components/AnalysisInput';

function createClient(): AnalysisClient {
  return {
    analyzeQr: vi.fn().mockResolvedValue(mockResponses.low),
  };
}

describe('App analysis workflow', () => {
  it('FE-T01: displays all required fields after a successful QR analysis', async () => {
    const user = userEvent.setup();
    const client = createClient();
    render(<App client={client} />);

    const file = new File(['qr image'], 'sample.png', { type: 'image/png' });
    fireEvent.change(screen.getByLabelText('QR image file'), { target: { files: [file] } });
    await user.click(screen.getByRole('button', { name: 'Analyze QR image' }));

    await waitFor(() => expect(screen.getByRole('region', { name: 'Destination assessment' })).toBeInTheDocument());
    expect(screen.getAllByText(mockResponses.low.input_url)).toHaveLength(2);
    expect(screen.getAllByText(mockResponses.low.final_url as string)).toHaveLength(2);
    expect(screen.getByText('No malicious indicators detected')).toBeInTheDocument();
    expect(screen.getByText('Low risk')).toBeInTheDocument();
    expect(screen.getByText(String(mockResponses.low.risk_score))).toBeInTheDocument();
    expect(screen.getByText(mockResponses.low.summary)).toBeInTheDocument();
    expect(screen.getByText(mockResponses.low.recommendation)).toBeInTheDocument();
    expect(client.analyzeQr).toHaveBeenCalledWith(file);
  });
});
