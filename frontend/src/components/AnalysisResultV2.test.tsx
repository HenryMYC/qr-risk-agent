import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import {
  analysisV2ContextMocks,
  analysisV2Mocks,
} from '../mocks/analysisV2Responses';
import { normalizeAnalysisResponse } from '../services/analysisAdapter';
import { AnalysisResultV2 } from './AnalysisResultV2';

const resultCases = [
  ['web_url', analysisV2Mocks.webUrl],
  ['payment', analysisV2Mocks.payment],
  ['wechat_contact_card', analysisV2Mocks.wechatContactCard],
  ['app_deep_link', analysisV2Mocks.appDeepLink],
  ['plain_text', analysisV2Mocks.plainText],
  ['wifi', analysisV2Mocks.wifi],
  ['unknown', analysisV2Mocks.unknown],
] as const;

describe('AnalysisResultV2', () => {
  it.each(resultCases)('I2-FE-T12 / FE-I2-PD-01: renders the %s payload result', (_type, response) => {
    const result = normalizeAnalysisResponse(response);
    render(<AnalysisResultV2 result={result} />);

    expect(screen.getByRole('region', { name: 'QR destination assessment' })).toBeInTheDocument();
    expect(screen.getAllByText(result.payload.displayContent).length).toBeGreaterThan(0);
    expect(screen.getByText(result.assessment.summary)).toBeInTheDocument();
    expect(screen.getByText(result.assessment.recommendation)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /pay|add|launch|connect/i })).not.toBeInTheDocument();
  });

  it('I2-FE-T13 / FE-I2-PD-05: displays Unknown as uncertain, never as safe', () => {
    render(<AnalysisResultV2 result={normalizeAnalysisResponse(analysisV2Mocks.unknown)} />);

    expect(screen.getByText('Unknown risk')).toBeInTheDocument();
    expect(screen.getByText('Unrecognised content')).toBeInTheDocument();
    expect(screen.getByText('Not scored')).toBeInTheDocument();
    expect(screen.queryByText(/safe/i)).not.toBeInTheDocument();
  });

  it('I2-FE-T14 / FE-I2-PD-09, FE-I2-PD-11: shows the API-provided context mismatch warning', () => {
    render(
      <AnalysisResultV2
        result={normalizeAnalysisResponse(analysisV2ContextMocks.monashPaymentMismatch)}
      />,
    );

    const warning = screen.getByRole('alert', {
      name: 'The image description and QR action do not match',
    });
    expect(warning).toHaveTextContent('view enrolment information');
    expect(warning).toHaveTextContent('initiate a WeChat payment workflow');
    expect(warning).toHaveTextContent('visible instruction presents an information');
    expect(screen.getByText('Do not proceed with the payment. Verify the service through an official Monash channel.')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /pay|open/i })).not.toBeInTheDocument();
  });

  it('I2-FE-T15 / FE-I2-PD-09: does not show a mismatch warning for a matching response', () => {
    render(<AnalysisResultV2 result={normalizeAnalysisResponse(analysisV2Mocks.webUrl)} />);

    expect(screen.queryByRole('alert', {
      name: 'The image description and QR action do not match',
    })).not.toBeInTheDocument();
  });

  it('I2-FE-T16 / FE-I2-PD-09: shows a neutral note when context extraction is unavailable', () => {
    render(
      <AnalysisResultV2
        result={normalizeAnalysisResponse(analysisV2ContextMocks.contextUnavailable)}
      />,
    );

    expect(screen.getByRole('complementary', { name: 'Image context unavailable' })).toHaveTextContent(
      'no context comparison was made',
    );
    expect(screen.queryByText(/do not match/i)).not.toBeInTheDocument();
  });

  it('I2-FE-T17 / FE-I2-PD-07: keeps long decoded content in a breakable field', () => {
    const response = {
      ...analysisV2Mocks.unknown,
      payload: {
        ...analysisV2Mocks.unknown.payload,
        display_content: `xyzcorp-v7://${'very-long-token-'.repeat(30)}`,
      },
    };
    const result = normalizeAnalysisResponse(response);
    render(<AnalysisResultV2 result={result} />);

    expect(screen.getByText(/very-long-token/)).toHaveClass('payload-content');
  });
});
