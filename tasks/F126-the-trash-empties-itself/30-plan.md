# F126 — plan

## Held for the maintainer

None. Each fork the lead named has a default this plan takes, argued
below and listed under "Open to veto": which device purges (every
device, ADR-0013's own text), what an open note does (it waits until
it closes), whether the tombstone is `DeleteForever`'s (it is), and
whether the shell needs a message (it does not). **No ADR changes, and
no message or binding changes.**

## Open to veto

| # | Default taken | Why it is the obvious one | The alternative |
|---|---|---|---|
| V1 | **Every device sweeps**, on its own clock, and whichever pass gets there first sends the delete; a second `DELETE` of a purged record is answered and forgotten (`pass.rs` `record_delete_answered`). | ADR-0013: "Purging happens when a client observes the trash period has elapsed … each one runs its own timer". The Dart client did exactly this. | Elect one device: needs coordination the server cannot give without reading content (ADR-0001). |
| V2 | **The sweep runs at the end of a sync pass that ended `Completed`**, in that last step, after its pull drained and its push; the deletes go out at the next pass's step 3 (5 s later in the foreground). | It reads the account as the pull just delivered it — a restore made elsewhere is seen before anything is swept — which is where the Dart client put it (after pull and push). | Sweep at the start of a pass, before step 3: reads what the device held when it last pulled, possibly days ago, and purges a restore another device made meanwhile (SD below). Rejected. A new delete stage after the pull, inside the engine: a pass-shape change in `keepclone-sync` for a gap of one pass; rejected here, filed as a finding (Risks, first). |
| V3 | **The exit flush and a pass that did not complete sweep nothing.** | An incomplete pull has not seen a restore; the exit flush sends no record deletes, so a sweep there would sit unsent across a background. The Dart flush that could not reach the server purged nothing. | Sweep on the exit flush too: widens the gap V2 keeps to one pass. |
| V4 | **A note a session holds open is left alone** until it is closed; the first completed pass after that sweeps it. | The purge is garbage collection (ADR-0013 r1), so it may wait; compaction already skips open notes for the same reason; nobody watching a note in the trash's read-only view sees it vanish. | Sweep it and let the step's refresh drop the session, as a pulled tombstone does: the editor closes with "This note was deleted forever." Correct, but it takes a note away from someone reading it, for nothing. |
| V5 | **The window is read inside the sweep's transaction** from the settings record: absent is the shipped 7 days (`Settings::trash_window_days`); a record that will not read, or a non-positive value, **sweeps nothing** that pass. | A purge is irreversible; the view's fall back to seven days hides a note, the sweep's would destroy one the account's 30-day window still keeps. | The view's rule (fall back to seven): purges notes a longer window keeps whenever the read fails. |
| V6 | **The sweep is `DeleteForever`'s act**: `CheckedWrite::delete_record` per note, the stamp read in the same transaction, pictures' deletes queued by the tombstone (ADR-0014 §5), `DELETE /sync/records/{id}` at step 3. | ADR-0013's 2026-08-13 revision: the delete forever "is the same act". Nothing new on the wire. | A sweep-only path: a second way to delete for good. |
| V7 | **No event and no message of its own.** The swept notes were already in no view (same cutoff as `admits`), the pass's end reprojects every view anyway, and a failed sweep ends the pass `Refused` the way a failed refresh does (`record.rs` `record_ended`). | Keep states the window once and says nothing when a note goes; the shell already follows every view. | A `TrashSwept` event or a count on `PassFinished`: a bindings change nobody draws. |

```text
SD  V2 — why the sweep follows the pull and never leads it

 phone (trash: milk, trashed day 0)     server            laptop
   | background day 2                     |                  |
   |                                      |<- Restore milk --| day 3, pushed
   | foreground day 10                    |                  |
   |                                      |                  |
   | REJECTED: sweep first, then step 3   |                  |
   |   milk trashed_at = day 0 < day 3 -> tombstone         |
   |   DELETE milk ---------------------->| purges the       |
   |                                      | restore          |
   |                                      |-- tombstone ---->| milk gone, no copy
   |                                                         | (nothing owed)
   | TAKEN: step 3, pull (drains), ..., push, then the sweep |
   |   pull brings the restore: trashed_at cleared           |
   |   sweep finds nothing past the window                   |
```

The rejected order silently undoes a restore — the thing ADR-0013 r4
forbids. The taken order leaves one narrow gap, named under Risks.

## Analysis

```yaml
the filter:     application/views.rs admits() - Trash admits
                trashed_at >= trashed_after; nothing else reads the age
the cutoff:     application.rs trash_window_start() = account.seconds()
                - days * notes::SECONDS_A_DAY; days from
                application/notes.rs trash_window_days(), which falls
                back to 7 on any failure
the act:        account/notes.rs Account::delete_forever - checked_write,
                note_meta(TrashedAt) then CheckedWrite::delete_record,
                which tombstones (checked.rs tombstone: picture deletes
                queued, forget_record, tombstoned = 1, due_at cleared)
the send:       keepclone-sync pass.rs start_record_deletes - step 3 of
                a Sync pass, before the pull; the exit flush has no
                delete stage (first_step: ExitFlush goes to seal/push or
                to the pull)
the pass end:   application/record.rs after_record_step - on
                RecordNext::Ended(outcome) -> record_ended, then
                record_events(applied || ended), then PassFinished; the
                Application only ever drives RecordPass::Sync (the exit
                flush is lifecycle's Account::flush_on_exit)
Completed:      keepclone-sync status.rs - "Pulled to the end of the log,
                and pushed what the gate and the account let through"
open notes:     Account.open_notes (account.rs:104); the step's refresh
                drops a session whose note no longer reads
the walk:       CheckedWrite::notes() reads closed notes from the note
                index (no decode) and an open one from the kept copy
```

## Implementation Strategy

1. **The act, in the account** (`account/notes.rs`, beside
   `delete_forever`): `Account::sweep_trash(&mut self)` — one
   `checked_write` that reads the window from the settings map
   (`CheckedWrite::map` of `settings_id`) under V5's rule, computes the
   cutoff from `self.seconds()`, walks `CheckedWrite::notes()`, skips
   every note in `open_notes`, and tombstones each whose `trashed_at` is
   older than the cutoff (strictly: `admits` keeps `>=`). Answers what
   it swept (a count or the ids — the executor's choice; nothing outside
   the tests reads it).
2. **The moment, in the application** (`application/record.rs`): in the
   step that ends a record pass with `PassOutcome::Completed`, run the
   sweep before the pass's events are built, so the end-of-pass
   reprojection already reflects it. A sweep error is answered as the
   pass's refusal, as a failed refresh is.
3. **The window rule stays one rule.** The cutoff the sweep uses and
   the one `admits` uses must be the same arithmetic on the same clock;
   factor it rather than write it twice. `trash_window_days`'s
   fall-back-to-seven stays the view's; the sweep's stricter reading
   (V5) is its own and says why.
4. **Docs**: `application-api.md` "The trash window" names the sweep,
   its moment, V4 and V5; `record.rs`'s module doc gains the sweep in
   its step list; `views.rs` `admits` and `application.rs`
   `trash_window_start` doc comments stop saying "another unit's".

Rejected shapes: a sweep inside `keepclone-sync` (the engine does not
know the trash; ADR-0013 puts the rule with the notes domain); a
timer of its own (ADR-0038 r8 — a job on a clock belongs in a step or a
command; the schedule already runs a pass every 5 s in the foreground);
sweeping in `Account::record_stepped` (it cannot tell the exit flush,
which also ends `Completed` after a pull, from a sync pass).

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  Account::sweep_trash - the one transaction
core/crates/keepclone-core/src/application/record.rs:
  call it at a Completed end; module doc
core/crates/keepclone-core/src/application.rs:
  trash_window_start's doc; the cutoff factored if step 3 needs it
core/crates/keepclone-core/src/application/views.rs:
  admits' doc comment names the sweep
core/crates/keepclone-core/src/application/notes.rs:
  only if the shared cutoff lands here
core/crates/keepclone-core/tests/application_trash_sweep.rs:
  new - the claims below, through the Application over FakeServer
core/doc/architecture/application-api.md:
  "The trash window"
```

## Task Checklist

1. Baseline: `cargo test`, `cargo clippy` green before the first edit;
   note the counts.
2. `Account::sweep_trash` (Strategy 1).
3. The call at a `Completed` end (Strategy 2).
4. Tests, each claim proven red without the change where it can be:
   - a note trashed inside the window is still on this device, in the
     Trash view and on the server after a completed pass;
   - a note past the window is gone from this device after the first
     completed pass, the server holds only its tombstone after the
     next, and a second device holds nothing of it after its pull —
     with no copy and no notice on either;
   - a note past the window is swept by the first completed pass after
     its session closes, and not while it is open (the session and its
     reads stay intact);
   - a pass that ends `Unreachable` and the exit flush sweep nothing;
   - a window lengthened between passes keeps a note the old one would
     have swept, and shortened sweeps it at the next pass, same process;
   - a note deleted forever by hand and then past the window is deleted
     once: nothing more is sent for it;
   - offline across the boundary: a restore another device pushed while
     this one was away survives this device's return (on the server and
     on both devices); a note another device already purged is dropped
     here with no copy (r5) and nothing swept twice;
   - two devices past the window both sweep the same note: the account
     ends with the note gone and no copy on either;
   - a swept note's pictures are owed their deletes (ADR-0014 §5);
   - a pass that sweeps nothing decodes no note row
     (`Account::note_rows_decoded`, as `application_sync.rs`'s tick
     guard holds it).
5. Docs (Strategy 4).
6. The done gate.

## Boundaries

- **No change in `keepclone-sync`.** The pass's steps, their order, the
  exit flush and `record_delete_answered` stay as they are; the sweep is
  the application's, over `CheckedWrite`'s existing surface
  (`notes`, `map`, `settings_id`, `delete_record`). If that surface
  cannot answer something the sweep needs, stop and say so rather than
  widen the engine.
- **No change to `messages.rs`, the bindings or anything under
  `bindings/`** — not even a doc comment: the Flutter binding's
  generated code carries them, and a message change is scheduled one at
  a time by the lead. `ViewFilter::Trash`'s comment is already true.
- **`DeleteForever`, `TrashDueUnder`, `SetTrashWindowDays` and
  `admits` keep their answers.** `NoteNotInTrash`, the seven-day fall
  back of the view, and the `>=` that keeps a note on the boundary in
  the trash are unchanged; the sweep deletes exactly what `admits` stops
  showing and nothing it still shows.
- **`Account::sync_pass` / `flush_on_exit` / `drive` do not sweep.**
  Only the Application's sync pass does (V2, V3).
- **No ADR edit.** ADR-0013 already says what this builds; the
  maintainer is away and no revision is authorised.
- **No `mobile/` change.** The shell's trash view follows the core's
  view; the editor's gone path is untouched.
- `doc/architecture/deletion.md` stays as written; it is true of this
  change.

## Definition of done

```sh
cd core && cargo fmt --check                              # no diff
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd core && cargo test -p keepclone-core --test application_trash_sweep
grep -n "sweep_trash" core/crates/keepclone-core/src/application/record.rs
                                          # the call is in the pass's end
grep -rn "another unit's" core/crates/keepclone-core/src core/doc/architecture/application-api.md
                                          # returns nothing
git diff --stat -- core/crates/keepclone-sync core/crates/keepclone-core/src/application/messages.rs core/bindings mobile doc/adr
                                          # empty
```

No emulator step gates this task. The result names one by-hand check
for the next device batch: trash a note, move the emulator's date eight
days on, bring the app to the foreground — the trash is empty, and the
backend's rows for that id are one tombstone.

## Risks

- **A delete owed across a background.** The sweep tombstones at the
  end of pass N; its `DELETE` goes at pass N+1's step 3, before that
  pass pulls. Where the app goes to the background between the two and
  another device pushes a restore made before the boundary while
  offline, pass N+1 purges an acknowledged restore and that device
  loses it without a copy. It needs a restore made offline in the last
  moments of the window; `DeleteForever` tapped before a background has
  the same gap. Filed as a finding, not closed here (Boundaries: no
  engine change).
- **A window this device has not caught up with.** A device that has
  not pulled a lengthened window — or holds the settings record's
  newer row in the quarantine (ADR-0024) — sweeps on the old one.
  ADR-0013's 2026-08-13 revision accepts the disagreement while a
  setting propagates; a quarantine can make it last until the app is
  updated. Named, not closed; filed as a finding.
- **A device clock far ahead** sweeps notes the others still show in
  their trash. ADR-0013 accepts each device's own timer; nothing here
  makes it worse than the Dart client.
- **Cost per pass.** The sweep walks every note every 5 s. The walk
  reads the index, not the rows; what would show a regression is the
  tick guard in `application_sync.rs` and `keystroke_over_a_session.rs`
  going red.
- **An open note's kept copy.** Reading the notes inside the sweep's
  transaction must not drop or refill the open note's kept copy (the
  sweep skips it before reading it); the tick guard shows it.
