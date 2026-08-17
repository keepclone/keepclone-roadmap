# Retire the orphan planning docs and make this roadmap the single backlog

# Abstract

Four unlinked docs each hold part of the backlog

# Context

Four planning docs - the user's handwritten backlog, a status and handover
note, a client hand-off note for the following iteration, and the review
artifacts this roadmap was migrated from - each carried open work, none was
linked from an index, and they overlapped without referencing each other.

Most of that is now settled outside this task. All four are gone from the
working tree and their open items exist here as tasks, the last of them on
2026-08-03 after a sweep confirmed every item it still listed had a task and
created `F041` for the one that did not. The docs that pointed at it,
README.md and both architecture.md files, were repointed at doc/roadmap/ in
the same pass. The retire-or-re-scope fork this task was written with is
therefore closed in favour of retiring.

What remains is the linking half, which nothing has done: CLAUDE.md's
"Start here" lists README.md, doc/adr/, doc/architecture.md,
doc/prototype.md, doc/security.md and the two component architecture docs,
and omits doc/roadmap/, doc/encryption.md and doc/recovery.md. A backlog
nobody is pointed at is the failure this task exists to prevent, and it is
currently reachable only by already knowing it is there.

# Goal

Finish the half that remains: make doc/roadmap/ reachable from where a
reader starts, so the single backlog is the discoverable one, add the two
docs the index has always omitted, and leave nothing pointing at a doc that
no longer exists.

# Acceptance Criteria

- CLAUDE.md's "Start here" links doc/roadmap/, doc/encryption.md and
  doc/recovery.md.
- README.md links the roadmap where a reader looks for what comes next.
- Nothing outside a final-status task still points at a retired planning
  doc. A task whose status is final keeps its citations, because they are
  part of a record that is closed; every other task must stand on live
  sources alone.
- The user's handwritten backlog was never edited here; changes to it were
  to be proposed rather than made.

# Evidence

- CLAUDE.md "Start here" - the list the three docs are missing from
- doc/roadmap/ROADMAP.md - the backlog being linked to
- None of the four planning docs is present in the working tree, so the
  retirement half is done
