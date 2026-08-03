# Contribution Rules

## Core rules

1. Do not push directly to `main`.
2. Create branches from the latest `main`.
3. Use one branch for one logical task.
4. Use clear commit messages that include the module or requirement ID when applicable.
5. Run relevant module tests before opening a Merge Request.
6. At least one other team member must review each Merge Request.
7. The author must not be the only reviewer.
8. Never force-push to `main`.
9. Never commit secrets or real `.env` files.
10. Schema changes require team confirmation and corresponding updates to code, tests, Trello, and documentation.

## Branch workflow

Start every task from the latest `main`:

```bash
git switch main
git pull origin main
git switch -c <type>/<short-task-name>
```

Recommended branch prefixes:

- `feat/` for application features
- `fix/` for bug fixes
- `data/` for dataset work
- `test/` for test and integration work
- `docs/` for documentation
- `chore/` for repository maintenance

Keep commits focused and use clear messages, for example:

```text
feat(backend): add REQ-2 URL analysis endpoint
test(agent): cover AC-3 timeout response
docs(api): document URL analysis contract
```

## Merge Requests

Before opening a Merge Request:

- Rebase or merge the latest `main` into the branch as agreed by the team.
- Run all tests relevant to the changed module.
- Confirm that no secret, credential, local path, build output, or personal file is included.
- Update related tests and documentation.
- Summarize the change and provide verification steps in the Merge Request description.
- Request review from at least one team member who is not the author.

Do not merge until required reviews pass and the branch meets the course or GitLab protection rules.

## Secrets and local configuration

Create local environment files from the committed examples:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
cp agent/.env.example agent/.env
cp sandbox_worker/.env.example sandbox_worker/.env
```

Real `.env` files, API keys, tokens, and passwords must stay on the local machine or in the deployment platform's protected environment variables. Do not share credentials through GitLab, Trello, shared documents, or normal group messages.

If a credential is committed, revoke and replace it immediately. Removing it from the latest commit does not remove it from Git history.

## Owner-level access

All six team members currently inherit Owner access from the parent GitLab group. Do not:

- Remove or weaken `main` branch protection.
- Change project visibility.
- Delete the project, branches, or tags.
- Force-push protected branches.
- Change member roles or permissions without team and course approval.

Keep the school's inherited GitLab settings when they conflict with local preferences.
