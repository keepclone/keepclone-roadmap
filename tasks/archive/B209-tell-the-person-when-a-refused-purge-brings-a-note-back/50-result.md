# B209 — result

## Commit

Tip `7b99aff9` on branch
`fix/B209-tell-the-person-when-a-refused-purge-brings-a-note-back`,
cut from main `e5d8095f`, rebased by the lead onto `6ccc1c7e` (B166 and
B069 landed; no conflict): `69f12dc1` (the change, `Closes B209`,
before the rebase `bcc2a923`) and `7b99aff9` (review round 1's
answers, naming B209 without a keyword; before the rebase `85a04517`,
amended by the lead after round 2 with one rewrapped messages.rs
paragraph and the regenerated bindings). The reviewer ran every suite
at `7de4dd54` and `7b99aff9`: core 1680, mobile 1936, measure 5,
bindings twice identical.
both under the lead's permission. Taken over by the lead's brief: the
task's start, `roady task review`, and the commits (made here, in the
worked repository only; nothing committed in the store). The first
commit's message:

```text
fix(sync): tell the person when a refused purge brings a note back

A note deleted forever, or emptied from the trash, came back on the
device with no word when the server refused the delete over another
device's change. The person expected that content gone.

The engine now keeps the records its refused-delete fetch brought
back, in memory, until the facade takes them; the facade raises
DeletedNotesReturned with the notes this device holds, once, in the
step whose fetch brought them, after the notices and before the
status. The list says "A deleted note was changed on another device,
so it is back." with Open, or the count for several. Nothing is
stored; a flush names nothing and the next step does; a delete that
failed for a while names nothing. ADR-0013 records the rule (RFC001,
RFC005).

Closes B209
```

## Summary

Where to look, in the order the event travels:

- `keepclone-sync` `fetch.rs` `fetched`: the records a refused delete's
  fetch moved (the set it already computed for `received_records`) are
  also added to `engine.returned_records`; `engine.rs` holds the field
  and `take_returned_records()`.
- `keepclone-core` `account.rs` `take_returned_notes()`: takes the set
  and keeps the notes this device holds (V3).
- `application/messages.rs`: `CoreEvent::DeletedNotesReturned { note_ids }`.
- `application/record.rs` `record_events`: raised after the notices and
  before the status; `pulled` (the flush) raises none.
- `mobile/lib/notes/list/notes_list_screen.dart` `_heard`: the snackbar,
  with Open for one note.
- Bindings regenerated; ADR-0013 and four architecture docs.

No change to `store.rs`, `checked.rs`, `apply.rs`, `push.rs`, `pass.rs`,
the copy notices, `B187`'s refusal, the trash's emptying, picture
deletes, `Card`, views, `SyncRunning`, the backend, the wire or
`frontend/`. Nothing new is stored; no migration.

### The veto table, as taken

| # | Taken as planned? |
|---|---|
| V1 `DeletedNotesReturned { note_ids }`, one per step, id order | yes |
| V2 recorded in `fetched`, on the engine beside `received_records` | yes |
| V3 notes only, and only notes back on this device | yes; tested (a fetch of rows all held names nothing) |
| V4 after the notices, before the status; the flush takes none | yes |
| V5 not replayed on `Start` | yes |
| V6 host is the list's `_heard`; said at once over any route; Open pushes the editor as a card's tap does | yes |
| V7 the two sentences | yes, verbatim |
| V8 `B182`'s test split | yes: renamed `the_note_comes_back_as_a_restore_pulled_would_with_no_copy`, the event claims are new tests |
| V9 ADR-0013 text as H2 drafts it | yes, with one change made at review (below) |
| V10 replaces any message showing | yes (`_say`); tested |

### ADR-0013, as written (for the maintainer at the accept)

The 2026-10-07 entry's sentences "the device fetches the note back as
the account has it, and says nothing (the maintainer, 2026-09-29). A
notice was weighed: … two people disagreeing." now read "the device
fetches the note back as the account has it, and says so (the entry
below)."

New entry, last under `## Revisions`, dated 2026-10-09 (the date it was
written; if it lands on another day, the date and `revised:` change):

> **2026-10-09** — **A note a refused purge brings back is shown on the
> device that asked for the purge** (`RFC001`, `B209`). The person who
> tapped Delete forever, or whose trash emptied a note on its own,
> expected its content gone; a note fetched back with no word breaks
> that expectation, so r4's "never silently undoing a delete" covers a
> delete the person asked for, whether the account took it or not. The
> case against a notice — that one after the emptying names a note the
> person did not touch — was weighed and outweighed. One rule covers
> the tap and the emptying: the core names every note a refused
> `DELETE` brought back, in the step that fetched it, and the device
> shows a short message, with a way to open the note when one came
> back, for this session only; nothing is stored and no other device is
> told. A `DELETE` that failed for a while (no network, a server error)
> is sent again and brings nothing back, so it says nothing.

**One change from H2's draft, for the maintainer:** the draft said "shows
a short message with a way to open the note"; with several notes back
there is no Open (V7), so it reads "shows a short message, with a way to
open the note when one came back" (review round 1).

`revised:` already listed 2026-10-09. `binds:` gained
`mobile/lib/notes/list/notes_list_screen.dart`. r4 is unchanged.

## Acceptance Criteria

Every test below was run on the change and, where it says so, went red
on a stub or a mutation (log, "Mutations"). Test files:
`core/crates/keepclone-core/tests/application_delete_race.rs` (facade,
fake server) and `core/crates/keepclone-sync/tests/deletes.rs` (engine).

1. **One event naming the notes a refused delete brought back, in the
   step whose fetch applied them; one rule for Delete forever and the
   emptying; no reason.**
   - `a_delete_forever_a_restore_refused_names_the_note_on_the_phone_alone`
     and `an_emptying_a_restore_refused_names_the_note_on_the_phone_alone`
     (C1, C2): exactly one event naming the note; the event right after
     it is `StatusChanged`; no `NoticeRaised` after it. Red on the stub;
     red when raised after the status.
   - `two_notes_one_emptying_brought_back_are_named_in_one_event` (C3):
     one event, both ids in order. Red on the stub.
   - `a_note_a_refused_delete_brought_back_is_named_once` (engine).
     Red on the stub.
   - `a_note_back_only_as_rows_held_unread_is_not_named` (V3): red when
     the account's notes filter is dropped.
   - The variant has one field, `note_ids` (`messages.rs`).
2. **The fork case raises the same event; its delete is not sent again.**
   `a_note_deleted_before_a_forks_refetch_is_named_once_never_resent`
   (C6): named once over three passes; `DELETE`s sent: `[0]`, one. Red
   on the stub.
3. **A temporary failure raises nothing and leaves the delete owed; an
   unraced delete raises nothing; no other device raises it.**
   - `a_delete_that_fails_for_a_while_names_nothing_and_is_sent_again`
     (C4): unreachable, then 503, then reachable: `DELETE`s sent 1, 2,
     3; no event; the account holds the tombstone alone. Red when an
     ended delete is made to owe a fetch.
   - `a_delete_forever_nobody_raced_still_purges_the_note_and_its_pictures`
     (C5): no event on the phone or the laptop.
   - C1/C2 above: the laptop that restored raises none.
   - `a_delete_refused_as_malformed_is_forgotten_with_no_fetch_and_no_word`
     (RFC005's 400, through `FakeServer::refuse_next_record_delete_as_invalid`):
     one `DELETE`, no fetch, no event, the note in neither list. Red
     when a 400 is made to owe a fetch.
   - `a_fetch_that_finds_the_note_deleted_…` and
     `a_fetch_that_finds_nothing_left_…` (C8): nothing named. Red when
     the engine names every owed id.
   - `a_note_whose_fetch_a_stop_cut_off_is_named_by_the_next_process`
     (C7): named once by the process after the stop. Red on the stub.
   - `a_note_named_once_is_not_named_again_by_a_start_or_a_pass` (C9).
   - `a_note_an_exit_flush_fetched_back_is_named_by_the_next_pass`
     (C10): the flush brings the note back and names nothing; the next
     pass names it once; the pass after, nothing. Red on the stub; red
     when the flush raises it.
4. **A toast; for one note a link that opens it; nothing stored** —
   `mobile/test/notes/list/notes_list_note_back_test.dart`:
   - S1 `one note back says so, and Open shows the editor on it`: the
     sentence, then the editor on `milk` and one `OpenNote(milk)`.
   - S2 `several notes back are counted, with nothing to open`: the
     count sentence, no `SnackBarAction`.
   - S3 `a note back while an editor covers the list is said over the
     editor`: the sentence is a descendant of `NoteEditorScreen`.
   - `a note back replaces the message already showing` (V10): only
     the newer sentence is found.
   - `an event naming no note says nothing`.
   - Red: S1, S2 when Open does nothing and several get the one-note
     sentence; S1–S3 when `_heard` drops the arm; the V10 test when
     `_say` drops `removeCurrentSnackBar`. Nothing stored, by
     reading: the arm only calls `_say` (no field, no command), and
     the core stores nothing (C9; no migration, no table touched).
5. **The wording**: "A deleted note was changed on another device, so it
   is back." / "N deleted notes were changed on another device, so they
   are back." No internal state named. Asserted verbatim by S1–S3.
6. **ADR-0013** in V9's words with the one change above; `cairn adr
   check`: no findings.
7. **Bindings regenerated; a second run changes nothing**: at
   `85a04517`, the md5 of all 9 generated files after run 1 equals run
   2's (`diff` empty), as it did at `bcc2a923` (three runs); the
   "randomly pick one" line printed nothing; `mobile/.fvmrc`
   unchanged.

## Changes

```yaml
core/crates/keepclone-sync/src/engine.rs:  returned_records, its take, docs
core/crates/keepclone-sync/src/fetch.rs:   fetched fills it; its doc
core/crates/keepclone-core/src/account.rs: take_returned_notes
core/crates/keepclone-core/src/account/labels.rs: notes_among pub(super)
core/crates/keepclone-core/src/account/notes.rs: delete_forever doc
core/crates/keepclone-core/src/application/messages.rs: the variant;
  a LabelsChanged doc line rewrapped; SyncNow's and TryPictureAgain's
  "waits twice as long" made true at the longest wait (from B166)
core/crates/keepclone-sync/tests/support/fake_server.rs: the next record
  DELETE refused 400 on demand
core/crates/keepclone-core/src/application/record.rs: the raise, docs
core/crates/keepclone-core/src/application/sync.rs: pulled's doc
core/bindings/flutter/src/frb_generated.rs: regenerated
mobile/packages/keepclone_core/lib/src/rust/** (3 files): regenerated
mobile/lib/notes/list/notes_list_screen.dart: _heard's arm, the
  sentences, Open
core/crates/keepclone-core/tests/application_delete_race.rs: C1-C5,
  C9, C10, V3, the 400; Raced
core/crates/keepclone-sync/tests/deletes.rs: C6-C8, the engine's once
mobile/test/notes/list/notes_list_note_back_test.dart: S1-S3, V10,
  empty
core/doc/architecture/application-api.md: the event, the order, a
  paragraph on where it is said, DeleteForever, Start, the flush
core/doc/architecture/sync.md: the SC's fetch arrow
doc/architecture/deletion.md: Purging
mobile/doc/architecture/notes-list.md: the section, the Delete forever
  paragraph
doc/adr/0013-deletion-via-tombstone-and-purge.md: V9
```

`account/notes.rs` and `account/labels.rs` were not in the plan's file
list: a doc the change made false, and a visibility.

## Tests

On the tree at `85a04517`:

```yaml
cd core && cargo fmt --check:                          clean
cd core && cargo clippy --all-targets -- -D warnings:  clean
cd core && cargo test --no-fail-fast:   1671 passed, 0 failed, 57 ignored
                                        (97 binaries)
cd mobile && fvm dart format .:         224 files, 0 changed
cd mobile && fvm flutter analyze:       No issues found
cd mobile && fvm flutter test:          1919 passed
cd mobile && fvm flutter test tool/measure: 5 passed at bcc2a923 —
  release library (cargo build --release -p keepclone-flutter --lib
  --examples), the second device, on a stack of its own
  (keepclone-b209, ports 8209/9209), taken down with down -v. Not run
  again at 85a04517: its regeneration changed doc comments in one Dart
  file only, and frb_generated.rs not at all
codegen twice, md5 of 9 files compared:  identical
codegen "randomly pick one" line:        prints nothing
cairn adr check / cairn arch check:      no findings
```

No device step: the race needs a second device, which the facade tests
drive, and the sentence is a widget test.

## Documentation

Updated as listed. Left alone: `wire-contract.md` (the wire did not
change), `bindings.md` (no new trap), the copy-notice docs.

Folded in: a `LabelsChanged` doc line in `messages.rs` ran to 100
columns; rewrapped (no test: a doc comment).

## Follow-up

None.
