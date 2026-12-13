import { CircleAlert, Info } from 'lucide-react';
import type { AnalysisViewModel } from '../types/analysis';

interface ContextWarningProps {
  context: AnalysisViewModel['assessment']['context'];
  imageContext: AnalysisViewModel['imageContext'];
}

export function ContextWarning({ context, imageContext }: ContextWarningProps) {
  if (context.hasMismatch && context.imageClaim) {
    return (
      <section className="context-warning" role="alert" aria-labelledby="context-warning-heading">
        <div className="context-warning-icon" aria-hidden="true">
          <CircleAlert size={22} />
        </div>
        <div className="context-warning-content">
          <p className="section-label">Context warning</p>
          <h3 id="context-warning-heading">The image description and QR action do not match</h3>
          <dl className="context-comparison">
            <div>
              <dt>Image appears to claim</dt>
              <dd>{context.imageClaim}</dd>
            </div>
            <div>
              <dt>QR action detected</dt>
              <dd>{context.decodedAction}</dd>
            </div>
          </dl>
          {context.reason ? <p className="context-warning-reason">{context.reason}</p> : null}
        </div>
      </section>
    );
  }

  if (!imageContext.isAvailable && imageContext.extractionStatus === 'unavailable') {
    return (
      <aside className="context-note" aria-label="Image context unavailable">
        <Info size={18} aria-hidden="true" />
        <span>Image context could not be extracted, so no context comparison was made.</span>
      </aside>
    );
  }

  return null;
}
