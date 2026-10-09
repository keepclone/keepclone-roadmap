# B209 — plan

Prepared 2026-10-09 against `main` at `f9a6ec26`, under a lead; the
maintainer was away. Re-checked the same day at `9f22fa4a` (main
`378ec21f` plus two ADR doc commits), with `B182`, `B206`, `B187` and
`B183` landed: every file, symbol, test and doc named below is there.
`B164` and `F153` are in flight on branches and share files with this
plan (Definition of done, "Shared with tasks in flight").

## Decided

**H1 — the event carries no reason** (`RFC005`, option A, accepted
2026-10-09). The server has one refusal that brings a note back: 409
`record_changed`. This core never causes a 400 `applied_seq_invalid`:
`store.rs` `RecordRow::delete_names` names at least 0, and
`delete_here` makes a note deleted while it owes a fork's refetch name
0, which the server refuses 409 like any other refused delete. So the
fork case raises the same event with the same wording, which is true
there (a fork only happens because another device wrote past this
one). No delete is sent again: re-sending it after the fetch would
purge whatever the fetch brought, a restore this device never showed
among it, which is the loss `B182` closed. A 400 stays as `B182` left
it (`pass.rs` `record_delete_answered` forgets the record as taken).
Example: the phone was offline long enough that the laptop's
checkpoint cut the note's history past it (a fork); before the
refetch lands, the person deletes the note forever; the delete names
0, is refused 409, and the note comes back with the toast.

**H2 — ADR-0013's text** is taken by the lead as a default (V9);
`RFC001` authorises the change in substance and names the reword of
the 2026-10-07 entry. The text, to land in step 7:

1. In the **2026-10-07** entry, replace "the device fetches the note
   back as the account has it, and says nothing (the maintainer,
   2026-09-29). A notice was weighed: one after a tapped Delete
   forever and not after the sweep is behaviour a person cannot
   predict, one after both is noise, and what it would explain is two
   people disagreeing." with "the device fetches the note back as the
   account has it, and says so (the entry below)."
2. A new entry, dated the day it lands, last in `## Revisions` (after
   `B183`'s 2026-10-09 entry):

> **A note a refused purge brings back is shown on the device that
> asked for the purge** (`RFC001`, `B209`). The person who tapped
> Delete forever, or whose trash emptied a note on its own, expected
> its content gone; a note fetched back with no word breaks that
> expectation, so r4's "never silently undoing a delete" covers a
> delete the person asked for, whether the account took it or not.
> The case against a notice — that one after the emptying names a
> note the person did not touch — was weighed and outweighed. One
> rule covers the tap and the emptying: the core names every note a
> refused `DELETE` brought back, in the step that fetched it, and the
> device shows a short message with a way to open the note, for this
> session only; nothing is stored and no other device is told. A
> `DELETE` that failed for a while (no network, a server error) is
> sent again and brings nothing back, so it says nothing.

3. `revised:` gains the date if it is not listed yet; `binds:` gains
   `mobile/lib/notes/list/notes_list_screen.dart`. Then
   `cairn adr check`.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **`CoreEvent::DeletedNotesReturned { note_ids }`**: one per pass step whose fetch brought notes back, naming each, in id order. | `AttachmentsArrived` is the precedent: one per step, naming exactly what moved. All owed fetches go in one `records:fetch`, so an Empty trash refused for many notes is one event and one sentence. | One event per note: the shell would queue a toast per note. |
| V2 | **Recorded where the fetch applies the rows** (`fetch.rs` `fetched`, the records in `returning` that a row applied to), kept on the engine beside `received_records` until taken. | That is where the note is back; the decision rests on stored state (`refetch_due`), so a stop between the refusal and the fetch still names the note when the fetch lands in the next process. Nothing new is stored. | Record at the refusal (`record_delete_answered`): the note is not back yet, and the link would open nothing. |
| V3 | **Only notes, and only notes back on this device.** A fetch whose rows are all held in the quarantine names nothing; the note appears later, when they apply, with no message. Account records (labels, devices, settings) are never named. | "Once the note is back" (Goal); a link to a note this device does not hold opens nothing. Since `B187`, a Delete forever over a held row is refused before anything is sent, so this needs a held row that arrives after the tap. | Store a mark (a migration step) and name the note when its first row applies. |
| V4 | **Raised by `record_events` after the notices and before the status**; an exit flush does not take them (`pulled` raises no notices either), so they stay on the engine for the next record step of the same process. A process that dies first loses them; the note is in place. | The fixed order of `application-api.md`; the flush's own rule ("no notices, which a background shell may drop unseen"). | Raise them in the flush too. |
| V5 | **Not replayed on `Start`**; nothing is stored. | `RFC001`'s answer: in session only. | Keep them until acknowledged, as notices are. |
| V6 | **The shell host is the notes list** (`notes_list_screen.dart` `_heard`), which is mounted for the whole open phase. Said at once, even under a route the list pushed (the app's one `ScaffoldMessenger` shows it on the top route), with `persist: false`. **Open** pushes the editor on the note as a card's tap does (`_pushAndDrainOnReturn`). | The list already hears events and pushes the editor; the slice reaches the editor already, so no new edge. Not deferred like `LabelsChanged`: a message held until return would arrive when the person no longer expects it. | `SyncRunning` as host: it would need to push the editor, a `sync -> editor` reach it has only through `row_card.dart`. |
| V7 | **The sentences.** One note: **"A deleted note was changed on another device, so it is back."** with the action **Open**. Several: **"N deleted notes were changed on another device, so they are back."** with no action. | "Deleted" without "you" is true of a tap and of the emptying. Several notes have no one note to open, and they may be in different views. | Several: **Open** opens the first; or one toast per note. |
| V8 | The split of `B182`'s test: its "no copy notice" claim stays (no copy is made), and the event claims are new tests beside it. | The RFC001 review's split. | — |
| V9 | **ADR-0013's text is H2's draft above**, the 2026-10-07 entry reworded in place. | `RFC001`'s answer names the reword; a reader who stops at the older entry would otherwise read a rule that no longer holds. | Leave the 2026-10-07 entry as written and let the new entry correct it, as the record's 2026-09-14 entry did for 2026-08-19. |
| V10 | **The toast replaces any message already showing**, as every `_say` does (`removeCurrentSnackBar`). | One message at a time is the list's rule; the note-is-back message is the newer news. | Queue it behind the current one. |

## Analysis

What happens at `9f22fa4a`:

```yaml
the refusal (keepclone-sync):
  pass.rs record_delete_answered: 409 record_changed -> owe_fetch_of_deleted
    (refetch_due = 1); any other refusal or a 200 -> forgotten as taken;
    Exchange::Ended (no network, 5xx) -> returns Ended, the delete stays
    owed
  fetch.rs refetch: one records:fetch for every record owing one
  fetch.rs fetched: forget_refused_deletes answers `returning` (each
    fetch-owed record, with whether this device created it); each row
    applied; `records` = returning records a row moved;
    received_records.extend(records); a returning record with no row in
    the answer owes its picture deletes and stays gone
  engine.rs received_records and take_received_records - taken only by
    account/labels.rs strip_purged_after_pull, so it cannot double as
    this task's set
the facade (keepclone-core):
  application/record.rs record_events (from after_record_step): views,
    open notes, labels, notices (raise_notices), status
  application.rs start_and_announce: a Start empties the due trash and
    replays the stored notices; nothing of this task's
  application/sync.rs pulled (the flush): no notices
  application/messages.rs CoreEvent; NoticeRaised is the stored copy
    notice (ADR-0027), not this
the trash (B183, landed): EmptyDueTrash and Start empty it through
  account/notes.rs sweep_trash -> delete_record; the DELETE goes with a
  later pass, so a refused emptying comes back as a refused tap does
the shell:
  notes_list_screen.dart _heard: LabelsChanged only; _say shows a
    snackbar with an optional action, persist: false
  _tapped / _pushAndDrainOnReturn: how the editor is opened
  test/support/fake_core_client.dart raise(): how a widget test feeds
    an event
```

```text
SD  after this task (the B182 race; the emptying's is the same from the DELETE)

 phone                                server            laptop
  | Delete forever on milk               |                 |
  |   [deleted here]                     |<-- restore -----|
  | pass: DELETE applied_seq=n --------->| 409 record_     |
  |   [fetch owed]                       |   changed       |
  | same pass: records:fetch ----------->|                 |
  |   rows applied: milk is back         |                 |
  |   step's events: views, notes,       |                 |
  |   labels, notices,                   |                 |
  |   DeletedNotesReturned [milk], status|                 |
  | toast: "A deleted note was changed   |                 |
  |   on another device, so it is back." |                 |
  |   [Open] -> editor on milk           |                 |
```

## Implementation Strategy

1. **The engine's set** (`keepclone-sync`): a pass-independent
   `returned_records` beside `received_records`, filled in `fetched`
   with the same `records` (returning records a row applied to), and a
   `take_returned_records()` with a doc saying what it holds and that
   it is not stored.
2. **The account** (`keepclone-core` `account.rs`): takes the set and
   answers the ids that are notes this device holds (V3).
3. **The vocabulary** (`messages.rs`): `CoreEvent::DeletedNotesReturned
   { note_ids }`, its doc saying when it is raised, that nothing is
   stored, that no other device raises it, and why it carries no
   reason: one cause brings a deleted note back, the record changed on
   another device (RFC005). Regenerate.
4. **The raise** (`application/record.rs` `record_events`): after
   `raise_notices`, one event when the account answers any id (V4).
   The `record_events` doc and `pulled`'s doc name it.
5. **The shell** (`notes_list_screen.dart`): `_heard` gains the arm;
   the sentence and the **Open** action (V6, V7).
6. **Docs** (Checklist 7), ADR-0013's text (V9) among them.

Rejected on the way: a reason field (`RFC005`); re-sending the fork case's
delete after the refetch (unsafe, `RFC005`); raising at the refusal (V2);
reusing `NoticeRaised` (stored, about copies); reusing
`received_records` (taken by the label strip).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/engine.rs:      the set, its take, the
                                               field carried where
                                               received_records is (F153)
core/crates/keepclone-sync/src/fetch.rs:       fill it; fetched's doc
                                               ("with no notice" goes)
core/crates/keepclone-core/src/account.rs:     the notes among it (or
                                               the account file that
                                               fits best) (F153)
core/crates/keepclone-core/src/application/messages.rs: the variant (F153)
core/crates/keepclone-core/src/application/record.rs:   the raise, doc
core/crates/keepclone-core/src/application/sync.rs:     pulled's doc
core/bindings/flutter/src/frb_generated.rs:    regenerated (F153)
mobile/packages/keepclone_core/lib/src/rust/**: regenerated (F153)
mobile/lib/notes/list/notes_list_screen.dart:  the arm, the sentences,
                                               Open
core/crates/keepclone-core/tests/application_delete_race.rs: C1-C5, C9, C10
core/crates/keepclone-sync/tests/deletes.rs:   C6-C8 (engine level)
mobile/test/notes/list/:                       S1-S3, beside
                                               notes_list_under_sync_test
                                               or in a file of their own
core/doc/architecture/application-api.md:      the event list, the order,
                                               DeleteForever's "with no
                                               notice" (F153)
core/doc/architecture/sync.md:                 the SC "[fetch owed]"
                                               arrow names the event (B164)
doc/architecture/deletion.md:                  "with no notice" (Purging)
mobile/doc/architecture/notes-list.md:         the toast; the refusal
                                               paragraph's last sentence
doc/adr/0013-deletion-via-tombstone-and-purge.md: V9's text, as H2
                                               above gives it
```

`(F153)` and `(B164)` mark a file that task's branch also changes
(Definition of done, "Shared with tasks in flight").

## Task Checklist

1. Rebase onto main once `F153` has landed (the message change lands
   after it); check the assumptions below; a broken one is a log line.
2. Core, test first. The claims, each a test that can fail:
   - **C1** — `B182`'s race with Delete forever: the pass that fetches
     the note back raises exactly one `DeletedNotesReturned` naming
     it, after the notices and before the status; the phone still has
     no copy notice.
   - **C2** — the same with the trash's emptying (`EmptyDueTrash`, as
     the race file's offline emptying arranges it) in place of the tap.
   - **C3** — two notes both raced, deleted in one Empty trash: one
     event naming both.
   - **C4** — the `DELETE` fails for a while (unreachable, then a
     5xx): no event in that pass; the delete is still owed; the pass
     after it, with nobody racing, purges the note and raises none.
   - **C5** — an unraced Delete forever: no event; the laptop that
     restored, in the race, never raises one.
   - **C6** — a note deleted while it owes a fork's refetch
     (`a_delete_before_a_forks_refetch_lands_is_refused_and_the_note_returns`'s
     arrangement): the note is named once, and no second `DELETE` of
     it is sent across the following passes.
   - **C7** — a stop after the refusal and before the fetch, reopened
     over the same file: the fetch in the new process names the note,
     once.
   - **C8** — the fetch finds a tombstone or nothing (another device's
     delete was taken first): nothing is named.
   - **C9** — a `Start` after the note was named raises no event for
     it.
   - **C10** — a note the exit flush fetched back (the race file's
     "owed across an exit flush" arrangement): the flush's events name
     nothing, and the next record step of the same process names it
     once (V4).
3. Strategy 1-4; regenerate the bindings (toolbox rows).
4. Shell, test first, with the fake core's `raise`:
   - **S1** — one note named: the one-note sentence and **Open**;
     tapping **Open** shows the editor on that note.
   - **S2** — three named: the count sentence, no action.
   - **S3** — named while the editor of another note covers the list:
     the sentence shows over the editor.
5. Every existing delete, sweep and copy-notice test stays green.
6. `cd mobile && fvm dart format .`, analyze, test.
7. Docs, in the same pass:
   - `application-api.md`: the event in the events list (when, how
     many, that nothing is stored), and the order paragraph ("the
     notices or the arrivals" gains it).
   - `sync.md`: the `[fetch owed]` arrow's "counted as received" adds
     that the note is named to the shell.
   - `deletion.md`: "and shows it there, with no notice" says the
     device tells the person, in session.
   - `notes-list.md`: a short section stating the claim (a note a
     refused purge brought back is said, with a way to open it), and
     the Delete forever paragraph's last sentence ("… comes back to
     this device as the account has it, with no notice (ADR-0013).")
     names the toast.
   - `application-api.md`'s DeleteForever entry: "with no notice — as
     the emptying's deletes do" says the device tells the person.
   - ADR-0013: V9's text, verbatim, then `cairn adr check`.
8. The Definition of done's checks; the result lists V1-V10 as taken
   or changed.

## Boundaries

- **`B182`'s states and answers are unchanged**: `store.rs`,
  `checked.rs`, `apply.rs`, `push.rs`, and `pass.rs`
  `record_delete_answered`'s mapping (a 400 stays "taken", `RFC005`).
  `fetch.rs` changes only by recording what it already computes.
  No migration step; nothing new is stored.
- **`received_records` and `take_received_records` keep their
  meaning and their one consumer** (`account/labels.rs`).
- **The copy notices are untouched**: `NoticeRaised`, `Notice`,
  `fork_notices`, `raise_notices`, the copy review screen.
- **`B187`'s refusal is untouched**: `Failure`, `DeletedForever`,
  `trash_actions.dart` and its sentences. This task adds no `Failure`.
- **The trash's emptying and its trigger stay as `B183` left them**
  (`sweep_trash`, `EmptyDueTrash`, `next_trash_due_at`, the shell's
  `sync_clock.dart`).
- **Picture deletes are `B206`'s**: `blobs.rs`, `blob_delete_waits`.
- **No `Card`, view or sync-screen change**; `SyncRunning` is not
  edited.
- **No ADR text but V9's.**
- **Nothing of `F153`'s or `B164`'s** beyond the textual rebase: the
  status, `blobs_not_on_device`, `stalled_blobs`, the transfer and its
  request bounds are read, not changed.
- **No backend, wire or `frontend/` change.**

## Definition of done

The product checks the paths imply (`doc/toolbox.md`), each from the
directory it names:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
#   twice, the md5 of every generated file compared (toolbox row), and
#   the "randomly pick one" row
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn adr check
cairn arch check
```

A message change: it lands alone (`core/doc/architecture/bindings.md`,
"`api.rs` and the two generated halves are a serial merge point").
`F153` holds that place now, so this task lands after it: rebase onto
main once `F153` has landed, then regenerate, never merge generated
files by hand. No device step: the race needs a second device; the
facade tests drive it and the sentence is a widget test.

### Shared with tasks in flight

Read at their tips with `git diff 378ec21f..<tip> --stat`. Before the
step that edits a file below, rebase onto the task's landing (main
with its merge); if it has not landed, stop there and say so.

```yaml
F153 (feat/F153-sync-screen-says-what-is-missing, d050130c,
      in progress; RFC008's R1-R6 still to come, which add a status
      field in messages.rs and more in application-api.md):
  core/crates/keepclone-sync/src/engine.rs: its stalled_blobs field
    sits beside received_records, where step 3 adds the set
  core/crates/keepclone-core/src/account.rs: its exports
  core/crates/keepclone-core/src/application/messages.rs
  core/bindings/flutter/src/frb_generated.rs
  mobile/packages/keepclone_core/lib/src/rust/**
  core/doc/architecture/application-api.md
B164 (fix/B164-picture-upload-hangs-after-network-change, 30c05f56,
      in review):
  core/doc/architecture/sync.md: its transfer sections; this task's
    edit is the SC "a record's way out", far from them
```

Assumptions about the tree, to check before the first edit (each held
at `9f22fa4a`):

- `fetched` is the one place a refused record is applied back, and
  `forget_refused_deletes` the one place `returning` is built.
- `received_records` is taken only by `strip_purged_after_pull`.
- `record_events` (called from `after_record_step`) is the one place a
  record step's events are built; `pulled` the flush's;
  `start_and_announce` raises the stored notices on `Start`.
- No `match` on `CoreEvent` outside `keepclone-core` is exhaustive
  (`bindings/flutter/src/actor.rs` builds events, matches none; the
  wasm binding names no variant); every `CoreEvent` switch in
  `mobile/lib` has a default arm or tests one variant.
- The flush (`flush_on_exit`) drives the same record steps and may run
  the refetch; V4 covers it either way.
- From `B187`: Delete forever over a held row answers
  `NoteHasUnreadChange` and sends nothing (`account/notes.rs`
  `delete_forever`), so C1-C10 need no held row; its held-after-tap
  case is this plan's V3. `notes-list.md`'s Delete forever paragraph
  ends "… with no notice (ADR-0013)."; `application-api.md` carries
  its heading "A Delete forever waits for a change this device cannot
  read" and `deletion.md` "Purging" its sentence, beside which this
  task's edits go.
- From `B183`: `record_ended` no longer empties the trash;
  `EmptyDueTrash` and `Start` do, through `sweep_trash`, and the
  `DELETE` still goes at a pass's record-delete stage.
  `application_delete_race.rs` arranges the offline emptying and the
  exit-flush race (C2, C10 sit beside them).

## Risks

- **A toast lost to a backgrounded app**: a note fetched back by the
  exit flush is named at the next record step of the same process; a
  process killed first never says it. The note is in place.
- **A note back in the trash** (another device restored and trashed it
  again): "is back" is still true; **Open** opens it in the editor,
  which reads its trashed state.
- **Regeneration noise**: a hand merge of generated files is never
  right; rebase and regenerate.
- **A wording the maintainer vetoes** is a sentence change in one file
  and its test (V7).
