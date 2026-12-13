import type { PayloadViewModel } from '../types/analysis';

export const PAYLOAD_PRESENTATIONS = {
  web_url: { label: 'Website link', description: 'A web address that can be inspected before opening.' },
  payment: { label: 'Payment workflow', description: 'A QR payload that initiates a payment workflow.' },
  wechat_contact_card: { label: 'WeChat contact', description: 'A QR payload associated with adding a WeChat contact.' },
  app_deep_link: { label: 'App deep link', description: 'A link that targets a location inside an application.' },
  plain_text: { label: 'Plain text', description: 'Readable text that does not directly launch an external action.' },
  wifi: { label: 'Wi-Fi configuration', description: 'Network configuration data for a Wi-Fi connection.' },
  unknown: { label: 'Unrecognised content', description: 'The QR was decoded, but its content type is not reliably supported.' },
} as const;

function Value({ children }: { children: string | number }) {
  return <dd className="breakable-value">{children}</dd>;
}

function DetailRow({ label, value }: { label: string; value: string | number }) {
  return (
    <div>
      <dt>{label}</dt>
      <Value>{value}</Value>
    </div>
  );
}

export function PayloadDetails({ payload }: { payload: PayloadViewModel }) {
  return (
    <section className="payload-section" aria-labelledby="payload-details-heading">
      <div className="section-heading-row">
        <div>
          <p className="section-label">Decoded content</p>
          <h3 id="payload-details-heading">{PAYLOAD_PRESENTATIONS[payload.type].label}</h3>
        </div>
        <span className="payload-type-code">{payload.type}</span>
      </div>

      <p className="payload-description">{PAYLOAD_PRESENTATIONS[payload.type].description}</p>
      <code className="payload-content">{payload.displayContent}</code>

      <dl className="payload-details-grid">
        {payload.type === 'web_url' ? (
          <>
            <DetailRow label="Normalised URL" value={payload.details.normalizedUrl} />
            <DetailRow label="Final URL" value={payload.details.finalUrl ?? 'Not available'} />
          </>
        ) : null}
        {payload.type === 'payment' ? (
          <>
            <DetailRow label="Platform" value={payload.platform ?? 'Not identified'} />
            <DetailRow label="Workflow" value={payload.details.action} />
            <DetailRow label="Payment kind" value={payload.details.paymentKind ?? 'Not specified'} />
          </>
        ) : null}
        {payload.type === 'wechat_contact_card' ? (
          <>
            <DetailRow label="Platform" value={payload.platform ?? 'WeChat'} />
            <DetailRow label="Detected action" value={payload.details.action} />
          </>
        ) : null}
        {payload.type === 'app_deep_link' ? (
          <>
            <DetailRow label="Scheme" value={payload.scheme ?? 'Not identified'} />
            <DetailRow label="Host" value={payload.details.host ?? 'Not available'} />
            <DetailRow label="Path" value={payload.details.path ?? 'Not available'} />
            <DetailRow label="Action hint" value={payload.details.actionHint ?? 'Not available'} />
          </>
        ) : null}
        {payload.type === 'plain_text' ? (
          <DetailRow label="Text length" value={`${payload.details.textLength} characters`} />
        ) : null}
        {payload.type === 'wifi' ? (
          <>
            <DetailRow label="Network name" value={payload.details.ssid ?? 'Not available'} />
            <DetailRow label="Security" value={payload.details.security ?? 'Not specified'} />
            <DetailRow label="Hidden network" value={payload.details.hidden === null ? 'Not determined' : payload.details.hidden ? 'Yes' : 'No'} />
            <DetailRow label="Password present" value={payload.details.passwordPresent ? 'Yes, value hidden' : 'No'} />
          </>
        ) : null}
        {payload.type === 'unknown' ? (
          <>
            <DetailRow label="Decoded length" value={`${payload.details.length} characters`} />
            <DetailRow label="Structure hint" value={payload.details.structureHint ?? 'Not available'} />
          </>
        ) : null}
      </dl>

      {payload.type === 'payment' || payload.type === 'wechat_contact_card' || payload.type === 'app_deep_link' || payload.type === 'wifi' ? (
        <p className="no-action-note">No automatic action is available from this result.</p>
      ) : null}
    </section>
  );
}
