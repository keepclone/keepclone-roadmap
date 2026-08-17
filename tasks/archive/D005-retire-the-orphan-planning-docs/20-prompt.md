# Execution Prompt

Migrated from the legacy roadmap, then rewritten on 2026-08-03 once the
retirement half was done outside the task. Read `10-description.md` first:
this prompt assumes its context and evidence and does not repeat them.

---

The four orphan planning docs are already retired and their open items are
tasks here; do not go looking for them. What is left is making this backlog
discoverable and removing what still points at them.

Add doc/roadmap/, doc/encryption.md and doc/recovery.md to CLAUDE.md's
"Start here", each with the one-line description that list uses, saying what
the reader gets from it rather than what it contains. Check README.md points
at the roadmap where a reader looks for what comes next.

Then sweep for anything still pointing at a doc that no longer exists. A
task at a final status keeps its pointers - they are part of a closed
record. Every other task must stand on live sources: drop the citation, and
where a task was being sent to a retired doc to fetch something it needs,
recover that fact and write it into the task instead. A task left with an
empty Evidence section needs a real one, grounded in the code.
