# Execution Log

## 2026-08-09 — agent — read the code the task names

Confirmed the finding. `AuthService.enrol` wipes local data only when the
bound account differs (`auth_service.dart:149-153`), so re-enrolling into the
same account keeps `key_value['sync_cursor']`. The signal that distinguishes
the cases is already present and needs nothing new: `restore()` never calls
`enrol()`, so an ordinary restart cannot reach this code at all, and the
login gate in `app.dart` only appears with no session — meaning "the database
is bound to *this* account and an enrolment is happening" is exactly a
re-enrolment after a lost session.

Next: settle what a fresh pull does to work this device has not delivered.

## 2026-08-09 — agent — a fresh pull rewinds undelivered work

`SyncEngine.flush` pulls before it pushes, and `SyncRepository.applyRemote`
is a blind `insertOnConflictUpdate`. Re-reading the log from seq 0 therefore
re-applies the device's own last *pushed* version over the domain tables,
while the newer edit survives only as a frozen row in the outbox. The push
that follows makes that newer edit the account's head, and `_pushQueued`'s
contiguous-cursor skip means the device never applies its own write: every
other device shows the new content, the returning one shows the old, and no
cursor is left that would fetch the difference back.

Two aggravations worth writing down:

- `scheduled_snapshots` is worse than the outbox. Those records have not been
  assembled yet, so a rewind happens *before* `SnapshotQueue` reads the
  tables it assembles from — the edit is lost outright rather than displayed
  stale.
- The window is narrow but real. A signed-out device cannot be edited (the
  gate in `app.dart` swaps to login), so pending work at re-enrolment always
  predates the sign-out.

Next: check this against the ADRs before inventing a mechanism for it.

## 2026-08-09 — agent — the ADRs already own the mechanism

ADR-0027 states this defect nearly verbatim ("the push was contiguous with
D1's cursor, D1 skips its own write and never applies it… The pushing device
disagrees with its own push") and decides its resolution: `parentChangeId`,
head tracking, and the outbox gate of ADR-0028, with keep-both conflict
copies. Both are Accepted/unbuilt and are built by B010 and F043, which sit
later in the v1 order.

So the first idea — skipping the apply for records with queued rows — was
dropped. It would be a second, undecided resolution mechanism contradicting
ADR-0027 §2-3.

B010 does not close this case either: the queued row's parent *is* the head
here, so it is not a fork and passes the gate untouched. The rewind is
inbound, and it is only reachable in the one scenario F012 is written for
(`depends_on: [B006]` already).

Next: put the remaining fork to the user.

## 2026-08-09 — user — keep the tasks separate, pull F012 into v1

Asked whether to merge B006 and F012. Recommended against: F012's "re-create
under new UUIDs" is the same machinery as B010's keep-both conflict copy, and
its "do not push this row" is ADR-0028's gate, so merging would build a
private copy of both before they exist and then rework it.

Decided: B006 stays narrow and resets the pull position only when this device
owes the account nothing; F012 moves from v2 into v1, ordered after B010 and
F043, gains a dependency on them, and lifts the condition when it lands.

This narrows B006's first acceptance criterion, so `10-description.md` and
`30-plan.md` were updated and `ai_confidence` set to 5 — the open question was
put to the user, answered, and checked against ADR-0003, ADR-0013, ADR-0027
and ADR-0028.

Next: implement.

## 2026-08-09 — agent — implementation

`LocalAccountData` gained two single-purpose members rather than one method
carrying a hidden policy: `hasUndeliveredChanges()` and
`forgetPullPosition()`. The decision between them stays in
`AuthService._rejoinAfterSignOut`, where it is visible and documented, rather
than in the adapter.

`sync_cursor` moved from a private constant in `SyncRepository` to
`syncCursorKey` in `core/database/key_value_table.dart`, beside `deviceIdKey`
and `accountIdKey`, which are already read from more than one feature. Two
copies of the literal string was the alternative.

`_startSyncing` in the integration harness now closes the previous
`ApiClient`. It never mattered before because no test enrolled twice.
