# Roadmap

Rough by design: phases are ordered, milestones inside a phase can move. Each phase has exit criteria — a milestone is ticked only once its part of them is verified (use `/milestone-done`).

Philosophy: **build by hand, notice the duplication, extract it, then build on top.** The chassis is discovered, not designed up front (ADR-007).

---

## Phase 0 — Foundations

Goal: a repository where adding a service is boring.

- [x] **0.1 Workspace** — uv workspace, ruff, pyrefly (strict), pytest (+ cov, sugar, timeout, codspeed), prek hooks (ADR-009). A `justfile` with `up`, `down`, `test`, `lint`, `fmt`, `typecheck`.
- [ ] **0.2 Local infra** — `deploy/compose/`: Postgres (init script creating one database per service), Garage (+ layout, key and bucket bootstrap), Kafka in KRaft mode (+ topic bootstrap, UI to be decided), grafana/otel-lgtm. Healthchecks on everything.
- [ ] **0.3 CI skeleton** — lint, typecheck and tests on every push.

**Exit:** `just up` brings all infra up healthy and Grafana is reachable; `just lint typecheck test` passes; CI is green.
**Learn:** uv workspaces, compose healthchecks.

---

## Phase 1 — `documents`, by hand

Goal: one real service with **no shared library**. Duplicate freely; log every chassis candidate in `docs/JOURNAL.md`.

- [ ] **1.1 Skeleton** — FastAPI app, pydantic-settings config validated at boot, Dishka container (APP/REQUEST scopes), structlog JSON logs, `/health/live` and `/health/ready`.
- [ ] **1.2 Folders & documents** — SQLAlchemy models, Alembic migrations, repositories, CRUD endpoints. Domain errors mapped to problem+json.
- [ ] **1.3 Versions & storage** — streamed multipart upload to Garage, sha256, version listing, streamed download, duplicate detection.
- [ ] **1.4 Trash** — soft delete, restore, list filters.
- [ ] **1.5 Graceful shutdown** — run uvicorn programmatically; on SIGTERM fail readiness, drain, close the container.

**Exit:** upload → list → download → trash → restore works over HTTP; integration tests run against real Postgres and Garage; killing the process mid-upload leaves no orphan rows or half-committed versions.
**Learn:** Dishka scopes with FastAPI, async SQLAlchemy sessions, streaming uploads, process lifecycle.

---

## Phase 2 — `processing`, by hand, + events

Goal: a second service, the first async flow, and the reliability patterns.

- [ ] **2.1 Outbox in documents** — outbox table written in the same transaction as the version; a relay publishes to Kafka through FastStream.
- [ ] **2.2 Processing consumer** — FastStream subscriber on `documents.version.uploaded.v1`: fetch the blob, extract text (txt, PDF), store the text in Garage, publish `processing.text.extracted.v1` or `.failed.v1`.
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

- [ ] **6.1 Auth** — dev token issuer; JWT validation in the chassis; `Principal` in DI; role checks; tenant isolation tests (tenant A can never see tenant B).
- [ ] **6.2 Context everywhere** — tenant and actor propagated through HTTP, gRPC, events and workflows, asserted in tests.
- [ ] **6.3 audit service** — consumes every event; append-only store; query API. Measure how long it takes to build on the chassis.
- [ ] **6.4 Errors & resilience pass** — consistent error codes across HTTP / gRPC / events; timeouts and circuit breakers on outbound calls.

**Exit:** isolation tests pass across all entry points; audit shows a complete history for a document's whole lifecycle.

---

## Phase 7 — Ops

Goal: run it like production.

- [ ] **7.1 Images** — one image per service, roles as commands; small, non-root, reproducible builds.
- [ ] **7.2 Kubernetes** — kind or k3d; one Deployment per role; probes wired to chassis health; PodDisruptionBudgets; resource requests.
- [ ] **7.3 GitOps & secrets** — Flux reconciling the manifests; secrets from Vault.
- [ ] **7.4 Chaos & load** — kill pods during uploads, pipelines and reviews: no lost events, no duplicate side effects. A basic load test with dashboards.

**Exit:** a full lifecycle (upload → extract → search → review → retention) survives rolling restarts and random pod kills.

---

## Phase 8 — Stretch

- [ ] Rust port of `search` or `audit` against the same OpenAPI / AsyncAPI contracts — proves the contracts are language-agnostic.
- [ ] SSE stream of processing status.
- [ ] OCR · thumbnails · Meilisearch · ACLs · LLM auto-tagging · minimal UI.
