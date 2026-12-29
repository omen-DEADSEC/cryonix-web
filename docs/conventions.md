# Coding conventions

## Commits

Format: `JIRA-KEY: short description in present tense`

```
SCRUM-19: add staff account request form
SCRUM-19: validate organisation email domain
```

Small commits that each do one thing. Never commit `.env`, model weights, or `node_modules`.

## Where code goes

| What | Where |
|---|---|
| A new backend module (accounts, monitoring, alerts…) | `backend/apps/<name>/` – create the folder `backend/apps/<name>`, run `docker compose exec backend python manage.py startapp <name> apps/<name>`, then set `name = "apps.<name>"` in its `apps.py`, add it to `LOCAL_APPS` in `config/settings/base.py`, and add its URLs in `config/urls.py` |
| Backend API endpoints | `apps/<name>/views.py`, `serializers.py`, `urls.py` (DRF) |
| Background jobs | `apps/<name>/tasks.py` (Celery `@shared_task`) |
| Backend tests | `apps/<name>/tests.py` (or a `tests/` folder) |
| Model endpoints | `model-service/app/routers/<name>.py`, request/response shapes in `app/schemas/` |
| Model loading and inference | `model-service/app/ml/` |
| React pages | `frontend/src/pages/` |
| Reusable React components | `frontend/src/components/` |
| React tests | `frontend/tests/` (Vitest, `npm test`) |
| API calls from React | `frontend/src/api/` (use the shared `client.js`) |

## Python (backend, model-service)

- Formatter and linter: **ruff** (settings in `ruff.toml`). Runs on every commit through pre-commit.
- Names: `snake_case` for functions and variables, `PascalCase` for classes.
- Settings and secrets come from environment variables, never written in code.
- Every new endpoint gets at least one test.

## React (frontend)

- Linter: **Oxlint** (`npm run lint`). Formatter: **Prettier** (`npm run format`).
- Components in `PascalCase.jsx`, one component per file.
- Call the backend only through `src/api/`, never with hard-coded URLs.

## Pull requests

- Title: `SCRUM-19: staff account request`
- Description: what changed, how to test it, screenshots for UI changes.
- Before asking for review: tests pass, `npm run lint` and `ruff check` are clean.
