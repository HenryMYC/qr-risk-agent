# Sandbox Setup, GitHub Publishing, and Server Deployment

## Purpose and current scope

This guide explains how to:

1. run the Playwright sandbox locally on macOS with Docker Desktop;
2. prove that the Agent and Backend are using the real sandbox;
3. publish the repository to GitHub without replacing the existing GitLab remote;
4. deploy the current full-stack MVP to one Linux server;
5. preserve the security boundary between Backend, Agent, and browser worker.

The current repository has a deployment-oriented sandbox Dockerfile, but it does **not** yet contain production Dockerfiles for Backend or Frontend, a production Compose file, or a reverse-proxy configuration. The existing Compose file is a sandbox build/runtime helper, not a complete full-stack production deployment. The deployable path documented below therefore uses:

- Nginx for the built React frontend and `/api` reverse proxy;
- one systemd-managed FastAPI/Agent process;
- one Docker-managed Playwright sandbox worker bound to loopback only.

The Backend keeps `REAL_AGENT_CALLABLE=agent:analyze_url` for Iteration 1 compatibility and automatically discovers the companion `agent.analyze_payload` callable from the same root module. The V2 Backend response adapter and Frontend support all seven Iteration 2 payload types without changing the frozen HTTP contract.

## Security rules

- Never commit `backend/.env`, `sandbox_worker/.env`, API keys, or shared secrets.
- Rotate any key that has been pasted into chat, a ticket, a screenshot, or another non-secret channel before deployment.
- Use a private GitHub repository unless the team has explicitly approved public release of the source and dataset.
- Expose only the public reverse proxy on ports 80/443.
- Bind Backend and sandbox ports to `127.0.0.1`; never expose sandbox port 9000 publicly.
- Give Backend and sandbox the same random `SANDBOX_SHARED_SECRET` through separate local/deployment secret files.
- Do not mount the Docker socket or host directories into the sandbox.
- Keep the browser worker non-root, read-only, resource-limited, and restricted to HTTP/HTTPS ports.
- Application SSRF checks are defense in depth. A public deployment also needs an egress firewall or proxy that blocks private, loopback, link-local, reserved, and cloud metadata networks.
- Do not use live malicious URLs from a developer laptop. Start with controlled or known-safe pages.

## Part A: local macOS sandbox setup

### A1. Prerequisites

Start Docker Desktop and verify both the client and Linux VM:

```bash
docker info
docker compose version
```

`docker info` must show a `Server` section. A client-only result means Docker Desktop is not ready.

### A2. Configure the worker

From the repository root:

```bash
cp sandbox_worker/.env.example sandbox_worker/.env
openssl rand -hex 32
```

Put the generated 64-character value into the ignored worker file:

```dotenv
SANDBOX_SHARED_SECRET=<64-character-random-secret>
SANDBOX_ALLOWED_HOSTS=example.com,monash.edu,www.monash.edu
SANDBOX_ALLOWED_PORTS=80,443
```

`SANDBOX_ALLOWED_HOSTS` is for controlled local fixtures. Hostnames in this list bypass normal public-IP resolution checks, so do not add wildcards or untrusted names.

Verify without printing the secret:

```bash
.venv/bin/python - <<'PY'
from dotenv import dotenv_values

values = dotenv_values("sandbox_worker/.env")
print("secret_length:", len(values.get("SANDBOX_SHARED_SECRET") or ""))
print("allowed_hosts:", values.get("SANDBOX_ALLOWED_HOSTS"))
PY
```

### A3. Build the pinned worker image

```bash
docker compose build sandbox-worker
docker images | grep sandbox
```

The Playwright/Chromium image is several gigabytes. The first build may take several minutes.

### A4. Download the matching official seccomp profile

The Dockerfile pins Playwright `v1.60.0`, so use the matching profile:

```bash
curl -L \
  https://raw.githubusercontent.com/microsoft/playwright/v1.60.0/utils/docker/seccomp_profile.json \
  -o /tmp/qr-risk-agent-playwright-seccomp.json

python -m json.tool /tmp/qr-risk-agent-playwright-seccomp.json >/dev/null \
  && echo "seccomp profile valid"
```

The file is approximately 13 KB. Redownload it after `/tmp` is cleared.

### A5. Start the locally hardened worker

This combination was validated on Apple Silicon Docker Desktop with a real Chromium navigation:

```bash
docker run -d \
  --name qr-sandbox-local \
  --env-file sandbox_worker/.env \
  --user pwuser \
  --security-opt seccomp=/tmp/qr-risk-agent-playwright-seccomp.json \
  --security-opt no-new-privileges:true \
  --cap-drop ALL \
  --cap-add SYS_CHROOT \
  --read-only \
  --tmpfs /tmp:size=256m,mode=1777 \
  --pids-limit 128 \
  --memory 768m \
  --cpus 1 \
  --init \
  --shm-size 1g \
  -p 127.0.0.1:9000:9000 \
  qr-risk-agent-sandbox-worker:latest
```

Why `SYS_CHROOT` is present: the repository drops all Linux capabilities, while Chromium's sandbox requires `chroot` in this Docker Desktop path. Adding only `SYS_CHROOT`, together with the official Playwright seccomp profile, preserves the other restrictions. Adding `SYS_ADMIN` is not required by this validated configuration.

### A6. Verify health and real Chromium navigation

```bash
docker ps --filter name=qr-sandbox-local
docker logs --tail 30 qr-sandbox-local
curl http://127.0.0.1:9000/health
```

The health response must contain:

```json
{"status":"ok","service":"sandbox-worker","inspection_configured":true}
```

Load the secret into a temporary shell variable and perform an authenticated inspection:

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

A successful result contains `status: ok`, HTTP 200, and title `Example Domain`. The browser is headless; the structured JSON is the visible proof of execution.

### A7. Connect the standalone Agent

```bash
PYTHONPATH=. .venv/bin/python - <<'PY'
import json
import os
from dotenv import load_dotenv

load_dotenv("sandbox_worker/.env")
os.environ["SANDBOX_BASE_URL"] = "http://127.0.0.1:9000"
os.environ["AGENT_REQUIRE_SANDBOX"] = "true"
os.environ["DEEPSEEK_API_KEY"] = ""
os.environ["GOOGLE_SAFE_BROWSING_API_KEY"] = ""
os.environ["VIRUSTOTAL_API_KEY"] = ""

from agent.factory import build_agent_from_env

trace = build_agent_from_env().analyze_url_with_trace("https://example.com/")
print(json.dumps(trace.result, indent=2))
for observation in trace.observations:
    print(
        observation.source,
        observation.status,
        observation.duration_ms,
        [item.code for item in observation.evidence],
    )
PY
```

The output must show:

```text
inspect_page_in_sandbox ok
sandbox_inspection_completed
```

### A8. Connect the local Backend

Set the following in ignored `backend/.env`, replacing existing entries instead of duplicating them:

```dotenv
USE_MOCK_AGENT=false
REAL_AGENT_CALLABLE=agent:analyze_url
SANDBOX_BASE_URL=http://127.0.0.1:9000
SANDBOX_SHARED_SECRET=<same value as sandbox_worker/.env>
AGENT_REQUIRE_SANDBOX=true
AGENT_MAX_TOOL_CALLS=4
```

Restart Backend after changing environment files:

```bash
PYTHONPATH=.:backend \
.venv/bin/python -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8000
```

In a second terminal:

```bash
curl -sS \
  --max-time 90 \
  -X POST http://127.0.0.1:8000/api/analyze-url \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/"}' \
  | .venv/bin/python -m json.tool

docker logs --tail 30 qr-sandbox-local
```

The API evidence must include `sandbox_inspection_completed`, and worker logs must contain `POST /inspect ... 200 OK`.

### A9. Local lifecycle commands

```bash
docker stop qr-sandbox-local
docker start qr-sandbox-local
docker restart qr-sandbox-local
docker logs --tail 30 qr-sandbox-local
```

The container keeps the configuration used when it was created. Recreate it after changing security flags, port publishing, or `sandbox_worker/.env`.

### A10. Troubleshooting

`Cannot connect to the Docker daemon`:

- Start Docker Desktop and wait for `docker info` to show its Server section.

`No usable sandbox` or `sys_chroot("/proc/self/fdinfo/")`:

- Confirm the matching official seccomp profile is valid.
- Confirm both `--cap-drop ALL` and `--cap-add SYS_CHROOT` are present.
- Do not replace this with broad `--privileged` access.

Health succeeds but `/inspect` returns 401:

- Backend and worker secrets do not match.

Health succeeds but `/inspect` returns 422:

- The target violated scheme, port, host, DNS, or private-network policy.

Agent returns `unknown` after a timeout:

- Check worker logs, `SANDBOX_TIMEOUT_SECONDS`, Backend's total Agent timeout, DNS, and target reachability.

## Part B: publish the repository to GitHub

### B1. Prepare a private empty repository

Create a new private GitHub repository without initializing README, `.gitignore`, or license files. This repository already has those files and history.

Keep the school GitLab remote named `origin`. Add GitHub as a second remote:

```bash
git remote -v
git remote add github git@github.com:<OWNER>/<REPOSITORY>.git
git remote -v
```

If SSH is not configured, use the HTTPS URL from GitHub instead. Do not put a token in the remote URL.

### B2. Merge through the existing team workflow

Do not publish an unreviewed feature branch as production `main`.

1. Commit the documentation and code on the feature branch.
2. Push the feature branch to GitLab.
3. Open and review a GitLab Merge Request into `main`.
4. After merge, update local `main`.

```bash
git switch main
git pull --ff-only origin main
```

### B3. Scan before publishing

```bash
git status --short
git grep -l -I -E 'sk-[A-Za-z0-9]{16,}|AIza[A-Za-z0-9_-]{20,}'
git ls-files | grep -E '(^|/)\.env($|\.)'
```

The first scan should produce no filenames. Only `.env.example` templates should appear in the second scan. A clean current-tree scan does not prove that old commits never contained secrets; rotate any previously exposed key before deployment.

### B4. Push the reviewed branch to GitHub

```bash
git push -u github main
```

Push feature branches only when the team needs them on GitHub:

```bash
git push github feat/i2-multitype-agent
```

This local repository is a partial clone. If a GitHub push reports a missing promisor object, make a fresh full clone from GitLab and add the GitHub remote in that clone before retrying.

## Part C: deploy the current MVP to one Linux server

### C1. Recommended MVP topology

```text
Internet
  -> HTTPS :443
  -> Nginx
       -> React static files
       -> /api/* -> 127.0.0.1:8000 FastAPI + Agent
                         -> 127.0.0.1:9000 sandbox-worker
                         -> DeepSeek / Safe Browsing / VirusTotal APIs
```

Only Nginx is public. Backend and sandbox listen on loopback.

For a course MVP, start with one current Ubuntu LTS server with approximately 4 vCPU, 8 GB RAM, and at least 30 GB available disk. A smaller server may work at concurrency 1, but Chromium images and concurrent page contexts consume significant memory and disk.

### C2. Install prerequisites

Install from official sources:

- Git;
- Python 3.11 and venv support;
- Node.js 20 or a compatible version satisfying `frontend/package.json`;
- Tesseract OCR (`tesseract-ocr`) when image-context comparison is required;
- Nginx;
- Docker Engine and the Docker Compose plugin.

Use Docker's official Ubuntu repository rather than the convenience script for production.
The package names and Python-version availability depend on the selected Ubuntu
release. After installation, verify the actual runtime binaries instead of
assuming they are present:

```bash
python3.11 --version
node --version
tesseract --version
docker info
docker compose version
nginx -v
```

Backend remains available when Tesseract is missing, but it reports image
context as `unavailable`; context matching and mismatch scoring then cannot run.

### C3. Clone and install

Example deployment directory:

```bash
sudo mkdir -p /opt/qr-risk-agent
sudo chown "$USER":"$USER" /opt/qr-risk-agent
git clone git@github.com:<OWNER>/<REPOSITORY>.git /opt/qr-risk-agent
cd /opt/qr-risk-agent
```

Install Backend/Agent dependencies:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r backend/requirements.txt
```

`backend/requirements.txt` installs Python packages only. It does not install
the system-level Tesseract executable or Docker/Chromium runtime.

Build the Frontend for same-origin `/api` access:

```bash
npm ci --prefix frontend
VITE_API_BASE_URL= npm --prefix frontend run build
```

Copy the immutable build to the Nginx web root:

```bash
sudo mkdir -p /var/www/qr-risk-agent
sudo cp -a frontend/dist/. /var/www/qr-risk-agent/
```

### C4. Create production secrets

Create ignored `backend/.env` and `sandbox_worker/.env` from the templates. Generate a new production-only shared secret:

```bash
openssl rand -hex 32
```

Minimum Backend settings:

```dotenv
USE_MOCK_AGENT=false
REAL_AGENT_CALLABLE=agent:analyze_url
AGENT_TIMEOUT_SECONDS=60
AGENT_MAX_CONCURRENCY=2
AGENT_MAX_TOOL_CALLS=4
AGENT_REQUIRE_SANDBOX=true
SANDBOX_BASE_URL=http://127.0.0.1:9000
SANDBOX_SHARED_SECRET=<production-random-secret>
ALLOWED_ORIGINS=https://<YOUR-DOMAIN>

DEEPSEEK_API_KEY=<deployment-secret>
DEEPSEEK_MODEL=deepseek-v4-flash
GOOGLE_SAFE_BROWSING_API_KEY=<deployment-secret>
VIRUSTOTAL_API_KEY=<deployment-secret>
```

Worker settings:

```dotenv
SANDBOX_SHARED_SECRET=<same-production-random-secret>
SANDBOX_NAVIGATION_TIMEOUT_MS=12000
SANDBOX_OVERALL_TIMEOUT_SECONDS=18
SANDBOX_SETTLE_MS=1000
SANDBOX_MAX_REQUESTS=100
SANDBOX_MAX_TEXT_CHARS=4000
SANDBOX_ALLOWED_PORTS=80,443
SANDBOX_ALLOWED_HOSTS=
SANDBOX_CHROMIUM_EXECUTABLE=
```

For a service that accepts arbitrary public QR URLs, an empty `SANDBOX_ALLOWED_HOSTS` makes the worker resolve each target and reject non-global IP addresses. Do not add arbitrary public domains to the bypass list.

Protect the files:

```bash
chmod 600 backend/.env sandbox_worker/.env
```

### C5. Build and start the production sandbox

Store the pinned profile outside `/tmp`:

```bash
sudo mkdir -p /etc/qr-risk-agent
sudo curl -L \
  https://raw.githubusercontent.com/microsoft/playwright/v1.60.0/utils/docker/seccomp_profile.json \
  -o /etc/qr-risk-agent/playwright-seccomp-v1.60.0.json
python -m json.tool /etc/qr-risk-agent/playwright-seccomp-v1.60.0.json >/dev/null
```

Build and run:

```bash
docker compose build sandbox-worker

docker run -d \
  --name qr-sandbox \
  --restart unless-stopped \
  --env-file sandbox_worker/.env \
  --user pwuser \
  --security-opt seccomp=/etc/qr-risk-agent/playwright-seccomp-v1.60.0.json \
  --security-opt no-new-privileges:true \
  --cap-drop ALL \
  --cap-add SYS_CHROOT \
  --read-only \
  --tmpfs /tmp:size=256m,mode=1777 \
  --pids-limit 128 \
  --memory 768m \
  --cpus 1 \
  --init \
  --shm-size 1g \
  -p 127.0.0.1:9000:9000 \
  qr-risk-agent-sandbox-worker:latest
```

Verify locally on the server before starting Backend:

```bash
curl http://127.0.0.1:9000/health
docker logs --tail 30 qr-sandbox
```

### C6. Run Backend/Agent with systemd

Create `/etc/systemd/system/qr-risk-backend.service`:

```ini
[Unit]
Description=QR Risk FastAPI Backend and Agent
After=network-online.target docker.service
Wants=network-online.target
Requires=docker.service

[Service]
Type=simple
User=<DEPLOYMENT-USER>
Group=<DEPLOYMENT-GROUP>
WorkingDirectory=/opt/qr-risk-agent
Environment="PYTHONPATH=.:backend"
EnvironmentFile=/opt/qr-risk-agent/backend/.env
ExecStart=/opt/qr-risk-agent/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

Replace the user/group placeholders, then enable it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now qr-risk-backend
sudo systemctl status qr-risk-backend
curl http://127.0.0.1:8000/api/health
```

Use one Uvicorn process for the current MVP. Multiple workers would each create their own Agent singleton, concurrency pool, and in-memory state.

### C7. Configure Nginx

Create `/etc/nginx/sites-available/qr-risk-agent`:

```nginx
server {
    listen 80;
    server_name <YOUR-DOMAIN>;

    root /var/www/qr-risk-agent;
    index index.html;
    client_max_body_size 5m;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 90s;
    }
}
```

Enable and test:

```bash
sudo ln -s /etc/nginx/sites-available/qr-risk-agent /etc/nginx/sites-enabled/qr-risk-agent
sudo nginx -t
sudo systemctl reload nginx
```

Add HTTPS using the server provider's managed certificate feature or the official Certbot instructions for the selected Linux distribution. Do not leave API-key traffic on plain HTTP.

### C8. Production smoke test

```bash
curl https://<YOUR-DOMAIN>/api/health

curl -sS \
  --max-time 90 \
  -X POST https://<YOUR-DOMAIN>/api/analyze-url \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/"}'

sudo journalctl -u qr-risk-backend -n 50 --no-pager
docker logs --tail 50 qr-sandbox
```

The response should include `sandbox_inspection_completed`; sandbox logs should include an authenticated `POST /inspect ... 200 OK`.

### C9. Deploy an update

```bash
cd /opt/qr-risk-agent
git pull --ff-only
.venv/bin/python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
VITE_API_BASE_URL= npm --prefix frontend run build
sudo cp -a frontend/dist/. /var/www/qr-risk-agent/
docker compose build sandbox-worker
docker stop qr-sandbox
docker rm qr-sandbox
```

Re-run the hardened `docker run` command from C5, then:

```bash
sudo systemctl restart qr-risk-backend
sudo systemctl reload nginx
```

Run the health and API smoke tests after every deployment. For safer updates, automate these steps in a deployment script or CI/CD workflow only after the manual path is stable.

## Part D: future one-command container deployment

Before claiming that the entire project supports `docker compose up -d` in production, add and test:

- a pinned, non-root Backend Dockerfile;
- a multi-stage Frontend build served by Nginx;
- a production Compose file with public proxy, private Backend, and private sandbox networks;
- Compose secrets or the hosting provider's secret manager;
- the pinned Playwright seccomp profile;
- health checks and dependency ordering;
- HTTPS termination;
- egress firewall/proxy rules for the sandbox;
- image tags, rollback procedure, and CI tests;

Docker recommends a production-specific Compose override rather than assuming a development Compose file is production-ready.

## Official references

- [GitHub: adding locally hosted code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
- [GitHub: managing remote repositories](https://docs.github.com/en/get-started/git-basics/managing-remote-repositories)
- [Docker Engine installation on Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
- [Docker: use Compose in production](https://docs.docker.com/compose/how-tos/production/)
- [Playwright Python Docker guide](https://playwright.dev/python/docs/docker)
