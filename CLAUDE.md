# Folio — a minimal EDMS as the backdrop for a microservice chassis

## What this repo is

Folio is a deliberately small Electronic Document Management System split into a few Python microservices. The EDMS is the **backdrop**. The real goal is to design, extract and harden a reusable **microservice chassis** (lifecycle, config, DI, telemetry, errors, health, outbox/inbox, contracts, auth) by building real features on top of it. A later stretch goal is porting one service to Rust against the same contracts.

Before doing anything non-trivial, read:

- `docs/PROJECT.md` — features, domain model, events, API sketch
- `docs/ARCHITECTURE.md` — services, infra, cross-cutting conventions
- `docs/ROADMAP.md` — phases and milestones; **the first unchecked milestone is the current one**
- `docs/DECISIONS.md` — decisions already made; don't silently relitigate them
- `docs/JOURNAL.md` — learnings and chassis candidates so far

## Collaboration mode (learning project)

Default: **mentor mode**.

- The user writes domain logic and chassis code. You plan, explain trade-offs, review, point to official docs, and write tests when asked.
- You may freely scaffold boilerplate: config files, compose files, CI, Dockerfiles, migration skeletons.
- Before implementing anything beyond boilerplate, propose a plan and wait for a go.
- If the user says **"drive"** for a step or milestone, implement it fully, then walk them through what you did and why.
- Prefer explaining *why* over dumping code. Flag anything that looks like a chassis candidate.

## Stack

- Python 3.13+, uv workspace, ruff, pyrefly (strict preset), pytest (+ coverage, pytest-cov, pytest-sugar, pytest-timeout, pytest-codspeed), prek — see ADR-009
- FastAPI · Pydantic v2 · pydantic-settings · Dishka · FastStream (Kafka, ADR-011) · SQLAlchemy 2 async + Alembic · asyncpg
- Garage (S3-compatible, ADR-010) for blobs and extracted text
- Temporal Python SDK from phase 5
- structlog + OpenTelemetry; local backend: grafana/otel-lgtm
- These libraries move fast. **Check current docs before relying on an API from memory** — e.g. the Dishka ↔ FastStream integration now lives in the separate `dishka-faststream` package.

## Conventions

- `domain/` never imports FastAPI, FastStream, SQLAlchemy, grpc or Temporal.
- One Dishka container per process. Scopes mean the same everywhere: `APP` = settings, pools, clients; `REQUEST` = one HTTP request, one message, or one activity execution. Workflow code never touches the container.
- One image per service; runtime roles are CLI subcommands (`serve`, `consume`, `worker`).
- Each service owns its database. No cross-service DB access — use APIs or events.
- Events: versioned names (`documents.version.uploaded.v1`), standard envelope (ARCHITECTURE.md), published through the transactional outbox, consumed idempotently via an inbox.
- Errors: typed domain errors with stable codes; adapters map them (problem+json, gRPC status, commit/retry topic/dead-letter topic).
- Config is validated at startup. A bad config crashes the process at boot, not on the first request.
- Strict typing; no `Any` leaking out of adapters.
- Contract packages (`*_api`) never depend on implementation packages. Committed schemas (`openapi.json`, `asyncapi.json`) are always regenerated, never hand-edited.

## Guardrails

- **Do not create or extend `chassis/` before phase 3.** In phases 1–2, duplicate on purpose and log candidates in `docs/JOURNAL.md`.
- Don't add infrastructure or dependencies beyond what ARCHITECTURE.md / DECISIONS.md list without asking. If a new decision is made, add an ADR.
- Don't tick roadmap checkboxes unless the exit criteria were actually verified (`/milestone-done`).
- Never commit secrets. Dev values live in `.env.example`-style files only.

## Commands

- `/milestone [id]` — plan the current (or given) milestone.
- `/milestone-done` — verify exit criteria, tick the roadmap, update the journal.

Task runner: `just` (installed in the dev group — run through `uv run just …` or with the venv active). `just` alone lists recipes.

- `just sync` — install all workspace members + dev tools from the lockfile
- `just fmt` / `just lint` — ruff format + fix / ruff check + format check
- `just typecheck` — pyrefly (strict preset)
- `just test [args]` · `just cov [args]` · `just bench [args]` — pytest, with coverage, with CodSpeed
- `just hooks` — run every prek hook on all files
- `just up` / `just down` — local infra via docker compose (from milestone 1.3; services join as milestones need them)
