import { CircleAlert, RefreshCw } from 'lucide-react';
import { getUserFacingErrorMessage } from '../services/errorPresentation';
import type { ErrorDetail } from '../types/api';

interface AnalysisErrorProps {
  error: ErrorDetail;
  onRetry: () => void;
}

export function AnalysisError({ error, onRetry }: AnalysisErrorProps) {
  return (
    <section className="analysis-error" role="alert" aria-labelledby="analysis-error-heading">
      <div className="error-icon" aria-hidden="true">
        <CircleAlert size={21} />
      </div>
      <div className="error-content">
        <h2 id="analysis-error-heading">Analysis could not be completed</h2>
        <p>{getUserFacingErrorMessage(error.code)}</p>
        {error.retryable ? (
          <button className="retry-button" type="button" onClick={onRetry}>
            <RefreshCw size={16} aria-hidden="true" />
            Retry analysis
          </button>
        ) : null}
      </div>
    </section>
  );
}
