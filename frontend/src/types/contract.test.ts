import { expectTypeOf, it } from 'vitest';
import type { AnalysisResponseV2, PayloadView } from './analysis';
import type { paths } from './qr.generated';

it('keeps generated response tags, required nulls and the public Wi-Fi allow-list', () => {
  type Responses = paths['/api/analyze-qr']['post']['responses'];
  type Payment = Extract<PayloadView, { payload_type: 'payment' }>;
  type Wifi = Extract<PayloadView, { payload_type: 'wifi' }>;

  expectTypeOf<Responses[200]['content']['application/json']>().toEqualTypeOf<AnalysisResponseV2>();
  expectTypeOf<Responses[422]['content']['application/json']['success']>().toEqualTypeOf<false>();
  expectTypeOf<Payment['details']>().toEqualTypeOf<{
    action: 'payment';
    payment_kind: string | null;
  }>();
  expectTypeOf<keyof Wifi['details']>().toEqualTypeOf<
    'ssid' | 'security' | 'hidden' | 'password_present'
  >();
  expectTypeOf<AnalysisResponseV2['assessment']['binary_prediction']>().toEqualTypeOf<0 | 1 | null>();
});
