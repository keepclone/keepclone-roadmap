# B082 — result

## Commit

```text
fix(labels): keep a purged label off a note that an undo restores

Undoing a step made before a purge restored its label ids as Loro
recorded them: the label taken off an open note and then purged came
back on an undo, an add undone came back on a redo. Nothing was drawn,
but the id synced to every device and undid ADR-0018's strip.

After every undo or redo that changes an open note, the account strips
the carried ids whose entry or alias chain ends at a purge, outside
undo and in the same write. Keyed on the purge, not on resolving to
nothing, so a label this device has not pulled yet stays on the note.

Closes B082
```

## Summary

`Account::edit_note` reads the labels record before an `Undo` or `Redo`
(so a failed read refuses the press with the session unmoved), runs
it, and when it changed the note asks that record which of the note's
carried ids end at a purge (`Labels::purged_among`) and strips them
through `Session::strip_labels` — one commit outside undo — before the
one `write_note`. A step holding only purged ids is spent: it answers
`changed: true`, shows nothing, and the next undo reaches the step
below. The four "open to veto" defaults are implemented as written.

Where to look: `edit_note` / `strip_purged_labels` in
`account/notes.rs`, and `purged_among` / `ends_at_purge` in the
document crate's `account/labels.rs`.

## Changes

```yaml
core/crates/keepclone-document/src/account/labels.rs:
  Labels::purged_among   the ids among those given whose entry or alias
                         chain ends at Purged; unknown ids, chains that
                         leave what the record knows and loops are not
  chain_end              the one walk of an alias chain, purge included;
                         resolve and ends_at_purge both read it
  ends_at_purge          whether the chain stops at Purged (private)
core/crates/keepclone-document/tests/account_records.rs:
  purged_among over purged, trashed, an alias to each, unknown
core/crates/keepclone-core/src/account/notes.rs:
  edit_note              labels_snapshot before an Undo/Redo, strips
                         after one that changed the note, one write
  run_on_session         the stamped run, split out to keep it short
  strip_purged_labels    carried ids -> purged ones -> strip_labels
core/crates/keepclone-core/tests/application.rs:
  six tests and the stored_ids / undo / redo /
  an_open_note_and_a_label helpers
core/doc/architecture/document.md:
  own-write trap: undo across a purge, why keyed on purged, why read
  before the rewind; binds account/notes.rs and the document crate's
  account/labels.rs
core/doc/architecture/application-api.md:
  the purge paragraph: a step holding purged ids is spent
```

## Tests

```text
cargo fmt --check                          clean
cargo clippy --all-targets -- -D warnings  clean
cargo test                                 every suite ok, 0 failed
git status --porcelain core/bindings/flutter mobile/packages   nothing
```

Load-bearing tests, each seen red under the plan's mutation (40-log.md
has the exact edits):

- `undoing_a_removal_after_a_purge_puts_no_id_of_the_label_back` —
  strip dropped
- `undoing_a_removal_after_a_purge_pulled_from_elsewhere_puts_no_id_back`
  — strip dropped
- `redoing_an_add_after_a_purge_puts_no_id_of_the_label_back` — strip
  on Undo only
- `the_undo_after_a_spent_one_reaches_the_edit_before_it_and_no_id` —
  strip committed inside undo
- `one_undo_puts_back_a_merged_label_an_open_note_lost_and_one_redo`
  (B080's) — strip every carried id
- `an_id_the_labels_record_does_not_know_comes_back_with_its_undo` —
  keyed on `resolve(..).is_none()`
- `a_trashed_label_taken_off_comes_back_with_its_undo_and_its_restore`
  and `only_ids_whose_chain_ends_at_a_purge_are_purged_among_those_asked`
  — a chain ending at Trashed counts as purged

Not pinned: a labels read failing before the rewind. No test double
can fail it; `Account` holds a concrete SQLite `Storage`.

The redo test redoes an undone add rather than the undone removal: that
redo only re-deletes and cannot fail (log, plan corrected). No binding
changed; no Flutter gate.

## Documentation

`document.md`'s own-write trap and `application-api.md`'s purge
paragraph say what an undo across a purge does. ADR-0018 and ADR-0039
are unchanged: this implements them.

## Follow-up

- **An alias can stay live under a purged label's name when the purge
  is made before the merge reached the purging device.** Seen while the
  pulled-purge test raced the merge: the laptop read the survivor
  `Purged` and the alias `Active { name: "work" }`. Not assessed beyond
  the test; may be what ADR-0018's concurrent-merge case accepts.
- Plan Risks stand: no strip on import, so an id put onto a note
  concurrently with its purge is not taken off.
