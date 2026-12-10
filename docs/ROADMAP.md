# Roadmap

Rough by design: phases are ordered, milestones inside a phase can move. Each phase has exit criteria — a milestone is ticked only once its part of them is verified (use `/milestone-done`).

Philosophy: **build by hand, notice the duplication, extract it, then build on top.** The chassis is discovered, not designed up front (ADR-007). Infrastructure arrives when a feature needs it, not before (ADR-012).

---

## Phase 0 — Foundations

Goal: a repository where adding a service is boring.

- [x] **0.1 Workspace** — uv workspace, ruff, pyrefly (strict), pytest (+ cov, sugar, timeout, codspeed), prek hooks (ADR-009). A `justfile` with `up`, `down`, `test`, `lint`, `fmt`, `typecheck`.
- [ ] **0.2 CI** — GitHub Actions: lint, typecheck and tests on every push.

**Exit:** `just lint typecheck test` passes locally and CI is green.
**Learn:** uv workspaces, GitHub Actions with uv.

---

## Phase 1 — `documents`, one service hardened step by step

Goal: one real service, brought from "hello world" to production-shaped, **one concern per milestone**. Narrow feature set: folders and document metadata first, file content later. No shared library: log every chassis candidate in `docs/JOURNAL.md`. Each milestone pulls in only the infrastructure it needs (`deploy/compose/` grows as it goes).

- [ ] **1.1 Skeleton** — FastAPI app, pydantic-settings config validated at boot, structlog JSON logs, `/health/live`.
- [ ] **1.2 Domain & DI** — `domain/` separated from adapters; Dishka container (APP/REQUEST scopes); folders CRUD against an in-memory repository.
- [ ] **1.3 Persistence** — Postgres in compose (healthcheck, one database per service); SQLAlchemy async models, Alembic migrations, repositories, transaction per request; folders and documents stored.
- [ ] **1.4 Errors & domain rules** — typed domain errors with stable codes mapped to problem+json; validation; pagination; trash and restore (soft delete) as domain rules.
- [ ] **1.5 Integration tests** — test harness against real Postgres (testcontainers vs compose: decide here), fixtures, isolation between tests.
- [ ] **1.6 Lifecycle & health** — uvicorn run programmatically, `serve` subcommand; `/health/ready` checks dependencies; on SIGTERM fail readiness, drain, close the container.
- [ ] **1.7 Telemetry** — grafana/otel-lgtm in compose; OTel traces and metrics; `trace_id` and `request_id` in logs; one request visible in Grafana.
- [ ] **1.8 Image** — one image, role as a CLI command, runs against compose infra.
- [ ] **1.9 Versions & storage** — Garage in compose (layout, key and bucket bootstrap); streamed multipart upload, sha256, version listing, streamed download, duplicate detection.
- [ ] **1.10 Auth & tenancy** — dev token issuer, JWT validation, `Principal` in DI, role checks, tenant isolation tests.

**Exit:** create folder → upload → list → download → trash → restore works over HTTP, as two tenants that cannot see each other; integration tests run against real Postgres and Garage; killing the process mid-upload leaves no orphan rows or half-committed versions; one request is visible end to end in Grafana; the service runs from its image.
**Learn:** FastAPI + Dishka scopes, async SQLAlchemy, streaming uploads, process lifecycle, OTel basics, JWT.

---

## Phase 2 — `processing`, a second service, + events

Goal: the first async flow and the reliability patterns — the point where a second service is genuinely needed.

- [ ] **2.1 Outbox in documents** — Kafka in compose (KRaft, explicit topic bootstrap; topic layout and UI decided here); outbox table written in the same transaction as the version; a relay publishes through FastStream.
- [ ] **2.2 Processing consumer** — new service: FastStream subscriber on the upload event: fetch the blob, extract text (txt, PDF), store the text in Garage, publish `processing.text.extracted.v1` or `.failed.v1`.
- [ ] **2.3 Idempotency & failure** — inbox table (dedupe on `event_id`), retries with backoff via retry topics, a dead-letter topic, a poison-message test (it must not block its partition).
- [ ] **2.4 Status back-propagation** — documents gains a `consume` role and updates `processing_status` from processing events.
- [ ] **2.5 One trace across the hop** — OTel context from the HTTP upload through the outbox, the broker and the consumer, visible as a single trace in Grafana/Tempo.

**Exit:** uploading a PDF ends with `processing_status=done`; redelivering the same message is a no-op; a corrupt file ends in the dead-letter topic with status `failed`; one end-to-end trace.
**Learn:** outbox/inbox, at-least-once delivery, FastStream + Dishka, context propagation over messages.

---

## Phase 3 — Extract the chassis

Goal: turn the duplication from phases 1–2 into `chassis/`. Extract only what **both** services actually use.

- [ ] **3.1 Review the journal** — go through the candidates, decide in/out, record notable choices in `DECISIONS.md`.
- [ ] **3.2 Config, logging, telemetry, errors** — into `chassis`.
- [ ] **3.3 DI base** — base providers (settings, DB engine/session, S3 client, broker) and the scope conventions.
- [ ] **3.4 Runner & health** — `svc run serve|consume`, ordered startup/shutdown, readiness that includes draining.
- [ ] **3.5 Outbox & inbox** — as chassis components.
- [ ] **3.6 Refactor both services** onto the chassis and delete the duplicates.

**Exit:** both services shrink noticeably with behaviour and tests unchanged; a brand-new empty service boots with config, logs, traces, health and graceful shutdown in under ~30 lines of service code.
**Learn:** library API design — and what *not* to abstract.

---

## Phase 4 — Contracts + `search` (the chassis's first real test)

Goal: a third service should be cheap. If it isn't, fix the chassis, not the service.

- [ ] **4.1 Contract packages** — `documents_api`, `processing_api`: Pydantic models for HTTP and events, Protocols for services. Generate and commit `openapi.json` and `asyncapi.json` (FastStream can produce AsyncAPI).
- [ ] **4.2 CI gates** — schema drift check (regenerate and diff) and breaking-change check (oasdiff for OpenAPI; an AsyncAPI diff tool or a schema snapshot test).
- [ ] **4.3 search service** — consumes extraction events, indexes the latest version in Postgres FTS (tsvector), exposes `GET /search`.
- [ ] **4.4 Internal gRPC** — search calls documents (e.g. `GetDocuments(ids)`) to drop trashed documents and enrich results. Evaluate code-first options (e.g. pydantic-rpc) vs plain grpcio. Use Dishka's grpcio integration; propagate deadlines.
- [ ] **4.5 Typed clients** — typed clients shipped in the `*_api` packages, using chassis timeouts, retries and propagation.

**Exit:** search finds an uploaded PDF by its content within seconds; changing a contract without regenerating fails CI; a breaking contract change fails CI; service code for search contains no infrastructure plumbing.
**Learn:** contract-first in spirit with code-first tools; gRPC in Python.

---

## Phase 5 — Durable workflows (Temporal)

Goal: long-running processes without hand-rolled state machines.

- [ ] **5.1 Worker role** — `svc run worker`; Temporal client and worker built from the container; a custom **Dishka activity interceptor** (REQUEST scope per activity execution); OTel and tenant context through Temporal headers.
- [ ] **5.2 Pipeline as a workflow** — scan (stub) → extract → notify; retry and timeout policy per activity. The consumer only starts the workflow (workflow id = version id, so it's idempotent).
- [ ] **5.3 Review / approval** — one workflow per review request; signals for decisions; timer-based escalation; document status updates.
- [ ] **5.4 Retention** — per-folder policies with durable timers; legal hold blocks deletion; archive/delete emit events.

**Exit:** killing workers mid-pipeline resumes correctly; a review completes through signals; a retention timer fires in a time-skipping test environment.
**Learn:** the determinism boundary, workflows vs activities, idempotent activities.

---

## Phase 6 — Governance

- [ ] **6.1 Context everywhere** — tenant and actor (HTTP auth from 1.10, in the chassis since phase 3) propagated through gRPC, events and workflows, asserted in tests.
- [ ] **6.2 audit service** — consumes every event; append-only store; query API. Measure how long it takes to build on the chassis.
- [ ] **6.3 Errors & resilience pass** — consistent error codes across HTTP / gRPC / events; timeouts and circuit breakers on outbound calls.

**Exit:** isolation tests pass across all entry points; audit shows a complete history for a document's whole lifecycle.

---

## Phase 7 — Ops

Goal: run it like production.

- [ ] **7.1 Images** — harden the images from 1.8 for every service: small, non-root, reproducible builds.
- [ ] **7.2 Kubernetes** — kind or k3d; one Deployment per role; probes wired to chassis health; PodDisruptionBudgets; resource requests.
- [ ] **7.3 GitOps & secrets** — Flux reconciling the manifests; secrets from Vault.
- [ ] **7.4 Chaos & load** — kill pods during uploads, pipelines and reviews: no lost events, no duplicate side effects. A basic load test with dashboards.

**Exit:** a full lifecycle (upload → extract → search → review → retention) survives rolling restarts and random pod kills.

---

## Phase 8 — Stretch

- [ ] Rust port of `search` or `audit` against the same OpenAPI / AsyncAPI contracts — proves the contracts are language-agnostic.
- [ ] SSE stream of processing status.
- [ ] OCR · thumbnails · Meilisearch · ACLs · LLM auto-tagging · minimal UI.
