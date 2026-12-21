# AGENTS.md

- Stack: Python 3.14, Django 6, DRF, Celery + Redis, PostgreSQL. Manage dependencies only via `uv add` / `uv remove` / `uv lock` (never hand-edit deps in `pyproject.toml` or `uv.lock`).
- Run all migrations, tests, mypy, and `manage.py` commands through Docker Compose: `docker compose exec django <cmd>` (e.g. `docker compose exec django python manage.py makemigrations <app>`, `docker compose exec django pytest`).
- Model changes must ship with a migration. Migrations are excluded from ruff and coverage.
- Never commit secrets; `.envs/` holds env files, keep real secret values out of the repo.
- Before finishing: `pre-commit run --all-files` → `docker compose exec django python manage.py makemigrations --check` → `docker compose exec django pytest`.
- mypy is optional: django-stubs + DRF stubs, `config.settings.test`, migrations ignored.

## Layout

- `config/`: settings, root urls, Celery app.
- `core/`: Django apps.
- `tests/`: top-level tests.
- `compose/`: Dockerfiles and start scripts.
- `.envs/`: environment files.

## Agent rules

- Ask before making medium or large decisions (new dependencies, new apps or models, changed APIs, schema changes, deleting code, restructuring folders).
- Small details (naming, formatting, minor helpers) may be decided without asking; mention them in the final answer.
- Don't assume unclear requirements. If something is ambiguous, ask.
- Don't run tests unless explicitly asked.
- Don't read or modify `.venv/` or other large generated folders.
