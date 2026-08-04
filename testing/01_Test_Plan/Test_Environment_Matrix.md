# Test Environment Matrix

Update this file whenever a test round is executed.

| Environment ID | Date | Git Commit | Frontend URL | Backend URL | Agent Mode | Browser | Python | Node | Dataset Version | Tester | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ENV-LOCAL-MOCK-001 | 2026-08-03 | TBD | http://localhost:5173 | http://localhost:8000 | Mock | TBD | 3.11.x | 20.x | development v1.0 | qingzhou | Initial planned local mock environment. |
| ENV-LOCAL-MOCK-002 | 2026-08-04 | `2d8786c` | http://127.0.0.1:5173 | http://127.0.0.1:8000 | Mock | curl/service smoke | 3.11.15 | 24.14.0 | 46 rows: development/evaluation/demo | Siyu Liu | Backend, frontend, dataset, and local service smoke passed. |
| ENV-LOCAL-REAL-001 | TBD | `2d8786c` | http://localhost:5173 | http://localhost:8000 | Real | TBD | 3.11.15 | 24.x | 46 rows: development/evaluation/demo | Siyu Liu | Pending local `backend/.env` provider keys. |
| ENV-DEPLOYED-REAL-001 | 2026-08-04 | `2d8786c` | http://10.193.0.10:5173 | http://10.193.0.10:8000 | Real | Playwright/Chrome smoke | 3.11 via conda | server npm/Vite | 46 rows: development/evaluation/demo | Siyu Liu | Deployment smoke passed; external access may require VPN or reverse proxy. |
