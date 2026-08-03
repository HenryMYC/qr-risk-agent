import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { AnalysisInput, type AnalysisClient } from './AnalysisInput';
import { mockResponses } from '../mocks/apiResponses';
import { ApiClientError } from '../services/apiClient';

function createClient() {
  const client: AnalysisClient = {
    analyzeUrl: vi.fn().mockResolvedValue(mockResponses.low),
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
  it('FE-T02: rejects an empty URL without calling the API client', async () => {
    const user = userEvent.setup();
    const client = createClient();
    render(<AnalysisInput client={client} />);

    await user.click(screen.getByRole('button', { name: 'Analyze URL' }));

    expect(client.analyzeUrl).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveTextContent('Enter a URL before starting the analysis.');
  });

  it('FE-T03: rejects unsupported URL protocols before submission', async () => {
    const user = userEvent.setup();
    const client = createClient();
    render(<AnalysisInput client={client} />);

    await user.type(screen.getByLabelText('Website URL'), 'ftp://example.com');
    await user.click(screen.getByRole('button', { name: 'Analyze URL' }));

    expect(client.analyzeUrl).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveTextContent('http:// or https://');
  });

  it('keeps URL and QR inputs mutually exclusive', async () => {
    const user = userEvent.setup();
    render(<AnalysisInput client={createClient()} />);

    await user.type(screen.getByLabelText('Website URL'), 'https://example.com');
    await user.click(screen.getByRole('button', { name: 'Upload QR image' }));

    expect(screen.queryByLabelText('Website URL')).not.toBeInTheDocument();
    expect(screen.getByLabelText('QR image file')).toBeInTheDocument();
  });

  it('FE-T04: shows a valid file and sends it once through the QR client', async () => {
    const user = userEvent.setup();
    const client = createClient();
    render(<AnalysisInput client={client} />);

    await user.click(screen.getByRole('button', { name: 'Upload QR image' }));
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

    await user.click(screen.getByRole('button', { name: 'Upload QR image' }));
    const file = new File(['pdf'], 'document.pdf', { type: 'application/pdf' });
    fireEvent.change(screen.getByLabelText('QR image file'), { target: { files: [file] } });

    expect(screen.getByRole('alert')).toHaveTextContent('PNG, JPG, or JPEG');
    await user.click(screen.getByRole('button', { name: 'Analyze QR image' }));
    expect(client.analyzeQr).not.toHaveBeenCalled();
  });

  it('rejects a file that exceeds the frontend size limit', async () => {
    const user = userEvent.setup();
    const client = createClient();
    render(<AnalysisInput client={client} />);

    await user.click(screen.getByRole('button', { name: 'Upload QR image' }));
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
      analyzeUrl: vi.fn().mockReturnValue(deferred.promise),
      analyzeQr: vi.fn(),
    };
    render(<AnalysisInput client={client} />);

    await user.type(screen.getByLabelText('Website URL'), 'https://example.com');
    const submitButton = screen.getByRole('button', { name: 'Analyze URL' });
    await user.click(submitButton);

    await waitFor(() => expect(submitButton).toBeDisabled());
    expect(screen.getByRole('button', { name: 'Analyzing...' })).toBeDisabled();
    fireEvent.click(submitButton);
    expect(client.analyzeUrl).toHaveBeenCalledTimes(1);

    deferred.resolve(mockResponses.low);
    await waitFor(() => expect(screen.getByText('Analysis complete. Results are ready to display.')).toBeInTheDocument());
  });

  it('FE-T09: retries a timeout with the original URL', async () => {
    const user = userEvent.setup();
    const client: AnalysisClient = {
      analyzeUrl: vi
        .fn()
        .mockRejectedValueOnce(new ApiClientError(mockResponses.timeout.error, 504))
        .mockResolvedValueOnce(mockResponses.low),
      analyzeQr: vi.fn(),
    };
    render(<AnalysisInput client={client} />);

    await user.type(screen.getByLabelText('Website URL'), 'https://retry.example.com/path');
    await user.click(screen.getByRole('button', { name: 'Analyze URL' }));
    expect(await screen.findByRole('button', { name: 'Retry analysis' })).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('took too long');

    await user.click(screen.getByRole('button', { name: 'Retry analysis' }));
    await waitFor(() => expect(client.analyzeUrl).toHaveBeenCalledTimes(2));
    expect(client.analyzeUrl).toHaveBeenNthCalledWith(2, 'https://retry.example.com/path');
  });

  it('preserves the selected QR file when retrying a timeout', async () => {
    const user = userEvent.setup();
    const client: AnalysisClient = {
      analyzeUrl: vi.fn(),
      analyzeQr: vi
        .fn()
        .mockRejectedValueOnce(new ApiClientError(mockResponses.timeout.error, 504))
        .mockResolvedValueOnce(mockResponses.low),
    };
    render(<AnalysisInput client={client} />);

    await user.click(screen.getByRole('button', { name: 'Upload QR image' }));
    const file = new File(['qr image'], 'retry.png', { type: 'image/png' });
    fireEvent.change(screen.getByLabelText('QR image file'), { target: { files: [file] } });
    await user.click(screen.getByRole('button', { name: 'Analyze QR image' }));
    await screen.findByRole('button', { name: 'Retry analysis' });

    await user.click(screen.getByRole('button', { name: 'Retry analysis' }));
    await waitFor(() => expect(client.analyzeQr).toHaveBeenCalledTimes(2));
    expect(client.analyzeQr).toHaveBeenNthCalledWith(2, file);
    expect(screen.getByText('retry.png')).toBeInTheDocument();
  });
});
