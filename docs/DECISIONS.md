# Decisions (lightweight ADRs)

Format: context → decision → consequences. Append new entries at the bottom. To change a decision, add a new entry that supersedes the old one — don't rewrite history.

## ADR-001 — Python first, Rust later

**Context.** The long-term goal is a Rust microservice chassis and learning Rust. Designing a chassis and learning a language at the same time doubles the risk.
**Decision.** Build and validate the chassis design in Python (a familiar ecosystem). Port parts to Rust afterwards.
**Consequences.** Python-specific shortcuts are fine, but note in the journal wherever the Rust version would deliberately differ (e.g. compile-time DI, type-level determinism for workflows).

## ADR-002 — Stack

**Decision.** FastAPI, Pydantic v2, pydantic-settings, Dishka, FastStream on RabbitMQ, SQLAlchemy 2 (async) + Alembic, MinIO / S3, Temporal (from phase 5), structlog + OpenTelemetry. Tooling: uv workspace, ruff, pyright (strict), pytest.
**Consequences.** RabbitMQ chosen for explicit dead-letter and retry semantics. NATS JetStream remains a valid swap later; FastStream abstracts most of the difference.

## ADR-003 — Code-first contracts, contract-first in spirit

**Context.** Contract-first mirrors service boundaries and suits AI-assisted development: the contract is a small, reviewable artifact, and breaking changes can be checked mechanically. The author prefers code-first.
**Decision.** Each service has a `*_api` package containing only Pydantic models and Protocols. OpenAPI and AsyncAPI documents (and proto, if gRPC is used) are generated from it, committed, and gated in CI.
**Consequences.** Contract changes show up as explicit diffs. Implementation packages depend on the api package, never the reverse.

## ADR-004 — One image, several runtime roles

**Decision.** Each service ships as one image with a CLI: `svc run serve|consume|worker`. In Kubernetes each role is its own Deployment.
**Consequences.** Roles scale and fail independently but share one bootstrap: config, DI, telemetry, shutdown.

## ADR-005 — Uniform DI scopes

**Decision.** One Dishka container per process. `APP` = long-lived resources. `REQUEST` = one HTTP request, one message, or one activity execution. Workflow code gets no container access.
**Consequences.** A service class written once is injectable in every adapter. Temporal needs a custom activity interceptor — that's chassis work.

## ADR-006 — Transactional outbox and inbox

**Decision.** Producers publish through a transactional outbox. Consumers deduplicate with an inbox keyed on `event_id`.
**Consequences.** At-least-once delivery with effectively-once side effects, at the cost of extra tables and a relay.

## ADR-007 — Discover the chassis, don't design it up front

**Decision.** No shared library until two services exist (phase 3). Duplication in phases 1–2 is intentional and logged in `JOURNAL.md`.
**Consequences.** Slower start; the chassis only contains needs that were proven twice.

## ADR-008 — One database per service

**Decision.** Separate Postgres databases (same instance locally). No cross-service queries.
**Consequences.** search keeps its own index; data crosses service boundaries only through events or APIs.

## ADR-009 — Dev tooling: prek, pyrefly, pytest plugins

**Context.** ADR-002 named pyright (strict) and the roadmap named pre-commit. Faster, uv-native alternatives exist, and the test setup needs coverage, timeouts and benchmarks from the start.
**Decision.** Supersedes the tooling part of ADR-002.
- Git hooks: **prek** (drop-in pre-commit replacement, same `.pre-commit-config.yaml`, installed through uv).
- Type checking: **pyrefly** with `preset = "strict"`, replacing pyright.
- Tests: pytest with `coverage`, `pytest-cov`, `pytest-sugar`, `pytest-timeout`, `pytest-codspeed`.
**Consequences.** Pyrefly's strict preset differs from pyright strict (different rule bundle), so "strict typing" means whatever pyrefly strict reports. Per-path strictness cannot use a preset in `[[sub-config]]`; overrides need explicit error severities. Benchmarks use `@pytest.mark.benchmark` and run as ordinary tests unless `--codspeed` is passed.
