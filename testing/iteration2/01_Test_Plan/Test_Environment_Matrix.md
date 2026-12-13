# Iteration 2 Test Environment Matrix

An executed result is valid only when the Git commit and relevant environment fields are recorded.

| Environment ID | Purpose | Application baseline | Agent mode | OCR | Browser | Python | Node | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| I2-ENV-LOCAL-FB | Initial Frontend-Backend baseline | `c4c0ad5` | Mock | Not enabled | To record | To record | To record | Ready | Pending execution log |
| I2-ENV-LOCAL-FULL | Full local integration | Pending combined integration commit | Mock and Real | Required for context run | To record | To record | To record | Blocked | Agent not yet integrated |
| I2-ENV-DEPLOYED | Release deployment | Pending release commit | Release configuration | Required or limitation recorded | Incognito browser | N/A | N/A | Not Run | Pending deployment evidence |
| I2-ENV-CLEAN | Fresh clone / clean worktree | Pending release commit | Mock minimum | Optional for setup gate | To record | 3.11.x target | 20.x target | Not Run | Pending clean-setup log |

## Required runtime facts

- Backend host and port.
- Frontend host and port.
- Git branch and full commit SHA.
- Operating system.
- Python, Node and npm versions.
- Agent mode and provider configuration state without recording secrets.
- OCR dependency and language-pack availability.
- Dataset file SHA or commit.
- Browser name, version and viewport for UI evidence.
