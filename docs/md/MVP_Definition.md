# MVP Definition

**Project:** QR Risk Agent  
**Iteration:** Iteration 1 MVP, with Iteration 2 refinement direction  
**Defined audience:** Public users who receive QR codes and want to check a destination before opening it.  
**Primary value proposition:** Give a non-technical user a quick, understandable risk assessment for a QR code destination without requiring them to manually inspect a suspicious link.

## 1. MVP Goal

The Iteration 1 MVP is the smallest usable and deployable version of the system that still delivers meaningful value and integrates AI-assisted URL risk analysis.

The MVP allows a user to upload a QR code image, have the system decode the embedded URL, send that URL to a risk-analysis Agent, and receive a clear risk result with a score, summary, evidence, and recommendation. In Iteration 1, decoding was validated primarily against clear, front-facing screenshot-style QR images; reliability for real-world phone photographs is a known limitation.

## 2. MVP Scope

### In Scope

| Area | MVP capability | Value delivered |
|---|---|---|
| QR input | User can upload a PNG, JPG, or JPEG QR image up to 5 MB. Iteration 1 is validated primarily with clear, front-facing screenshot-style images. | Matches the core user problem while establishing a controlled first data scope. |
| QR decoding | Backend decodes QR images using OpenCV QRCodeDetector. Clear dataset-style images are supported; phone-taken photographs may fail to decode. | Avoids manual URL entry while making the Iteration 1 decoding boundary explicit. |
| URL validation | Backend accepts only normalized HTTP or HTTPS URLs. | Prevents unsupported or unsafe URL schemes from entering the Agent flow. |
| Risk analysis | Backend calls either Mock Agent or Real Agent through the fixed `agent:analyze_url` contract. | Integrates AI/model-assisted classification into the workflow. |
| Result display | Frontend shows risk level, risk score, decoded URL, summary, binary prediction, and recommendation. | Makes the result understandable for a public user. |
| Error handling | System returns typed errors for invalid URL, unsupported file type, file too large, QR not found, Agent timeout, Agent invalid output, Agent unavailable, and internal error. | Keeps common failure paths controlled and user-readable. |
| Testing | Frontend, backend, Agent, and sandbox policy tests are documented. | Supports the rubric requirement for continuous testing and validation. |

### Out of Scope for Iteration 1

| Deferred item | Reason |
|---|---|
| Manual URL entry in the frontend | QR-only scope keeps the first increment focused and avoids adding a second input path before the QR workflow is stable. |
| Production deployment with public malicious URL browsing | The sandbox service exists but requires Docker/container deployment and infrastructure egress controls before safe live use. |
| User accounts or scan history | Not required for the first usable risk-checking workflow. |
| Automated Trello/GitLab CI/CD pipeline | FIT GitLab CI/CD performance constraints are noted in the backend README; local test commands are documented instead. |
| Guaranteed benign classification | `unknown` is deliberately supported because no-match or stale evidence is not proof of safety. |
| Robust recognition of phone-taken QR photographs | Iteration 1 validation focuses on clear screenshot-style samples. Handling perspective distortion, glare, blur, distance, uneven lighting, and background clutter is deferred to Iteration 2 backend and dataset work. |

## 3. Core User Stories

### US-01: Upload QR Image

**As a** public user,  
**I want** to upload a QR code image,  
**so that** I can check the destination before opening it.

**Acceptance criteria**

- The user can select a PNG, JPG, or JPEG file.
- The selected file name and size are displayed.
- Files over 5 MB are rejected.
- Unsupported file types are rejected before analysis.
- The UI does not show manual URL controls in Iteration 1 QR-only scope.

### US-02: Decode QR Destination

**As a** public user,  
**I want** the system to decode the QR image automatically,  
**so that** I do not need to manually type or inspect the URL.

**Acceptance criteria**

- Clear, front-facing QR screenshots matching the Iteration 1 dataset are decoded by the backend.
- Real-world phone photographs with perspective distortion, glare, blur, distance, uneven lighting, or background clutter may return `QR_NOT_FOUND`; this is a documented Iteration 1 limitation.
- Images without a readable QR return `QR_NOT_FOUND`.
- QR decoding runs outside the event loop so API responsiveness is preserved.
- The decoded URL is validated before Agent analysis.

### US-03: Analyze URL Risk

**As a** public user,  
**I want** the decoded URL to be analyzed for risk,  
**so that** I can make a safer decision before visiting the link.

**Acceptance criteria**

- The backend calls the configured Agent through `REAL_AGENT_CALLABLE=agent:analyze_url` when Real Agent mode is enabled.
- Mock Agent mode is available for stable local development and demo.
- Agent output must contain exactly the required risk-result fields.
- Backend rejects malformed Agent output as `AGENT_INVALID_OUTPUT`.
- Agent calls are concurrency-limited and timeout-controlled.

### US-04: Display Risk Result

**As a** public user,  
**I want** a clear result showing risk level, score, and recommendation,  
**so that** I understand what action to take.

**Acceptance criteria**

- Result displays `low`, `medium`, `high`, or `unknown` risk.
- `unknown` is not presented as safe.
- Risk score is shown from 0 to 100.
- The decoded input URL and final URL are visible.
- Recommendation text is safety-oriented and readable.
- Long URLs and summaries do not break the layout on narrow screens.

### US-05: Handle Errors Safely

**As a** public user,  
**I want** readable error messages when analysis cannot complete,  
**so that** I know whether to retry or choose another file.

**Acceptance criteria**

- Unsupported files, oversized files, missing QR codes, invalid URLs, Agent timeouts, Agent unavailable, and invalid Agent output return typed errors.
- Retry is shown only when the error is retryable.
- The selected QR file is preserved after retryable Agent errors.
- Internal exception details are not exposed to the user.

## 4. MVP Success Criteria

The Iteration 1 MVP is considered successful when:

- A user can open the frontend at `http://localhost:5173`.
- The frontend can send a QR upload to `POST /api/analyze-qr`.
- The backend can decode supported clear QR screenshot images and reject unreadable or invalid image cases safely.
- Iteration 1 success does not require robust decoding of phone-taken QR photographs; that capability is planned for Iteration 2.
- The backend can call Mock or Real Agent mode and return the fixed response schema.
- The frontend can display low, medium, high, and unknown outcomes.
- The system does not crash on the common demo paths.
- Tests and validation evidence are documented in the shared project folder.

## 5. MVP Release Gate and Scope Control

The team used a release-gate approach during Iteration 1 rather than treating separate module tests as sufficient for release. Early QA records showed that backend, Agent, data, and frontend branch-level tests were passing, but the system was still marked `Not Ready` because several integration and validation items were unresolved.

Key release-gate checks included:

- Backend API tests for BE-T01 to BE-T10.
- Agent and sandbox worker tests for AG-T01 to AG-T08.
- Frontend QR workflow tests for FE-T01 to FE-T10.
- Dataset structure checks for development, evaluation, and demo splits.
- End-to-end frontend-backend-Agent integration checks.
- Smoke-test readiness after a runnable deployment address was available.
- Clean-clone and README verification after frontend, backend, and Agent integration.

The release decision changed only after the critical MVP path became demonstrable: QR upload, backend decode, URL validation, Mock Agent integration, typed response handling, and frontend result display. This kept the MVP small but reliable, which aligns with the rubric requirement for a usable and deployable first increment.

## 6. Iteration 1 Process Evidence

The project records show that the MVP scope was actively managed during development:

- The data branch was merged to `main` after fixing demo image paths, normalising CSV image paths to Linux-style relative paths, replacing `QR_EVAL_014` with a true decode-failure sample, and aligning dataset decoding with OpenCV.
- Backend regression testing was repeated after the dataset update. The latest recorded main-branch check passed 32 unit and concurrency tests, confirmed all 46 QR sample states, matched all 24 successful decoded URLs exactly, and returned `QR_NOT_FOUND` for all 22 expected failure samples. These results measure the existing dataset and do not establish robustness for phone-taken QR photographs.
- Frontend development and tests were completed and merged to `main` after changing only the `frontend/` folder.
- Because the real Agent classification accuracy still needed improvement, the team chose to use Mock Agent mode to unblock frontend-backend integration, then connect the real Agent later through the same backend contract.
- Frontend-backend integration was completed and pushed to `feat/frontend-backend-integration`.

## 7. Design Choices Linked to the MVP

| Decision | Reason | Audience impact |
|---|---|---|
| QR-only frontend workflow | Keeps the first iteration focused on the most distinctive risk scenario. | Reduces confusion for public users and supports a simple demo path. |
| Clear risk levels plus numeric score | Combines quick interpretation with extra detail. | Users can understand both severity and confidence-like magnitude. |
| Conservative `unknown` state | Avoids falsely presenting insufficient evidence as safe. | Supports safer user decision-making. |
| Frontend calls backend only | Keeps API keys and model integrations out of the browser. | Improves privacy and security. |
| Fixed backend-Agent contract | Allows frontend/backend/Agent work to proceed independently. | Reduces integration risk and improves maintainability. |
| Mock Agent mode | Enables repeatable testing and classroom demo without live API keys. | Improves reliability during assessment. |

## 8. Iteration 2 Refinement Direction

Iteration 2 should build on the working MVP rather than changing its core workflow. The priority should be robustness and evidence quality:

- Deploy and smoke-test the isolated `sandbox_worker` service.
- Add retry/backoff for transient reputation-provider failures.
- Improve structured logging for per-tool latency and fallback activation.
- Expand held-out QR and URL test data, including phone-taken QR photographs across devices, angles, distances, lighting conditions, glare, blur, and background clutter, plus newly created phishing-like URL fixtures.
- Improve the backend OpenCV decoding pipeline for real-world photos by evaluating preprocessing and fallback strategies such as perspective correction, resizing, grayscale and contrast enhancement, denoising or sharpening, and adaptive thresholding; record before-and-after decode results.
- Consider reintroducing manual URL input only after the QR workflow remains stable.
- Improve Trello tracking by linking every Iteration 2 card to feedback, acceptance criteria, tests, and evidence.
