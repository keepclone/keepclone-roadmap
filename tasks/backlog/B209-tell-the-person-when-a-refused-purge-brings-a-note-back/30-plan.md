# B209 — plan

Prepared 2026-10-09 against `main` at `f9a6ec26` (B182 and B206
landed), under a lead; the maintainer was away. `B187` is in progress
on `fix/B187-delete-forever-over-an-unread-restore`; what its plan
says it adds is written here as assumptions to re-check once it lands
(Definition of done). `B183` (ready) lands before this too.

## Held for the maintainer

### H1 — The event's reason, and the "400 case"

`RFC001`'s verdict says the event carries the reason, only the 409
gets a wording, and the 400 (`applied_seq_invalid`) is re-queued once
the owed refetch lands. That rests on the 400 being what a note
deleted while it owes a fork's refetch gets. The code says otherwise:

```yaml
read at f9a6ec26:
  store.rs delete_names: applied.min(unapplied - 1).max(0) - never
    missing, never below 0
  store.rs delete_here: a note owing a fork's refetch gets
    unapplied_seq 1, so its delete names 0
  SyncController.appliedSeqOf: 400 only when the value is missing,
    not a number, or below 0
  so: the fork case is a 409 record_changed over 0, fetched back like
    any other; no 400 is ever caused by this core
  pass.rs record_delete_answered: a 400 (any refusal but
    record_changed) forgets the record as taken
```

Example: the phone was offline long enough that the laptop's
checkpoint cut the note's history past it (a fork). The phone resets
the note and owes a fetch of its rows; before that fetch lands, the
person deletes the note forever. The delete names 0, the server
refuses it 409, and the note comes back. Re-sending the delete after
the fetch would purge whatever the fetch brought, including a restore
the laptop made that the phone never showed: `B182`'s loss.

| Option | What it means | Cost |
|---|---|---|
| **A (recommended)** | The event names the notes and carries no reason. The fork case raises it with the same wording, which is true there (a fork only happens because another device wrote past this one). No re-queue. A 400 stays as `B182` left it. | Departs from the verdict's "carries the reason"; a later cause adds a field then, as a message change. |
| B | Keep a reason field with one variant (`ChangedElsewhere`) for future causes. | A type in the bindings with one value; the shell switches on nothing. |
| C | Make the 400 a refusal too (fetch back) with its own reason and a second wording. | A stored reason (a migration step 0011) or a reason lost across a stop, for an answer this core never causes. |

Recommendation **A**. The plan below is written for A; B adds one enum
and a field, C is a different task.

### H2 — ADR-0013's wording

`RFC001` authorises the change in substance; the lead's rule is that
an ADR changes only on the maintainer's word, so no step below writes
it. Proposed, to land in this task once approved:

1. In the **2026-10-07** entry, replace "the device fetches the note
   back as the account has it, and says nothing (the maintainer,
   2026-09-29). A notice was weighed: one after a tapped Delete
   forever and not after the sweep is behaviour a person cannot
   predict, one after both is noise, and what it would explain is two
   people disagreeing." with "the device fetches the note back as the
   account has it, and says so (the entry below)."
2. A new entry, dated the day it lands, last in `## Revisions`:

> **A note a refused purge brings back is shown on the device that
> asked for the purge** (`RFC001`, `B209`). The person who tapped
> Delete forever, or whose trash's sweep took a note, expected its
> content gone; a note fetched back with no word breaks that
> expectation, so r4's "never silently undoing a delete" covers a
> delete the person asked for, whether the account took it or not.
> The case against a notice — that one after the sweep names a note
> the person did not touch — was weighed and outweighed. One rule
> covers the tap and the sweep: the core names every note a refused
> `DELETE` brought back, in the step that fetched it, and the device
> shows a short message with a way to open the note, for this session
> only; nothing is stored and no other device is told. A `DELETE`
> that failed for a while (no network, a server error) is sent again
> and brings nothing back, so it says nothing.

3. `revised:` gains the date; `binds:` gains
   `mobile/lib/notes/list/notes_list_screen.dart`. Then
   `cairn adr check`.

The alternative to (1): leave the 2026-10-07 entry as written and let
the new entry correct it. Recommendation: (1), because a reader who
stops at the older entry would otherwise read a rule that no longer
holds.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **`CoreEvent::DeletedNotesReturned { note_ids }`**: one per pass step whose fetch brought notes back, naming each, in id order. | `AttachmentsArrived` is the precedent: one per step, naming exactly what moved. All owed fetches go in one `records:fetch`, so an Empty trash refused for many notes is one event and one sentence. | One event per note: the shell would queue a toast per note. |
| V2 | **Recorded where the fetch applies the rows** (`fetch.rs` `fetched`, the records in `returning` that a row applied to), kept on the engine beside `received_records` until taken. | That is where the note is back; the decision rests on stored state (`refetch_due`), so a stop between the refusal and the fetch still names the note when the fetch lands in the next process. Nothing new is stored. | Record at the refusal (`record_delete_answered`): the note is not back yet, and the link would open nothing. |
| V3 | **Only notes, and only notes back on this device.** A fetch whose rows are all held in the quarantine names nothing; the note appears later, when they apply, with no message. Account records (labels, devices, settings) are never named. | "Once the note is back" (Goal); a link to a note this device does not hold opens nothing. Since `B187`, a Delete forever over a held row is refused before anything is sent, so this needs a held row that arrives after the tap (`B187`'s V5). | Store a mark (a migration step) and name the note when its first row applies. |
| V4 | **Raised by `record_events` after the notices and before the status**; an exit flush does not take them (it raises no notices either), so they stay on the engine for the next record step of the same process. A process that dies first loses them; the note is in place. | The fixed order of `application-api.md`; the flush's own rule ("no notices, which a background shell may drop unseen"). | Raise them in the flush too. |
| V5 | **Not replayed on `Start`**; nothing is stored. | The verdict: in session only. | Keep them until acknowledged, as notices are. |
| V6 | **The shell host is the notes list** (`notes_list_screen.dart` `_heard`), which is mounted for the whole open phase. Said at once, even under a route the list pushed (the root `ScaffoldMessenger` shows it on the top route), with `persist: false`. **Open** pushes the editor on the note as a card's tap does (`_pushAndDrainOnReturn`). | The list already hears events and pushes the editor; the slice reaches the editor already, so no new edge. Not deferred like `LabelsChanged`: a message held until return would arrive when the person no longer expects it. | `SyncRunning` as host: it would need to push the editor, a `sync -> editor` reach it has only through `row_card.dart`. |
| V7 | **The sentences.** One note: **"A deleted note was changed on another device, so it is back."** with the action **Open**. Several: **"N deleted notes were changed on another device, so they are back."** with no action. | "Deleted" without "you" is true of a tap and of the sweep. Several notes have no one note to open, and they may be in different views. | Several: **Open** opens the first; or one toast per note. |
| V8 | The split of `B182`'s test: its "no copy notice" claim stays (no copy is made), and the event claims are new tests beside it. | The RFC review's split. | — |

## Analysis

What happens at `f9a6ec26`:

```yaml
the refusal (keepclone-sync):
  pass.rs record_delete_answered: 409 record_changed -> owe_fetch_of_deleted
    (refetch_due = 1); any other refusal or a 200 -> forgotten as taken;
    Exchange::Ended (no network, 5xx) -> returns Ended, the delete stays
    owed
  fetch.rs refetch: one records:fetch for every record owing one
  fetch.rs fetched: forget_refused_deletes answers `returning` (the
    fetch-owed records); each row applied; `records` = returning
    records a row moved; received_records.extend(records); a returning
    record with no row in the answer owes its picture deletes and stays
    gone
  engine.rs:398 received_records, :960 take_received_records - taken
    by account/labels.rs strip_purged_after_pull, so it cannot double
    as this task's set
the facade (keepclone-core):
  application/record.rs record_events: views, open notes, labels,
    notices (raise_notices), status
  application/sync.rs pulled (the flush): no notices
  application/messages.rs CoreEvent; NoticeRaised is the stored copy
    notice (ADR-0027), not this
the shell:
  notes_list_screen.dart _heard: LabelsChanged only; _say shows a
    snackbar with an optional action, persist: false
  _tapped / _pushAndDrainOnReturn: how the editor is opened
  test/support/fake_core_client.dart raise(): how a widget test feeds
    an event
```

```text
SD  after this task (the B182 race; the sweep's is the same from the DELETE)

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
   stored, and that no other device raises it. Regenerate.
4. **The raise** (`application/record.rs` `record_events`): after
   `raise_notices`, one event when the account answers any id (V4).
   The `record_events` doc and `pulled`'s doc name it.
5. **The shell** (`notes_list_screen.dart`): `_heard` gains the arm;
   the sentence and the **Open** action (V6, V7).
6. **Docs** (Checklist 7). ADR-0013 only as H2 is answered.

Rejected on the way: a reason field (H1); re-sending the fork case's
delete after the refetch (unsafe, H1); raising at the refusal (V2);
reusing `NoticeRaised` (stored, about copies); reusing
`received_records` (taken by the label strip).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/engine.rs:      the set, its take, the
                                               field carried where
                                               received_records is
core/crates/keepclone-sync/src/fetch.rs:       fill it; fetched's doc
                                               ("with no notice" goes)
core/crates/keepclone-core/src/account.rs:     the notes among it (or
                                               the account file that
                                               fits best)
core/crates/keepclone-core/src/application/messages.rs: the variant
core/crates/keepclone-core/src/application/record.rs:   the raise, doc
core/crates/keepclone-core/src/application/sync.rs:     pulled's doc
core/bindings/flutter/src/frb_generated.rs:    regenerated
mobile/packages/keepclone_core/lib/src/rust/**: regenerated
mobile/lib/notes/list/notes_list_screen.dart:  the arm, the sentences,
                                               Open
core/crates/keepclone-core/tests/application_delete_race.rs: C1-C5, C9
core/crates/keepclone-sync/tests/deletes.rs:   C6-C8 (engine level)
mobile/test/notes/list/:                       S1-S3, beside
                                               notes_list_under_sync_test
                                               or in a file of their own
core/doc/architecture/application-api.md:      the event list, the order
core/doc/architecture/sync.md:                 the SC "[fetch owed]"
                                               arrow names the event
doc/architecture/deletion.md:                  "with no notice" (~:40)
mobile/doc/architecture/notes-list.md:         the toast; the refusal
                                               paragraph's last sentence
doc/adr/0013-deletion-via-tombstone-and-purge.md: only H2's approved
                                               text
```

## Task Checklist

1. Check the assumptions below; a broken one is a log line. H1 must be
   answered before the first edit, H2 before step 7's ADR line; if
   either is not, stop there and say so.
2. Core, test first. The claims, each a test that can fail:
   - **C1** — `B182`'s race with Delete forever: the pass that fetches
     the note back raises exactly one `DeletedNotesReturned` naming
     it, after the notices and before the status; the phone still has
     no copy notice.
   - **C2** — the same with the sweep in place of the tap.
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
     the refusal paragraph's last sentence (as `B187` left it) names
     the toast.
   - ADR-0013: H2's approved text, verbatim, then `cairn adr check`.
8. The Definition of done's checks; the result lists V1-V8 as taken or
   changed, and H1-H2 as answered.

## Boundaries

- **`B182`'s states and answers are unchanged**: `store.rs`,
  `checked.rs`, `apply.rs`, `push.rs`, and `pass.rs`
  `record_delete_answered`'s mapping (a 400 stays "taken", H1 A).
  `fetch.rs` changes only by recording what it already computes.
  No migration step; nothing new is stored.
- **`received_records` and `take_received_records` keep their
  meaning and their one consumer** (`account/labels.rs`).
- **The copy notices are untouched**: `NoticeRaised`, `Notice`,
  `fork_notices`, `raise_notices`, the copy review screen.
- **`B187`'s refusal is untouched**: `Failure`, `DeletedForever`,
  `trash_actions.dart` and its sentences. This task adds no `Failure`.
- **The sweep and its trigger are `B183`'s** (`sweep_trash`,
  `EmptyDueTrash`, the schedule).
- **Picture deletes are `B206`'s**: `blobs.rs`, `blob_delete_waits`.
- **No `Card`, view or sync-screen change**; `SyncRunning` is not
  edited.
- **No ADR text but H2's approved wording.**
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

A message change: it lands alone in the message slot, after `B187` and
`B183`, and rebases onto both and regenerates. No device step: the race
needs a second device; the facade tests drive it and the sentence is a
widget test.

Assumptions about the tree, to check before the first edit:

- `fetched` is the one place a refused record is applied back, and
  `forget_refused_deletes` the one place `returning` is built.
- `received_records` is taken only by `strip_purged_after_pull`.
- `record_events` is the one place a record step's events are built;
  `pulled` the flush's.
- No `match` on `CoreEvent` outside `keepclone-core` is exhaustive
  (`bindings/flutter/src/actor.rs` builds events, matches none); every
  `CoreEvent` switch in `mobile/lib` has a default arm.
- The flush (`flush_on_exit`) may run the refetch; V4 covers it either
  way.

Once `B187` lands, re-check:

- Delete forever over a held row answers `NoteHasUnreadChange` and
  sends nothing (`account/notes.rs` `delete_forever`), so C1-C9 need
  no held row; `B187` V5's held-after-tap case is this plan's V3.
- `notes-list.md`'s refusal paragraph ends as `B187` V7 left it ("…
  fetched back with no notice" or similar); this task rewrites that
  sentence.
- `B187`'s new heading in `application-api.md` and its sentence in
  `deletion.md` "Purging" are where this task's edits go beside them.
- `messages.rs` and the generated bindings carry `B187`'s `Failure`.

Once `B183` lands, re-check:

- `application/record.rs` `record_ended` no longer sweeps; the sweep is
  `EmptyDueTrash`'s, and its deletes still go at a pass's record-delete
  stage, so C2 arranges the sweep through that command.
- `application_delete_race.rs` as `B183` left it.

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
