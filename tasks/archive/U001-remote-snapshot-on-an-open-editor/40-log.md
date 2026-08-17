# Execution Log

## 2026-08-12 — agent — read the ground before proposing a rule

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
ADR-0027, ADR-0028, ADR-0024, `doc/architecture.md` (sync loop, history),
`frontend/doc/architecture.md` (EditorSession, persistence), and the code:
`editor_session.dart`, `note_service.dart`, `note_repository.dart`,
`note_record_handler.dart`, `record_gateway.dart`, `record_handler.dart`,
`snapshot_queue.dart`, `sync_engine.dart`, `note_editor_screen.dart`,
`notes_module.dart`.

### What the code actually does

1. **Assembly is deferred.** `NoteService.recordTransaction` writes the
   `documents` row and calls `RecordGateway.markDirty`, which only writes a
   `scheduled_snapshots` marker. The payload is assembled from the domain
   tables later — 5 s of quiet, editor close, or app background. So between
   a keystroke and that flush, the local edit exists **only** in the domain
   tables and in the editor's memory.

2. **`applyRemote` overwrites exactly those tables.** A remote version
   arriving inside the debounce window therefore destroys a local edit that
   was never assembled. ADR-0027's gate does not cover this: the gate
   inspects *frozen* outbox rows, and here no row exists yet.

3. **The session re-writes the note continuously.** `EditorSession` holds
   the `Document` in memory; the next transaction writes it back over
   whatever `applyRemote` just stored. So which side is lost depends only on
   whether the user types again — and both directions are silent.

4. The notes list already updates live (it watches the tables). Only the
   editor is blind.

### The insight that shapes the decision

**A live session is a continuous writer to its record.** While it is open,
the record cannot be settled on this device: applying a remote version
locally is undone by the next keystroke, and reloading the editor yanks text
from under a cursor, which ADR-0027 §5 forbids. That leaves two coherent
shapes — hold the arriving version until the session ends, or let the
session's own writes fork and resolve them — and it is why "apply and hope"
is not on the list.

The corollary is the one place this device knows it forked without any
causal metadata: the session opened on version X, a version Y ≠ X arrived,
and the edit on screen is based on X. `parentChangeId` and head tracking
(B010, unbuilt) are not needed to see *this* fork.

### Sequencing problem found

U001 is position 25 in v1; B010 (the outbox gate, ADR-0027/0028) is 28. So
no gate exists yet. Walked the close-time orderings without one:

- flush local, then apply held → this device shows the remote text while it
  pushes the local text: the "device disagrees with its own push" divergence
  B010 exists to close. **Worse than today.**
- apply held, then flush → the flush assembles the remote text and the
  user's unsaved edit is dropped. **Today's bug, unfixed.**

So U001 cannot meet its own acceptance criterion by deferring to the gate:
either it materialises keep-both itself at session end, or it is reordered
behind B010. Put to the user as an explicit scope question rather than
decided silently.

**Next:** put the rule and the scope question to the user, then write the
ADR.

## 2026-08-12 — agent — decision taken with the user

Two questions put, both answered.

**The rule — "held while you type".** A version arriving for a note whose
session has an unassembled edit is held, not applied; a session with nothing
unassembled applies and reloads, so a note being read stays live as it does
in Keep. Chosen over "hold whenever the editor is open" (simpler, but leaves
an idle open note stale with no hint, which is worse than Keep at reading in
order to be simpler at writing) and over "apply always and fork at the gate"
(cheapest, but a live session keeps rewriting the record, so the device
never converges while the editor is open).

**The order — B010 first.** Rather than build a slice of keep-both here, the
milestone runs B010 before U001, so keep-both is written once and this task
calls it.

### Written in this pass

- `doc/adr/0030-versions-arriving-under-a-live-editor.md` — new. Six
  decisions, the alternatives with their reasons, the costs, and the build
  order.
- `doc/adr/0027-…` §5 no longer defers to U001; a revision records that
  keep-both gained a second trigger and is therefore a domain method rather
  than a branch in the gate, and that its re-fetch suggestion did not
  survive (a fetch returns the newest version, which after the session's own
  commit is this device's own text).
- `doc/adr/0024-…` — revision naming the second inbound hold and the three
  rules that differ from quarantine, so B003 does not collapse them.
- `doc/adr/0016-…` — revision naming the window deferred assembly opens
  between a change and its flush, which no outbox rule can see.
- `doc/adr/README.md` — indexed; 0027 marked revised.
- `doc/architecture.md` — the flush-before-apply rule and the live-editor
  hold in the sync loop; the "not built yet" entry updated.
- `frontend/doc/architecture.md` — "A live session is a writer, so sync
  waits for it" under `EditorSession`, with the three-branch table; the
  blind-overwrite paragraph cross-referenced.
- `ADR-0028` was checked and left alone. Its reasoning is untouched — the
  gate gains no reason code and loses none; what changed is who else calls
  the resolution behind `conflict`, which is ADR-0027's §3 and is recorded
  there.

### Not written in this pass

No production code. The implementation is what B010 unblocks, and the plan,
prompt and acceptance criteria were rewritten for it.

**Status:** `in-progress` → `blocked`, `depends_on: [B010]`. `confidence`
7 → 9 now that the rule is settled and argued (ICE 252 → 324); `ease`
unchanged at 4, since the code is the same code. `ai_confidence` stays 3,
held there only by the cap on the `U` type.

**Next:** B010. Return here when it is done; nothing in this task needs
re-deciding.

## 2026-08-12 — agent — unblocked and built

B010 is `done`, so this is `blocked` → `in-progress`. The rule was not
reopened; the implementation followed `30-plan.md` with three things it did
not anticipate.

### 1. The hold has to freeze the outbox, and ADR-0030 said it did not

The ADR's cost section said this hold "deliberately lets the outbox run,
because the session's own commit is what becomes the copy". True of the
commit, false of everything before it: a session flushes every five seconds
of quiet, and every one of those rows is assembled from tables that provably
exclude the held version. Releasing one overwrites, on the server, the
version this device chose to wait on — and it wins simply by arriving later.

So a held note is frozen in both directions, which is ADR-0024 §2's rule and
ADR-0028's `frozen-by-inbound-hold`, reached one task before the seam that
will name it. `SyncEngine._released` asks `RecordGateway.isFrozen` and
leaves those rows queued; they leave the outbox with the copy when the
session ends.

**The same wrong sentence was in ADR-0024's revision too** — it was written
in the same pass as ADR-0030's. Both corrected, both with the reason.

### 2. Everything at session end is one transaction, and its order is load-bearing

The local text lives *only* in the domain tables — that is what holding the
version preserved — so the release has to read it out, withdraw what the
note owed, write the copy, and only then let the held version overwrite
those tables. Split into separate transactions, a crash between the second
and third loses the user's text outright; a crash after the copy leaves the
hold standing and makes a second copy at the next launch. One
`Transactor.run` around the lot.

### 3. Session close cannot afford a database read

`EditorSession.dispose` used to call `flushPending`, which is a no-op with
no buffered edit and touches no table. `endSession` reading
`held_note_versions` every time broke `app_test`: the widget tree unmounts,
the read is started but not awaited, and the database closes underneath it.

Fixed at the source rather than in the harness: `NoteService` keeps an
in-memory set of the notes *this process* has held a version for, and only
that set is consulted on close. It cannot be wrong for a hold this process
made, and a hold left by a previous process is what `releaseHeldVersions()`
takes at launch. The table stays the record; the set is the shortcut.

### Also worth writing down

- **Showing an arriving version means replacing the `EditorState`.**
  AppFlowy's `Document` is `final` on it. `AppFlowyEditor.didUpdateWidget`
  handles a swapped state (it rebuilds its services and re-attaches the
  renderer), so the session swaps the field, re-subscribes its transaction
  listener and notifies. The old state is *not* disposed — consistent with
  what this class already did, and disposing one the mounted widget still
  points at during the current frame is a hazard nothing here needs.
- **The reload reads the database from a stream listener fired inside the
  apply transaction.** Drift serialises it after the commit, so it sees the
  new version rather than the old one. Not left to reasoning: the test that
  asserts the editor shows the arriving version is exactly this path.
- The notice needed no new code — `keepBoth`'s existing `conflictCopies`
  stream and the notes-list `SnackBar` from B010 cover the release too.

### Verification

- `fvm flutter analyze` — clean.
- `fvm flutter test` — 360 passed, 8 skipped (the live-backend integration
  tests skip themselves with no server on :8080).
- Backend untouched by this task.

**Status:** `blocked` → `in-progress` → `review`.
