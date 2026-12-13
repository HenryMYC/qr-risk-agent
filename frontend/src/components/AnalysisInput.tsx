import { useRef, useState } from 'react';
import { FileCheck2, FileImage, LoaderCircle, Upload, X } from 'lucide-react';
import { apiClient } from '../services/apiClient';
import { toErrorDetail } from '../services/errorPresentation';
import { validateQrFile } from '../services/inputValidation';
import type { AnalysisResult, ErrorDetail } from '../types/api';
import type { AnalysisViewModel } from '../types/analysis';
import { AnalysisError } from './AnalysisError';

type SubmissionState = 'idle' | 'loading' | 'success' | 'error';

export interface AnalysisClient {
  analyzeQr(file: File): Promise<AnalysisResult | AnalysisViewModel>;
}

interface AnalysisInputProps {
  client?: AnalysisClient;
  onAnalysisAttempt?: () => void;
  onSuccess?: (result: AnalysisResult | AnalysisViewModel) => void;
  onError?: (error: unknown) => void;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function AnalysisInput({
  client = apiClient,
  onAnalysisAttempt,
  onSuccess,
  onError,
}: AnalysisInputProps) {
  const [file, setFile] = useState<File | null>(null);
  const [feedback, setFeedback] = useState('');
  const [errorDetail, setErrorDetail] = useState<ErrorDetail | null>(null);
  const [state, setState] = useState<SubmissionState>('idle');
  const requestInFlight = useRef(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const isLoading = state === 'loading';

  function resetFeedback() {
    if (!isLoading) setState('idle');
    setFeedback('');
    setErrorDetail(null);
  }

  function clearSelectedFile() {
    setFile(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  }

  function handleFileChange(nextFile: File | null) {
    resetFeedback();
    if (!nextFile) {
      clearSelectedFile();
      return;
    }

    const validation = validateQrFile(nextFile);
    if (!validation.valid) {
      clearSelectedFile();
      setFeedback(validation.message ?? 'Choose a supported QR image.');
      setState('error');
      return;
    }

    setFile(nextFile);
  }

  async function submitCurrentInput() {
    if (requestInFlight.current) return;

    setFeedback('');
    setErrorDetail(null);
    setState('idle');
    onAnalysisAttempt?.();

    const validation = validateQrFile(file);
    if (!validation.valid) {
      setFeedback(validation.message ?? 'Choose a supported QR image.');
      setState('error');
      return;
    }

    requestInFlight.current = true;
    setState('loading');

    try {
      const result = await client.analyzeQr(file as File);

      setState('success');
      setFeedback('Analysis complete. Results are ready to display.');
      onSuccess?.(result);
    } catch (error) {
      const detail = toErrorDetail(error);
      setState('error');
      setErrorDetail(detail);
      onError?.(error);
    } finally {
      requestInFlight.current = false;
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await submitCurrentInput();
  }

  return (
    <section className="analysis-workspace" aria-labelledby="analysis-heading">
      <div className="workspace-heading">
        <p className="section-label">QR code check</p>
        <h2 id="analysis-heading">Upload a QR code to analyze</h2>
      </div>

      <form className="analysis-form" onSubmit={handleSubmit} noValidate>
        <div className="field-group">
          <span className="field-label">QR image</span>
          <label className="file-picker" htmlFor="qr-file">
            <Upload size={21} aria-hidden="true" />
            <span>
              <strong>Choose an image</strong>
              <small>PNG, JPG or JPEG up to 5 MB</small>
            </span>
          </label>
          <input
            ref={fileInputRef}
            id="qr-file"
            className="file-input"
            type="file"
            aria-label="QR image file"
            accept=".png,.jpg,.jpeg,image/png,image/jpeg"
            onChange={(event) => handleFileChange(event.target.files?.[0] ?? null)}
          />
          {file ? (
            <div className="file-meta">
              <span className="file-details">
                <FileCheck2 size={17} aria-hidden="true" />
                <span>
                  <strong>{file.name}</strong>
                  <small>{formatFileSize(file.size)}</small>
                </span>
              </span>
              <button
                className="icon-button"
                type="button"
                aria-label="Remove selected QR image"
                onClick={() => handleFileChange(null)}
              >
                <X size={17} aria-hidden="true" />
              </button>
            </div>
          ) : null}
        </div>

        <button className="submit-button" type="submit" disabled={isLoading}>
          {isLoading ? (
            <>
              <LoaderCircle className="loading-icon" size={18} aria-hidden="true" />
              Analyzing...
            </>
          ) : (
            <>
              <FileImage size={18} aria-hidden="true" />
              Analyze QR image
            </>
          )}
        </button>

        <p
          className={`form-feedback${state === 'error' ? ' is-error' : ''}${state === 'success' ? ' is-success' : ''}`}
          aria-live="polite"
          role={state === 'error' && feedback !== '' ? 'alert' : undefined}
        >
          {feedback}
        </p>
      </form>

      {errorDetail ? (
        <AnalysisError error={errorDetail} onRetry={() => void submitCurrentInput()} />
      ) : null}
    </section>
  );
}
