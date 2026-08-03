import {
  CircleHelp,
  ShieldAlert,
  ShieldCheck,
  TriangleAlert,
  type LucideIcon,
} from 'lucide-react';
import type { AnalysisResult, RiskLevel } from '../types/api';

interface RiskPresentation {
  label: string;
  description: string;
  Icon: LucideIcon;
}

export const RISK_PRESENTATIONS: Record<RiskLevel, RiskPresentation> = {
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

function getBinaryPredictionLabel(prediction: AnalysisResult['binary_prediction']): string {
  if (prediction === 1) return 'Malicious indicators detected';
  if (prediction === 0) return 'No malicious indicators detected';
  return 'Not determined';
}

function getDisplayedUrl(url: string | null): string {
  return url ?? 'Not available';
}

export function AnalysisResultCard({ result }: { result: AnalysisResult }) {
  const risk = RISK_PRESENTATIONS[result.risk_level];
  const RiskIcon = risk.Icon;

  return (
    <section
      className={`result-panel risk-${result.risk_level}`}
      aria-labelledby="analysis-result-heading"
    >
      <div className="result-header">
        <div className="result-title-group">
          <p className="section-label">Analysis result</p>
          <h2 id="analysis-result-heading">Destination assessment</h2>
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
          <p className="risk-summary">{result.summary}</p>
        </div>
      </div>

      <div className="result-score" aria-label={`Risk score ${result.risk_score} out of 100`}>
        <span>Risk score</span>
        <strong>
          {result.risk_score}
          <small>/100</small>
        </strong>
      </div>

      <dl className="result-details">
        <div>
          <dt>Input URL</dt>
          <dd className="breakable-value">{result.input_url}</dd>
        </div>
        <div>
          <dt>Final URL</dt>
          <dd className="breakable-value">{getDisplayedUrl(result.final_url)}</dd>
        </div>
        <div>
          <dt>Binary prediction</dt>
          <dd>{getBinaryPredictionLabel(result.binary_prediction)}</dd>
        </div>
        <div>
          <dt>Recommendation</dt>
          <dd>{result.recommendation}</dd>
        </div>
      </dl>
    </section>
  );
}
