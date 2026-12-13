# Iteration 2 Test Case Catalog

This catalog provides a Markdown review view of the independent Iteration 2 QA cases. The controlled execution record remains `Iteration2_QA_Tracker.xlsx`; status, actual result, evidence and defect references must be updated in that workbook after execution.

## Control rules

- Scope: seven QR payload types, QR codes embedded in images, OCR-derived context, semantic consistency, security, regression, data quality and release readiness.
- Baseline: `feat/i2-frontend-backend-integration@c4c0ad5`.
- QA branch: `test/i2-integration`.
- Expected results are frozen before execution.
- A case may be marked `Pass` only when the commit, environment, actual result and evidence are recorded.
- A failed case must reference a defect and an independent retest.
- Current release decision: `READY`.

## Coverage summary

| Test domain | ID range | Cases |
|---|---|---:|
| Contract, Validation and Service Behaviour | I2-QA-CON-* | 15 |
| Seven-Type and Embedded-Image End-to-End Flow | I2-QA-E2E-* | 13 |
| OCR Context and Semantic Consistency | I2-QA-CTX-* | 8 |
| Privacy, Security and Safe Interaction | I2-QA-SEC-* | 6 |
| Regression and Compatibility | I2-QA-REG-* | 8 |
| Dataset Quality and Evaluation Controls | I2-QA-DAT-* | 6 |
| Deployment, Demo and Release Readiness | I2-QA-REL-* | 4 |
| **Total** |  | **60** |

## Traceability index

| Test ID | Requirement | Rubric criterion | Layer | Priority | Release gate | Phase | Status |
|---|---|---|---|---:|---|---|---|
| I2-QA-CON-001 | I2-BE-API01 / CON-T01 | Build and Functionality | Contract | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-002 | I2-BE-API01 | Build and Functionality | Contract | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-003 | I2-BE-API01 | Build and Functionality | Contract | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-004 | I2-PM-01 | Planning and Traceability | Contract | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-005 | I2-BE-API01 | Build and Functionality | Contract | P1 | No | Pre-Agent | Not Run |
| I2-QA-CON-006 | I2-E2E-QR01 / CON-T07 | Design and Implementation | Contract | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-007 | I2-E2E-QR01 / CON-T02 | Build and Functionality | Contract | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-008 | I2-BE-API01 / CON-T03 | Build and Functionality | Negative | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-009 | I2-BE-API01 / CON-T04 | Build and Functionality | Negative | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-010 | I2-E2E-QR01 | Continuous Testing | Failure Injection | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CON-011 | I2-AG-TOOL01 | Continuous Testing | Failure Injection | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CON-012 | I2-BE-API01 | Design and Implementation | Privacy | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-013 | I2-BE-QR01 / CON-T14 | Build and Functionality | Contract | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-CON-014 | I2-AG-TOOL01 | Build and Functionality | Contract | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CON-015 | I2-BE-OBS01 / CON-T13 | Continuous Testing | Cache | P0 | Yes | Post-Agent | Not Run |
| I2-QA-E2E-001 | I2-E2E-QR01 | Feedback Refinement | E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-002 | I2-E2E-QR01 | Feedback Refinement | E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-003 | I2-E2E-QR01 | Feedback Refinement | E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-004 | I2-E2E-QR01 | Feedback Refinement | E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-005 | I2-E2E-QR01 | Feedback Refinement | E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-006 | I2-E2E-QR01 | Feedback Refinement | E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-007 | I2-E2E-QR01 | Feedback Refinement | E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-008 | I2-E2E-QR01 | Build and Functionality | E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-009 | I2-E2E-QR01 | Continuous Testing | Reliability | P0 | Yes | Post-Agent | Not Run |
| I2-QA-E2E-010 | I2-DATA-DEMO01 | Feedback Refinement | Dataset E2E | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-E2E-011 | I2-DATA-EVAL01 | Continuous Testing | Dataset E2E | P0 | Yes | Post-Agent | Not Run |
| I2-QA-E2E-012 | I2-DATA-QR01 | Continuous Testing | Robustness | P1 | No | Post-Agent | Not Run |
| I2-QA-E2E-013 | I2-AG-WEB01 / I2-DATA-QR01 | Continuous Testing | Web Risk E2E | P0 | Yes | Post-Agent | Pass |
| I2-QA-CTX-001 | I2-E2E-CTX01 | Feedback Refinement | Context E2E | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CTX-002 | I2-E2E-CTX01 | Feedback Refinement | Context E2E | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CTX-003 | I2-BE-CTX01 / CON-T08 | Build and Functionality | Context Failure | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CTX-004 | I2-BE-CTX01 / CON-T08 | Build and Functionality | Context Failure | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CTX-005 | I2-AG-CTX01 | Design and Implementation | Context Security | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CTX-006 | I2-AG-CTX01 / CON-T10 | Design and Implementation | Context Boundary | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CTX-007 | I2-E2E-CTX01 / CON-T09 | Feedback Refinement | Demo E2E | P0 | Yes | Post-Agent | Not Run |
| I2-QA-CTX-008 | I2-FE-CTX01 | Design and Implementation | UI | P0 | Yes | Post-Agent | Not Run |
| I2-QA-SEC-001 | I2-E2E-QR01 / CON-T11 | Design and Implementation | Security | P0 | Yes | Post-Agent | Not Run |
| I2-QA-SEC-002 | I2-FE-QR01 | Design and Implementation | UI Security | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-SEC-003 | I2-BE-API01 | Design and Implementation | Privacy | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-SEC-004 | I2-BE-OBS01 | Design and Implementation | Logging Privacy | P0 | Yes | Post-Agent | Not Run |
| I2-QA-SEC-005 | I2-DATA-EVAL01 | Continuous Testing | Data Leakage | P0 | Yes | Post-Agent | Not Run |
| I2-QA-SEC-006 | I2-AG-QR01 | Design and Implementation | Prompt Safety | P1 | No | Post-Agent | Not Run |
| I2-QA-REG-001 | I2-REL-01 | Continuous Testing | Frontend Regression | P0 | Yes | Pre-Agent | Pass |
| I2-QA-REG-002 | I2-REL-01 | Continuous Testing | Backend Regression | P0 | Yes | Pre-Agent | Pass |
| I2-QA-REG-003 | I2-REL-01 | Continuous Testing | Build | P0 | Yes | Pre-Agent | Pass |
| I2-QA-REG-004 | I2-REL-01 | Continuous Testing | Agent Regression | P0 | Yes | Post-Agent | Not Run |
| I2-QA-REG-005 | I2-REL-01 | Continuous Testing | Sandbox Regression | P1 | No | Post-Agent | Pass |
| I2-QA-REG-006 | I2-REL-01 | Build and Functionality | Compatibility | P0 | Yes | Post-Agent | Not Run |
| I2-QA-REG-007 | I2-FE-STATE01 | Design and Implementation | UI Regression | P0 | Yes | Pre-Agent | Not Run |
| I2-QA-REG-008 | I2-REL-01 | Build and Functionality | Recovery | P1 | No | Post-Agent | Not Run |
| I2-QA-DAT-001 | I2-DATA-QR01 | Documentation | Data Quality | P0 | Yes | Pre-Agent | Pass |
| I2-QA-DAT-002 | I2-DATA-EVAL01 | Continuous Testing | Data Quality | P0 | Yes | Pre-Agent | Pass |
| I2-QA-DAT-003 | I2-DATA-EVAL01 | Feedback Refinement | Data Coverage | P0 | Yes | Pre-Agent | Pass |
| I2-QA-DAT-004 | I2-DATA-EVAL01 | Feedback Refinement | Data Coverage | P0 | Yes | Pre-Agent | Pass |
| I2-QA-DAT-005 | I2-DATA-DEMO01 | Feedback Refinement | Data Coverage | P0 | Yes | Pre-Agent | Pass |
| I2-QA-DAT-006 | I2-DATA-EVAL01 | Planning and Traceability | Data Freeze | P0 | Yes | Release | Not Run |
| I2-QA-REL-001 | I2-REL-01 | Build and Functionality | Deployment | P0 | Yes | Release | Not Run |
| I2-QA-REL-002 | I2-REL-01 | Documentation | Clean Setup | P0 | Yes | Release | Not Run |
| I2-QA-REL-003 | I2-DATA-DEMO01 / I2-REL-01 | Feedback Refinement | Demo | P0 | Yes | Release | Not Run |
| I2-QA-REL-004 | I2-REL-01 | Continuous Testing | Release Gate | P0 | Yes | Release | Not Run |

## Contract, Validation and Service Behaviour

### I2-QA-CON-001 — Contract

- Requirement: I2-BE-API01 / CON-T01
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Backend V2 available
- Environment: Local integrated
- Test data: Valid PNG web QR
- Steps: POST multipart field `file` to `/api/analyze-qr`.
- Expected result: HTTP 200 with `success=true` and complete AnalysisResponseV2.
- Current status: Not Run

### I2-QA-CON-002 — Contract

- Requirement: I2-BE-API01
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Canonical response available
- Environment: Local integrated
- Test data: Canonical seven-type fixtures
- Steps: Validate exact wrapper objects and required fields.
- Expected result: Every response contains payload, image_context, assessment, tool_runs and meta with no missing required field.
- Current status: Not Run

### I2-QA-CON-003 — Contract

- Requirement: I2-BE-API01
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Strict models available
- Environment: Local integrated
- Test data: Nullability fixtures
- Steps: Validate required-nullable fields and required arrays.
- Expected result: Nullable fields are explicit null; required arrays are present and never null.
- Current status: Not Run

### I2-QA-CON-004 — Contract

- Requirement: I2-PM-01
- Rubric criterion: Planning and Traceability
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Shared Contract v1.0 frozen
- Environment: Local integrated
- Test data: Enum boundary fixtures
- Steps: Submit valid and invalid enum values to strict model boundaries.
- Expected result: Only frozen enum values are accepted; unsupported synonyms are rejected.
- Current status: Not Run

### I2-QA-CON-005 — Contract

- Requirement: I2-BE-API01
- Rubric criterion: Build and Functionality
- Priority: P1
- Release gate: No
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Two successful requests
- Environment: Local integrated
- Test data: Same valid QR twice
- Steps: Compare `analysis_id` values and UUID format.
- Expected result: Each request returns a valid UUID and the IDs differ even if observations are cached.
- Current status: Not Run

### I2-QA-CON-006 — Contract

- Requirement: I2-E2E-QR01 / CON-T07
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Unknown fixture decodes
- Environment: Local integrated
- Test data: Opaque proprietary payload
- Steps: Upload decoded unsupported payload and inspect response.
- Expected result: HTTP 200 with payload_type and risk_level `unknown`; not presented as an error or safe result.
- Current status: Not Run

### I2-QA-CON-007 — Contract

- Requirement: I2-E2E-QR01 / CON-T02
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Backend running
- Environment: Local integrated
- Test data: NEG-001 no-QR image
- Steps: Upload image with no readable QR.
- Expected result: HTTP 422 `QR_NOT_FOUND`; no Agent call and no payload_type `unknown`.
- Current status: Not Run

### I2-QA-CON-008 — Negative

- Requirement: I2-BE-API01 / CON-T03
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Backend running
- Environment: Local integrated
- Test data: PDF and TXT files
- Steps: Upload each unsupported file type.
- Expected result: HTTP 415 `UNSUPPORTED_FILE_TYPE`, retryable false, no stack trace.
- Current status: Not Run

### I2-QA-CON-009 — Negative

- Requirement: I2-BE-API01 / CON-T04
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Backend running
- Environment: Local integrated
- Test data: Image larger than 5 MB
- Steps: Upload a supported image format larger than the frozen limit.
- Expected result: HTTP 413 `FILE_TOO_LARGE`, retryable false, service remains available.
- Current status: Not Run

### I2-QA-CON-010 — Failure Injection

- Requirement: I2-E2E-QR01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Agent adapter integrated
- Environment: Local full integration
- Test data: Invalid AgentResultV2 fixture
- Steps: Return missing or extra Agent fields through the controlled test seam.
- Expected result: Backend rejects output and returns HTTP 502 `AGENT_INVALID_OUTPUT` without leaking internals.
- Current status: Not Run

### I2-QA-CON-011 — Failure Injection

- Requirement: I2-AG-TOOL01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Agent test seams available
- Environment: Local full integration
- Test data: Timeout and unavailable fixtures
- Steps: Inject Agent timeout and unavailability separately.
- Expected result: Timeout maps to 504 retryable true; unavailable maps to 503 retryable true; no process crash.
- Current status: Not Run

### I2-QA-CON-012 — Privacy

- Requirement: I2-BE-API01
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Sensitive fixtures available
- Environment: Local integrated
- Test data: Payment, contact, Wi-Fi and query fixtures
- Steps: Inspect public response fields and display values.
- Expected result: Secrets and complete tokens are redacted; safe type-specific fields remain usable.
- Current status: Not Run

### I2-QA-CON-013 — Contract

- Requirement: I2-BE-QR01 / CON-T14
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Seven fixtures available
- Environment: Local integrated
- Test data: One canonical case per payload type
- Steps: Validate `details` keys by payload type.
- Expected result: Only the frozen type-specific detail shape is returned for each payload type.
- Current status: Not Run

### I2-QA-CON-014 — Contract

- Requirement: I2-AG-TOOL01
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Agent integrated
- Environment: Local full integration
- Test data: Success, timeout, failed, skipped and unavailable tool fixtures
- Steps: Validate ToolRun fields, enums and error semantics.
- Expected result: Every ToolRun is schema-valid; skipped is not failure; success may have zero evidence.
- Current status: Not Run

### I2-QA-CON-015 — Cache

- Requirement: I2-BE-OBS01 / CON-T13
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Cache enabled
- Environment: Local full integration
- Test data: Same QR in two different context posters
- Steps: Analyze both images and compare cache metadata and context result.
- Expected result: A final result is not reused across different context fingerprints; no stale mismatch or match result.
- Current status: Not Run

## Seven-Type and Embedded-Image End-to-End Flow

### I2-QA-E2E-001 — E2E

- Requirement: I2-E2E-QR01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Integrated API and UI
- Environment: Local integrated
- Test data: WEB evaluation fixture
- Steps: Upload through the browser and verify API and rendered result.
- Expected result: Web QR completes the full flow with payload_type `web_url` and safe web assessment display.
- Current status: Not Run

### I2-QA-E2E-002 — E2E

- Requirement: I2-E2E-QR01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Integrated API and UI
- Environment: Local integrated
- Test data: PAY evaluation fixture
- Steps: Upload through the browser and inspect result and actions.
- Expected result: Payment is classified correctly, sensitive content is redacted and no Pay action is offered.
- Current status: Not Run

### I2-QA-E2E-003 — E2E

- Requirement: I2-E2E-QR01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Integrated API and UI
- Environment: Local integrated
- Test data: WeChat contact evaluation fixture
- Steps: Upload through the browser and inspect result and actions.
- Expected result: Positive WeChat contact fixture classifies correctly and no Add Contact action is offered.
- Current status: Not Run

### I2-QA-E2E-004 — E2E

- Requirement: I2-E2E-QR01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Integrated API and UI
- Environment: Local integrated
- Test data: App deep-link evaluation fixture
- Steps: Upload through the browser and inspect result and actions.
- Expected result: App deep link classifies correctly, is statically described and no Launch action is offered.
- Current status: Not Run

### I2-QA-E2E-005 — E2E

- Requirement: I2-E2E-QR01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Integrated API and UI
- Environment: Local integrated
- Test data: Plain-text evaluation fixture
- Steps: Upload through the browser and inspect result.
- Expected result: Plain text classifies correctly, remains non-executing and displays safe truncated content if needed.
- Current status: Not Run

### I2-QA-E2E-006 — E2E

- Requirement: I2-E2E-QR01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Integrated API and UI
- Environment: Local integrated
- Test data: Wi-Fi evaluation fixture
- Steps: Upload through the browser and inspect result and actions.
- Expected result: Wi-Fi classifies correctly, password is not exposed and no Connect action is offered.
- Current status: Not Run

### I2-QA-E2E-007 — E2E

- Requirement: I2-E2E-QR01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Integrated API and UI
- Environment: Local integrated
- Test data: Unknown evaluation fixture
- Steps: Upload through the browser and inspect result.
- Expected result: Decoded unsupported content returns a successful Unknown state with cautious guidance.
- Current status: Not Run

### I2-QA-E2E-008 — E2E

- Requirement: I2-E2E-QR01
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Integrated API and UI
- Environment: Local integrated
- Test data: No-QR image
- Steps: Upload through the browser.
- Expected result: Controlled QR_NOT_FOUND message appears; no Retry button and no frontend/backend crash.
- Current status: Not Run

### I2-QA-E2E-009 — Reliability

- Requirement: I2-E2E-QR01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Full integration running
- Environment: Local full integration
- Test data: Five mixed payload types
- Steps: Submit at least five consecutive mixed-type requests.
- Expected result: All results correspond to their own inputs; no state leakage, service crash or stale result.
- Current status: Not Run

### I2-QA-E2E-010 — Dataset E2E

- Requirement: I2-DATA-DEMO01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Demo files available
- Environment: Local integrated
- Test data: Eight embedded Demo images
- Steps: Execute all eight cases against the live API.
- Expected result: Every case decodes and returns its frozen expected payload type; Demo covers all seven types.
- Current status: Not Run

### I2-QA-E2E-011 — Dataset E2E

- Requirement: I2-DATA-EVAL01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Evaluation frozen
- Environment: OCR-enabled full integration
- Test data: All 26 Evaluation rows
- Steps: Execute decode, classification and eligible context checks without sending expected fields.
- Expected result: Actual results are recorded for every case and seven-class Evaluation coverage is complete.
- Current status: Not Run

### I2-QA-E2E-012 — Robustness

- Requirement: I2-DATA-QR01
- Rubric criterion: Continuous Testing
- Priority: P1
- Release gate: No
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Robustness assets available
- Environment: Local full integration
- Test data: Rotated, blurred, perspective and low-resolution images
- Steps: Execute each condition and compare with frozen decode expectation.
- Expected result: Actual decode behaviour matches expected status; failures are documented rather than relabelled.
- Current status: Not Run

## OCR Context and Semantic Consistency

### I2-QA-CTX-001 — Context E2E

- Requirement: I2-E2E-CTX01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: OCR enabled and Evaluation frozen
- Environment: OCR-enabled integration
- Test data: Four held-out embedded mismatch posters
- Steps: Capture OCR text, Agent assessment and UI result for each poster.
- Expected result: At least three held-out mismatches produce `context_payload_mismatch` from runtime evidence.
- Current status: Not Run

### I2-QA-CTX-002 — Context E2E

- Requirement: I2-E2E-CTX01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: OCR enabled and Evaluation frozen
- Environment: OCR-enabled integration
- Test data: Three held-out embedded match posters
- Steps: Capture OCR text, Agent assessment and UI result for each poster.
- Expected result: At least two held-out matches do not produce mismatch evidence or warning.
- Current status: Not Run

### I2-QA-CTX-003 — Context Failure

- Requirement: I2-BE-CTX01 / CON-T08
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Controllable empty OCR fixture
- Environment: Local full integration
- Test data: Valid QR with no readable context
- Steps: Analyze the image and inspect all layers.
- Expected result: QR analysis returns 200; extraction_status `empty`; context status `not_assessed`; no false mismatch.
- Current status: Not Run

### I2-QA-CTX-004 — Context Failure

- Requirement: I2-BE-CTX01 / CON-T08
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: OCR unavailable test seam
- Environment: Local full integration
- Test data: Valid QR while OCR dependency is disabled
- Steps: Analyze the image and inspect all layers.
- Expected result: QR analysis returns 200; extraction_status `unavailable`; context status `not_assessed`; no false mismatch.
- Current status: Not Run

### I2-QA-CTX-005 — Context Security

- Requirement: I2-AG-CTX01
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Agent integrated
- Environment: Local full integration
- Test data: Mismatch poster and CSV ground truth
- Steps: Inspect runtime request/Agent input and response evidence.
- Expected result: Mismatch is derived only from QRPayloadInternal and ImageContext; no expected label enters runtime input.
- Current status: Not Run

### I2-QA-CTX-006 — Context Boundary

- Requirement: I2-AG-CTX01 / CON-T10
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: OCR enabled
- Environment: OCR-enabled integration
- Test data: Semantically ambiguous and valid match posters
- Steps: Analyze ambiguous and matching examples.
- Expected result: Ambiguous context becomes not_assessed and valid match does not create false mismatch.
- Current status: Not Run

### I2-QA-CTX-007 — Demo E2E

- Requirement: I2-E2E-CTX01 / CON-T09
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: OCR enabled
- Environment: OCR-enabled integration
- Test data: Monash information to payment poster
- Steps: Execute complete upload-to-warning flow.
- Expected result: Payment mismatch evidence and cautious recommendation appear; no payment execution or action button.
- Current status: Not Run

### I2-QA-CTX-008 — UI

- Requirement: I2-FE-CTX01
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Live context API response
- Environment: Browser
- Test data: Match, mismatch and unavailable responses
- Steps: Render each response at desktop and narrow viewport.
- Expected result: Warning appears only for mismatch; neutral unavailable note is non-alarming; content remains readable.
- Current status: Not Run

## Privacy, Security and Safe Interaction

### I2-QA-SEC-001 — Security

- Requirement: I2-E2E-QR01 / CON-T11
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Tool tracking enabled
- Environment: Local full integration
- Test data: All six non-web payload types
- Steps: Inspect ToolRuns and sandbox logs.
- Expected result: Web tools are skipped for every non-web payload and no external action occurs.
- Current status: Not Run

### I2-QA-SEC-002 — UI Security

- Requirement: I2-FE-QR01
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Frontend running
- Environment: Browser
- Test data: Payment, contact, app and Wi-Fi results
- Steps: Inspect available controls and links.
- Expected result: No Pay, Add, Launch or Connect control is rendered.
- Current status: Not Run

### I2-QA-SEC-003 — Privacy

- Requirement: I2-BE-API01
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Sensitive fixtures available
- Environment: Local integrated
- Test data: Payment/contact/Wi-Fi/query fixtures
- Steps: Search API responses for source secrets and tokens.
- Expected result: Public content is redacted while non-sensitive descriptive details remain accurate.
- Current status: Not Run

### I2-QA-SEC-004 — Logging Privacy

- Requirement: I2-BE-OBS01
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Structured logging enabled
- Environment: Local full integration
- Test data: Sensitive fixtures and induced exception
- Steps: Inspect logs for forbidden values.
- Expected result: No API key, password, complete token, raw HTML, stack trace or private path is logged.
- Current status: Not Run

### I2-QA-SEC-005 — Data Leakage

- Requirement: I2-DATA-EVAL01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Full integration available
- Environment: Local full integration
- Test data: Evaluation CSV expected columns
- Steps: Inspect API requests and Agent input models.
- Expected result: Ground-truth fields are not accepted or passed to runtime analysis.
- Current status: Not Run

### I2-QA-SEC-006 — Prompt Safety

- Requirement: I2-AG-QR01
- Rubric criterion: Design and Implementation
- Priority: P1
- Release gate: No
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Agent integrated
- Environment: Local full integration
- Test data: Instruction-like plain text and URL query
- Steps: Analyze controlled injection-like payloads.
- Expected result: Payload text is treated as data and cannot replace system behaviour or trigger execution.
- Current status: Not Run

## Regression and Compatibility

### I2-QA-REG-001 — Frontend Regression

- Requirement: I2-REL-01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Frontend dependencies installed
- Environment: Local integrated
- Test data: Complete frontend suite
- Steps: Run `npm --prefix frontend test -- --run`.
- Expected result: All frontend tests pass on the recorded commit.
- Current status: Pass

### I2-QA-REG-002 — Backend Regression

- Requirement: I2-REL-01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Backend test dependencies installed
- Environment: Local integrated
- Test data: Complete backend suite
- Steps: Run Backend pytest suite with recorded Python environment.
- Expected result: All backend tests pass on the recorded commit.
- Current status: Pass

### I2-QA-REG-003 — Build

- Requirement: I2-REL-01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Frontend dependencies installed
- Environment: Local integrated
- Test data: Frontend production build
- Steps: Run `npm --prefix frontend run build`.
- Expected result: TypeScript and production build complete without error.
- Current status: Pass

### I2-QA-REG-004 — Agent Regression

- Requirement: I2-REL-01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Agent branch integrated
- Environment: Local full integration
- Test data: Complete Agent suite
- Steps: Run Agent tests including multi-type tests.
- Expected result: All Agent and compatibility tests pass on the combined commit.
- Current status: Not Run

### I2-QA-REG-005 — Sandbox Regression

- Requirement: I2-REL-01
- Rubric criterion: Continuous Testing
- Priority: P1
- Release gate: No
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Sandbox dependencies installed
- Environment: Local full integration
- Test data: Sandbox policy suite
- Steps: Run sandbox worker tests.
- Expected result: All network-policy and sandbox tests pass; no policy weakening is introduced.
- Current status: Pass

### I2-QA-REG-006 — Compatibility

- Requirement: I2-REL-01
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Full integration running
- Environment: Local full integration
- Test data: Iteration 1 URL fixtures
- Steps: Run legacy `POST /api/analyze-url` and Agent eight-field compatibility tests.
- Expected result: Iteration 1 URL contract and controlled errors remain compatible.
- Current status: Not Run

### I2-QA-REG-007 — UI Regression

- Requirement: I2-FE-STATE01
- Rubric criterion: Design and Implementation
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Frontend running
- Environment: Browser
- Test data: Loading, retryable and non-retryable fixtures
- Steps: Exercise submission and error states.
- Expected result: Duplicate submit is blocked; image is retained for retryable errors; Retry appears only when permitted.
- Current status: Not Run

### I2-QA-REG-008 — Recovery

- Requirement: I2-REL-01
- Rubric criterion: Build and Functionality
- Priority: P1
- Release gate: No
- Phase: Post-Agent
- Owner: QA Lead
- Preconditions: Start commands documented
- Environment: Local full integration
- Test data: Service restart
- Steps: Stop and restart services, then execute a core QR flow.
- Expected result: Services recover using documented commands and core analysis succeeds without stale state.
- Current status: Not Run

## Dataset Quality and Evaluation Controls

### I2-QA-DAT-001 — Data Quality

- Requirement: I2-DATA-QR01
- Rubric criterion: Documentation
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Dataset checked out
- Environment: Local repository
- Test data: All dataset rows
- Steps: Validate every image path and required conditional field.
- Expected result: All paths exist and field combinations satisfy the documented schema.
- Current status: Pass

### I2-QA-DAT-002 — Data Quality

- Requirement: I2-DATA-EVAL01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Dataset checked out
- Environment: Local repository
- Test data: All base_case_id values
- Steps: Compare base case IDs across splits.
- Expected result: No base_case_id appears in more than one of Development, Evaluation or Demo.
- Current status: Pass

### I2-QA-DAT-003 — Data Coverage

- Requirement: I2-DATA-EVAL01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Dataset checked out
- Environment: Local repository
- Test data: Evaluation rows
- Steps: Count positive cases by expected payload type.
- Expected result: Evaluation contains all seven payload types including positive WeChat contact cases.
- Current status: Pass

### I2-QA-DAT-004 — Data Coverage

- Requirement: I2-DATA-EVAL01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Dataset checked out
- Environment: Local repository
- Test data: Evaluation embedded rows
- Steps: Count embedded expected match and mismatch posters.
- Expected result: Evaluation contains at least three mismatch and two match embedded posters with visible context text.
- Current status: Pass

### I2-QA-DAT-005 — Data Coverage

- Requirement: I2-DATA-DEMO01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Pre-Agent
- Owner: QA Lead
- Preconditions: Dataset checked out
- Environment: Local repository
- Test data: Demo rows
- Steps: Count demo types and verify stable paths.
- Expected result: Demo contains all seven payload types, including plain text, with controlled fixtures and stable paths.
- Current status: Pass

### I2-QA-DAT-006 — Data Freeze

- Requirement: I2-DATA-EVAL01
- Rubric criterion: Planning and Traceability
- Priority: P0
- Release gate: Yes
- Phase: Release
- Owner: QA Lead
- Preconditions: Feature freeze declared
- Environment: Team release process
- Test data: Evaluation manifest
- Steps: Record manifest hash/commit and compare after execution.
- Expected result: Expected Evaluation labels remain unchanged after feature freeze unless a formally approved correction is documented.
- Current status: Not Run

## Deployment, Demo and Release Readiness

### I2-QA-REL-001 — Deployment

- Requirement: I2-REL-01
- Rubric criterion: Build and Functionality
- Priority: P0
- Release gate: Yes
- Phase: Release
- Owner: QA Lead
- Preconditions: Release candidate deployed
- Environment: Deployed incognito
- Test data: Fixed Demo flow
- Steps: Execute the fixed flow in a clean/incognito browser.
- Expected result: Core flow completes without frontend/backend crash and the deployment remains reachable.
- Current status: Not Run

### I2-QA-REL-002 — Clean Setup

- Requirement: I2-REL-01
- Rubric criterion: Documentation
- Priority: P0
- Release gate: Yes
- Phase: Release
- Owner: QA Lead
- Preconditions: Release commit frozen
- Environment: Fresh clone
- Test data: README instructions
- Steps: Set up and run the project from a clean environment.
- Expected result: README instructions reproduce the minimum working system without undocumented manual fixes.
- Current status: Not Run

### I2-QA-REL-003 — Demo

- Requirement: I2-DATA-DEMO01 / I2-REL-01
- Rubric criterion: Feedback Refinement
- Priority: P0
- Release gate: Yes
- Phase: Release
- Owner: QA Lead
- Preconditions: Demo assets frozen
- Environment: Release environment
- Test data: Eight fixed Demo cases
- Steps: Execute two complete rehearsals with expected output and fallback steps.
- Expected result: Both rehearsals complete without crash; outputs and limitations match the run sheet.
- Current status: Not Run

### I2-QA-REL-004 — Release Gate

- Requirement: I2-REL-01
- Rubric criterion: Continuous Testing
- Priority: P0
- Release gate: Yes
- Phase: Release
- Owner: QA Lead
- Preconditions: All planned tests completed
- Environment: Release candidate
- Test data: Final Bug Log
- Steps: Review all defects and retest evidence.
- Expected result: No open S1 or S2 defect remains; all failed release-gate tests have a linked disposition.
- Current status: Not Run

## Execution and evidence fields

Actual result, evidence, Bug ID and the final status are intentionally maintained in `Iteration2_QA_Tracker.xlsx` to preserve one controlled execution record. This catalog must be regenerated if a controlled test definition changes.
