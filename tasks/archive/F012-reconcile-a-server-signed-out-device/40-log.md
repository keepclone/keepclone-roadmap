# Execution Log

## 2026-08-12 — agent — context read, dependencies verified

`B006`, `B010` and `F043` are all `done`, so nothing blocks execution.

Read their results and the code they left behind. What B010 actually built,
against what `30-plan.md` assumed:

- **Head tracking is general.** `record_heads` holds one row per record for
  every kind, written from both directions (`SyncRepository.trackHead`,
  `headOf`). The plan's discriminator exists as named.
- **The copy path is `NoteService.keepBoth`**, reached from sync only through
  `RecordGateway.resolveFork` → `RecordHandler.resolveFork`. It writes the
  copy through `_writeConflictCopy`: fresh id, the user's own `updatedAt`, a
  `Conflicted copy:` title, `forkedFrom`, no rank, a root version, and
  `markDirty` for the copy.
- **The notice is `NoteService.conflictCopies`**, a broadcast `Stream<String>`
  of copy ids, surfaced as a `SnackBar` with an "Open copy" action on the
  notes list. It carries one copy per event and has no room for a count.
- **F043 turned the outbox into a gated table.** `record_snapshots` has
  `hold_reason`/`error_type`, and `SyncRepository.outboxRows()` returns every
  row, held or not. `SyncEngine._gate` runs between the pull and the push.

## 2026-08-12 — agent — the two deviations from the plan, and why

**1. The re-read no longer re-applies versions this device has already
applied, and that is what lifts B006's condition.**

`30-plan.md` and `20-prompt.md` step 4 say: push, then apply what was pushed
back onto the domain tables, so the device does not disagree with its own
push. That is a repair for damage the re-read causes. The damage is avoidable
instead: during the rejoin re-read, a snapshot whose `seq` is at or below its
record's tracked head is one this device has already applied, so applying it
again says nothing new — it only overwrites the undelivered edit sitting in
the domain tables. Skipping those leaves the local branch intact, and
acceptance criterion 7 ("the device agrees with what it sent") holds because
nothing overwrote what it is about to send.

This is also exactly the sentence ADR-0003's 2026-08-09 revision gives as the
reason for the exception being lifted here — "re-reading rewrites the tables a
queued snapshot was assembled from" — so removing the rewrite is the honest
fix rather than a workaround for it.

It is scoped to the rejoin re-read and not applied to the ordinary pull. In
the steady state the cursor never goes backwards, so the case barely arises,
and widening it would be an unrelated change to every sync.

**2. The pass runs on a re-read that started at position zero, not merely on
one that drained.**

The plan's durable marker survives an interrupted pull, but a marker alone is
not enough: the cursor is persisted per page, so a second flush would drain
the log from *halfway* and classify local notes against a partial delivered
set — every note from the first half would look deleted. So while the marker
is set, the pull starts from the beginning each time. That is idempotent, and
it costs a repeated full read only when a pull was interrupted.

**3. Everything owed is assembled into outbox rows before the pass.**

`hasUndeliveredChanges()` counts `scheduled_snapshots` as well as queued rows,
and an edit still in the debounce buffer exists only in the domain tables. If
the classification dropped a deleted record while one of those was
outstanding, that edit would go with it. `RecordGateway.flushAll()` (new, over
`SnapshotQueue.flushAll`) takes them first, so the branch being classified is
entirely in the outbox.

## 2026-08-12 — agent — scope reading

`10-description.md`'s Goal is *"filter those edits against a fresh pull"*, and
every acceptance criterion but one is about a queued edit. The pass therefore
classifies **the records this device owes the account work for**, not every
local note. A local note the fresh pull did not deliver, with a tracked head
and *no* undelivered edit, is a note the account deleted while this device was
away and whose tombstone was already collected — this pass leaves it alone.
That gap is real and is B006's, not this task's: recorded as a follow-up in
`50-result.md` rather than fixed here, because deleting notes nobody edited on
the strength of an absence is a decision of its own.

Non-note kinds stay out, as criterion 9 requires. It is expressed without sync
naming a kind: the domain answers `RecordHandler.restoreDeleted`, whose
default keeps nothing and reports no record as finished with, so a labels or
settings record missing from the log is left alone rather than dropped.

## 2026-08-12 — agent — the user's constraint: never upload to another account

Asked mid-task to take care that notes cannot be uploaded to a different
account. Three things make that structural rather than incidental:

- `AuthService._reconcileLocalData` wipes the database when the account being
  enrolled into differs from the one it is bound to, *before* binding. The
  rejoin marker is only ever written on the same-account branch.
- The marker lives in `key_value`, which `AppDatabase.clearAccountData()`
  empties, so it cannot survive an account switch.
- Belt and braces: the marker's value is the account id it was written for,
  and `SyncRepository.isRejoinPending()` reports true only when it still
  matches `account_id`. A marker that somehow outlived a wipe names an account
  the database is no longer bound to and is ignored. Covered by a test.

## 2026-08-12 — agent — built, and one case the plan did not have

The pass is `RejoinReconciler`, run by `SyncEngine.flush` between the pull
and the push. Building it turned up a case neither the description nor the
plan names, and it is the one the acceptance test exercises:

**A tombstone arriving during the re-read destroys the branch before the pass
can rescue it.** `_forget` drops the record's outbox rows along with its
domain rows — it has to, or an outbox row would push a deleted note straight
back — so a device whose re-read still delivers the tombstone (collection has
not taken it yet) would lose the edit silently. The pass would then find no
rows for that record and do nothing.

So the re-read leaves a tombstone alone when the record still has rows in the
outbox, and the pass drops the record itself a moment later, once the domain
has taken what it wants of the branch. The two skips are the same sentence —
the re-read must not destroy what this device has not delivered — which is
why they are one predicate, `_leftToTheRejoinPass`.

**A second thing the plan did not have:** a rejoining device pushes nothing
at all until a re-read reaches the end. The plan only said the *pass* waits
for a drained log. But if the push ran anyway, an edit for a note the device
cannot yet see is gone would resurrect it — which is the defect this task
exists to close, arriving through the door the task left open. It is a
`return` with a warning rather than a fifth outbox hold reason: the rows are
untouched and the next flush sends them, and inventing a hold for a
server-fault path would be scope ADR-0028 did not ask for.

## 2026-08-12 — agent — validation

- `fvm flutter analyze` — clean.
- `fvm flutter test` with `docker compose up --build -d` on `:8080` and
  `--dart-define=KEEPCLONE_SERVER_URL=http://localhost:8080` —
  **468 passed, none skipped**. Without a backend it is 459 passed, 8
  skipped, which is the integration file skipping itself.
- The new `test/sync/rejoin_reconciliation_test.dart` is 15 cases; the two
  integration cases run against the real server.

One test artifact worth knowing: `trashed_at` is stored to the second, so a
`Duration.zero` trash window does not make a note purgeable in the same
second it was trashed. The integration test's deleting device uses a
retention of `-2s`.

## 2026-08-12 — agent — left open deliberately

A local note the fresh pull did not deliver, with a tracked head and **no**
undelivered edit, is a note the account deleted while this device was away
and whose tombstone was collected before it came back. This pass does not
touch it, because it only ever looks at records with outbox rows. Dropping
those notes is the rest of what B006 promised, and it is a decision about
notes nobody edited — recorded as a follow-up in `50-result.md` rather than
taken as a side effect here.

## 2026-08-12 — agent — correction to the entry above

The 2026-08-12 entry on the account constraint names the reader as
`SyncRepository.isRejoinPending()`. It shipped as
`SyncRepository.rejoinNeedsReconciling()`; the behaviour described is what
was built. Corrected here rather than above, since this file is append-only.

## 2026-08-12 — agent — scope widened by the user: unedited notes too

The follow-up recorded above — a note the account deleted that this device
never edited lingers forever — was put to the user, who asked for it inside
this task rather than a later one. The reading in the earlier entry, that it
was a decision of its own, is superseded by that.

It also came with a correction worth recording: the user's recollection was
that a tombstone lives forever, which would make the lingering note
impossible. It does not. ADR-0013 has always said a tombstone is dropped once
every active device's cursor is past it, and `TombstoneCollector` →
`purgeDeliveredTombstones` implements exactly that. What makes the case real
is that `DeviceService.signOutInactive` *deletes* the device row and
`DeviceCursorReconciler.forgetRevokedDevices` drops its cursor with it, so a
signed-out device stops holding the floor down and the tombstone it never
pulled is collected without it. The other half of the recollection — that a
remote sign-out means a wipe on re-login — is the one thing the record
rejects: `doc/recovery.md` promises the opposite, and ADR-0013 says
discarding unsynced edits is not acceptable.

**What changed in the code.** The rule became a set difference rather than a
walk of the outbox: the records `record_heads` says the account had, minus
the records the re-read delivered. An undelivered edit is now something one
of those records may additionally carry rather than the thing being looked
for.

- `record_heads` gained a `kind` column. A record found this way has no
  tombstone and therefore nothing else to say which feature owns it, and the
  destructive step must be the domain's answer rather than sync's guess. It
  joins the initial schema rather than arriving in a migration, the call
  `AppDatabase` documents and `B003`/`F043` made before.
- `DeletedBranch` became `DeletedRecord`, whose `branch` is nullable — most
  deleted records carry nothing, and null is the ordinary case rather than a
  gap. `RecordHandler.restoreDeleted` became `resolveDeleted` for the same
  reason: it is asked about records now, not about branches.
- `NoteService.resolveDeleted` returns every record it was handed, since a
  note the account deleted goes whether or not anything was rescued from it.
  The notice still counts only the copies.
- The frontend architecture doc's claim that folding `record_heads` into the
  purge ledger "would mean a kind column" is now half-wrong and was fixed:
  the column exists, and what still argues against folding is the filter and
  the pruning rule.

Two new tests: an unedited deleted note is dropped and announces nothing, and
a labels record the log does not mention stays put — the same absence, and
the answer that has to differ.

`fvm flutter analyze` clean; `fvm flutter test` against the live backend
**470 passed, none skipped**.
