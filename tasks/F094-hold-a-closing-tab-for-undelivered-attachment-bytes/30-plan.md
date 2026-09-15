# Plan: F094

## Analysis

What the exit question is made of today (`F091`):

```yaml
SyncModule.hasUndeliveredWork():     sync_module.dart:538
  SnapshotQueue.hasUnqueuedEdits     the debounce buffer, and the write
  SyncStatus.hasUndeliveredWork      sync_status.dart:400
    pendingChanges > heldRows        outbox rows no fault is holding
    activity == uploading            latched, either source
```

`SyncStatus` is derived from one reading of the database taken by
`SyncStatusTracker._read()` and kept in `_Facts`; `_republish()` derives
from that reading at the current instant. The reading is retaken on every
scheduler outcome — every tick publishes one, `SyncSkipped` included — on
`updateRequired`/`accountFull` changing, and on `SnapshotQueue.onQueuedWith`,
which `SyncModule` wires to `refreshStatus` so a queued edit does not wait
for a tick (`frontend/doc/architecture/sync-status.md`, "A fact this rests
on has to reach it within one tick").

Bytes are outside all of it. The three things that know about pending
blobs:

| where | what it is | why it is not the fact |
| --- | --- | --- |
| `SyncModule.pendingUploads` | `_WatchedWhileListened` over `watchPendingUploads` | current only between the first and last listener — a picture tile; counts too-large and unnamed blobs |
| `SyncModule.pendingUploadCount()` | `pendingUploads()` ∩ `addressesNamedAmong` | two awaited queries; counts too-large blobs, which is right for its one reader (signing out) |
| `AttachmentTransfers._nextUpload` | pending − tried − too-large, then named | the pass's own next-one-to-send, not an existence fact |

`_nextUpload` is what the tab should agree with: **the question is worth
asking exactly when the pass would deliver something by staying.** That
is `F091`'s own rule for rows — a permanently refused row is out of the
predicate, because staying delivers nothing and the tab would then ask
forever. A blob the server refused as too large is the same case, and
ADR-0032's 2026-09-14 revision already keeps it off this axis; a blob no
record names is one the pass will not send either.

**"Named" has two meanings and this one is the pass's.**
`addressesNamedAmong` is a note row or a held version; a picture only a
queued outbox row's payload names is deliberately skipped by the upload
pass and kept by the launch drop
(`frontend/doc/architecture/attachments.md`, "A picture no note row names
can still be the only copy a queued branch needs"). Staying would not
deliver it, so it is out of the question too — and the predicate must not
grow the launch drop's wider notion to "fix" that.

Cadence is why the fact belongs on the tracker. The moment the note row
is delivered — the instant the current predicate goes false — is a
`SyncCompleted` outcome, which is a `_read()`. Reading the bytes in that
same read hands the question over with no gap.

## Implementation Strategy

One bool, read where every other outbox fact is read.

```yaml
BlobRepository.deliverableUploads():  pending AND NOT refused-too-large,
                                      one query, oldest first
BlobStore.deliverableUploads():       forwards; the one definition
SyncStatusTracker._read():            addresses = blobs.deliverableUploads()
                                      bytes = addresses.isNotEmpty &&
                                        gateway.addressesNamedAmong(...)
                                          .isNotEmpty
SyncStatus.undeliveredAttachmentBytes: a field, carried in _Facts
SyncStatus.hasUndeliveredWork:        ... || undeliveredAttachmentBytes
```

The gateway join runs only when the blob query came back non-empty, so an
account with no pending picture pays one indexed query per tick and no
join.

**Rejected: a permanent listener on `SyncModule`'s pending-uploads
notion** — a module-lifetime subscription over `watchPendingUploads`,
`asyncMap`ped through the gateway into a plain `bool` field, ORed in as a
third source of `SyncModule.hasUndeliveredWork()`. It answers sub-second
rather than per read, and it is the wrong trade here:

- it runs a database query for the app's life, which is the exact thing
  `_WatchedWhileListened` was written to avoid ("a screen with no picture
  on it runs no query at all"), and its doc comment records a widget-test
  teardown that a module-lifetime subscription is on the wrong side of;
- it gives the predicate a second cadence, so the handover from "the row
  is pending" to "the bytes are pending" is two clocks instead of one
  read;
- it splits the predicate's reasons across two files, where the getter's
  doc comment is currently the one place they live.

What it would buy — sub-second currency — is worth nothing here: the gap
this task closes opens only *after* the note row was delivered, which is
itself a read.

**Rejected: a count on the status.** ADR-0032 §7 and `attachmentsNotOnDevice`
already say why — a number falling once per picture republishes the status
once per picture, and the status is compared by value precisely so a
republish rebuilds nothing.

**Rejected: excluding a full account.** A queued edit on a full account
holds the tab today (an edit waiting for room is not a held row, ADR-0028
§3), so bytes behave the same way. Staying is actionable: the user can
free space. Only a per-blob permanent refusal is out.

## Assumptions

Decided here, each with what changes if the maintainer says otherwise.

```yaml
A1  the fact is a bool on SyncStatus, read by the tracker
    if_no: the permanent listener above — SyncStatus untouched, a third
           source inside SyncModule.hasUndeliveredWork(), and the
           ADR-0032 revision says why bytes stay off the status axis and
           where the fact lives instead. Files, checklist and gate move
           to sync_module.dart and its test; the docs and the ADR work
           stand as written.
    decided: yes, as recommended, on 2026-09-16 by the session driving the
      task on the maintainer's instruction.
A2  undelivered bytes == pending AND NOT refused-too-large AND named in
    the pass's sense (addressesNamedAmong); a full account does not
    exclude them
    if_no (account-full excludes): one more condition in the tracker's
           read, a line in the ADR revision, one more test claim
    decided: yes, as recommended, on 2026-09-16 by the session driving the
      task on the maintainer's instruction.
A3  the end-to-end case is confirmed once in a browser, on the
    executor's own stack
    if_no: the VM proof is the whole gate and the result records that the
           browser path was not re-run since F091
    decided: yes, as recommended, on 2026-09-16 by the session driving the
      task on the maintainer's instruction.
A4  nothing on screen changes — no badge, no sentence, no tile mark
    if_no: a separate task; not this one's scope
    decided: yes, as recommended, on 2026-09-16 by the session driving the
      task on the maintainer's instruction.
A5  AttachmentTransfers._nextUpload reads the same deliverableUploads(),
    so the pass and the predicate cannot drift
    if_no: the pass keeps its own pending + too-large composition, and
           deliverableUploads()'s doc comment names the agreement it
           has to keep
    decided: yes, as recommended, on 2026-09-16 by the session driving the
      task on the maintainer's instruction.
A6  ADR-0037 gets a dated revision entry too, because its F091 entry says
    bytes are outside the question and that stops being true; no claim
    and no body paragraph is edited — r5 and §"the third exit" both say
    "an edit", and rewording the record's own argument is the
    maintainer's
    if_no: only ADR-0032 is revised, and the ADR-0037 wording is left to
           the maintainer entirely
    decided: yes, as recommended, on 2026-09-16 by the session driving the
      task on the maintainer's instruction. r5 of ADR-0037 is reworded by the driving session at accept, not here.
```

## Files to Modify

| file | why it changes |
| --- | --- |
| `frontend/lib/sync/data/blob_repository.dart` | `deliverableUploads()`: pending and not refused as too large, in one query, oldest first |
| `frontend/lib/sync/domain/blob_store.dart` | forwards it; the one definition both readers use |
| `frontend/lib/sync/domain/sync_status.dart` | `undeliveredAttachmentBytes` field on the constructor, `from`, `unknown`, `==`, `hashCode`; ORed into `hasUndeliveredWork`; the getter's doc comment gains the third case and says why too-large and unnamed are out |
| `frontend/lib/sync/domain/sync_status_tracker.dart` | takes the `BlobStore`, reads the fact in `_read()`, carries it in `_Facts`, passes it in `_republish()` |
| `frontend/lib/sync/sync_module.dart` | hands the tracker the blob store it already holds |
| `frontend/lib/sync/domain/attachment_transfers.dart` | `_nextUpload` reads `deliverableUploads()` instead of pending-then-filter (A5) |
| `frontend/test/sync/sync_status_test.dart` | `statusOf` gains the parameter; the predicate's truth table gains the byte cases |
| `frontend/test/sync/sync_status_tracker_test.dart` | the fact over a real database: named, unnamed, too-large, uploaded, and the count-free republish |
| `frontend/test/sync/sync_module_test.dart` | the exit question answers true from bytes alone, with an empty outbox and an idle activity |
| `frontend/test/sync/record_attention_test.dart` | only if it calls `SyncStatus.from` directly |
| `frontend/test/sync/attachment_transfers_test.dart` | only if A5 moves a fake's surface |
| `doc/adr/0032-what-the-app-says-about-sync.md` | dated revision entry, `revised:` list |
| `doc/adr/0037-web-is-a-supported-target.md` | dated revision entry (A6), `revised:` list |
| `doc/adr/README.md` | the two rows re-rendered from the frontmatter (`cairn adr list`) |
| `frontend/doc/architecture/outbox.md` | the third exit: the attachment limit is gone; what the question now covers, and the one tick it can lag by |
| `frontend/doc/architecture/sync-status.md` | the closing-tab bullet, and a third case under "A fact this rests on has to reach it within one tick" |
| `frontend/README.md` | its web paragraph says the tab is held for "an edit"; a picture's bytes are now in it too |

## Task Checklist

1. Establish the baseline: `fvm flutter analyze`, `fvm flutter test`,
   `cairn arch check`, `cairn adr check`, and the greps in the gate, so
   every line below is known to be about this change.
2. `deliverableUploads()` on the repository and the store, with the
   predicate stated once in its doc comment.
3. `undeliveredAttachmentBytes` on `SyncStatus`, ORed into
   `hasUndeliveredWork`; equality and `hashCode` carry it.
4. The tracker reads it in `_read()` and carries it in `_Facts`; the
   module hands over the blob store.
5. `_nextUpload` reads the same query (A5).
6. Tests for the claims below.
7. Docs: `outbox.md`, `sync-status.md`, `frontend/README.md`.
8. ADRs: the dated revision entries, the `revised:` lists, the re-rendered
   index rows.
9. The gate, then the browser confirmation (A3), then `50-result.md`.

**Claims the tests have to settle** (the mechanism is the executor's):

- a pending blob a record names makes `SyncStatus.hasUndeliveredWork`
  true with an empty outbox, an idle activity and nothing listening to
  `SyncModule.pendingUploads`
- a pending blob the server refused as too large does not
- a pending blob no record names does not
- an uploaded blob does not
- the status taken with three such pictures equals the one taken with
  two: the value does not move per picture
- the bytes alone move nothing else — health, loudness, severity, remedy,
  `pendingChanges`, `isSettled` are what they are without them
- `SyncModule.hasUndeliveredWork()` is true from the bytes alone, which
  is the cut upload the task exists for
- the pass still sends the oldest pending picture first and still skips a
  too-large one (A5: the existing suite is the proof, and stays green)

## Boundaries

- **`SyncModule.pendingUploads`, `tooLargeUploads` and
  `_WatchedWhileListened` are untouched.** Picture tiles keep their
  listener-scoped notion; nothing about a tile's mark changes.
- **`pendingUploadCount()` keeps its meaning**, too-large blobs included.
  Its one reader is signing out, where a picture that will never upload is
  still a picture that is about to be lost.
- **No count reaches `SyncStatus`**, and no surface gains a mark: not the
  badge (ADR-0032: the badge counts edits), not the sync screen, not the
  icon, not a note card.
- **`isSettled`, `_healthOf`, `_loudnessOf`, `_remedyOf`, `_systemicRows`
  and `SyncSeverity` do not read the new field.** It feeds
  `hasUndeliveredWork` and nothing else, so a pending picture never
  colours anything or raises a banner.
- **`HoldTheClosingTab`, both installers, the `app.dart` wiring,
  `SnapshotQueue.hasUnqueuedEdits` and `deliverOnTheWayOut` are
  untouched.** The wiring `F091` built is what this fact flows through.
- **The pass's ordering, its `tried` set, its account-room check and
  `uploadsStopped` do not change** — A5 replaces where its candidate list
  comes from and nothing else.
- **The predicate asks `addressesNamedAmong` and decodes no queued
  payload.** The launch drop's wider notion of "named" belongs to the
  launch drop; reaching for it here would hold the tab for a picture the
  pass will not send (`attachments.md`'s trap on branch-only pictures).
- **No new dependency, no schema change, no wire change, nothing in
  `backend/`.**
- **No ADR claim, alternative or rationale is edited** — dated revision
  entries only (`doc/adr/00-RULES.md`).
- **The shared stack is never rebuilt.** A browser check runs against a
  stack of the executor's own.

## Definition of done

Mechanical, from `doc/toolbox.md` and the cairn/roady toolboxes:

```sh
cd frontend && fvm dart format .            # nothing left to change
cd frontend && fvm flutter analyze          # No issues found!
cd frontend && fvm flutter test             # all green, above step 1's count
cairn arch check                            # no findings
cairn adr check                             # no findings
roady task check                            # no findings
```

Narrow to this change — each was silent, or said something else, before
the first edit:

```sh
# the predicate has one definition, in the store and its readers only
grep -rn "deliverableUploads" frontend/lib --include=*.dart

# the tracker does not reach for the listener-scoped notion
grep -n "watchPendingUploads\|pendingUploadCount\|pendingUploads" \
    frontend/lib/sync/domain/sync_status_tracker.dart   # nothing

# the new fact feeds the exit question and nothing that renders
grep -n "undeliveredAttachmentBytes" frontend/lib/sync/domain/sync_status.dart
grep -rn "undeliveredAttachmentBytes" frontend/lib/sync/presentation \
    frontend/lib/notes --include=*.dart                 # nothing

# the limit this task closes is no longer described as accepted
grep -n "F094" frontend/doc/architecture/outbox.md      # nothing
```

`build_runner` is not run: nothing annotated `@freezed` or
`@JsonSerializable` changes and no drift table moves. `fvm flutter build
web` is not needed either: nothing here is web-only code.

**By hand, once, in a browser** (A3), against a stack of the executor's
own from the repository root:

```sh
WEB_PORT=9091 BACKEND_PORT=8091 \
    docker compose -p keepclone-mine up --build -d
docker compose -p keepclone-mine down -v
```

What has to be seen:

- a tab whose note is delivered and whose picture's bytes were cut off
  raises the browser's confirmation — the case that is indefinite today;
- a tab whose only pending picture the server refused as too large does
  not.

Machine facts for that run: the maintainer's Brave is connected, so the
browser is driven **only** through the Claude Chrome extension tools by
tab id, `mcp__claude-in-chrome__tabs_context_mcp` first; there is **no
operating-system-level keyboard or mouse input, ever**; the shared stack
on `:8080` is never rebuilt; and a `PreToolUse` hook refuses a toolchain
command that has no `doc/toolbox.md` row, so the two lines above are the
stack's whole lifecycle — `docker compose stop` is not a shipped line.

## Risks

- **The cut is hard to isolate from outside the page.** Getting "note
  delivered, bytes not" needs the blob request to fail while the record
  push succeeds, and the stack cannot be half-stopped with a shipped
  command. The page's own request path is what the extension can reach.
  If the state cannot be produced, the log says so and the VM proof
  stands — it does not become an excuse to widen the gate.
- **The tab can ask for up to one loop tick after the last byte lands.**
  Nothing re-reads on an upload finishing; the next outcome does, within
  the five-second loop. Same class as the activity latch's documented
  one-second overshoot, and the answer to the dialog is "wait".
- **The dialog can appear over a settled icon and an empty badge.** True
  since `F091` for a buffered edit, and more visible now: the reason is on
  the picture's own mark, which is only on screen if that note is open.
  `sync-status.md` currently claims the reason is always on screen beside
  it — that sentence is part of what this task fixes.
- **The pass and the predicate could still drift** if A5 is declined; then
  the shared doc comment is the only thing holding them together, and a
  future filter added to one has to be added to the other.
- **A required parameter on `SyncStatus.from` ripples** to the tracker and
  to `statusOf` in the tests. Small, but it is where an unrelated test file
  may need a line.
- **One more query per status read, forever.** An indexed
  `uploaded_at IS NULL AND refused_too_large_at IS NULL` on a small table,
  with the gateway join skipped when it comes back empty.
