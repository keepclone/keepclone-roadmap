# Execution Log

## 2026-08-13 — agent — read the code against the plan

The plan asked for the debounce to be checked against the code before
execution. It is worse than the plan assumed:

- `NoteService.createNote` marks the note dirty at creation, so the 5s
  debounce (`SnapshotQueue`) starts before the editor is even on screen.
- `SyncScheduler` ticks every 5s, and an open editor does **not** hold the
  outbox: `OutboxHold.frozenByOwningDomain` needs a *held version*, not an
  open session.

So a note created and left empty on screen for ~10 seconds is already on the
account when the user backs out. Withdrawing and deleting the local rows
would then leave an empty record on the account and on every other device —
the discard would be local only.

Put to the user as a fork (local discard / trash it / purge it).

## 2026-08-13 — user — a contentless note is not a record at all

The answer replaces the fork rather than picking from it:

> if the note does not yet have any content, it should not create a record on
> the wire at all. we need to delay that until the first content hits. on
> google keep: adding a label is not recorded as content and also not pinning
> or archiving the note.

That dissolves the problem: a note nobody has typed into never reaches the
account, so discarding it cannot leave anything behind. It also settles what
"empty" means for the discard test — labels, pin and archive are not content
— so one predicate answers both questions.

Scope grew accordingly: the task now carries a wire rule as well as the
discard. `10-description.md` updated, `ease` 9 → 5 (ICE 200). `impact` left
at 5: the rule arguably raises it, but prioritisation is the user's.

## 2026-08-13 — agent — the rule needs both halves

"No content → no record" alone is wrong for a note the account already has:
emptying an existing note is an edit the other devices must see (AC 2), and
after it that note is contentless *and* published — pinning or labelling it
would then queue nothing and diverge silently.

So the gate is: **a note owes the account a record once it holds content, or
once it already has one.** The second half needs a question sync can answer
and the notes domain cannot — `RecordGateway.hasRecord`, backed by the
queue's dirty buffer, `scheduled_snapshots`, `record_snapshots` and
`record_heads`. Asked only when there is no content, so it is off the
typing path.

Contradicts nothing in `doc/adr/0016-snapshot-cadence-and-retention.md`'s
cadence, but does narrow its outbound rule: "a change saved on this device
and owed to nobody is the failure that rule exists for" now has one
deliberate exception. Named in `10-description.md`; an ADR amendment is
proposed to the user rather than written unilaterally (root `CLAUDE.md`:
decisions are argued before they are recorded).

Next: implement the gate, then the discard.

## 2026-08-13 — agent — implemented

Two halves, in `NoteService`:

- `_owesARecord(noteId, {body})` — content now (`holdsContent`, the new
  `note_content.dart`), or a record already
  (`RecordGateway.hasRecord` → `SnapshotQueue.hasRecord`, over the dirty
  buffer, `scheduled_snapshots`, `record_snapshots` and `record_heads`).
  `createNote` no longer marks dirty, and needs no transaction now that it
  writes one row and promises nothing.
- `endSession(noteId, discardIfEmpty:)` — a third outcome beside the
  commit-on-close and the held-version release. Reads the note back from the
  database, withdraws what it owed, forgets it, and announces it on
  `discardedNotes`; the notes list turns that into the snackbar, the way it
  already does for conflict copies.

Two bugs found on the way, both real rather than test-only:

1. **The session settled ahead of its own last write.** `updateTitle` and
   `recordTransaction` are fire-and-forget by construction, so closing could
   read the note as it was one keystroke ago — and *discard* a note that had
   just been typed into. `EditorSession._track` keeps the last write and
   `_settle` waits for it. Found because it broke
   `dispose() flushes any pending buffered document change`, which had been
   passing on microtask ordering that one extra `await` changed.
2. **`_discards.add` threw on a closed controller** when the app was torn
   down while a session was still settling. Every notice this service
   publishes now goes through `_announce`, which drops the notice when
   nothing is listening — the behaviour `copyNotices` already documented.

Two test-infrastructure findings worth keeping:

- `await` on a **pre-completed future** never resumes under a widget test's
  fake clock (`architecture.md`, "a few things that bit us"). `_lastWrite`
  is nullable for that reason — with nothing written, `_settle` awaits
  nothing at all rather than `Future.value()`.
- **A drift stream's `.first` never completes inside `testWidgets`.** It
  hangs the runner with no diagnostic at all — no timeout, no stack. The new
  list-screen test asserts through the widget tree instead.

Also: in `app_test`, a pushed route is **not** unmounted by replacing the
root widget, nor by popping it — the editor comes down in the binding's own
cleanup, after the test body has closed the database. Timeboxed rather than
chased: `_settle` logs a failure instead of throwing, which is safe because
`scheduled_snapshots` still owes any snapshot it misses
(`doc/adr/0016-snapshot-cadence-and-retention.md`).

Test fallout: 32 tests across 9 files created a note and expected a record.
Each now gives the note content — `TestHarness.aNoteWithContent`, and local
equivalents where there is no harness.

`fvm flutter analyze`: clean. `fvm flutter test`: 748 passing.

Next: `50-result.md`, and put the ADR-0016 amendment to the user.

## 2026-08-13 — user — Keep discards *to the trash*

Checked against Keep directly:

> new note, backing out => note is created but empty and in trash. Same for
> when the user types something on a new note and deletes it again.

That replaces the premise the wire rule was built on. The rule existed to
make a *hard* delete safe; a trashing needs no such protection — the trashed
snapshot is an ordinary one, it converges on every device and the retention
window drops it after seven days
(`doc/adr/0013-deletion-via-tombstone-and-purge.md`). The residual case in
the entry above disappears with it: a note typed into and emptied again ends
up trashed everywhere, not deleted here and alive on the account.

The two rules also fight each other, which is what made this either/or
rather than both: under "no record until content", trashing an empty note
would queue nothing, so it would sit in the local trash on one device only —
and seven days later retention would ask the server to purge a record it
never had.

Reverted: the `createNote` gate, `_owesARecord`, `RecordGateway.hasRecord`,
`SnapshotQueue.hasRecord`, the withdraw-and-forget discard, and with them
all 32 test adjustments across 9 files. `doc/architecture.md` (root) went
back to its original text; the discard is described beside trashing instead.

Kept, because they are true either way: `holdsContent`, the `justCreated`
plumbing, the notice stream and snackbar, and the two bugs from the entry
above — a session settling ahead of its own last write would have trashed a
note that had just been typed into, and the notice thrown at a closed
controller.

`_discardIfEmpty` is now `trash(noteId)` plus the notice, and it runs
*before* `flushPending` so the version taken on close carries `trashedAt`
rather than describing an empty live note that a second version corrects.

`fvm flutter analyze`: clean. `fvm flutter test`: 744 passing.

No ADR amendment is owed any more: nothing about the cadence, the outbound
rule or the deletion model changes. The discard is a client behaviour that
produces an ordinary trashed snapshot.

## 2026-08-13 — user — the snackbar says it in English

`Leere Notiz verworfen` → `Empty note discarded`, which is Keep's own
wording. The rest of the shell is English, so the note in `20-prompt.md`
about keeping the German verbatim until F024 is gone with it.
