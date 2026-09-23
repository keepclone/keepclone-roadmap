# Log — F128

## Baseline, before the first edit

Branch `feat/F128-a-cards-label-ids` cut at `e9f2ba1` (main after B068,
F125, B051, F121, F119, B072, B073).

```yaml
core:
  cargo fmt --check:                       clean
  cargo clippy --all-targets -D warnings:  clean
  cargo test:                              74 binaries, 891 passed, 0 failed
mobile:
  fvm flutter analyze:                     No issues found
  fvm flutter test:                        1061 passed
grep lines:
  LabelsCarried in lib/src/rust:           0 files
  "^enum LabelCoverage" in label_sheet:    line 6
  "nothing the core|nothing to seed it from" in mobile/doc:
    slices/list/list.md:82, architecture/notes-list.md:492 and :497 —
    the passages this task rewrites — and architecture/notes-list.md:474
```

`notes-list.md:474` ("`SignedOut` and `AccountFull` get their own
sentence; nothing the core answered is rendered") is about the batch
bar's refusals and is not this task's. The gate line expects nothing
and could not read nothing on this tree; it is judged against the
baseline: the three hits this task owns are gone, :474 stays.

## Plan corrected: the vocabulary's attribute stub

The Files to Modify list missed
`core/bindings/flutter/src/third_party/keepclone_core/application/messages.rs`.
Every enum `messages.rs` declares needs a `#[frb(non_opaque)]` stub
there. Without it the generator still wrote a plain Dart
`enum LabelCoverage`, and the mobile analyzer and tests passed, but the
binding's `every_enum_the_vocabulary_declares_has_a_stub_beside_the_binding`
failed: "these enums cross as opaque handles ... ["LabelCoverage"]". The
stub was added at the end, where the declaration order puts it. The
generator was rerun: none of the generated files changed (an enum
without data crosses the same way), and a second run changed nothing
either. `api.rs` still gains no line.

## Where the rule is shared

- `active_carried(carried, resolved)` in `application.rs` is the rule
  `names_of` applied inline: an id counts only when it resolves to an
  Active entry, and ids that merged into one entry count once, keyed by
  the surviving id. `names_of` is now that map's names, sorted. The read
  takes its keys.
- `resolve_each(carried)` is the per-note resolve loop the editor's
  `label_names` had inline. It moved to `application.rs` so the editor
  and the read call one function. The projection keeps its batched
  `resolve_carried`.
- B051's `Labels::carried_ids` goes the other direction: from a label to
  every id a note may carry for it. The read goes from a note to its
  labels, so it does not call `carried_ids`. Both go through
  `Labels::resolve`, and neither walks the alias chain on its own.
- The listing is `labels()`'s own: `listed_labels()` was factored out of
  it and the read keeps the entries that are not `trashed`. So the order
  is `Labels`' order by construction.

## Load-bearing tests: seen red

Before the handler existed (the four types added, no dispatch arm),
all eight new tests in `tests/application.rs` failed with
`Refused { Internal { "LabelsCarried was dispatched to the wrong half" } }`.
Each mutation below was applied to the finished code, run, and reverted.

| # | test | mutation | red |
| --- | --- | --- | --- |
| 1 | `a_label_both_notes_carry_is_all_one_carries_some_and_neither_none` | `coverage`: `all if all == carriers.len()` became `all if all > 0` (any for all) | red, with 2 others |
| 1 | same | `carried_by_each` counts every note the account lists instead of the named ones (the fixture has a third, unlabelled note) | red, and `no_named_note_answers_every_label_none` |
| 2 | `two_notes_carrying_the_two_ids_of_a_merged_label_carry_the_survivor` | `carried_by_each` pushes the note's raw ids instead of the active surviving ones | red, alone |
| 3 | `a_note_carrying_both_ids_of_a_merge_counts_once` | `carried_by_each` pushes one carrier per resolved id instead of one per note (count ids) | red, with 2 others |
| 4 | `a_trashed_label_is_not_listed_and_counts_toward_nothing` | the read's `.filter(\|label\| !label.trashed)` removed | red, alone |
| 5 | `a_named_note_this_device_does_not_hold_is_left_out_of_the_count` | the `NoSuchNote \| RecordDeleted => continue` arm removed (refuses) | red, alone |
| 5 | same | that arm pushes an empty set before continuing (the note is counted as carrying nothing) | red, alone |
| 6 | every new test in `application.rs` | the dispatch arm `Command::LabelsCarried { .. }` removed | all 8 red, `Internal` |
| 7 | `one_undo_puts_back_a_merged_label_an_open_note_lost_and_one_redo` (existing strip test) | `active_carried` keyed by the carried id instead of the survivor (`let into = id;`) | red, with test 2's |

Claim 4 against the plan's mutation. The plan names "drop the `Active`
filter in the shared rule". Applied (`LabelEntry::Active { name } |
LabelEntry::Trashed { name }` in `active_carried`), it turns
`a_label_that_is_trashed_purged_or_unknown_contributes_no_chip` red and
leaves claim 4's test green. The read lists only untrashed labels, so a
trashed id in a note's set matches no row. The listing filter is the
one claim 4's test guards. The shared rule's filter is guarded by the
strip test.

Claim 6, the no-account half. `tests/session.rs`'s `account_commands()`
lists `LabelsCarried`, and the two tests over it (`NoAccount` with no
account, `AccountNotOpen` when enrolled) passed from the first run. The
session routes by phase, not by variant, so no edit could have turned
them red short of breaking the routing for every command. The
open-account half of the claim is the `Internal` red above.

`a_note_that_lost_a_merged_label_under_both_ids_reads_none` is the
assertion B051 left for this task. After `RemoveLabel` by the survivor
on a note carrying both ids, the note reads `None`. It was red at the
no-handler step, and green once the read existed.

`asking_which_labels_notes_carry_writes_nothing_and_raises_no_event`
holds the "a read" criterion: with a view open, the reply raises no
event and the note's label set is unchanged.

## Gate, after the change

```yaml
core:
  cargo fmt --check:                       clean
  cargo clippy --all-targets -D warnings:  clean
  cargo test:                              74 binaries, 899 passed, 0 failed
generator:
  generate:                                wrote only frb_generated.rs and lib/src/rust/**
  collision check:                         prints nothing
  second run:                              no file moved (status and diff equal before and after)
mobile:
  packages/keepclone_core fvm flutter analyze:  No issues found
  fvm dart format .:                       0 changed
  fvm flutter analyze:                     No issues found
  fvm flutter test:                        1061 passed
grep lines:
  LabelsCarried in lib/src/rust:           3 files
  "^enum LabelCoverage" in label_sheet:    nothing
  "nothing the core|nothing to seed it from": notes-list.md:474 only (baseline, not this task's)
```

The first `cargo clippy` after the vocabulary change failed in
`keepclone-flutter` on a non-exhaustive match over `Reply`. That was the
committed `frb_generated.rs` lagging behind the vocabulary, and the
generator closed it.

## Rebased onto 7b8e129, then 870cd9f

The coordinator asked for two rebases before review.

- **7b8e129 (D018, B071).** No conflicts. The B071 edits to
  `notes-list.md` and `list.md` merged beside this task's passages. B071
  touched neither `label_sheet.dart`, its test, the core nor the
  bindings package, so the seam is as it was.
- **870cd9f (B080).** One conflict, in `tests/application.rs`, in two
  hunks:
  - The import list: B080 added `Operation` and this task added
    `LabelCoverage`. Both are kept.
  - The appended tests: B080's block comes first, then this task's. Both
    are kept whole.
  - `application-api.md` merged by itself. B080's `Session::strip_labels`
    paragraph and this task's section are both there.

Gate on the result: one commit, a416a0b, whose parent is 870cd9f.

```yaml
core:
  cargo fmt --check:                       clean
  cargo clippy --all-targets -D warnings:  clean
  cargo test:                              74 binaries, 907 passed, 0 failed
generator:
  generate + collision check:              prints nothing; git status clean after
mobile:
  packages/keepclone_core analyze:         No issues found
  fvm dart format .:                       0 changed
  fvm flutter analyze:                     No issues found
  fvm flutter test:                        1070 passed
grep lines:
  LabelsCarried in lib/src/rust:           3 files
  "^enum LabelCoverage":                   nothing
  "nothing the core|...":                  notes-list.md:475 only (the baseline hit, moved one line)
```
