# Journal

Running log of learnings, surprises and chassis candidates. Appended by `/milestone-done` and by hand.

## Chassis candidates

Anything written twice (or that obviously will be) goes here during phases 1–2. Reviewed in milestone 3.1.

| Seen in | Concern | Notes |
|---|---|---|
| 0.1 · root `pyproject.toml` | Shared tool config (ruff, pyrefly, pytest, coverage) | Workspace-level, inherited by every member. Not chassis — listed so 3.1 doesn't re-ask. |
| 0.1 · `[tool.pytest]` | Test conventions: `integration` marker, `--import-mode=importlib`, default timeout | Revisit in 1.2 once tests hit real Postgres/Garage; may grow shared fixtures (a test-support package, not the runtime chassis). |

## Log

<!-- YYYY-MM-DD · milestone · what was learned / what surprised / what to revisit -->

2026-12-10 · 0.1 Workspace · Mostly familiar tooling. The discovery was `just` as a language-agnostic task runner, compared with poethepoet: better fit once commands are mostly docker/infra or multi-language, while Poe stays simpler for Python-only repos with a local venv. Also surprising: prek installs hooks through git's config-based hooks (`hook.*` in `.git/config`) rather than `.git/hooks/`, with an absolute path to the venv binary.
Decisions along the way: prek + pyrefly + pytest plugins (ADR-009); per-service `api/` + `app/` workspace members (ARCHITECTURE layout); Garage instead of MinIO (ADR-010) and Kafka instead of RabbitMQ (ADR-011), both for learning.
To revisit: in 3.1, pin services to a chassis version instead of tracking the workspace head, to feel versioning; once `processing` exists, pick CI jobs from the dependency graph (changes to `chassis/`, `*-api` or `uv.lock` run everything).

2026-12-10 · 0.2 CI · Learned the basics of GitHub Actions, and a uv workspace pitfall: with a virtual root, a plain `uv sync` does not install the workspace members (clear in the uv docs — I had misread them). Fixed by having the root depend on `documents` as a workspace source, at the cost of listing every new member there. Also noted: Actions only warns on an unknown `with:` input (`requires-checksums` silently disabled checksum verification); test "CI goes red" on a branch, not on `main`.
