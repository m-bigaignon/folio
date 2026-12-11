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

## ADR-010 — Garage instead of MinIO

**Context.** ADR-002 picked MinIO as the S3-compatible blob store. The choice of S3 implementation is a learning opportunity in itself, and the services only depend on the S3 API.
**Decision.** Supersedes the MinIO part of ADR-002. Use **Garage** (Deuxfleurs, Rust, S3-compatible) for blobs and extracted text, locally and in later phases.
**Consequences.**
- Services still talk plain S3; nothing in `domain/` changes. Endpoint, region and path-style addressing come from config.
- Garage needs an explicit bootstrap: cluster layout (assign + apply), an access key, buckets, and key permissions on them. That becomes part of the compose init in 0.2.
- Garage implements a subset of S3: no bucket versioning, no object lock, no bucket notifications. Folio's versions live in Postgres and retention/legal hold run through Temporal timers (5.4), so none of these are relied on — but they must stay that way.

## ADR-011 — Kafka instead of RabbitMQ

**Context.** ADR-002 picked RabbitMQ for its explicit dead-letter and retry semantics. The goal here is learning, and Kafka is the more common event backbone to learn.
**Decision.** Supersedes the RabbitMQ part of ADR-002. Use **Kafka** (KRaft mode, no ZooKeeper) through FastStream's Kafka integration. Topics are created explicitly, not auto-created.
**Consequences.**
- Kafka has no broker-side dead-lettering or delayed redelivery. Retries with backoff and dead-lettering become application work: retry topics and a dead-letter topic (DLT) per consumer group. This is the main extra cost, and the main thing to learn, in 2.3.
- A message that keeps failing blocks its partition (head-of-line blocking) until it is retried elsewhere or dead-lettered.
- The partition key decides ordering. Keying by `document_id` gives per-document ordering, which status back-propagation (2.4) relies on.
- Delivery stays at-least-once: offsets are committed after processing, so the inbox (ADR-006) is still required.
- Still open: the FastStream Kafka backend (aiokafka-based `faststream.kafka` vs librdkafka-based `faststream.confluent`), and which web UI (if any) replaces the RabbitMQ management UI. Decide in 0.2.

## ADR-012 — Infrastructure just in time; one service hardened step by step

**Context.** The first roadmap set up all local infrastructure (Postgres, Garage, Kafka, otel-lgtm) in phase 0, before any feature needed it, and spread the service-level concerns across several phases. That front-loads configuration whose purpose hasn't been felt yet and makes it hard to see where the project stands.
**Decision.** Phase 0 is reduced to the workspace and CI. Phase 1 takes **one service** (`documents`) through a ladder of milestones, **one concern each** (skeleton, DI, persistence, errors, integration tests, lifecycle, telemetry, image, storage, auth), on a deliberately narrow feature set. Each piece of infrastructure joins `deploy/compose/` in the milestone whose feature first needs it. The second service arrives with the first event (phase 2), because the cross-service concerns only exist between two services. HTTP auth moves from phase 6 to 1.10; a first image moves from phase 7 to 1.8.
**Consequences.** Complements ADR-007: the chassis is still extracted only after two services exist (phase 3). Decisions tied to infrastructure are taken when it arrives: Postgres users per database in 1.3, bucket ownership in 1.9, topic layout, Kafka client and Kafka UI in 2.1 (ADR-011's "decide in 0.2" now means 2.1).

## ADR-013 — Service configuration convention

**Context.** Every service reads its config from the environment through pydantic-settings (ADR-002), validated at boot. Whatever shape the first service uses will be copied by every other one and later extracted into the chassis, so the convention is fixed now.
**Decision.**
- Environment variables are prefixed with the service name: `<SERVICE>_` (e.g. `DOCUMENTS_LOG_LEVEL`). Nested groups use pydantic-settings' nested delimiter.
- The settings object is built once, at process start, before the server accepts connections, and passed in explicitly (app factory now, DI from 1.2). Never at import time, never lazily on first use.
- Logging is configured through settings: `<SERVICE>_LOG_LEVEL` and `<SERVICE>_LOG_FORMAT` (`json` | `console`). **`json` is the default**, so any environment that sets nothing emits machine-readable logs; local `.env` files opt into `console`. Only the final renderer differs between formats; the processor chain before it is identical.
- Dev values live in a committed `.env.example`; the real `.env` is git-ignored.
**Consequences.** JSON output can be checked locally by flipping one variable. Both formats must be covered by tests so the less-used one cannot rot. The base fields (service name, environment, logging) are a chassis candidate for phase 3.
