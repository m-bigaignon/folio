# Folio — a minimal EDMS

## Purpose

Folio is a small but realistic Electronic Document Management System (EDMS). Tenants upload documents, documents get immutable versions, content is extracted and indexed, every change is audited, and documents follow lifecycle rules (review/approval, retention).

It is deliberately sized to be finishable while still exercising every chassis concern: synchronous APIs, asynchronous events, long-running workflows, multi-tenancy, observability and operations.

API-only. A UI is a stretch goal.

## Features

### Core (phases 1–4)

- **Folders** — hierarchical, per tenant.
- **Documents** — title, tags, folder, status, owner.
- **Versions** — every upload creates an immutable version (filename, content type, size, sha256, blob key). Any version can be downloaded.
- **Trash** — soft delete and restore.
- **Duplicate detection** — an upload whose sha256 already exists in the tenant is flagged.
- **Text extraction** — asynchronous after each upload (plain text and PDF; DOCX optional). Status is visible on the version: `pending → processing → done | failed`.
- **Full-text search** — over the latest version of each document, filtered by tenant, folder and tags.

### Lifecycle (phase 5)

- **Processing pipeline as a workflow** — scan (stub) → extract → notify the index, with per-step retries and timeouts.
- **Review / approval** — request a review on a version; reviewers approve or reject; a timeout escalates; the document status follows the outcome.
- **Retention policies** — per folder (`keep N days, then archive | delete`); a legal hold blocks deletion. Implemented with durable timers.

### Governance (phase 6)

- **Audit trail** — every state change is recorded, append-only, queryable by subject, actor and time range.
- **Multi-tenancy and roles** — `tenant_id` and `roles` (`reader`, `editor`, `admin`) come from the JWT and propagate everywhere: HTTP, gRPC, events and workflows. Tenant A can never see tenant B's data.

### Stretch

OCR (Tesseract) · thumbnails · SSE stream of processing status · per-document sharing / ACLs · Meilisearch or OpenSearch instead of Postgres FTS · LLM-based auto-tagging · minimal web UI · Rust port of one service.

## Non-goals

A real identity provider (a dev token issuer is enough until the stretch phase), in-browser editing, collaborative editing, WebDAV, scaling beyond a handful of replicas.

## Domain model (initial)

| Entity | Owner service | Key fields |
|---|---|---|
| Folder | documents | id, tenant_id, parent_id, name |
| Document | documents | id, tenant_id, folder_id, title, tags[], status (`active`, `in_review`, `approved`, `archived`, `trashed`), current_version_id, legal_hold, created_by, created_at |
| DocumentVersion | documents | id, document_id, number, blob_key, filename, content_type, size, sha256, processing_status, uploaded_by, uploaded_at |
| RetentionPolicy | documents | id, tenant_id, folder_id, keep_days, action (`archive`, `delete`) |
| ExtractionResult | processing | version_id, text_key, chars, language?, error? |
| SearchEntry | search | document_id, version_id, tenant_id, folder_id, title, tags, tsvector |
| AuditEntry | audit | id, event_id, tenant_id, actor, action, subject_type, subject_id, occurred_at, data |

Extracted text lives in object storage. Events carry the object key, never the text itself (claim-check pattern).

## Events (v1, initial catalogue)

All events use the envelope described in `ARCHITECTURE.md`.

| Event | Producer | Payload |
|---|---|---|
| `documents.document.created.v1` | documents | document_id, folder_id, title, tags |
| `documents.document.updated.v1` | documents | document_id, changed fields |
| `documents.version.uploaded.v1` | documents | document_id, version_id, number, blob_key, content_type, size, sha256 |
| `documents.document.trashed.v1` | documents | document_id |
| `documents.document.restored.v1` | documents | document_id |
| `documents.document.deleted.v1` | documents | document_id |
| `processing.text.extracted.v1` | processing | document_id, version_id, text_key, chars |
| `processing.text.failed.v1` | processing | document_id, version_id, reason |
| `documents.review.completed.v1` (phase 5) | documents | document_id, version_id, outcome |
| `documents.document.archived.v1` (phase 5) | documents | document_id, policy_id |

## HTTP API sketch

### documents

```
POST   /folders
GET    /folders/{id}
POST   /documents                              multipart: file + metadata → document + v1
GET    /documents                              ?folder_id&tag&status
GET    /documents/{id}
PATCH  /documents/{id}                         title, tags, folder_id
POST   /documents/{id}/versions                multipart
GET    /documents/{id}/versions
GET    /documents/{id}/versions/{n}/content    streamed, or redirect to a presigned URL
DELETE /documents/{id}                         → trash
POST   /documents/{id}/restore
POST   /documents/{id}/reviews                 (phase 5)
POST   /reviews/{id}/decision                  (phase 5)
```

### search

```
GET /search?q=&folder_id=&tag=
```

### audit

```
GET /audit?subject_id=&actor=&from=&to=
```

## Glossary

- **Chassis** — the shared library every service builds on: lifecycle, config, DI, telemetry, errors, health, outbox/inbox, contracts, auth.
- **Role** — a way a service process runs: `serve` (HTTP/gRPC), `consume` (message consumers), `worker` (Temporal).
- **Contract package** — a `*_api` package holding only the Pydantic models and Protocols that define what a service exposes.
