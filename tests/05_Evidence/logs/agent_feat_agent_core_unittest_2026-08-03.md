# Agent Branch Unit Test Evidence

## Test Round

- Date: 2026-08-03
- Tested branch: `origin/feat/agent-core`
- Tested commit: `19fc1e6`
- Local worktree: `/private/tmp/qr-risk-agent-agent-test`
- Environment: Local Real Agent branch with fake providers for unit tests
- Python: 3.11.15
- Virtual environment: `/private/tmp/qr-agent-venv311`

## Commands

```bash
/private/tmp/qr-agent-venv311/bin/python -m unittest discover -s agent/test -p "test_*.py" -v
/private/tmp/qr-agent-venv311/bin/python -m unittest discover -s sandbox_worker/test -p "test_*.py" -v
/private/tmp/qr-agent-venv311/bin/python -m compileall -q agent sandbox_worker
```

## Results

```text
Ran 26 tests in 0.003s

OK
```

```text
Ran 7 tests in 0.005s

OK
```

`compileall` completed with exit code 0.

## Coverage Recorded

This test run is recorded as evidence for:

- `AG-T01`: benign URL case
- `AG-T02`: malicious URL case
- `AG-T03`: unavailable URL handling
- `AG-T04`: controlled tool timeout
- `AG-T05`: empty tool result with complete schema
- `AG-T06`: batch schema validation
- `AG-T07`: repeated run stability
- `AG-T08`: prompt-injection-like URL treated as data

## Notes

The Agent unit tests use fake model responses and fake HTTP clients. They do not require API keys, public network access, or a browser. Full end-to-end validation still requires backend integration and frontend workflow testing.

