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
| `a_note_carrying_both_ids_of_a_merged_label_loses_both` | M2: in the per-id loop (first `each` in account/notes.rs, after review `editor::remove_labels`), break after the first id that changed the note | it and the open-note test; rerun at the loop's final home: those two plus the three review tests below |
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

## Review: fix first, small

The review's five points, as the lead relayed them, and what was done:

1. **V5 flipped** (the reviewer's call): the removals through an open
   session are one undo group. `Session::remove_labels` opens it with
   `begin_undo_group` around `editor::remove_labels` inside `run`, the
   way `type_in` groups typing. One undo brings the label back under
   every id; one redo takes it off again. `purge_label`'s open-session
   loop is left one `remove_label` per id: out of B051's scope.
2. The "two undo steps" sentence in `application-api.md` says what the
   group does; `document.md`'s set-operation table gains the
   `remove_labels` row.
3. V3 pinned: a trashed, unpurged label comes off under both ids.
4. Removing by the alias from a note carrying both ids takes both off.
5. The per-id loop is shared: `editor::remove_labels` in the document
   crate replaces both `each` (account/notes.rs) and purge's `strip`
   (account/labels.rs); the stored branches call it directly. Purge's
   stored-note behaviour is unchanged: one commit per id, `changed`
   folded.

| test | mutation | red with it |
| --- | --- | --- |
| `one_undo_puts_back_a_merged_label_an_open_note_lost_and_one_redo` | M10: drop the `begin_undo_group`/`end_undo_group` pair in `Session::remove_labels` | it alone: after one undo, `can_undo: true` |
| `a_merged_label_in_the_trash_comes_off_under_both_ids` | M8: `carried_label_ids` answers empty unless the label resolves `Active` | it alone |
| `a_merged_label_taken_off_by_its_alias_takes_both_ids_off` | M9: `carried_ids` takes `id` itself as the target, unresolved | it alone |

The undo test asserts the one-press shape both ways; under M10 it fails
at the undo half, since a per-id redo is also one press there.

**The shared target served crypto test binaries built in another
worktree.** After the squash, `cargo test` failed in seven
keepclone-crypto binaries, every one reading its vectors from
`.claude/worktrees/agent-ad6ebb50c512547b4/core/...`, a path that is
gone. `CARGO_MANIFEST_DIR` is compiled in, and cargo reused those
binaries because nothing in crypto changed here. Touching the crypto
sources forced a rebuild from this tree, and the suite went green.
Nothing in this change reaches keepclone-crypto.

## Delta review: accept, three low items

1. `document.md`'s "One operation, one commit, one undo step" names
   `remove_labels` as an exception, a commit per id held in one undo
   group through a session, so the rule and the table row agree.
2. `removing_labels_a_note_does_not_carry_writes_nothing`
   (keepclone-document, `tests/operations.rs`): `editor::remove_labels`
   over ids the note lacks is unchanged, and through a session it
   leaves no undo step.
3. `purging_a_merged_label_takes_its_alias_off_a_stored_note`
   (keepclone-core, `tests/account_sync.rs`): a stored note carrying the
   label only under its alias loses it to a purge of the survivor.

| test | mutation | red with it |
| --- | --- | --- |
| `removing_labels_a_note_does_not_carry_writes_nothing` | A: `editor::remove_labels` answers `Edit::changed()` whatever happened | it alone |
| the same | A': it removes and commits each id with no membership check | it alone |
| `purging_a_merged_label_takes_its_alias_off_a_stored_note` | `editor::remove_labels` stops after the first id, changed or not (`break` at the loop's end) | it, and seven application tests |

**Purge leaving an uncarrying note out of its write can't be seen, so
there is no test for that half of item 2.** A test that counted the
server's rows for a bystander note across a purge and a pass stayed
green under A and under A'. The engine drops a write that changed
nothing: `merge_edit` returns early when the import did not apply
(keepclone-sync `engine.rs`), so neither the server log, the stored
row, nor anything the account answers differs. What remains is a
decode the engine's `documents_decoded` counts, which the account does
not expose. Widening the facade for one test was out of scope, and a
test that cannot fail was dropped rather than kept. The
document-crate test pins the `changed` answer purge's filter reads.

The break-on-changed variant of the stop-early mutation (M2) leaves
the alias-only purge test green: that note's one carried id is the
second in the set, and it still comes off. Only stopping after the
first id, changed or not, strands it.

## Choices inside the plan

- The factored method is `Labels::carried_ids` — purge's own doc
  already named the set "every id a note may carry"; purge calls it on
  the resolved target.
- `NoteWrite::Label { id, carried }` split into `AddLabel { id }` and
  `RemoveLabels { ids }`: the two do not share a shape (one id as
  given against a set), and a bool selecting between them would hide
  that. The per-id loop is `editor::remove_labels` (see the review
  section).
- The trap binds `account/labels.rs` as well as `account/notes.rs`:
  `carried_label_ids` lives there and is the half a reader of the
  account's label reads would change.
