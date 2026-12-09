---
description: Plan the current roadmap milestone (or the one given)
argument-hint: "[milestone id, e.g. 1.3]"
---

Read `docs/ROADMAP.md`. Target milestone: $ARGUMENTS if given, otherwise the first unchecked one.

Then read what is relevant in `docs/PROJECT.md`, `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, the "Chassis candidates" table in `docs/JOURNAL.md`, and the current code the milestone touches.

Produce a short plan:

1. Goal and exit criteria, restated in your own words.
2. Ordered steps, each small enough to finish and test on its own.
3. For each step: what the user writes vs what you scaffold (follow the collaboration mode in CLAUDE.md).
4. Concepts worth understanding first, with links to official docs. Check the current API of fast-moving libraries (Dishka, FastStream, Temporal SDK, pydantic-rpc) rather than relying on memory.
5. Risks and decisions needed. If something conflicts with `DECISIONS.md`, say so explicitly.
6. Anything that looks like a chassis candidate.

Do not write code yet. Wait for the user's go.
