# Log — B051

Branch `fix/B051-removing-a-merged-label`, cut from d9e5509 (main by
sha, the lead's instruction; the worktree's own main was stale).

## Baseline, before any edit

```yaml
cargo fmt --check:                      clean
cargo clippy --all-targets -D warnings: clean
generated-files diff-stat from d9e5509: prints nothing
cargo test:                             green (exit 0)
```

## Red first

The reproduction, on d9e5509's code with only the tests added: three
tests fail, each with the alias id still in the note's own set
("the note still carries {<alias id>}"). The bug was real as described.

Every load-bearing test, with the mutation that turned it red (each
applied alone to the finished change, run, and reverted with git):

| test | mutation | red with it |
| --- | --- | --- |
| `a_label_taken_off_a_note_carrying_it_under_an_alias_stays_off` | M1: remove only the id given (d9e5509's code) | the three merged-id tests |
| `a_note_carrying_both_ids_of_a_merged_label_loses_both` | M2: in `each`, break after the first id that changed the note | it, and the open-note test |
| `a_merged_label_comes_off_a_note_an_editor_holds_open` | M3: in `set_note_label`, clear the resolved set when `holds_note_open` (the session gets the given id only) | it alone |
| `a_merged_label_taken_off_by_its_alias_comes_off` | M4: the removal set is `{resolve_label(id).0}` only (the id given when it resolves to nothing) | it, and the three merged-id tests |
| `a_label_id_the_account_does_not_know_still_comes_off` | M5: drop `ids.insert(label_id)` | it alone |
| `adding_a_merged_label_by_its_alias_writes_the_alias_alone` | M6: `AddLabel` writes `resolve_label(id)`'s survivor | it alone |
| purge's `a_purged_label_resolves_to_none_and_names_every_id_notes_carry` (document crate, existing) | M7: `carried_ids` keeps only the target itself (`&& *other == target`) | it, and the three merged-id tests in keepclone-core: one set, shared |

The last three and the alias-removal test pass on d9e5509's code by
design: they pin what the change must not break or must keep doing,
so their red comes from the mutation alone.

## Hand-off

Committed on the branch as one commit on d9e5509, at the lead's
instruction (the skill's default is to propose only). The status stays
`in-progress`: the lead, not this session, runs the review transition.

Rebased onto 72033c8 (B068 landed) at the lead's request: no
conflict; B068's refusal in `application/notes.rs` reads the note and
never reaches `NoteWrite`; the gate reran green after touching the
sources, and the generated-files diff-stat taken against 72033c8
prints nothing.

## Choices inside the plan

- The factored method is `Labels::carried_ids` — purge's own doc
  already named the set "every id a note may carry"; purge calls it on
  the resolved target.
- `NoteWrite::Label { id, carried }` split into `AddLabel { id }` and
  `RemoveLabels { ids }`: the two do not share a shape (one id as
  given against a set), and a bool selecting between them would hide
  that. A small `each` runs a removal per id and folds `changed`, for
  both the session and the stored branch.
- The trap binds `account/labels.rs` as well as `account/notes.rs`:
  `carried_label_ids` lives there and is the half a reader of the
  account's label reads would change.
