---
description: Verify the current milestone, tick it, and update the journal
---

1. Identify the milestone being closed: the first unchecked one in `docs/ROADMAP.md`, unless the user names another.
2. Verify every relevant exit criterion by actually running things: tests, lint, typecheck, and the scenario described. Report each one as pass or fail with evidence.
3. If anything fails, stop, list what's missing, and do not tick the box.
4. If everything passes:
   - tick the checkbox in `docs/ROADMAP.md`;
   - ask the user for one or two sentences on what they learned, and append a dated entry to the Log in `docs/JOURNAL.md`;
   - add any new chassis candidates to the table in `docs/JOURNAL.md`;
   - if a notable decision was made, propose an ADR for `docs/DECISIONS.md`;
   - update the Commands section of `CLAUDE.md` if new task-runner commands appeared.
5. Name the next milestone in one line.
