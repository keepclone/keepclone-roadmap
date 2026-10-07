# B157 plan

## Open to veto

| # | Default | Why | Alternative |
|---|---|---|---|
| D1 | A fork reset whose reopen fails **ends the open note's session** in that refresh: removed from `open_notes`, marked changed; a read or an edit after it answers `NoteNotOpen` | The tombstone already does exactly this, and the shell already recovers from it (`OpenNote`, read, `B152`'s handover). One place changes, nothing waits | Keep the session and refuse every command on a note whose reset waits: every session entry gains a check, and `OpenNote` must learn to apply the reset, or the shell's reopen is a no-op and it locks. Or reopen before serving a command: the reopen then lands inside a command that was rebased against the old view log (`B151`'s hazard), and an unrelated command answers the read's error |
| D2 | `unapplied_resets` and the carry-over to the next step go | Once the session is dropped nothing holds the pre-reset document, and a note opened again is read as stored (what `close_note` already relies on) | Keep the field as a guard: dead state with a doc claiming a retry that no longer happens |
| D3 | The refresh still answers the read's failure, so the pass ends `Refused` and the status reads `Blocked` | The fault is real and is the device's; the contract "its end answers the first refresh failure" stays as written | Swallow it now that the session is gone: hides a storage fault |
| D4 | The engine's open mark stays (`SyncEngine::open`); only the account's session goes | The shell still holds the note open and sends `CloseNote` or `OpenNote`; the tombstone arm does not call `engine.close` either | Call `engine.close` at the drop: makes the note due now and lets compaction at it while a screen still shows it |
| D5 | No message, binding or shell change | `NoteNotOpen` and `NoteChanged` exist and the editor handles both (`open_note_editor.dart` `_readRefused`, `_reconcileNow`) | A new failure naming a reset: a message change for a path the shell already answers |

None of these is a signal: each is local to `account/notes.rs` and undone
by reverting it.

## Analysis (at f759ff94)

- **The reopen.** Every record step and every flush ends in
  `Account::bring_open_notes_up` -> `refresh_open_notes`
  (`account.rs:378-429`, `account/notes.rs:487-501`). It takes the
  engine's resets into `unapplied_resets`, then per open note
  `refresh_open_note` (503-534): `nothing_reached` answers false for a
  reset note (554-563); `engine.read_note(id)?` then
  `open_session(id, stored)?`. An `Err` from either returns with the
  pre-reset session still in `open_notes` and the id still in
  `unapplied_resets`; the next step's refresh retries it, and
  `close_note` (339-348) drops it.
- **A write in the window.** `edit_note` (390-415) and `apply_to_note`
  (1199-1215) run the change on the session first, then
  `engine.write_note` -> `merge_edit` (`keepclone-sync/src/engine.rs:
  1193-1244`) exports the session's updates since the row's version and
  imports them into the row's document. The reset row is a blank note
  plus the arriving checkpoint (`fork.rs:58-98`), shallow at the
  checkpoint's root. The session's new change depends on history the
  row's version covers but that lies before that root, so Loro refuses
  it: `ImportUpdatesThatDependsOnOutdatedVersion` ->
  `DocumentError::BehindCheckpoint` (`keepclone-document/src/loro/
  document.rs:794-812`; `sync.md` "A local edit's import never waits"
  says the same). The write rolls back; the command answers `Internal`
  (`application.rs` `refused`); the session keeps the change (`D045`).
  Traced, not run: step 1 records what the base answers.
- **The shell already recovers from a dropped session.** A tombstone's
  step drops the session and marks the note changed
  (`refresh_open_note`, the `None` arm); `application-api.md`
  (2066-2072) pins the sequence `NoteChanged` -> `NoteNotOpen` ->
  `OpenNote`. The editor on `NoteNotOpen` sends `OpenNote` then reads
  (`mobile/lib/notes/editor/open_note_editor.dart` `_reconcileNow`,
  `_readRefused`); a reopen refused again locks it (`_cannotRead`).
  `Application::open_note` (`application/editor.rs:132-143`) renews the
  note's view log when the account held no session, so every view drawn
  before is `ViewOutOfDate` — `B151`'s guarantee, reached by the
  other road.
- **The fault seam exists.** `tests/support/unreadable_note.rs`
  `StoredRows::break_note_once_reset` breaks the row in the page's
  transaction and `heal_note` mends it; `account_sync.rs` `ResetScene`
  (378-438) builds two open notes a pull resets over a database file.
  `TwoDevices::shell_on_peer` (`support/two_devices.rs:110-125`) gives
  an `Application` over a file for the facade-level test.

```text
SD  a fork reset whose reopen fails, after this task

 step: page ─▶ fork::behind_horizon (row := reset, copy, notice)
       refresh_open_notes
         reset note ─▶ read_note / open_session ─▶ Err
              open_notes.remove(id); changed_open_notes.insert(id)
         other notes refreshed as before; first Err answered
       events: NoteChanged{Remote}(id), NoticeRaised, ...
 shell: Note(id) ─▶ NoteNotOpen ─▶ OpenNote(id)
         row reads   ─▶ Done; log renewed; Note ─▶ reset text
         row fails   ─▶ refused; editor locks (no session held)
 Edit(id) before the reopen ─▶ NoteNotOpen (nothing written)
```

## Implementation Strategy

Change the reset arm of `refresh_open_note` only. The resets the
refresh takes from the engine are handled in that same refresh: each
reset note either reopens on the reset row (as today: `reset_open_notes`
and `changed_open_notes`) or, on any error from the read or the reopen,
loses its session (`open_notes.remove`, `changed_open_notes.insert`)
and the error is answered. The taken set is passed down (or the check
done before `nothing_reached`) instead of living on the account, so the
`unapplied_resets` field, its doc, its line in `close_note` and the
`retain` in `refresh_open_notes` go. `nothing_reached` keeps its guard
for a reset note, now read from the taken set.

Rejected on the way: keeping the session and refusing at every entry
(D1); reopening before a command (D1); a new failure variant (D5).

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  refresh_open_notes, refresh_open_note, nothing_reached: the reset arm
  and the guard read from the resets this refresh took; close_note
  loses its unapplied_resets line; their doc comments
core/crates/keepclone-core/src/account.rs:
  the unapplied_resets field and its initialiser go;
  bring_open_notes_up's doc ("keeps its reset for the next step's
  refresh")
core/crates/keepclone-core/tests/account_sync.rs:
  the claims below; a_reset_note_that_would_not_read_is_reopened_once_
  it_reads and a_note_closed_while_its_reset_waits_opens_as_it_is_
  stored state the carry-over this task removes, so they are rewritten
  to the new claim, not deleted unread
core/crates/keepclone-core/tests/<an application test file>:
  the facade-level sequence; application_rows.rs pins the tombstone's
  and application_view.rs the reset's, either is a fitting home
core/doc/architecture/sync.md:
  495-507 (the open note's bullet and its "(B157)") and the fork SD's
  last line (~729-731)
core/doc/architecture/application-api.md:
  2007-2024 (a reset that would not read keeps its reset) and the
  refresh row at ~1384-1388 ("whether no reset waits")
```

## Task Checklist

1. Before any edit, write the first test and run it at the base: record
   in the log what the base answers to the `Edit` after the heal
   (`Internal`/`BehindCheckpoint` as traced, a pending refusal, or an
   applied merge) and what the other device then pulls. That settles
   the first draft's open question.
2. Change the reset arm (Strategy), then remove `unapplied_resets`.
3. Rewrite the two carry-over tests; add the remaining claims.
4. Fix the docs listed, and grep core/ and doc/ for "keeps its reset",
   "reset waits", "unapplied" and "B157" so nothing still promises the
   retry.
5. Run the gate; write the result.

### Claims the tests must prove

- After a failed reopen and a heal, an `Edit` of the note is refused
  `NoteNotOpen`, and the stored note and the other device's copy of it
  after a pass hold the reset note's text alone. Red at the base.
- A meta write on the note from outside the editor in the same window
  (`SetPinned`, say) lands on the reset row, not on the pre-reset
  document.
- In the failed step, `NoteChanged { Remote }` is raised for the note,
  once.
- `OpenNote` after the heal answers `Done`; the read shows the reset
  text; an operation naming a view drawn before the reset is
  `ViewOutOfDate`, 0 included.
- `OpenNote` while the row still fails is refused, and a later read is
  not served from the pre-reset document.
- The other open note a pull reset in the same step still reopens
  (existing `a_refresh_failing_on_one_reset_note_still_reopens_the_
  others` keeps passing).
- The pass whose reopen failed ends with that failure
  (`PassFinished { Refused }` at the facade, `Err` from `sync_pass`).
- A later pass does not reopen or re-report the note: no reset is
  carried.

## Boundaries

```yaml
merge_edit and keepclone-sync: untouched. B050's refusal stays the
  backstop; the engine's kept copy is B136's (do not change
  KeptDocuments, its take/keep, or write_note's paths)
the success path: a reset that reopens keeps raising reset_open_notes
  and changed_open_notes exactly as now; forget_reset_views,
  changed_notes and Editors untouched
view logs: no retire or renew added at the drop. The log a refresh
  leaves when it ends a session is B161's, which shapes it on the
  floor rule; this task relies only on Application::open_note renewing
  the log when no session was held
the non-reset arms of refresh_open_note (the tombstone None arm, the
  merge into the session) and nothing_reached's kept-copy test:
  unchanged; a failing merge into a session that descends from its
  row is not this task
edit_note, apply_to_note, the session's rollback on a refused write:
  untouched (D045 documents it; rolling back is not this task)
held carets (Editors.held): untouched, as on the success path
the engine's open mark: stays (D4)
messages, bindings, mobile/: untouched (D5)
fork.rs, the copy and its notice: untouched
```

## Definition of done

Product checks (from `core/`, `doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

No binding regeneration and no mobile run: no message changes. If the
executor finds one is needed after all, the codegen row and the mobile
gate in `doc/toolbox.md` join the list and that is a log line.

Assumptions about the tree, to check before the first edit:

- `unapplied_resets` is read and written only in `account.rs` and
  `account/notes.rs`.
- `take_reset_records` is called only from `refresh_open_notes`.
- `Application::open_note` renews the view log when
  `holds_note_open` was false before the open.
- The reset row a fork writes is shallow (`behind_horizon` builds it
  from a blank note and a checkpoint).
- `break_note_once_reset` breaks the row in the page's own transaction,
  so the reopen in that step is what fails.
- No other code path takes the engine's resets outside a record step or
  a flush (`set_keyring` is not called from `keepclone-core`).

## Risks

- **The base answers otherwise than traced.** If step 1 shows the
  pre-reset write applied, the copy's text was being merged back and
  synced; the fix still closes it (no session is left to write from),
  but the result must say so, and the abstract's "refused" is wrong.
- **A shell that never reconciles** holds the note open in the engine
  with no session: the list reads it from the row (`Account::notes`
  falls back to `note`); an unreadable row then fails the list's
  projection, which keeps its last cards — as it would for any
  unreadable row once the note closes.
- **`B161` and this task touch the same drop.** If `B161` lands first
  it may retire the log at the drop; the reopen still renews it, so the
  `ViewOutOfDate` claim holds either way. Reading both before merging
  is the check.
