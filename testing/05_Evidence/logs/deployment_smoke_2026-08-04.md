# Deployment Smoke Test Evidence

Date: 2026-08-04

Deployment baseline: `main@2d8786c`

Deployment environment:

- Server: `manager-gpu-5090`
- Frontend URL: `http://10.193.0.10:5173`
- Backend URL: `http://10.193.0.10:8000`
- Backend mode: Real Agent
- Backend health result: `{"status":"ok","agent_mode":"real"}`

## Scope

This smoke test validates that the integrated Iteration 1 MVP can run from the deployed server environment and complete the core demo paths.

## Smoke Paths

| Test path | Input | Result |
| --- | --- | --- |
| Frontend home page | `http://10.193.0.10:5173` | Page loaded successfully |
| Benign QR | `data/qr_images/demo/QR_DEMO_001.png` | Result card displayed `Low risk`, score `10/100` |
| Malicious QR | `data/qr_images/demo/QR_DEMO_003.png` | Result card displayed `High risk`, score `85/100` |
| No-QR failure | `data/qr_images/demo/QR_DEMO_005.png` | Controlled error displayed: no QR code was found |

## Evidence Files

Screenshots:

- `testing/05_Evidence/screenshots/deployment_frontend_home_2026-08-04.png`
- `testing/05_Evidence/screenshots/deployment_demo_001_benign_result_2026-08-04.png`
- `testing/05_Evidence/screenshots/deployment_demo_003_malicious_result_2026-08-04.png`
- `testing/05_Evidence/screenshots/deployment_demo_005_qr_not_found_2026-08-04.png`

Video:

- `testing/05_Evidence/videos/deployment_smoke_demo_2026-08-04.webm`

## Result

Deployment smoke test passed. The deployed frontend loaded, the backend reported Real Agent mode, benign and malicious demo QR paths produced result cards, and the no-QR demo image produced a controlled error without crashing the application.

## Access Note

The deployed URL uses `10.193.0.10`, which appears to be an internal server address. Other team members may need Monash VPN / FIT network access, or导师/administrator support for a public reverse proxy, to open the deployment from outside the server network.
