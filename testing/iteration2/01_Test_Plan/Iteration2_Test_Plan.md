# Iteration 2 Test Plan

## 1. Purpose

This plan defines independent quality assurance for the Iteration 2 QR Risk Agent. Testing verifies that the system is significantly refined from Iteration 1, remains usable and deployable, supports seven QR payload types, decodes QR codes embedded in poster images, and evaluates context-payload consistency without executing unsafe actions.

Testing begins from pre-defined acceptance criteria and expected results. Implementation results must not be used to rewrite the expected behaviour after execution.

## 2. Rubric-driven quality objectives

| Rubric criterion | QA objective | Required evidence |
| --- | --- | --- |
| Refinement and enhancement from feedback | Demonstrate measurable improvement from the Iteration 1 URL-only and clear-image baseline. | Feedback traceability, before/after capability matrix, seven-type and embedded-poster results. |
| Iteration 2 planning | Link committed testing stories to acceptance criteria, priorities, owners, dependencies and evidence. | Traceability matrix, Trello links and dated execution records. |
| Design choices and implementation | Validate safe, audience-centred behaviour for non-web actions, Unknown results, mismatch warnings and privacy redaction. | Contract tests, UI evidence and security-negative tests. |
| Actual build and continuous testing | Independently execute contract, integration, E2E, regression, failure, deployment and clean-setup tests. | Command logs, actual results, Bug Log, retests and release decision. |
| Project documentation | Preserve pre-development expectations and post-development actual evidence in a reproducible structure. | Test plan, QA tracker, environment matrix, data inventory and release gate. |

## 3. Feedback-to-test traceability

| Iteration 1 feedback or limitation | Iteration 2 refinement | QA validation |
| --- | --- | --- |
| The system primarily assumed a QR contained a web URL. | Deterministic routing for `web_url`, `payment`, `wechat_contact_card`, `app_deep_link`, `plain_text`, `wifi` and `unknown`. | Contract, classifier and one E2E path per payload type. |
| Clear screenshot-style QR images did not represent realistic poster use. | Embedded poster images and robustness variants. | Decode and classification checks across embedded, rotated, low-resolution, perspective and blurred samples. |
| The system could not compare surrounding claims with decoded behaviour. | OCR ImageContext plus Agent semantic comparison. | Held-out match, mismatch and unavailable-context E2E tests. |
| Unknown results and provider degradation require cautious handling. | Explicit Unknown, ToolRun and retryable error states. | Unknown-vs-error, timeout, unavailable and skipped-tool tests. |
| Release evidence was assembled late in Iteration 1. | Continuous, versioned QA evidence and an explicit release gate. | Dated execution log, environment commit, Bug Log and final release checklist. |

## 4. Scope

### 4.1 In scope

- `POST /api/analyze-qr` multipart contract and V2 response schema.
- Seven payload classifications and type-specific safe details.
- QR decode success, decode failure and embedded-poster handling.
- OCR extraction statuses: `success`, `empty` and `unavailable`.
- Context assessments: `match`, `mismatch` and `not_assessed`.
- Agent dispatch, ToolRun reporting and controlled provider degradation.
- Public-response and logging redaction for payment, contact, URL query and Wi-Fi secrets.
- Frontend loading, duplicate-submit protection, retry, Unknown, evidence, warning and narrow-screen behaviour.
- Cache isolation across different context fingerprints.
- Dataset split integrity and held-out Evaluation coverage.
- Iteration 1 compatibility and full regression.
- Local, deployed and clean-environment validation.

### 4.2 Out of scope

- Database persistence, user history, historical analysis detail APIs and report export.
- Automatic payment, contact addition, application launch or Wi-Fi connection.
- Claims of universal fraud detection or verified identity.
- Training a custom QR detector, OCR model or large visual model.
- Real malicious transactions or use of personal payment/contact credentials.

## 5. Test approach

### 5.1 Contract testing

Validate exact field names, enums, required-nullable semantics, array shape, UUID analysis IDs, error mapping, privacy boundaries and Backend-Agent-Frontend agreement. Unknown must be an HTTP 200 success after decode; `QR_NOT_FOUND` must remain a decode error.

### 5.2 Module and integration regression

Independently rerun Backend, Frontend, Agent and sandbox suites on recorded commits. Module-owner results are supporting evidence, not substitutes for QA execution.

### 5.3 Dataset-driven E2E testing

Use the frozen Evaluation split for final claims. Development data may support diagnosis but must not be used to change expected Evaluation labels after feature freeze. Demo data is validated separately for repeatability.

### 5.4 Context-payload evaluation

For every held-out poster, record OCR extraction status, observed OCR text, actual payload type, actual context assessment and mismatch evidence before determining Pass or Fail. Ground-truth fields must never be sent to production endpoints.

### 5.5 Safety and privacy testing

Confirm that non-web payloads never enter the web sandbox or initiate external actions. Verify that public responses, UI and structured logs do not expose passwords, complete payment/contact tokens, API keys, stack traces, raw HTML or private filesystem paths.

### 5.6 Reliability and release testing

Exercise mixed consecutive requests, timeout/unavailable paths, cache isolation, process restart, production build, deployed smoke, incognito browser use and README-based clean setup.

## 6. Test environments

| Environment | Purpose | Required mode | Initial status |
| --- | --- | --- | --- |
| Local integrated | Contract, API, UI and dataset regression | Mock Agent, then Real Agent | Partially available |
| OCR-enabled local or controlled host | Real context extraction and mismatch evaluation | OCR enabled | Blocked until dependency is verified |
| Deployed system | Final smoke and demo rehearsal | Team release configuration | Not Run |
| Fresh clone / clean worktree | README reproducibility and dependency validation | Mock Agent minimum | Not Run |

The detailed environment record is maintained in the QA tracker and `Test_Environment_Matrix.md`.

## 7. Entry criteria

- Shared Contract v1.0 is frozen and accessible.
- Test cases contain Preconditions, Steps and Expected Result before execution.
- The tested branch and commit are recorded.
- Required dataset paths exist and the intended split is identified.
- Module owners provide executable start and test commands.
- Real OCR tests have an environment with the required OCR dependency.

## 8. Suspension and resumption criteria

Testing is suspended for a path when the build cannot start, the contract baseline is ambiguous, required test data is missing, or an S1 defect invalidates downstream results. Testing resumes only after a new commit and environment are recorded and the blocking defect has an owner.

## 9. Exit and release criteria

- All committed P0 acceptance criteria have evidence.
- All seven payload types pass at least one independent E2E path.
- Held-out Evaluation includes and passes at least three mismatch and two match poster paths, subject to recorded OCR limitations.
- Unknown, QR_NOT_FOUND and retryable errors are visibly distinct.
- No non-web external action is executed.
- Frontend, Backend and Agent contract checks pass on the release commit.
- Core Iteration 1 regression passes.
- No open S1 or S2 defect remains.
- Deployment smoke and clean-environment setup pass.
- Known limitations, final Evaluation results and the release decision are documented.

## 10. Defect severity

| Severity | Definition | Release rule |
| --- | --- | --- |
| S1 Critical | System cannot start, core flow crashes, secret exposure or unsafe external action occurs. | Immediate stop; release prohibited. |
| S2 High | A committed payload type, embedded QR, context warning or deployment core path fails. | Must be fixed and independently retested. |
| S3 Medium | Important boundary, wording, layout, OCR robustness or evidence issue with a working core path. | Fix if feasible; otherwise document limitation and owner. |
| S4 Low | Minor cosmetic or non-critical documentation issue. | May be deferred with a recorded reason. |

## 11. Evidence and change control

- Evidence filenames use English, a Test ID and ISO date where practical.
- Every result records commit, environment, actual outcome and evidence path.
- Contract changes require synchronized updates to Backend models, Agent models, Frontend types, mocks, tests and documentation.
- Expected Results remain unchanged after execution unless a formally approved contract change is recorded.
- A retest uses the original reproduction steps and records the fix commit or Merge Request.

## 12. Execution sequence

1. Freeze contract and data inventory.
2. Run current Frontend-Backend baseline regression.
3. Integrate the Agent branch through the team integration branch.
4. Run Backend-Agent contract and full automated regression.
5. Run seven-type and robustness E2E tests.
6. Run OCR-enabled held-out context evaluation.
7. Run privacy, failure, cache and consecutive-request tests.
8. Freeze features and execute final regression.
9. Execute deployment, incognito, clean-setup and demo rehearsal tests.
10. Close/retest S1/S2 defects and publish the final release decision.
