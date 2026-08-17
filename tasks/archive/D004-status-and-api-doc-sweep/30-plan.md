# Analysis

Position 33 of 34 in the v1 execution order.

It describes the state of the system, so it goes last among the doc work;
anything earlier is invalidated by the items above it.

Three documents, no source code. The work is verification first and prose
second: every line below was checked against the file named beside it
before it was written down, and the findings are in `40-log.md`.

Two items are larger than the legacy prompt suggested. `doc/prototype.md`
is wrong in both directions -- it lists as planned four things that shipped
(applying pulled changes, conflict resolution, trash, the dark mode toggle)
and lists as working one that did not (checkboxes) -- and
`backend/README.md`'s API section is wrong beyond the table, in the
sentence about who needs a token and in omitting the API version header
that every call now carries.

# Implementation Strategy

Correct each document against the code, and leave the boundary where the
acceptance criteria put it. Where a component's architecture doc already
states the truth (`backend/doc/architecture.md` has the right endpoint
table, `frontend/doc/architecture.md` the right tree), the README is
brought in line with it rather than restating it at length: a README is
the short version and the architecture doc is the reference.

# Files to Modify

- `doc/prototype.md` -- feature checklist, scope section, business model.
- `frontend/README.md` -- project layout.
- `backend/README.md` -- endpoint table and the notes under it.
- `README.md` -- the "gaps worth knowing" paragraph (added to this task
  during execution, at the user's request).

# Task Checklist

- [x] `doc/prototype.md` "Working today": checkboxes are not built (F008,
      backlog); the editor's markup is bold, italic, underline and two
      heading levels. Add what shipped and is missing: applying pulled
      changes, fork detection, trash, always-on encryption, the settings
      screen.
- [x] `doc/prototype.md` "Planned, not built yet": drop the four items
      that are built; keep live delivery (still a 5s poll), checkboxes,
      search, drag-to-reorder, colours, iOS; add sharing, key rotation and
      version history, which are designed and unbuilt.
- [x] `doc/prototype.md` scope section: sharing (F032, v5) and Google Keep
      import (all of v3) are on the roadmap, not out of scope.
- [x] `doc/prototype.md` business model and "Backend (built)": both frame
      end-to-end encryption as a prerequisite a hosted offering would have
      to add. It shipped, for every account, with no switch.
- [x] `frontend/README.md`: replace the layer-first tree with the
      feature-first one that exists.
- [x] `backend/README.md`: key endpoints are at `/auth/keys`; add
      `POST /sync/records:fetch`, `DELETE /sync/records/{recordId}` and
      `POST /sync/snapshots:purge`; `push` returns `rejected` and
      `/server/info` returns the API versions; the bearer token is
      required by everything except the three anonymous calls; every call
      outside `/server/info` and `/actuator/health` declares
      `Keepclone-Api-Version`.
- [x] SyncMaintenance and its 90-day inactivity threshold -- done ahead of
      this task: the pass in backend/doc/architecture.md, the value in
      ADR-0003.
- [x] `README.md`: the "gaps worth knowing" paragraph names two closed
      gaps as open -- a remote edit under a live editor (U001, settled by
      ADR-0030) and trash without a UI (F007, F011) -- and cites both by
      task id.
- [x] Verify each claim against the code before writing it.

# Risks

- **Widening into a general doc sweep.** The two architecture docs are
  adjacent to every file here. They were read as the reference to check the
  READMEs against and needed nothing; anything else found outside the four
  named documents goes to `50-result.md` as follow-up.
- **How deep to go in `README.md`.** It was added mid-execution, and the
  defect that prompted it is one paragraph. The rest of its Status section
  is accurate but written in layers, each paragraph dating from when its
  subject was the frontier. Correcting what is false is in scope;
  re-editing what is merely dated is not, and the line between them is the
  judgment this task's `ai_confidence` names.
- **Restating the architecture docs.** Both READMEs sit next to a longer
  document that covers the same ground correctly. The failure mode is two
  descriptions that drift apart again, so the README stays short and
  points at the other.
