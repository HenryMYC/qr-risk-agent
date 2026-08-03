import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { mockResponses } from '../mocks/apiResponses';
import { AnalysisResultCard, RISK_PRESENTATIONS } from './AnalysisResultCard';

describe('AnalysisResultCard', () => {
  it.each(['low', 'medium', 'high'] as const)('FE-T07: maps the %s response to a clear risk result', (riskLevel) => {
    render(<AnalysisResultCard result={mockResponses[riskLevel]} />);

    const presentation = RISK_PRESENTATIONS[riskLevel];
    expect(screen.getByText(presentation.label)).toBeInTheDocument();
    expect(screen.getByText(String(mockResponses[riskLevel].risk_score))).toBeInTheDocument();
    expect(screen.getByText(mockResponses[riskLevel].summary)).toBeInTheDocument();
    expect(screen.getByText(mockResponses[riskLevel].recommendation)).toBeInTheDocument();
    expect(screen.getAllByText(mockResponses[riskLevel].input_url)).toHaveLength(2);
    expect(screen.getAllByText(mockResponses[riskLevel].final_url as string)).toHaveLength(2);
    const binaryLabel = mockResponses[riskLevel].binary_prediction === 1
      ? 'Malicious indicators detected'
      : mockResponses[riskLevel].binary_prediction === 0
        ? 'No malicious indicators detected'
        : 'Not determined';
    expect(screen.getByText(binaryLabel)).toBeInTheDocument();
  });

  it('FE-T08: presents Unknown as an unresolved risk, not as safe', () => {
    render(<AnalysisResultCard result={mockResponses.unknown} />);

    expect(screen.getByText('Unknown risk')).toBeInTheDocument();
    expect(screen.getByText(RISK_PRESENTATIONS.unknown.description)).toBeInTheDocument();
    expect(screen.getByText(mockResponses.unknown.recommendation)).toBeInTheDocument();
    expect(screen.getByText('Not available')).toBeInTheDocument();
    expect(screen.queryByText(/safe|low risk/i)).not.toBeInTheDocument();
    expect(screen.getByLabelText('Unknown risk')).toBeInTheDocument();
  });

  it('keeps long URLs and summaries in breakable result fields', () => {
    render(
      <AnalysisResultCard
        result={{
          ...mockResponses.high,
          input_url: `https://example.com/${'long-path-segment-'.repeat(20)}`,
          summary: 'A long summary that should remain readable without forcing the page wider than its viewport.',
        }}
      />,
    );

    expect(screen.getByText(/long-path-segment/)).toHaveClass('breakable-value');
    expect(screen.getByText(/A long summary/)).toHaveClass('risk-summary');
  });
});
