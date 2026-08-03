import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { AnalysisInput, type AnalysisClient } from './AnalysisInput';
import { mockResponses } from '../mocks/apiResponses';
import { ApiClientError } from '../services/apiClient';

function createClient() {
  const client: AnalysisClient = {
    analyzeQr: vi.fn().mockResolvedValue(mockResponses.low),
  };

  return client;
}

function createDeferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((promiseResolve) => {
    resolve = promiseResolve;
  });

  return { promise, resolve };
}

describe('AnalysisInput', () => {
  it('FE-T03: exposes only the QR upload workflow', () => {
    render(<AnalysisInput client={createClient()} />);

    expect(screen.getByLabelText('QR image file')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Analyze QR image' })).toBeInTheDocument();
    expect(screen.queryByLabelText('Website URL')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Analyze URL' })).not.toBeInTheDocument();
  });

  it('FE-T02: rejects submission without a QR image', async () => {
    const user = userEvent.setup();
    const client = createClient();
    render(<AnalysisInput client={client} />);

    await user.click(screen.getByRole('button', { name: 'Analyze QR image' }));

    expect(client.analyzeQr).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveTextContent('Choose a PNG, JPG, or JPEG QR code image.');
  });

  it('FE-T04: shows a valid file and sends it once through the QR client', async () => {
    const user = userEvent.setup();
    const client = createClient();
    render(<AnalysisInput client={client} />);

    const file = new File(['qr image'], 'sample.png', { type: 'image/png' });
    fireEvent.change(screen.getByLabelText('QR image file'), { target: { files: [file] } });

    expect(screen.getByText('sample.png')).toBeInTheDocument();
    expect(screen.getByText('8 B')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Analyze QR image' }));
    await waitFor(() => expect(client.analyzeQr).toHaveBeenCalledWith(file));
    expect(client.analyzeQr).toHaveBeenCalledTimes(1);
  });

  it('FE-T05: rejects an unsupported file before submission', async () => {
    const user = userEvent.setup();
    const client = createClient();
    render(<AnalysisInput client={client} />);

    const file = new File(['pdf'], 'document.pdf', { type: 'application/pdf' });
    fireEvent.change(screen.getByLabelText('QR image file'), { target: { files: [file] } });

    expect(screen.getByRole('alert')).toHaveTextContent('PNG, JPG, or JPEG');
    await user.click(screen.getByRole('button', { name: 'Analyze QR image' }));
    expect(client.analyzeQr).not.toHaveBeenCalled();
  });

  it('rejects a file that exceeds the frontend size limit', () => {
    const client = createClient();
    render(<AnalysisInput client={client} />);

    const file = new File(['small placeholder'], 'large.png', { type: 'image/png' });
    Object.defineProperty(file, 'size', { value: 5 * 1024 * 1024 + 1 });
    fireEvent.change(screen.getByLabelText('QR image file'), { target: { files: [file] } });

    expect(screen.getByRole('alert')).toHaveTextContent('smaller than 5 MB');
    expect(client.analyzeQr).not.toHaveBeenCalled();
  });

  it('FE-T06: disables submission and prevents duplicate requests while loading', async () => {
    const user = userEvent.setup();
    const deferred = createDeferred<typeof mockResponses.low>();
    const client: AnalysisClient = {
      analyzeQr: vi.fn().mockReturnValue(deferred.promise),
    };
    render(<AnalysisInput client={client} />);

    const file = new File(['qr image'], 'loading.png', { type: 'image/png' });
    fireEvent.change(screen.getByLabelText('QR image file'), { target: { files: [file] } });
    const submitButton = screen.getByRole('button', { name: 'Analyze QR image' });
    await user.click(submitButton);

    await waitFor(() => expect(submitButton).toBeDisabled());
    expect(screen.getByRole('button', { name: 'Analyzing...' })).toBeDisabled();
    fireEvent.click(submitButton);
    expect(client.analyzeQr).toHaveBeenCalledTimes(1);

    deferred.resolve(mockResponses.low);
    await waitFor(() => expect(screen.getByText('Analysis complete. Results are ready to display.')).toBeInTheDocument());
  });

  it('FE-T09: preserves the selected QR file when retrying a timeout', async () => {
    const user = userEvent.setup();
    const client: AnalysisClient = {
      analyzeQr: vi
        .fn()
        .mockRejectedValueOnce(new ApiClientError(mockResponses.timeout.error, 504))
        .mockResolvedValueOnce(mockResponses.low),
    };
    render(<AnalysisInput client={client} />);

    const file = new File(['qr image'], 'retry.png', { type: 'image/png' });
    fireEvent.change(screen.getByLabelText('QR image file'), { target: { files: [file] } });
    await user.click(screen.getByRole('button', { name: 'Analyze QR image' }));
    expect(await screen.findByRole('button', { name: 'Retry analysis' })).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('took too long');

    await user.click(screen.getByRole('button', { name: 'Retry analysis' }));
    await waitFor(() => expect(client.analyzeQr).toHaveBeenCalledTimes(2));
    expect(client.analyzeQr).toHaveBeenNthCalledWith(2, file);
    expect(screen.getByText('retry.png')).toBeInTheDocument();
  });
});
