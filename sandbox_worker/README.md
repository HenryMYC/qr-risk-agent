# Sandbox Worker

The Sandbox Worker is a separate authenticated FastAPI service that uses headless Playwright/Chromium to collect bounded facts from one HTTP(S) page. It is a tool used by the Web URL Agent; it is not used for payment, contact, app, text, Wi-Fi, or unknown payloads.

## Runtime model

```text
Backend process
  -> in-process Agent
       -> HTTP POST /inspect with shared token
            -> sandbox-worker container
                 -> one long-lived Chromium process
                 -> fresh BrowserContext for this request
                 -> bounded navigation and extraction
                 -> close BrowserContext
            <- structured JSON only
```

The current implementation does **not** create and delete one Docker container per analysis. The container and Chromium process stay running. Each `/inspect` request receives a fresh ephemeral browser context, which is closed after the result. This is cheaper than a container per request while still avoiding a persistent page profile between inspections.

The worker does not make the final risk decision and does not call DeepSeek. It returns observations to the Agent, which combines them with other evidence and deterministic guardrails.

## What the browser inspects

For one navigation, `browser.py` can return:

- final URL and bounded redirect chain;
- HTTP status and page title;
- up to the configured number of visible-text characters;
- password-field, form, and iframe counts;
- cross-domain form-action hosts;
- external domains observed in requests;
- blocked-request count;
- popup and download attempts;
- bounded evidence codes for patterns such as credential forms, cross-domain submissions, urgent credential language, multiple redirects, prompt-injection-like page text, and unusual iframe counts.

It does not click links, fill or submit forms, enter credentials, accept downloads, grant browser permissions, persist cookies/profile state, or return raw HTML. Popups are closed, downloads are cancelled, dialogs are dismissed, service workers are blocked, and media/font requests are blocked.

JavaScript is enabled because many modern pages need it for meaningful inspection. Therefore the worker must remain isolated and resource-limited.

## HTTP contract and authentication

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Process health and whether a shared secret is configured |
| `POST` | `/inspect` | Inspect one URL supplied as `{"url":"https://..."}` |

`POST /inspect` requires:

```text
X-Sandbox-Token: <SANDBOX_SHARED_SECRET>
```

An empty worker secret makes inspection unavailable with HTTP 503. A mismatched token returns 401. The same secret must be set in `sandbox_worker/.env` and the Backend/Agent environment, but the two files must not be committed.

## Network policy

`network_policy.py` accepts only HTTP and HTTPS, denies embedded URL credentials, and permits only configured TCP ports. Unless a hostname is explicitly listed as a controlled fixture, every resolved address must be a global IP; private, loopback, link-local, reserved, multicast, and unspecified addresses are rejected.

The same policy is applied to the initial URL, browser subrequests, and the final page URL. Requests beyond `SANDBOX_MAX_REQUESTS` are blocked.

`SANDBOX_ALLOWED_HOSTS` is **not** a production domain allow-list. It is a development-fixture bypass for the normal global-IP resolution check. Never add wildcards, untrusted hosts, or broad production targets.

Application-level DNS checks cannot completely prevent DNS rebinding. A public deployment also needs infrastructure egress controls that block private, loopback, link-local, reserved, and cloud metadata networks. Those firewall/proxy rules are not implemented by this repository.

## Configuration

Copy the template:

```bash
cp sandbox_worker/.env.example sandbox_worker/.env
```

| Variable | Default | Enforced range or meaning |
|---|---:|---|
| `SANDBOX_SHARED_SECRET` | empty | Required for `/inspect`; use a long random secret |
| `SANDBOX_NAVIGATION_TIMEOUT_MS` | `12000` | 1,000-60,000 ms Playwright navigation timeout |
| `SANDBOX_OVERALL_TIMEOUT_SECONDS` | `18` | 2-120 s request timeout |
| `SANDBOX_SETTLE_MS` | `1000` | 0-5,000 ms wait after DOM content load |
| `SANDBOX_MAX_REQUESTS` | `100` | 1-500 browser requests |
| `SANDBOX_MAX_TEXT_CHARS` | `4000` | 100-10,000 visible-text characters |
| `SANDBOX_ALLOWED_PORTS` | `80,443` | Permitted destination TCP ports |
| `SANDBOX_ALLOWED_HOSTS` | empty | Exact controlled-fixture bypass names only |
| `SANDBOX_CHROMIUM_EXECUTABLE` | empty | Optional non-default Chromium path |

Generate a secret without committing or printing it in documentation:

```bash
openssl rand -hex 32
```

## Image and container controls

`docker/sandbox/Dockerfile` uses Microsoft's pinned Playwright Python `v1.60.0-noble` image, installs the worker dependencies, runs as `pwuser`, and starts one Uvicorn worker on port 9000.

The validated runtime adds:

- Chromium's matching official seccomp profile;
- non-root user;
- read-only root filesystem and bounded `/tmp`;
- all Linux capabilities dropped, with only `SYS_CHROOT` restored for Chromium's sandbox in the validated Docker Desktop path;
- `no-new-privileges`;
- PID, memory, CPU, and shared-memory limits;
- no host volume, Docker socket, or provider credentials;
- loopback-only host port publishing.

The root `docker-compose.yml` defines only this worker and is useful for building the image. Its current service drops all capabilities and does not attach the external Playwright seccomp profile or publish a host port. On the validated macOS setup, Chromium therefore requires the documented hardened `docker run` command rather than a plain `docker compose up`.

## Build, start, and verify

The complete validated macOS setup, including the matching seccomp download and the exact `docker run` flags, is in [Sandbox Setup and Server Deployment](../docs/Sandbox_Setup_and_Server_Deployment.md#part-a-local-macos-sandbox-setup).

Build from the repository root:

```bash
docker compose build sandbox-worker
```

After starting it with the documented command, verify:

```bash
docker ps --filter name=qr-sandbox-local
docker logs --tail 30 qr-sandbox-local
curl http://127.0.0.1:9000/health
```

Authenticated controlled-page inspection:

```bash
SANDBOX_TEST_TOKEN=$(.venv/bin/python -c \
  "from dotenv import dotenv_values; print(dotenv_values('sandbox_worker/.env')['SANDBOX_SHARED_SECRET'])")

curl -sS \
  -X POST http://127.0.0.1:9000/inspect \
  -H "Content-Type: application/json" \
  -H "X-Sandbox-Token: $SANDBOX_TEST_TOKEN" \
  -d '{"url":"https://example.com/"}' \
  | .venv/bin/python -m json.tool

unset SANDBOX_TEST_TOKEN
```

A successful response should have `status: "ok"`. The Backend/Agent proof is stronger: the API result should contain a successful `inspect_page_in_sandbox` tool run and `sandbox_inspection_completed` evidence, while worker logs show `POST /inspect ... 200 OK`.

Lifecycle commands:

```bash
docker stop qr-sandbox-local
docker start qr-sandbox-local
docker restart qr-sandbox-local
docker logs --tail 50 qr-sandbox-local
```

Recreate the container after changing its environment or creation-time security settings.

## Tests

```bash
python -m unittest discover -s sandbox_worker/test -p "test_*.py" -v
```

The current automated worker suite covers the URL/network policy. It does not launch Chromium. A real authenticated `/inspect` smoke test inside the pinned container is still required before deployment.

## Operational limits

- The worker starts one Chromium browser and one Uvicorn worker. Multiple requests can create multiple fresh contexts in that process; there is no worker-side queue or explicit concurrency semaphore.
- Backend's `AGENT_MAX_CONCURRENCY` is the current upstream bound for Agent calls, but not every Agent call necessarily invokes the sandbox.
- Anti-bot pages, CAPTCHAs, Cloudflare challenges, login walls, DNS failures, TLS failures, and policy blocks can prevent meaningful inspection. Such a result is incomplete evidence, not evidence of safety or maliciousness.
- BrowserContext isolation is not equivalent to a fresh container, VM, or Kubernetes Job per request.
- The current MVP has no Kubernetes Job implementation, browser-worker autoscaling, central rate limiting, persistent audit store, or infrastructure egress policy in source control.
- Never test known malicious public URLs from a developer laptop.
