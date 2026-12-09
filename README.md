# Folio

A minimal EDMS (Electronic Document Management System) built as a handful of Python microservices — the backdrop for designing, extracting and hardening a reusable microservice chassis.

- **What it does:** `docs/PROJECT.md`
- **How it's built:** `docs/ARCHITECTURE.md`
- **What's next:** `docs/ROADMAP.md`
- **Why it's built that way:** `docs/DECISIONS.md`
- **What I learned:** `docs/JOURNAL.md`

## Using this with Claude Code

1. Unzip, then `cd folio && git init && git add -A && git commit -m "docs: project brief"`.
2. Run `claude` in the folder. `CLAUDE.md` is loaded automatically.
3. Start with the kickoff prompt below, or run `/milestone`.
4. Close each milestone with `/milestone-done`.

### Kickoff prompt

> Read CLAUDE.md and everything in docs/. Summarise the project in five lines. Flag anything inconsistent, outdated (check current library docs), or that you'd challenge. Then run /milestone for 0.1.

### Changing how Claude works with you

`CLAUDE.md` defaults to **mentor mode**: you write the core code; Claude plans, explains, reviews and scaffolds boilerplate. Say "drive" for a step to let it implement, or edit the "Collaboration mode" section to change the default.
