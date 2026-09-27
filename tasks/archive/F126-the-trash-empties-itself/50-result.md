# F126 — result

## Commit

One commit on `feat/F126-the-trash-empties-itself`, base `eb105d44`:
`2786915c`.

```text
feat(notes): empty the trash at the end of every completed sync pass

A note past the trash window was only hidden from the view: it stayed
stored on every device and synced for ever unless someone tapped
Delete forever. The Dart client swept on every flush; the core had no
unit that did.

The sweep is Delete forever's act, in one transaction with the window
and the stamps it reads, at the end of a pass that pulled to the end,
so a restore made elsewhere is seen first. It leaves out a note held
open and a note the quarantine holds a row of, which may be a restore
this device cannot open yet. A window that will not read, is held in
the quarantine, or is not a positive number of days sweeps nothing.
The view and the sweep share one cutoff.

Closes F126
```

## Summary

- `Account::sweep_trash` (`account/notes.rs`) is `DeleteForever`'s act
  for every note whose `trashed_at` is older than the window's start.
  One `checked_write` reads the window, walks the notes, leaves out
  every note a session holds open and every note the quarantine holds
  a row of (ADR-0024), and tombstones the rest: pictures' deletes
  queued, `DELETE /sync/records/{id}` at the next pass's step 3.
- The Application calls it in `record_ended` (`application/record.rs`)
  when a record pass ends `Completed` and its refreshes held, before
  the end's events are built. A sweep error ends the pass `Refused`.
  Nothing else sweeps: not `Account::sync_pass`, not the exit flush,
  not a pass that ended any other way.
- The cutoff is one function, `account::trash_window_start`, used by
  the trash view, `TrashDueUnder` and the sweep; the sweep deletes
  `trashed_at < start`, the view keeps `>=`.
- The sweep's window rule is stricter than the view's (V5). An absent
  value means the week. These sweep nothing: a settings record that
  will not read, one the quarantine holds a row of, a stored value of
  another type (`Settings::stored_trash_window_days`, new in
  keepclone-document), and a window that is not positive.
- **Boundary widened by the lead (review round 1, D1):** one read-only
  `CheckedWrite::is_quarantined` in keepclone-sync, over the existing
  `store::is_quarantined`, so the quarantine check is inside the sweep's
  transaction (ADR-0038 r8). No other keepclone-sync change; no
  message, binding, ADR or `mobile/` change.

Where to look hardest:

- **The transaction**: `sweep_trash`'s closure puts the quarantine
  reads, the window, the walk (`CheckedWrite::notes`, which fills the
  index as any writer's walk does) and every `delete_record` under one
  `BEGIN IMMEDIATE`.
- **The two exclusions**: the open note is left out using
  `Account.open_notes`, after `CheckedWrite::notes` has already read it
  from the kept copy. A quarantined note is left out using
  `is_quarantined`, checked only for a note already due.
- **The restore race**: the delete goes at pass N+1's step 3, before
  that pass pulls (Findings, first).
- **The window read**: `sweep_window_days`. A failing `map()` sweeps
  nothing instead of refusing the pass.

## Changes

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  Account::sweep_trash; trash_window_start and SECONDS_A_DAY (moved
  here); sweep_window_days; trashed_before; unit tests for a readable
  window and one that will not read
core/crates/keepclone-core/src/account.rs:
  re-exports trash_window_start to the crate
core/crates/keepclone-core/src/application/record.rs:
  record_ended sweeps at a Completed end; the module's step list
core/crates/keepclone-core/src/application.rs:
  trash_window_start through the shared cutoff; its doc
core/crates/keepclone-core/src/application/settings.rs:
  TrashDueUnder's proposed cutoff through the shared function
core/crates/keepclone-core/src/application/notes.rs:
  SECONDS_A_DAY gone from here
core/crates/keepclone-core/src/application/views.rs:
  admits' doc names the sweep
core/crates/keepclone-document/src/account/settings.rs:
  stored_trash_window_days: absent told from wrong-typed
core/crates/keepclone-sync/src/checked.rs:
  CheckedWrite::is_quarantined (read-only; the lead's widening)
core/crates/keepclone-core/tests/application_trash_sweep.rs:
  new - 20 claims through the Application over FakeServer
core/doc/architecture/application-api.md:
  "The trash window": the view's fall back, and the sweep's moment,
  exclusions and window rule
```

## Tests

```yaml
cargo fmt --check:                               clean
cargo clippy --all-targets -- -D warnings:       0 warnings
cargo test --no-fail-fast at 2786915c:           1417 passed, 0 failed,
                                                 53 ignored (88 binaries)
application_trash_sweep x20:                     20 x 20 passed
red at 7c3850b6 (round 1's tip):                 exactly the three round-2
                                                 tests, each on its claim
red at ff4cfbc8 (the first base):                9 of the first 17 (log)
grep sweep_trash record.rs:                      the call in record_ended
grep "another unit's":                           nothing
diff --stat from eb105d44 over sync, messages.rs, bindings, mobile,
  doc/adr, deletion.md:                          checked.rs +7 only
live suites:                                     compiled under clippy,
                                                 not run (none gates)
```

```yaml
application_trash_sweep (20):
  inside the window: stays in the Trash view, on the device and server
  past the window: gone here after the first completed pass, server
    still live then, only a tombstone after the next, the second device
    holds nothing after its pull, no notice on either
  boundary: exactly at the window stays and shows; a second later goes
  restored locally: not swept
  deleted by hand, then past the window: one DELETE in all
  pictures: the swept note's blob is deleted on the account
  unreachable pass, 503 pass: nothing swept
  exit flush: nothing swept; the next pass sweeps
  open note: kept and readable while open; swept by the pass after close
  window 30 then 7, same process: kept, then swept
  window 0, window -3, window stored as text: nothing swept
  away across the boundary: a restore made elsewhere survives on the
    server and both devices, no DELETE; a note purged elsewhere is
    dropped with no copy and one DELETE in all
  two devices past the window: each sends its DELETE in its next pass
    and none in the pass after; gone from both and the account, no copy
  quarantine: a restore held there is not swept (no DELETE, live on the
    account, the restoring device keeps it); a window held there sweeps
    nothing
  a pass that sweeps nothing decodes no note row
account::notes unit tests (2):
  a readable window sweeps; a settings record that will not read
  sweeps nothing (a file a second connection spoils)
```

## Documentation

- `core/doc/architecture/application-api.md`, "The trash window".
- Doc comments: `admits` (`views.rs`), `trash_window_start`
  (`application.rs`), `record.rs`'s module and `record_ended`,
  `Settings::stored_trash_window_days`, `CheckedWrite::is_quarantined`.
- Left alone: `doc/architecture/deletion.md` (true as written),
  ADR-0013 (already describes this), and `messages.rs`'s
  `ViewFilter::Trash` comment (already true).

## Device check for the next batch (not run)

```text
1. Emulator, app signed in, foreground, window at the default 7 days.
   Create a note, trash it; wait until the status says synced. Read the
   newest rows of the backend's sync log (backend/README says how to
   reach the database) and note the record id the trash pushed.
2. Background the app. In the emulator's Settings > System > Date &
   time, turn automatic time off and set the date eight days on.
3. Foreground the app and wait ~10 s: two passes, the sweep at the
   first's end, the delete at the second's start.
Expect: Trash is empty and the note is in no view; the backend's rows
for that record id are one, a tombstone (deleted, no content).
Afterwards turn automatic time back on.
```

## Findings

1. **A delete owed between two passes can purge a restore** (plan,
   Risks first). The sweep tombstones at pass N's end, and the `DELETE`
   goes at pass N+1's step 3, before that pass pulls. The gap runs
   from pass N's last pull to pass N+1's step 3, whether the app is in
   the foreground or not. In the foreground that is the push plus about
   5 s; a background only stretches it. A restore another device pushes
   inside the gap is purged, and that device loses it without a copy.
   `DeleteForever` has the same gap. Closing it needs a delete stage
   after the pull, in `keepclone-sync`.
2. **A lengthened window this device has not pulled yet** (plan,
   Risks second): the device sweeps on the old window until its next
   pull. The quarantine case of this is closed here, because a held row
   of the settings record makes the sweep do nothing.
3. **A settings record that will not decode refuses every sync pass**
   (seen while testing: the seal's cadence read fails first). This is
   not the sweep's doing; the device cannot sync until the record is
   replaced.
4. **`DeleteForever` has D1's shape** (review): a user's delete forever
   sends a DELETE over a record this device holds a quarantined row
   of, which may be a restore it cannot open. The record-delete stage
   has no gate like the push's.
5. **T090's list of private test-database helpers gains `AFile`** in
   `account/notes.rs`'s unit tests. It removes its file on drop. It was
   kept by the lead's call; T103 covers the binding's copy.

## Follow-up

The findings above; none was folded in.
