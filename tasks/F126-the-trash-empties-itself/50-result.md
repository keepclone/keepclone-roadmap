# F126 — result

## Commit

Committed on `feat/F126-the-trash-empties-itself` (base `ff4cfbc8`) as
`763538b9` and `7c3850b6`; the last carries the footer.

```text
feat(notes): empty the trash at the end of every completed sync pass

A note past the trash window was only hidden from the view: it stayed
stored on every device and synced for ever unless someone tapped
Delete forever. The Dart client swept on every flush; the core had no
unit that did.

doc(notes): say who takes a note off the account when its time is up

Closes F126
```

## Summary

- `Account::sweep_trash` (`account/notes.rs`) is `DeleteForever`'s act
  for every note whose `trashed_at` is older than the window's start:
  one `checked_write` reads the window from the settings record, walks
  the notes, skips every note a session holds open, and tombstones the
  rest (pictures' deletes queued; `DELETE /sync/records/{id}` at the
  next pass's step 3).
- The Application calls it in `record_ended` (`application/record.rs`)
  when a record pass ends `Completed` and its refreshes held, before
  the end's events are built. A sweep error ends the pass `Refused`.
  Nothing else sweeps: not `Account::sync_pass`, not the exit flush,
  not a pass that ended any other way.
- The cutoff is one function, `account::trash_window_start`, used by
  the trash view, `TrashDueUnder` and the sweep; the sweep deletes
  `trashed_at < start`, the view keeps `>=`.
- The sweep's window rule is stricter than the view's (V5): absent is
  the week; a settings record that will not read, or a window that is
  not positive, sweeps nothing.
- No message, binding, `keepclone-sync`, ADR or `mobile/` change.

Where to look hardest:

- **The transaction** — `sweep_trash`'s closure: the window, the walk
  (`CheckedWrite::notes`, which fills the index as any writer's walk
  does) and every `delete_record` under one `BEGIN IMMEDIATE`.
- **The open-note skip** — by `Account.open_notes`, after
  `CheckedWrite::notes` has read the open note from the kept copy (log:
  skipping before the read needs a sync-crate surface).
- **The restore race** — the delete goes at pass N+1's step 3, before
  its pull (Findings, first).
- **The window read** — `sweep_window_days`: `map()` failing sweeps
  nothing rather than refusing the pass.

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
core/crates/keepclone-core/tests/application_trash_sweep.rs:
  new - 17 claims through the Application over FakeServer
core/doc/architecture/application-api.md:
  "The trash window" names the sweep, its moment, V4, V5, V7
```

## Tests

```yaml
cargo fmt --check:                               clean
cargo clippy --all-targets -- -D warnings:       clean, 0 warnings
cargo test --no-fail-fast, base ff4cfbc8:        1391 passed, 53 ignored
cargo test --no-fail-fast, branch:               1410 passed, 0 failed,
                                                 53 ignored (+17, +2)
grep sweep_trash record.rs:                      the call in record_ended
grep "another unit's":                           nothing
diff --stat sync, messages.rs, bindings, mobile, doc/adr: empty
live suites:                                     compiled under clippy,
                                                 not run (none gates)
```

```yaml
application_trash_sweep (17):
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
  window 0, window -3: nothing swept (pass Completed)
  away across the boundary: a restore made elsewhere survives on the
    server and both devices, no DELETE; a note purged elsewhere is
    dropped with no copy and one DELETE in all
  two devices past the window: gone from both and the account, no copy
  a pass that sweeps nothing decodes no note row
account::notes unit tests (2):
  a readable window sweeps; a settings record that will not read
  sweeps nothing (a file a second connection spoils)
random ids: application_trash_sweep ran 20 times, 20 x 17 passed
red at the base: 9 of the 17 (log)
```

## Documentation

- `core/doc/architecture/application-api.md`, "The trash window".
- Doc comments: `admits` (`views.rs`), `trash_window_start`
  (`application.rs`), `record.rs`'s module and `record_ended`.
- Left alone: `doc/architecture/deletion.md` (true as written),
  ADR-0013 (describes this already), `messages.rs`'s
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

1. **A delete owed across a background can purge a restore** (plan,
   Risks first). The sweep tombstones at pass N's end; the `DELETE`
   goes at pass N+1's step 3, before that pass pulls. A restore another
   device pushed in between — made offline in the window's last moments
   — is purged, and that device loses it without a copy. Same gap as
   `DeleteForever` tapped before a background. Closing it needs a
   delete stage after the pull, in `keepclone-sync`.
2. **A window this device has not caught up with** (plan, Risks
   second): a lengthened window not yet pulled, or held in the
   quarantine (ADR-0024), sweeps on the old one — until the app is
   updated, in the quarantine case.
3. **A non-integer `trash_window_days` reads as the week** in the sweep
   as in the view: `Settings::trash_window_days` does not tell a
   wrong-typed value from an absent one. No device writes one today.
4. **A settings record that will not decode refuses every sync pass**
   (seen while testing: the seal's cadence read fails first). Not the
   sweep's; the device cannot sync until the record is replaced.

## Follow-up

The findings above; none was folded in.
