# Result

## Commit

Committed on `fix/B161-drop-a-removed-notes-change-record` at f35f1335 (cut
from 0119513b), with the lead's permission:

```text
fix(sync): drop an open note's change record when sync removes the note

A pass step that left an open note unreadable (a purge, a fork reset
whose row would not read) ended the note's session in the account but
left the facade's view log and held carets for it until the shell's
close or the next Start. Nothing read them, but the record outlived
its session and the floor waited on that close to pass its views.

Each step now sweeps the facade after its refresh: every note whose
session the account no longer holds loses its view log, retired so no
view number repeats, and its carets, as a close drops them.

Closes B161
```

Under the lead's brief: no `roady task start` or `roady task review`
was run, and the store (this log and result) is left for the lead to
commit.

## Summary

- `Editors::forget(note_id)` is the facade half of a close: drop the
  note's carets (held, answered, newest held) and retire its log,
  which raises the floor. `close_note` now calls it.
- `Application::forget_ended_sessions` sweeps every note the facade
  holds a log or a caret for and calls `forget` on each one the
  account no longer holds open. `changed_notes` runs it after
  `forget_reset_views`, so every pass step, the exit flush and the
  transfer steps run it.
- Veto rows 1-7 followed as written: carets dropped too; one sweep, not
  a list from the account; floor raised through `retire`; a removed
  note's `ResolveCaret` answers `NoSuchAnchor`; the shell keeps its one
  `CloseNote` and only its two comments changed; one test path (the
  purge); no ADR edited.

Where to look: `core/crates/keepclone-core/src/application/editor.rs`
(`forget`, `note_ids`, `forget_ended_sessions`) and the one call in
`application.rs`.

## Acceptance Criteria

All tests below are in `core/crates/keepclone-core/tests/application_rows.rs`,
section "what the facade kept for an editor of the purged note". The
scenario (`editors_over_a_purge`): two notes open through the facade;
the first was read, edited (an answered caret) and read again, with a
caret held; the second was read with a caret held; another device has
purged the first; then one `SyncPass`.

"Without the sweep" below means the branch with only the
`forget_ended_sessions()` call in `changed_notes` left out. That tree
behaves as 0119513b does: the only other source change is `close_note`
calling `forget`, which runs the same four lines it ran before.

1. **After the pass, no view log and no caret for the removed note, and
   the floor past its views.**
   - `the_step_that_purges_an_open_note_drops_the_carets_held_in_it`:
     `carets_held()` goes from 3 to 1 (only the kept note's). Without
     the sweep: `left: 3, right: 1`.
   - `a_note_opened_after_the_purge_starts_past_the_purged_ones_views`:
     a note created and opened after the pass reads a view greater than
     the last view the purged note read. Without the sweep:
     `0 is not past 1`.
   - The log itself is not observable from outside the facade; the
     floor test shows it was retired, since `retire` is what raises the
     floor and removes the log in one step.

2. **Replies unchanged for read, edit, `OpenNote`, `CloseNote`.**
   - `an_editor_that_drew_the_purged_note_is_answered_as_if_it_drew_nothing`:
     after the pass a read and an edit (naming the view it last read)
     answer `NoteNotOpen`, `OpenNote` answers `NoSuchNote`, `CloseNote`
     answers `Done`. The same test pins the one changed reply (veto row
     4): `ResolveCaret` with the purged note's token answers
     `NoSuchAnchor`. Without the sweep it fails only there:
     `left: Refused { NoteNotOpen }`, `right: Refused { NoSuchAnchor
     { anchor_id: 2 } }`; the other four replies are the same on both.
   - The existing `an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused`
     passes unchanged.

3. **A note still held open keeps its view log, carets and views.**
   - `a_note_open_beside_the_purged_one_keeps_its_view_and_its_caret`:
     after the pass the kept note's caret resolves to `CaretAt { at: 2 }`
     and an edit naming the view it read before the pass is `Edited`.
   - Mutation, a sweep that forgets every note (holds-open check
     removed): fails with `NoSuchAnchor { anchor_id: 3 }` against
     `CaretAt { at: 2 }` (and the carets test fails, `left: 0`).
   - Mutation, a sweep that retires every note's log but keeps carets:
     fails with `ViewOutOfDate { view: 0, held: 2 }`, so the view half
     can fail on its own.
   - This test passes without the sweep too, as it should: it guards
     against sweeping too much, not too little.

4. **Docs.**
   - `core/doc/architecture/application-api.md`, under "A pass that
     changed no open note raises no `NoteChanged`": the step also drops
     the view log (views retired) and carets, `ResolveCaret` then
     answers `NoSuchAnchor`, and the shell's `CloseNote` finds nothing
     left. Also "An anchor never leaves the core": the step that ends
     the session drops the carets as `CloseNote` does.
   - `core/doc/architecture/sync.md`, "Each step ends in the open
     notes' refresh": "a tombstone drops it with its view log and
     carets".
   - `mobile/doc/architecture/editor.md`, the gone paragraph: the
     `CloseNote` is the screen's one close; the core already dropped
     the session, view log and anchors in the step.
   - `mobile/lib/notes/editor/open_note_editor.dart`, doc comment on
     `_gone`: the same claim. No Dart code change.
   - Reading: on the base, all four said the close drops the log, or
     said nothing about the log; `git diff 0119513b -- core/doc mobile`
     shows each change.

5. **Product checks** — see Tests.

## Changes

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  Editors::forget (carets + retire), Editors::note_ids, close_note
  through forget, Application::forget_ended_sessions; the module head
  and the Editors.logs doc say the step that ends a session drops them
core/crates/keepclone-core/src/application.rs:
  changed_notes calls forget_ended_sessions after forget_reset_views;
  its doc says so
core/crates/keepclone-core/tests/application_rows.rs:
  the scenario helper and four tests
core/doc/architecture/application-api.md, core/doc/architecture/sync.md,
mobile/doc/architecture/editor.md,
mobile/lib/notes/editor/open_note_editor.dart:
  docs as under criterion 4
```

## Tests

```yaml
cd core && cargo fmt --check:                     clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:             106 test binaries,
                                                  1868 passed, 0 failed,
                                                  60 ignored (#[ignore]
                                                  in the tree; this
                                                  change adds none)
cd mobile && fvm dart format .:                   261 files, 0 changed
cd mobile && fvm flutter analyze:                 No issues found
```

No device step: nothing the person sees changes (plan).

## Documentation

Updated: the four places under criterion 4 and the doc comments in
`editor.rs` and `application.rs`. Left alone: ADR-0043's list of when
kept changes are dropped (veto row 7), ADR-0013, ADR-0024.

## Follow-up

None.
