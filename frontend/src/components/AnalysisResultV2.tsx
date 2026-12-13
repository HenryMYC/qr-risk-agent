import {
  CircleHelp,
  ShieldAlert,
  ShieldCheck,
  TriangleAlert,
  type LucideIcon,
} from 'lucide-react';
import type { RiskLevel } from '../types/api';
import type { AnalysisViewModel } from '../types/analysis';
import { ContextWarning } from './ContextWarning';
import { PayloadDetails } from './PayloadDetails';

interface RiskPresentation {
  label: string;
  description: string;
  Icon: LucideIcon;
}

export const V2_RISK_PRESENTATIONS: Record<RiskLevel, RiskPresentation> = {
  low: {
    label: 'Low risk',
    description: 'No strong warning signs were identified.',
    Icon: ShieldCheck,
  },
  medium: {
    label: 'Medium risk',
    description: 'Some warning signs need additional caution.',
    Icon: TriangleAlert,
  },
  high: {
    label: 'High risk',
    description: 'Multiple suspicious warning signs were identified.',
    Icon: ShieldAlert,
  },
  unknown: {
    label: 'Unknown risk',
    description: 'There is not enough reliable information to determine the risk.',
    Icon: CircleHelp,
  },
};

function getPredictionLabel(prediction: AnalysisViewModel['assessment']['binaryPrediction']): string {
  if (prediction === 1) return 'Malicious indicators detected';
  if (prediction === 0) return 'No malicious indicators detected';
  return 'Not determined for this QR type';
}

function EvidenceList({ evidence }: { evidence: AnalysisViewModel['assessment']['evidence'] }) {
  return (
    <section className="evidence-section" aria-labelledby="evidence-heading">
      <div className="section-heading-row">
        <div>
          <p className="section-label">What was observed</p>
          <h3 id="evidence-heading">Evidence</h3>
        </div>
        <span className="evidence-count">{evidence.length} {evidence.length === 1 ? 'item' : 'items'}</span>
      </div>
      {evidence.length > 0 ? (
        <ul className="evidence-list">
          {evidence.map((item) => (
            <li key={`${item.source}-${item.code}`} className={`evidence-item evidence-${item.severity}`}>
              <span className="evidence-marker" aria-hidden="true" />
              <div>
                <strong>{item.description}</strong>
                <small>{item.source} · {item.code}</small>
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <p className="empty-state-copy">No additional warning evidence was returned for this analysis.</p>
      )}
    </section>
  );
}

export function AnalysisResultV2({ result }: { result: AnalysisViewModel }) {
  const risk = V2_RISK_PRESENTATIONS[result.assessment.riskLevel];
  const RiskIcon = risk.Icon;
  const scoreLabel = result.assessment.riskScore === null
    ? 'Not scored for this QR type'
    : `Risk score ${result.assessment.riskScore} out of 100`;

  return (
    <section
      className={`result-panel result-panel-v2 risk-${result.assessment.riskLevel}`}
      aria-labelledby="analysis-result-v2-heading"
    >
      <div className="result-header">
        <div className="result-title-group">
          <p className="section-label">Analysis result</p>
          <h2 id="analysis-result-v2-heading">QR destination assessment</h2>
        </div>
        <div className="risk-status" aria-label={risk.label}>
          <RiskIcon size={21} aria-hidden="true" />
          <span>{risk.label}</span>
        </div>
      </div>

      <div className="risk-summary-block">
        <div className="risk-icon-large" aria-hidden="true">
          <RiskIcon size={28} />
        </div>
        <div>
          <p className="risk-description">{risk.description}</p>
          <p className="risk-summary">{result.assessment.summary}</p>
        </div>
      </div>

      <div className="result-score" aria-label={scoreLabel}>
        <span>Risk score</span>
        <strong>
          {result.assessment.riskScore === null ? '—' : result.assessment.riskScore}
          <small>{result.assessment.riskScore === null ? 'Not scored' : '/100'}</small>
        </strong>
      </div>

      <div className="result-details">
        <div>
          <dt>Binary assessment</dt>
          <dd>{getPredictionLabel(result.assessment.binaryPrediction)}</dd>
        </div>
        <div>
          <dt>Analysis ID</dt>
          <dd className="breakable-value">{result.analysisId}</dd>
        </div>
      </div>

      <PayloadDetails payload={result.payload} />
      <ContextWarning context={result.assessment.context} imageContext={result.imageContext} />
      <EvidenceList evidence={result.assessment.evidence} />

      <section className="recommendation-section" aria-labelledby="recommendation-heading">
        <p className="section-label">Recommended next step</p>
        <h3 id="recommendation-heading">Use caution before continuing</h3>
        <p>{result.assessment.recommendation}</p>
      </section>
    </section>
  );
}
