# Iteration 2 Project Retrospective

**Project:** QR Risk Agent  
**Iteration:** Iteration 2  
**Document status:** Initial draft  
**Retrospective focus:** What went well, what challenges the team faced, and how the process can improve in the next iteration.

## 1. Retrospective Summary

Iteration 2 successfully responded to Ray's studio feedback: the project no longer treats QR codes as Web URLs only. The code now supports a multi-type QR analysis workflow covering Web URLs, payment payloads, WeChat contact cards, app deep links, plain text, Wi-Fi configuration, and unknown content. The strongest outcome is that the team expanded product value while preserving the Iteration 1 upload flow and URL compatibility.

The team also improved its development process under uncertainty. Because the final Iteration 2 dataset was not ready at the beginning, the team used a contract-first and seed-data approach: define the shared interface, prepare at least one sample per payload type, let frontend, backend, and Agent development proceed in parallel, then replace or expand fixtures as the dataset matured. This reduced blocking between modules and made integration possible before every final image was available.

The main process challenges were dataset maturity, context-label correctness, OCR reliability, and documentation timing. The team had to revise early assumptions about context match/mismatch labels, repair schema alignment problems, and accept that realistic generated backgrounds may look better but can reduce OCR accuracy. Documentation also lagged behind implementation, so the final documentation work needed to gather decisions from README files, testing notes, implementation records, dataset updates, and team discussion records.

## 2. What Went Well

| Area | What went well | Evidence |
|---|---|---|
| Feedback-driven scope | Ray's question about payment QR, WeChat contact QR, and Wi-Fi QR became the core Iteration 2 direction. | The implemented payload set now covers the original URL type plus six additional categories. |
| Contract-first parallel work | The team froze the key V2 response, payload, evidence, tool-run, and error boundaries before the final dataset was complete. | Shared interface guidance allowed frontend, backend, Agent, and testing work to proceed with mocks and seed fixtures. |
| Seed dataset unblocked development | Early development data provided at least one example per payload type, so implementation did not wait for every evaluation/demo image. | Development images and metadata were placed under `data/qr_images/development/iteration2/`, `data/dataset_iteration2.csv`, validation CSVs, and `payload_fixtures.jsonl`. |
| Preserved MVP flow | The team extended the system without changing the user's basic workflow: upload one QR image and read the assessment. | `/api/analyze-qr` remains the main endpoint and the frontend remains a single upload-result flow. |
| Additive architecture | Iteration 2 introduced V2 contracts and `analyze_payload` without removing the Iteration 1 URL callable. | `agent.analyze_url` remains available; `agent.analyze_payload` is additive. |
| Clear component ownership | Backend owns decoding/classification/redaction; Agent owns assessment; frontend owns presentation. | Root/module READMEs and code structure show stable boundaries. |
| Safety-first non-Web handling | Payment/contact/app/Wi-Fi payloads are never executed. | Agent static inspection and frontend "No automatic action" behaviour match the safety goal. |
| Redaction discipline | Sensitive tokens, payment payloads, URL queries, and Wi-Fi passwords are not exposed publicly. | Backend V2 response mapping builds public `PayloadView` fields. |
| Dataset expansion | The data folder now contains a multi-type Iteration 2 dataset with fixtures, embedded posters, variants, and validation outputs. | `data/README.md` records 101 Iteration 2 images across 55 base cases. |
| Dataset correction based on review | The team noticed that early data did not include enough mismatch examples and that QR-only images were being treated as if they had semantic background context. | Later dataset updates separated real OCR-readable poster context from neutral QR-only variants. |
| Frontend V2 support | The UI can render all seven payload types and context warnings. | `frontend/testing/Iteration2_Frontend_Test_Cases.md` records V2 adapter/UI/integration checks. |
| Frontend-backend integration | Integration work verified seven clear development images, embedded demo images, browser upload flows, redaction, unknown handling, and narrow viewport layout. | The integration notes record successful live API/browser checks and frontend regression results. |
| Backend/API foundation | Backend work covered Iteration 2 contract setup, raw payload decoding/classification, optional OCR, V2 `/api/analyze-qr`, Agent adapter, error handling, redaction, and TTL cache. | Team discussion records and backend tests show the backend supported both mock and compatibility URL adapter paths during integration. |
| Agent policy clarity | The non-Web mismatch scoring policy is explicit and limited to approved categories. | `agent/docs/Iteration2_Agent_Implementation.md` records high/medium mismatch rules and null binary prediction for non-Web cases. |
| Deployment awareness | The team identified operational dependencies instead of assuming local success would equal deployment success. | Discussion records called out Docker Desktop, sandbox configuration, shared secrets, Tesseract OCR, provider keys, and frontend/backend origin matching. |

## 3. Challenges Faced

| Challenge | Impact | Response |
|---|---|---|
| Turning broad feedback into a bounded MVP | "Support more QR types" could easily become an open-ended QR standard project. | The team defined seven supported types and returned `unknown` for unsupported structures. |
| Data was not fully ready at the start | Frontend, backend, and Agent could have blocked each other while waiting for final images. | The team used contract-first, mock-first, and seed-data development so each module could start with stable examples. |
| Some QR categories were hard to source | Payment, contact, app deep-link, Wi-Fi, and opaque payload examples could not all be safely collected from real services. | The team used controlled or synthetic fixtures and documented that test data must not contain real payment accounts, personal tokens, or real Wi-Fi secrets. |
| Evaluation data initially lacked mismatch coverage | Context-payload consistency could not be meaningfully evaluated if all evaluation cases were match/neutral. | The dataset was reviewed and improved so mismatch scenarios could be represented more deliberately. |
| Context labels were initially too broad | QR-only, rotated, blurred, or low-resolution images were sometimes treated as if they had semantic background context. | The team clarified that only text physically present and OCR-readable in an image can support `match` or `mismatch`; other variants should be `neutral` or `not_assessed`. |
| Balancing safety and usefulness | Non-Web QR codes are meaningful, but executing them would be unsafe. | The system inspects and explains non-Web payloads without action buttons or execution. |
| Context comparison depends on OCR quality | Tesseract may be unavailable or may extract poor text from posters. | OCR is represented as factual context with `success`, `empty`, or `unavailable`; the Agent can return `not_assessed`. |
| Realistic background images conflicted with OCR | More realistic or AI-generated poster backgrounds looked better but could reduce OCR accuracy and make automated context comparison less reliable. | The team prioritised simple, OCR-readable poster text for the MVP and deferred richer poster generation until the main flow was stable. |
| Dataset and policy alignment | Original labels and risk expectations needed to match the final approved context-risk policy. | The dataset README and Agent implementation record document the approved risk policy. |
| Frontend/backend contract mapping | Internal classifier details were not identical to the frozen public V2 details. | Backend mapping now converts internal parser facts into public contract fields before the frontend receives them. |
| Integration exposed schema mismatches | The seven payload-specific `details` objects had to match the frozen shared contract exactly. | Integration work corrected backend response mapping so frontend types could render all payloads consistently. |
| Context mismatch was not always verifiable in live local runs | Some local environments did not have Tesseract OCR installed, so real mismatch detection could not be fully demonstrated there. | The team recorded OCR-dependent checks separately and treated unavailable OCR as `not_assessed` rather than faking a match/mismatch. |
| Documentation lag | Code, tests, and dataset updates moved ahead of project-level docs. | This new Iteration 2 folder adds the MVP definition, technical documentation, and retrospective without changing Iteration 1 docs. |
| Live provider uncertainty | Web URL analysis still depends on optional external providers and sandbox availability. | Mock mode and deterministic fallback keep demos stable; provider absence is represented in tool runs. |
| Sandbox and deployment setup is easy to misconfigure | A plain `docker compose up` is not enough for the hardened sandbox path, and missing shared secrets or OCR tools can change runtime behaviour. | Deployment notes require the documented sandbox setup, matching shared secret, provider keys in local secrets, and `tesseract --version` verification. |
| Real-world coverage limits | The dataset includes strong fixtures but still cannot represent every real payment, contact, Wi-Fi, poster, or phone-photo QR condition. | Next iteration should add more real-world held-out images and document failure cases. |

## 4. Process Reflection

Iteration 2 shows that the team made a good technical decision by extending the existing architecture instead of replacing it. The backend V2 contract, Agent `analyze_payload` route, frontend discriminated union types, and dataset schema all point in the same direction. This made the product response to Ray's feedback concrete rather than only conceptual.

The strongest process decision was to avoid waiting for a perfect dataset. The team first created or collected simple examples for each category, shared the expected data locations and validation CSV files, and allowed the frontend/backend/Agent owners to develop against stable contracts. As better data became available, the team updated the dataset, merged it into the main branch, and used the same public API rather than changing frontend logic every time the data changed.

The team also learned that dataset work is not just file collection. The labels had to reflect what the runtime system can actually observe. A CSV scenario description is useful for evaluation, but it cannot be treated as runtime evidence. Only OCR-readable image text can support context comparison. This distinction improved the fairness of context-payload consistency testing and prevented the system from appearing more capable than it really was.

However, the work also shows a sequencing issue. Documentation should have been updated alongside the implementation and tests. Because the Iteration 2 documents were not created earlier, some decisions are now spread across module READMEs, testing notes, dataset notes, and code comments. The next iteration should treat documentation as part of the definition of done for each story.

## 5. What We Learned

| Learning | Why it matters |
|---|---|
| A QR code is not just a URL container. | The product must explain decoded actions, not only links. |
| Contract-first development reduces waiting. | Stable API shapes and mock examples let modules progress while data is still changing. |
| Seed data is useful, but evaluation data needs stricter design. | Development examples unblock implementation, but held-out evaluation must include realistic match, mismatch, neutral, and failure cases. |
| Non-Web QR analysis should be static by default. | Executing payment/contact/app/Wi-Fi actions would violate the safety purpose of the tool. |
| Context mismatch is a valuable risk signal. | A poster can say "information" while the QR decodes to payment, contact, or credential-related action. |
| Context evidence must be observable at runtime. | Dataset labels and scenario notes cannot replace OCR text extracted from the actual uploaded image. |
| `unknown` is a necessary safe outcome. | Unsupported payloads, missing OCR, stale provider evidence, and ambiguous context should not be labelled safe. |
| Redaction is part of the product, not just security cleanup. | Users need useful details, but the response must avoid leaking secrets or tokens. |
| Contract tests reduce integration risk. | Strict V2 models and frontend adapters make multi-type expansion manageable. |
| Visual realism can conflict with machine readability. | Rich generated backgrounds may look better for a demo but can hurt OCR and slow the core feature work. |

## 6. Improvements for the Next Iteration

| Improvement | How to apply it | Definition of done |
|---|---|---|
| Update docs with every story | Add documentation tasks to each Trello card or backlog item. | Code, tests, dataset notes, and project docs are updated before a card moves to Done. |
| Maintain a feedback-to-feature table | Record Ray/mentor/peer feedback and map it to MVP scope, implementation, tests, or deferred backlog. | Every feedback item has an owner, decision, and evidence link. |
| Strengthen real-world QR coverage | Add more phone photos, printed posters, glare, blur, distance, and low-light cases. | Dataset report shows before/after decode and OCR outcomes. |
| Design evaluation data before final scoring | Include match, mismatch, neutral, unknown, decode-failure, and OCR-unavailable cases in the held-out set. | Evaluation report shows coverage by payload type, context status, image condition, and expected action. |
| Keep context labels tied to real image content | Mark only images with OCR-readable surrounding text as match or mismatch. | QR-only and image-quality variants without semantic background are labelled neutral/not assessed. |
| Add OCR environment checks | Include a setup check that reports whether Tesseract is available. | Run sheet tells testers whether context comparison is expected to work. |
| Rerun full regression before submission | Use the final environment, not only recorded earlier test results. | Backend, frontend, Agent, sandbox policy, build, and compile checks are recorded with date and command. |
| Improve provider/sandbox observability | Record per-tool statuses and latency without secrets. | Demo evidence can explain why a result is high, low, or unknown. |
| Keep non-Web policy conservative | Only add calibrated scores for cases the team can justify and test. | New non-Web risk rules include rationale, fixture, test, and documentation update. |
| Separate polish work from core evidence | Treat realistic poster generation as optional after OCR and V2 analysis are stable. | Core dataset remains OCR-readable; enhanced visual assets are tested separately for OCR impact. |

## 7. Next Iteration Priorities

| Priority | Item | Rationale |
|---|---|---|
| P1 | Finalise and rerun full Iteration 2 regression evidence | Submission should rely on current, reproducible results. |
| P1 | Complete held-out context evaluation coverage | The system should be judged on unseen match/mismatch examples, not only development or demo fixtures. |
| P1 | Add more real-world context images | Ray's feedback is about realistic QR use, not only clean generated fixtures. |
| P1 | Make Tesseract/OCR setup clearer | Context mismatch is only meaningful when OCR is available. |
| P2 | Expand supported payment/contact/app patterns cautiously | More coverage improves usefulness, but unsupported cases should remain `unknown`. |
| P2 | Improve demo run sheet for seven payload types | Assessors should see each new payload type in a predictable demo path. |
| P2 | Smoke-test sandbox worker with controlled Web fixtures | Strengthens Web URL analysis beyond reputation-only evidence. |
| P3 | Consider user-facing explanation refinements | Unknown/not assessed wording can be made clearer after more user testing. |
| P3 | Explore richer embedded poster visuals after OCR baseline is stable | Visual polish should not reduce OCR accuracy or hide core evaluation behaviour. |

## 8. Retrospective Action Items

| Action item | Owner | Target | Acceptance criteria |
|---|---|---|---|
| Finalise Iteration 2 docs folder | Documentation owner | Iteration 2 submission | MVP definition, technical documentation, and retrospective exist without editing Iteration 1 docs, and each document points to its source evidence. |
| Create a seven-type demo checklist | Integration/demo owner | Before presentation | One demo case per payload type is listed with expected UI result, known limitations, and test file path. |
| Rerun automated tests | Component owners | Before release decision | Backend, frontend, Agent, sandbox policy, build, and compile results are recorded with date, command, environment, and output summary. |
| Verify Tesseract availability | Backend/integration owner | Before context demo | Setup/run sheet states whether OCR is enabled and shows one mismatch sample if available. |
| Validate context labels against image content | Data/testing owner | Before final evaluation | Match/mismatch labels are used only when surrounding image text is present and expected to be OCR-readable. |
| Document dataset revision history | Data/testing owner | Iteration 2 submission | Dataset document explains seed data, development data, evaluation data, demo data, schema fixes, and mismatch additions. |
| Link feedback to Trello cards | Project coordinator | Next planning session | Each mentor feedback item has a card, owner role, priority, status, and evidence link. |
| Expand real-world dataset | Data/backend owner | Next iteration | Additional images cover phone captures and printed/poster contexts with recorded decode/OCR outcomes. |

## 9. Conclusion

Iteration 2 made the product more realistic and more aligned with QR-code risks in daily life. The project now recognises that QR codes can represent payments, contacts, app actions, text, Wi-Fi configurations, unknown opaque payloads, and Web URLs. The team made strong safety choices: do not execute non-Web actions, redact sensitive details, keep unsupported cases unknown, and compare visible context only when OCR evidence exists.

## 10. References Used

This draft was prepared from:

- `README.md`
- `docs/README.md`
- `docs/md/Project_Retrospective.md`
- `docs/md/MVP_Definition.md`
- `backend/README.md`
- `frontend/README.md`
- `agent/README.md`
- `data/README.md`
- `sandbox_worker/README.md`
- `agent/docs/Iteration2_Agent_Implementation.md`
- `frontend/testing/Iteration2_Frontend_Test_Cases.md`
- `backend/testing/backend_test_result.md`
- `backend/testing/qr_decode_result.md`
- `agent/docs/Agent_Design_and_Validation_Report.md`
- anonymised Iteration 2 team discussion screenshots supplied with this review request
- `backend/app/contracts/models_v2.py`
- `backend/app/services/payload_classifier.py`
- `backend/app/api/routes.py`
- `agent/multitype.py`
- `frontend/src/components/PayloadDetails.tsx`
