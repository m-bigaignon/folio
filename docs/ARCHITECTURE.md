# Architecture

## Overview

```
client ─HTTP─▶ documents ─outbox─▶ Kafka ─▶ processing ─▶ extracted text in Garage
                 ▲     ▲               │  │          │
                 │     └─ status ──────┘  │          └─ processing.* events ─▶ Kafka
   gRPC (p4) ────┘                        ├─▶ search   (index · GET /search)
   from search                            └─▶ audit    (log   · GET /audit)

documents stores metadata in Postgres and blobs in Garage (S3-compatible).
Temporal (phase 5): workers in documents (review, retention) and processing (pipeline).
```

Main flows:

1. **Upload** — client → documents (HTTP). The version row and an outbox row are written in one transaction; the blob goes to Garage; the relay publishes `documents.version.uploaded.v1`.
2. **Extraction** — processing consumes the upload event, reads the blob, extracts text, stores it in Garage, publishes `processing.text.extracted.v1` or `.failed.v1`.
3. **Status** — documents consumes processing events and updates `processing_status`.
4. **Indexing** — search consumes extraction events and indexes the latest version; at query time it asks documents (gRPC) to drop trashed documents and enrich results.
5. **Audit** — audit consumes every event.

## Services

| Service | Roles | Owns | Depends on |
|---|---|---|---|
| documents | `serve`, `consume` (p2), `worker` (p5) | folders, documents, versions, blobs, retention policies, outbox | Postgres, Garage, Kafka, Temporal |
| processing | `consume`, later `worker` (p5) | extraction results, inbox | Garage, Kafka, Temporal |
| search | `serve`, `consume` | search index (Postgres FTS) | Postgres, Kafka, documents (gRPC) |
| audit | `serve`, `consume` | audit log | Postgres, Kafka |

## Local infrastructure (docker compose)

- **Postgres** — one database per service on one instance.
- **Garage** — S3-compatible storage (ADR-010), with a layout, key and bucket bootstrap.
- **Kafka** — KRaft mode, single broker, explicit topic bootstrap (ADR-011). Web UI to be decided.
- **Temporal dev server** — `temporal server start-dev`, from phase 5.
- **grafana/otel-lgtm** — OTel collector + Grafana + Tempo + Loki + Prometheus in one container.

Nothing else without an explicit decision in `DECISIONS.md`.

## Cross-cutting conventions (what the chassis will own)

1. **Lifecycle** — one runner per process: `svc run serve|consume|worker`.
   - Startup: load and validate config → build the Dishka container → readiness checks → start intake.
   - SIGTERM: fail readiness → stop intake → drain in-flight work → close the container (APP-scope finalizers) → flush telemetry.
2. **Config** — pydantic-settings, env-first, validated at boot. A bad config crashes the process at startup, never at the first request.
3. **DI** — Dishka, one container per process.
   - `APP` scope: settings, pools, clients.
   - `REQUEST` scope: one HTTP request, one message, or one activity execution.
   - Workflows never touch the container.
   - Integrations: FastAPI (built into Dishka), FastStream (`dishka-faststream` package), gRPC (Dishka's grpcio integration), Temporal (custom activity interceptor — chassis work).
4. **Telemetry** — structlog JSON logs carrying `trace_id`, `tenant_id`, `request_id`. OpenTelemetry traces and metrics. Context propagated through HTTP headers, message headers, gRPC metadata and Temporal headers.
5. **Errors** — a `DomainError` hierarchy with stable codes, mapped by adapters:
   - HTTP → `application/problem+json`
   - gRPC → status code + details
   - consumers → commit offset / retry topic with backoff / dead-letter topic
6. **Event envelope**

   ```
   event_id (uuid7) · type · version · occurred_at · tenant_id · actor
   correlation_id · causation_id · payload
   ```

   Trace context travels in message headers (W3C `traceparent`), not in the payload.
7. **Reliability** — transactional outbox in producers; inbox table in consumers (dedupe on `event_id`); retries with backoff through retry topics; one dead-letter topic per consumer group. Events are keyed by the aggregate id (e.g. `document_id`) so per-aggregate ordering holds within a partition.
8. **Health** — `/health/live` (process is alive) and `/health/ready` (dependencies reachable AND not draining).
9. **Contracts** — `*_api` packages with Pydantic models and Protocols only. Generated `openapi.json` / `asyncapi.json` are committed. CI fails on drift (schemas not regenerated) and on breaking changes.
10. **Auth** — dev JWT issuer (HS256 in dev). Claims: `sub`, `tenant_id`, `roles`. Validated by the chassis and exposed through DI as a `Principal` in REQUEST scope.
11. **Deadlines** (phase 4) — an inbound timeout/deadline is honoured and propagated to outbound calls with the remaining budget.

## Repository layout

```
pyproject.toml                virtual uv workspace root: members = ["services/*/*"] (+ chassis from phase 3)
chassis/                      shared library (phase 3+)
services/
  <service>/
    api/                      workspace member "<service>-api" — contract package (phase 4+)
      pyproject.toml
      src/<service>_api/      Pydantic models and Protocols only
    app/                      workspace member "<service>" — implementation, depends on <service>-api
      pyproject.toml
      src/<service>/
        domain/               pure logic, no framework imports
        adapters/             http.py, grpc.py, consumers.py, activities.py, repositories, storage
        providers.py          Dishka providers
        main.py               entry point (roles)
      migrations/             Alembic
      tests/
deploy/
  compose/                    local infra
  k8s/                        phase 7
docs/
```

Every directory under `services/<service>/` is a workspace member and must contain a `pyproject.toml`: only `api/` and `app/` live there. Anything owned by the implementation (migrations, tests, Alembic config) goes inside `app/`.
