# Project Retrospective

**Project:** QR Risk Agent  
**Iteration:** Iteration 1  
**Retrospective focus:** What went well, what challenges were faced, and how the team can improve its process for the next iteration.

## 1. Retrospective Summary

Iteration 1 delivered a usable QR-risk-checking MVP with a React frontend, FastAPI backend, QR decoding, fixed API contracts, Mock/Real Agent support, documented tests, and a dataset for validation. The strongest outcome was the clear separation between frontend, backend, Agent, and sandbox responsibilities, which allowed the system to remain testable even when live AI/provider services were not always available. However, QR decoding reliability was validated mainly on clear screenshot-style dataset images, and phone-taken QR photographs were often not recognized.

The main improvement areas are process discipline and real-world input robustness. Trello should show clearer backlog prioritisation, owners, acceptance criteria, and test evidence from the beginning of each story, not only after implementation. Iteration 2 should treat phone-photo QR recognition as a P1 improvement alongside sandbox deployment, retry/backoff for transient provider failures, and stronger evaluation evidence.

## 2. Process Evidence from Iteration 1

The team's working notes show a realistic iteration path: the project did not move directly from module-level completion to release. Instead, the release gate stayed closed until blocking integration and validation items were resolved.

| Stage | What happened | Retrospective meaning |
|---|---|---|
| First QA checkpoint | Backend, Agent, Data, and Frontend branch tests passed, but the release decision remained `Not Ready`. | The team avoided treating isolated test success as enough for a system demo. |
| Blocker tracking | Open items included demo CSV path errors, missing validation-result actual columns, incomplete frontend result-state rendering, retry UI verification, long-URL responsive check, E2E tests, deployment smoke test, and clean-clone verification. | The team had useful issue visibility, but these blockers should have been reflected more explicitly in Trello from the start. |
| Dataset correction | The data branch fixed OpenCV alignment, demo paths, Linux-style CSV paths, and the incorrect `QR_EVAL_014` failure label. | Data quality became a real engineering task, but the resulting validation set still underrepresents real-world phone photographs. Passing the dataset therefore does not prove phone-photo robustness. |
| Backend regression | After dataset updates, 32 backend unit/concurrency tests passed; 46 QR sample states matched expectation; 24 successful URLs matched exactly; 22 expected failures returned `QR_NOT_FOUND`. | Re-running backend regression after data changes reduced integration risk. |
| Integration sequencing | Because real Agent classification accuracy still needed improvement, the team used Mock Agent mode to unblock frontend-backend integration. | The team protected the demo path while preserving the real Agent integration contract. |
| Integration completion | Frontend-backend integration was completed and pushed to `feat/frontend-backend-integration`. | The MVP became demonstrable through the core QR upload and analysis workflow. |

## 3. What Went Well

| Area | Reflection | Evidence |
|---|---|---|
| MVP focus | The team kept Iteration 1 focused on the QR image upload workflow instead of expanding into multiple input modes too early. | Frontend README documents QR-only scope; UI omits manual URL controls. |
| Clear architecture | The system has a clean separation: frontend -> backend -> Agent, with sandbox as an optional isolated service. | Root README and module READMEs define boundaries. |
| Stable API contract | The backend exposes a small fixed API surface and validates Agent output strictly. | `/api/health`, `/api/analyze-url`, `/api/analyze-qr`; strict Pydantic schemas. |
| AI integration boundary | The Agent accepts one normalized URL and returns a fixed eight-field result. | Agent README and backend handoff document define the contract. |
| Safe fallback behavior | Unknown is treated conservatively and is not presented as safe. | Agent design and frontend tests cover unknown handling. |
| Testing culture | Test plans and results were documented across frontend, backend, Agent, and sandbox policy code. | Frontend: 24 tests passed; backend: 32 tests passed; Agent report: 45/45 Agent tests and 7/7 sandbox policy tests. |
| Dataset traceability | The project includes development, evaluation, and demo QR images with metadata and validation results. | `data/README.md` documents 46 cases. |
| Demo readiness | Mock Agent mode allows a stable demo path even without live provider credentials. | Backend `.env.example` and Agent adapter support Mock/Real modes. |
| Integration risk management | The team used Mock Agent mode to complete frontend-backend integration while real Agent accuracy was still improving. | `feat/frontend-backend-integration` was pushed after the core path was connected. |

## 4. Challenges Faced

| Challenge | Impact | Response |
|---|---|---|
| Balancing ambition with MVP scope | Manual URL input, sandbox browsing, live reputation providers, and model orchestration could have expanded the first iteration too much. | The frontend was kept QR-only while backend and Agent contracts remained extensible. |
| Live provider uncertainty | DeepSeek, Safe Browsing, and VirusTotal availability, stale evidence, API limits, and transient failures can affect classification. | Agent guardrails return `unknown` when evidence is insufficient; Mock Agent supports repeatable development. |
| Sandbox deployment complexity | Safe browser inspection needs container hardening and network egress controls. | `sandbox_worker` was implemented and unit-tested, but full live deployment is deferred until infrastructure is ready. |
| Environment mismatch | The project baseline is Python 3.11, while some local machines may have newer Python versions that can break pinned dependencies. | Documentation specifies Python 3.11.x and provides setup commands. |
| Coordinating module handoff | Frontend, backend, and Agent needed to agree on exact response fields and error behavior. | `backend/INTERFACE_HANDOFF.md` documented the fixed API and Agent contract. |
| Trello process evidence | Rubric requires visible backlog management, user stories, acceptance criteria, and up-to-date status. | Iteration 2 should improve Trello discipline by linking every card to acceptance criteria, owner, test evidence, and status. |
| Dataset consistency | Demo paths, CSV path style, and one evaluation label initially did not match the OpenCV backend behavior. | Dataset fixes were merged to `main`, then backend and QR regression tests were repeated. |
| Real-world QR photo recognition | Complete QR codes photographed with a phone may return `QR_NOT_FOUND` because of perspective, glare, blur, distance, uneven lighting, or background clutter. | The limitation is documented rather than hidden. OpenCV preprocessing and decoding improvements, together with a representative phone-photo dataset, are deferred to Iteration 2. |
| Release-gate clarity | Early module tests passed, but E2E, smoke testing, retry UI, and clean-clone verification were still pending. | The team kept the decision as `Not Ready` until the core integration path became demonstrable. |

## 5. Feedback Taken Forward

Iteration 1 testing identified a concrete limitation: the current OpenCV pipeline is reliable for clear screenshot-style QR codes in the dataset but often returns `QR_NOT_FOUND` for complete QR codes photographed with a phone. The Iteration 2 rubric places strong weight on refinement from Iteration 1 feedback, so this finding and other mentor, peer, or rubric feedback should be recorded directly in Trello and converted into one of:

- A bug fix card
- A robustness improvement card
- A UX improvement card
- A testing/documentation card
- A deferred backlog item with a clear reason

Feedback-to-action mapping for Iteration 2:

| Feedback theme | Iteration 2 action |
|---|---|
| Need stronger real-world risk evidence | Deploy and smoke-test sandbox worker with controlled fixture pages. |
| Unknown results are difficult for users to interpret | Improve unknown result wording and add clearer cautious recommendations. |
| Provider failures affect demo reliability | Add bounded retry/backoff and provider status logging. |
| Need clearer project control evidence | Update Trello with owners, labels, acceptance criteria, test evidence, and screenshots. |
| Need stronger documentation | Keep MVP, technical documentation, API contract, test results, and retrospective updated in `docs/`. |
| Phone-taken QR photographs are not decoded reliably | Expand the dataset with representative phone photos, improve the backend OpenCV preprocessing and decoding pipeline, and compare decode results against the Iteration 1 baseline. |

## 6. Process Improvements for Iteration 2

| Improvement | How to apply it | Definition of done |
|---|---|---|
| Start each story with acceptance criteria | No card moves into Doing until it has a user story, priority, owner, and acceptance criteria. | Trello card has checklist completed before coding starts. |
| Keep one clear owner per task | Assign one responsible team member to each implementation task, even when others review. | No Iteration 2 task has multiple primary owners. |
| Link tests to stories | Each story includes planned test cases before implementation and actual evidence after implementation. | Card links to test file, test result, screenshot, or API response evidence. |
| Update documentation continuously | Documentation changes are included with related feature or test changes. | `docs/` and module READMEs stay aligned with current behavior. |
| Use feedback as backlog input | Mentor/peer feedback becomes labelled Trello cards. | Feedback cards are prioritized and moved into Iteration 2 To Do or Deferred. |
| Protect demo reliability | Maintain Mock Agent mode and a known set of demo QR files. | Demo script works without requiring live provider success. |
| Improve robustness before adding scope | Prioritize sandbox deployment, retries, logging, and error wording over optional new features. | Common paths do not crash and transient failures remain controlled. |
| Make release gates explicit | Keep a visible release decision card with blockers, pass/fail status, and evidence links. | The team can explain why the system is Ready or Not Ready at any checkpoint. |
| Validate with representative real-world inputs | Capture phone photos across devices, angles, distances, lighting conditions, glare, blur, and backgrounds before declaring QR decoding robust. | A documented test matrix reports baseline and revised decode outcomes, including remaining failure cases. |

## 7. Iteration 2 Priorities

| Priority | Item | Rationale |
|---|---|---|
| P1 | Deploy and validate sandbox worker using controlled fixtures | Improves analysis of previously unseen URLs and supports the AI integration story. |
| P1 | Add retry/backoff for transient VirusTotal/provider failures | Improves reliability without weakening conservative safety behavior. |
| P1 | Improve Trello evidence and documentation traceability | Directly targets rubric criteria for planning and project documentation. |
| P2 | Add structured provider/tool latency logging | Helps diagnose slow or failed Agent decisions. |
| P1 | Improve OpenCV QR decoding and expand the phone-photo dataset | Addresses a demonstrated Iteration 1 limitation using representative real-world captures and recorded before-and-after results. |
| P2 | Improve unknown-state UX copy | Helps public users understand cautious next steps. |
| P3 | Consider manual URL frontend input | Useful extension, but lower priority than making QR workflow robust. |

## 8. Retrospective Action Items

| Action item | Owner | Target iteration | Acceptance criteria |
|---|---|---|---|
| Convert mentor and peer feedback into Trello cards | Project coordinator | Iteration 2 planning | Each feedback item has a card, label, priority, and decision. |
| Add Trello checklist template for user stories | Project coordinator | Iteration 2 planning | Template includes story, acceptance criteria, tests, owner, evidence, and done definition. |
| Validate sandbox worker in Docker | Agent/sandbox owner | Iteration 2 build | Health check passes and controlled fixture smoke test is documented. |
| Add provider retry/backoff | Agent owner | Iteration 2 build | Transient provider failure is retried within timeout budget and tested. |
| Improve real-world QR photo decoding | Backend/data owner | Iteration 2 build | Dataset includes representative phone photos across devices and capture conditions; OpenCV preprocessing and decoding changes are tested against a recorded baseline; remaining failures are documented. |
| Update run sheet for Windows and Unix | Backend/integration owner | Iteration 2 documentation | Setup commands are accurate for both environments. |
| Add final demo checklist | Whole team | Iteration 2 demo | Demo QR files, backend health, frontend URL, and expected results are recorded. |
| Add release decision card | Project coordinator | Iteration 2 planning | Release card lists open blockers, latest test evidence, smoke-test status, and final decision. |

## 9. Retrospective Conclusion

Iteration 1 achieved the most important MVP outcome: a working and testable QR risk analysis flow with clear system boundaries and controlled failure behavior for the validated screenshot-style data scope. It also revealed that this scope does not represent many real phone captures. The best path to a stronger Iteration 2 system is to improve OpenCV decoding and the phone-photo dataset, refine the existing workflow, improve live evidence collection, make provider failures more resilient, and keep Trello and documentation updated as project-control evidence throughout the iteration.
