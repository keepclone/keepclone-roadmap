# B187 — plan

Prepared 2026-10-07 against `main` at 32f04583 (B182 landed), under a
lead; the maintainer was away. The product questions were answered on
2026-09-29 (`10-description.md`, "Decided"): Delete forever refuses over
a held row, before anything is written, and says why. What is below
closes the implementation forks with defaults.

## Held for the maintainer

Nothing blocks execution. Worth the maintainer's eye: the sentences
(V4), which the maintainer left to preparation.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | `Account::delete_forever` reads the quarantine in the transaction that would tombstone (`checked.is_quarantined(note_id)`), **after** the trash check, and answers a new `DeletedForever::HasUnreadChange`; nothing is written. | The maintainer's gate. The same read the sweep (`F126`) and the push's freeze (`seal.rs:453`) use, so one rule answers all three. After the trash check, so a note restored here or elsewhere still answers `NoteNotInTrash` first. | Before the trash check: a held note outside the trash would answer the held refusal for a command no screen offers. |
| V2 | **A new `Failure::NoteHasUnreadChange { note_id }`.** A message change: the bindings are regenerated and the task takes the message slot. | The shell must word it apart from every other refusal; `NoteNotInTrash` would say "restored" of a note still in the trash. A failure with no shell arm would fall to "could not be deleted. Try again.", and trying again does nothing. | A `Card` flag that disables Delete forever on such a card: a change to `Card`, and a second place the rule shows. |
| V3 | **Only rows in the quarantine count**, not rows in `sync_waiting`. | "Held" is ADR-0024's word. A waiting row waits on history this device can fetch: `B182` caps the named seq below it, the server refuses, and the fetch brings the history, so the note comes back whole. A quarantined row comes back held, which is what this task closes. | Count waiting rows too: refuses a delete the next pass would resolve. |
| V4 | The sentences (shell, `trash_actions.dart`). One card: **"Not deleted: another device changed this note, and this device cannot read that change yet."** Empty trash, when every refusal worth a sentence is this one: **"1 note was not deleted: another device changed it, and this device cannot read that change yet."** / **"N notes were not deleted: another device changed them, and this device cannot read those changes yet."** Mixed with other refusals: the existing "N notes could not be deleted. Try again." | Says what happened and that nothing is lost. The remedy differs by cause (a key arrives by itself; a newer build needs an update) and the sync screen already names which (`sync_words.dart` `reasonForQuarantinedRow`). Empty trash says it because the note stays in the trash: the person asked for an empty trash and did not get one. | Name a remedy ("Update the app"): wrong when the key is merely not fetched yet. |
| V5 | **A held row that arrives after the tap is left as `B182` left it**: the delete is refused by the server, the fetch's rows are held "as for a new note", and the note is off this device until they apply, then shows restored. No test pins it here either. | The person asked for the note gone here and it is; the account keeps the restore; ADR-0024's "what is on screen is this device's own last state" is the deleted state. Keeping the note needs the document kept past the tap, which `B182` rejected (maintainer, 2026-09-29). | Bring the note back as a read-only trashed card at once: a stored state `B182`'s machine does not have. |
| V6 | **ADR-0024 gains the revision below and binds `account/notes.rs`; ADR-0013 is not edited.** | The rule is the quarantine's outbound freeze applied to the write that destroys most; ADR-0013's act (a tombstone, a `DELETE`) is unchanged. `00-RULES.md`: ADR-0013 was re-read; its reasoning does not move. | A sentence in ADR-0013 too: two records stating one rule. |
| V7 | **Fold-in**: `mobile/doc/architecture/notes-list.md`'s "A restore not yet pulled is ADR-0013's: the edit comes back as a copy, and the person is told" is false since `B182` (the note is fetched back with no notice); corrected in the paragraph this task edits. | The findings rule: a wrong sentence in a paragraph the task touches. | Leave it, file a doc task. |

## Analysis

What happens at 32f04583:

```yaml
the tap:
  mobile/lib/notes/list/trash_actions.dart deleteForever -> _actOn:
    a switch on the Failure; anything unnamed says "That note could not
    be deleted. Try again."
  emptyTrash: one DeleteForever per card (act_on_selection.dart);
    _worthSaying drops NoteNotInTrash; _sentenceForRefused words the rest
the core:
  application/notes.rs:139 delete_forever maps DeletedForever to Done,
    NoteNotInTrash or NoSuchNote
  account/notes.rs:794 delete_forever: one checked_write; reads
    TrashedAt; no quarantine read; checked.delete_record
  account/notes.rs:923 pub enum DeletedForever (re-exported, lib.rs:38)
  account/notes.rs:838 sweep_trash: skips a note with a held row
    (F126), with checked.is_quarantined (checked.rs:241 ->
    store.rs:723, sync_quarantine by record_id)
  messages.rs:747 Failure::NoteNotInTrash and its doc
after the tap (B182):
  store.rs delete_here: the document goes, held and waiting rows are
    forgotten, the delete names a seq below the lowest held row
  the server refuses it (deletes.rs
    a_delete_over_a_row_held_in_the_quarantine_is_refused); the fetch
    brings the rows back; they still will not open, so they are held
    and no note exists here until they apply
```

```text
SD  after this task (phone holds the laptop's restore, unread)

 phone                                server            laptop
  | pull: restore row will not open      |<-- restore ----| newer epoch
  |   -> quarantine; milk reads trashed  |                |
  | Delete forever on milk               |                |
  |   checked_write: in trash? yes       |                |
  |   held row? yes -> refused,          |                |
  |   nothing written                    |                |
  | "Not deleted: another device ..."    |                |
  | passes: no DELETE for milk --------->| rows all live  |
  | key or update arrives: row applies   |                |
  |   -> milk restored here              |                |
```

## Implementation Strategy

1. **Core gate** (`account/notes.rs`): `DeletedForever` gains
   `HasUnreadChange`; `delete_forever` checks the quarantine after the
   stamp check, inside the same `checked_write`, and returns it with
   nothing written. Its doc comment says why (V1, V3).
2. **The answer** (`application/notes.rs`): maps it to
   `Failure::NoteHasUnreadChange { note_id }`; its doc lists the third
   refusal.
3. **The vocabulary** (`messages.rs`): the variant, beside
   `NoteNotInTrash`, with a doc saying what state it names, that
   nothing was written, that the note stays in the trash as read here,
   and that it clears when the held row applies. Then regenerate the
   bindings (toolbox row).
4. **The shell** (`trash_actions.dart`): one arm in `_actOn`'s switch,
   the sentence beside `_restoredElsewhere`; `_sentenceForRefused`
   gains the held case (V4). `_worthSaying` keeps passing over
   `NoteNotInTrash` only.
5. **Docs and ADR** (step 7 below).

Rejected on the way: the record-delete stage skipping a held record
(the maintainer's other option); a card flag (V2).

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/notes.rs:   the gate, the enum,
                                                   delete_forever's doc
core/crates/keepclone-core/src/application/notes.rs: the mapping, doc
core/crates/keepclone-core/src/application/messages.rs: the Failure
core/bindings/flutter/src/frb_generated.rs:        regenerated
mobile/packages/keepclone_core/lib/src/rust/**:    regenerated
mobile/lib/notes/list/trash_actions.dart:          the sentences
core/crates/keepclone-core/tests/:                 the core claims below,
  beside F126's quarantine tests (application_trash_sweep.rs) or in a
  file of their own
mobile/test/notes/list/trash_view_test.dart:       the shell claims
core/doc/architecture/application-api.md:          the heading (AC4); the
  command table row "DeleteForever -> Done, or NoteNotInTrash"
doc/architecture/deletion.md:                      one sentence in "Purging"
mobile/doc/architecture/notes-list.md:             the refusal paragraph
                                                   (and V7)
doc/adr/0024-unapplicable-records-are-quarantined.md: the revision, binds
```

## Task Checklist

1. Check the assumptions below; a broken one is a log line.
2. Core, test first. The claims:
   - **C1 (AC1)** — F126's arrangement (`a_restore_this_device_holds_
     in_the_quarantine_is_not_swept`: the phone trashes and syncs, a
     device with a newer key epoch restores and pushes, the phone pulls
     and holds the row) with Delete forever in place of the clock: the
     command is refused `NoteHasUnreadChange`, and across the passes
     that follow the phone sends no `DELETE` of the note, every row of
     it on the account is live, and the restoring device holds it
     restored. On 32f04583 the command answers `Done` and a `DELETE`
     goes, so the "no DELETE" claim can fail.
   - **C2 (AC3)** — after the refusal the phone's Trash view still
     lists the note, its Notes view does not, its quarantine count is
     unchanged, and nothing of the note is owed (no tombstone row).
   - **C3** — the same device, a second trashed note with no held row:
     Delete forever answers `Done` and the note is purged at the next
     pass (AC2).
   - **C4** — a held note outside the trash answers `NoteNotInTrash`
     (V1's order).
3. The gate, the mapping, the variant (Strategy 1-3); regenerate.
4. Shell, test first, in `trash_view_test.dart` with its fake core:
   - **S1** — a card's Delete forever refused `NoteHasUnreadChange`
     says V4's one-card sentence, and the card stays.
   - **S2** — Empty trash over three notes, one refused so: the others
     go and the one-note sentence is said; two refused so: the
     two-note sentence; one refused so and one refused `SignedOut`:
     the signed-out sentence, as today.
5. Every existing delete-forever test, core and shell, stays green.
6. `cd mobile && fvm dart format .`, analyze, test.
7. Docs, in the same pass:
   - `application-api.md`, beside "DeleteForever refuses a note that
     is not in the trash": a heading stating the claim — **A Delete
     forever waits for a change this device cannot read** — then a
     `trap:` block binding `core/crates/keepclone-core/src/account/
     notes.rs`, then the prose: the held row may be a restore; the
     server would refuse the purge (`B182`) but the device would drop
     the note first and hold the rows the fetch brings back, so the
     note would vanish here until an update; refusing keeps it where
     the person saw it. The command table row gains the refusal.
   - `deletion.md` "Purging": one sentence that a Delete forever of a
     note this device holds an unreadable row of is refused here
     first, linking the heading.
   - `notes-list.md` around line 833: the new refusal and its
     sentences; V7's correction.
   - ADR-0024: the revision below, `revised:` gains the date, and
     `binds:` gains `core/crates/keepclone-core/src/account/notes.rs`;
     then `cairn adr check`.
8. The Definition of done's checks; the result lists V1-V7 as taken or
   changed.

**ADR text, drafted for the executor — apply it, do not re-argue
it.** Dated the day it is applied; ADR-0024's `## Revisions`, in date
order as that file keeps them (oldest first, so last).

> **The freeze covers a Delete forever** (`B187`). §2 keeps every
> write of a held record off the account, because this device's state
> of it excludes the held row; a delete is the write that destroys
> most. A Delete forever of a note the quarantine holds a row of is
> refused on the device, before anything is written, and the person is
> told another device changed the note in a way this one cannot read
> yet; the trash's sweep leaves such a note alone for the same reason
> (`F126`). The server would refuse the purge anyway — the `DELETE`
> names only rows its device applied
> ([ADR-0013](0013-deletion-via-tombstone-and-purge.md), `B182`) — but
> the device would have dropped the note first, and the rows its fetch
> brings back are held again: the note would leave this device until
> an update, for a delete the account never took. Refusing here keeps
> it where the person saw it, as "What the user sees" asks. A row that
> arrives after the tap is the server's to refuse, and the note
> returns once its rows apply.

## Boundaries

- **The sweep and the window are B183's.** Do not touch
  `sweep_trash`, `sweep_window_days`, `trash_window_start`, the
  settings, the schedule, or where the sweep runs
  (`application/record.rs`). B183 rebases onto this task and keeps the
  gate.
- **B182's states are untouched**: `keepclone-sync` (`store.rs`,
  `pass.rs`, `apply.rs`, `fetch.rs`, `checked.rs`) is read, not
  changed. V5's case keeps B182's behaviour and gets no test.
- **Picture deletes are B206's**: `blobs.rs`, `queue_deletes_of_note`
  and `blob_deletes.waits_on` are not touched. This task writes
  nothing, so it queues no picture delete.
- **No `Card`, view or sync-screen change**; no marker on a trashed
  card; `confirm_delete_forever.dart`'s question is unchanged.
- **`NoteNotInTrash` keeps its meaning**, and Empty trash still passes
  over it in silence.
- **Labels' delete forever (`PurgeLabel`) and account-record deletes**
  (`account_records.rs` `delete_from_account`) are untouched.
- **ADR-0013 is not edited** (V6), so the sentence `RFC001` holds is not
  reached.
- **No backend change.** No `frontend/` edit.

## Definition of done

The product checks the paths imply (`doc/toolbox.md`), each from the
directory it names:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
#   twice, the md5 of every generated file compared (toolbox row)
#   and the "randomly pick one" row: keepclone-core's public surface
#   changes (DeletedForever)
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn adr check
```

A message change: it lands alone in the message slot — after `B114`
and `B124`, and before `B183`, which rebases onto it and regenerates.
No device step: a held row needs a second device writing under a newer
key epoch; the facade tests drive that, and the sentence is a widget
test.

Assumptions about the tree, to check before the first edit:

- `DeletedForever` is matched only in `application/notes.rs:139-150`
  (and re-exported in `lib.rs`).
- `CheckedWrite::is_quarantined` is the one quarantine read the core
  crate uses (`account/notes.rs` `sweep_trash`, `sweep_window_days`).
- `Failure` is matched in `mobile/lib` with a default arm everywhere
  (`trash_actions.dart`, `refusal_text.dart`), so the new variant
  breaks no exhaustive switch.
- `two_devices.rs` has `device_with_a_newer_epoch` and `pass`, as
  F126's quarantine tests use them.
- `B124` and `B114` are the message changes landing before this; if
  either has not landed, whichever lands second rebases and regenerates.

## Risks

- **A held row of another record kind** (settings, labels) never
  reaches this gate: it reads the note's own id. Correct, since only
  the note's rows can be its restore.
- **A key that never arrives** keeps the note in the trash past its
  days: the sweep skips it too. The sync screen already lists the
  held row and its cause; nothing is lost.
- **Regeneration noise**: a hand merge of generated files is never
  right; rebase and regenerate.
- **A wording the maintainer vetoes** is a sentence change in one file
  and its test (V4).
