# Status and API doc sweep

# Abstract

Status docs describe an older system

# Context

prototype.md's checklist marks applying pulled changes as unbuilt (it is
closed) and checkboxes as working (the view is unbuilt), and its scope and
business-model sections predate shipped e2ee. frontend/README.md documents a
layer-first tree that no longer exists. backend/README.md's endpoint table
omits three implemented endpoints and still routes the key endpoints at
`/account/keys`, which T009 moved to `/auth/keys`.

The root README.md was added to this task during execution (2026-08-14, at
the user's request). Its "gaps worth knowing" paragraph names two that are
closed: a remote edit landing on an open editor, which U001 settled through
ADR-0030, and trash having no UI, which F007 and F011 built. It cites both
as open tasks by id.

This task also carried a status doc whose test command enumerated suites and
omitted test/database. That doc was retired by D005, and every surviving one
runs `fvm flutter test` bare, which covers the whole tree - so the defect
went with the file rather than needing a fix.

It also carried SyncMaintenance and the 90-day inactivity threshold, which
appeared in no doc and in no ADR as a value. Both are now written down --
the pass in backend/doc/architecture.md, the value in ADR-0003 -- so that
item is closed and no longer part of this task.

# Goal

Correct each against the code.

# Acceptance Criteria

- prototype.md's checklist matches what is built.
- frontend/README.md describes the feature-first tree that exists.
- backend/README.md's endpoint table lists every implemented endpoint, at
  the path its controller actually maps.
- README.md names no closed task as an open gap.
- Every claim is verified against the code before it is written.

# Evidence

- prototype.md:23,38
- frontend/README.md:35-44
- backend/README.md:50-63
- AccountKeyController.kt:24
- README.md:70-77
