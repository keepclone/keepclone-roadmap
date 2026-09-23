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
  `names_of` used to apply inline. An id counts only when it resolves to
  an Active entry. The result is a map keyed by the surviving id, so two
  ids that merged into one entry are one key. `names_of` takes that
  map's names, sorted, and the read takes its keys.
- `resolve_all(labels, ids)` resolves every id against one `Labels`
  snapshot. `Account::labels_snapshot` reads the settings and the labels
  record once. The projection's `resolve_carried`, the editor's
  `label_names` and the read all resolve through it. Before the review
  fix, each id cost two `resolve_label` calls, and each call re-read
  both records.
- B051's `Labels::carried_ids` goes the other direction: from a label to
  every id a note may carry for it. The read goes from a note to its
  labels, so it does not call `carried_ids`. Both go through
  `Labels::resolve`, and neither walks the alias chain on its own.
- The listing is `listed(entries)`, shared with `Labels`, over the same
  snapshot. The read keeps the entries that are not `trashed`, so the
  order is `Labels`' order by construction.
- The editor's `label_names` returns a `Result`, and `read_note` refuses
  when the labels record will not read, as a projection does. Before,
  that error was swallowed and the note came back with no chips.
  `a_note_read_is_refused_when_the_labels_record_will_not_read` in
  `tests/application_editor.rs` pins it. The fixture points the
  settings' `labels_record_id` at a note id, so the labels read meets
  `TypeMismatch`. The test is red when that site swallows the error
  with `label_names(..).unwrap_or_default()`: 33 passed, 1 failed.

## Load-bearing tests: seen red

Before the handler existed (the four types added, no dispatch arm),
every new `LabelsCarried` test in `tests/application.rs` failed with
`Refused { Internal { "LabelsCarried was dispatched to the wrong half" } }`.
Each mutation below was applied to the final code (the review fixes
included), run, and reverted.

| # | test | mutation | red |
| --- | --- | --- | --- |
| 1 | `a_label_both_notes_carry_is_all_one_carries_some_and_neither_none` | `coverage`: `all if all == carriers.len()` became `all if all > 0` (any for all) | red, with 3 others |
| 1 | same | `held_labels` reads every note the account lists instead of the named ones (the fixture has a third, unlabelled note) | red, and `no_named_note_answers_every_label_none` |
| 1 | same | `listed` sorts by id instead of `compare_names` (id order) | red, alone |
| 2 | `two_notes_carrying_the_two_ids_of_a_merged_label_carry_the_survivor` | the carriers take the note's raw ids instead of `active_carried`'s keys | red, alone |
| 4 | `a_trashed_label_is_not_listed_and_counts_toward_nothing` | the read's `.filter(\|label\| !label.trashed)` removed | red, alone |
| 5 | `a_named_note_this_device_does_not_hold_is_left_out_of_the_count` | the `NoSuchNote \| RecordDeleted` arm removed (refuses) | red, alone |
| 5 | same | that arm pushes an empty set (the note is counted as carrying nothing) | red, alone |
| 6 | every `LabelsCarried` test in `application.rs` | the dispatch arm removed | all 9 red, `Internal` |
| 7 | `a_note_carrying_both_ids_of_a_merged_label_draws_one_chip` | `active_carried` keyed by the carried id instead of the survivor | red, 3 of 3 runs, with `one_undo_puts_back_…` and test 2 |
| — | `a_note_in_the_trash_is_counted_like_any_other` | `held_labels` skips a note whose `Standing` has `trashed_at` | red, alone |

Claim 3 (`a_note_carrying_both_ids_of_a_merge_counts_once`, count ids,
not notes) was red under that mutation before the review rewrite. The
rewrite collects `active_carried` into a map keyed by the surviving id,
so a note has one key per label by construction, and "one carrier per
resolved id" is no longer a one-line change. Its guard is the key
mutation on row 7.

Claim 4 against the plan's mutation. The plan names "drop the `Active`
filter in the shared rule". That turns
`a_label_that_is_trashed_purged_or_unknown_contributes_no_chip` red and
leaves claim 4's test green. The read lists only untrashed labels, so a
trashed id in a note's set matches no row. The listing filter is the
one claim 4's test guards. The shared rule's filter is guarded by the
strip test.

Claim 6, the no-account half. `tests/session.rs`'s `account_commands()`
lists `LabelsCarried`, and both tests over it (`NoAccount`,
`AccountNotOpen`) passed from the first run. The session routes by
phase, not by variant.

`a_note_that_lost_a_merged_label_under_both_ids_reads_none` is the
assertion B051 left for this task. `asking_which_labels_notes_carry_writes_nothing_and_raises_no_event`
holds the "a read" criterion.

## Review items (accepted, closed before F129)

1. **Cost.** One labels snapshot per answer and one read per named note.
   The fixture: debug build, 300 notes each carrying 2 labels,
   `LabelsCarried` over all 300. It was timed next to `OpenView` over the
   same notes, which reads each note once too. Load average was 15, so
   absolute times swing about 2.5x; the ratio to the projection in the
   same run is the stable number.

   | code | LabelsCarried | OpenView, same run | Labels |
   | --- | --- | --- | --- |
   | before (the review's 1.91 s) | 1.98 s, 1.92 s, 2.11 s | 1.28 s, 1.77 s | 1.2 ms |
   | after | 0.61 s, 1.20 s, 0.53 s, 1.33 s | 1.20 s, 0.53 s, 1.34 s | 1.4 ms |

   After the fix, the read costs what opening a view over the same notes
   costs (within 1%). What is left is one document read per note, which
   only an index removes (T027). The timing test was a throwaway file
   and is not committed.
2. **Order fixture.** `labels_in_id_order` creates placeholder labels,
   sorts their ids and renames them, so the ids run against the name
   order (work < ideas < home by id). Red under id order by
   construction.
3. **A trashed note counts.** Pinned by
   `a_note_in_the_trash_is_counted_like_any_other`, with one sentence
   in `application-api.md` and in `held_labels`' doc.
4. **Docs and dedupe.** `resolve_each` is gone (`resolve_all` replaces
   it), and `contains_key` is gone. `a_note_carrying_both_ids_of_a_merged_label_draws_one_chip`
   is the direct strip test. The merge keeps the lowest id
   (`collapse_duplicate_names`), so the alias always sorts after the
   survivor. The test asserts that, so its fixture does not depend on
   chance.
5. `application-api.md`: the 129-character line is wrapped. The
   paragraph now also says what a read costs.

A mutation runner in the shared scratchpad was rewritten by another
session while this ran: it pointed at another worktree and never saved
this tree's files. One run applied a mutation here, and the restore then
wrote back pre-review copies. The review fixes were recovered from a
copy taken before the timing run, and checked by the gate and by every
mutation above. Later runs used a runner that restores from git.

## Rebases

- **7b8e129 (D018, B071).** No conflicts. B071 touched neither
  `label_sheet.dart`, its test, the core nor the bindings package.
- **870cd9f (B080).** One conflict in `tests/application.rs`: both
  imports (`Operation`, `LabelCoverage`) were kept, then B080's appended
  tests followed by this task's. `application-api.md` merged by itself.
- **628429a (T065, T066, B078).** No conflicts. B078's move tests and
  this task's are both in `tests/application.rs`. B078 changed two doc
  comments in `messages.rs` (`MoveNote`, `Failure::NoSuchNote`) without
  regenerating. The generator carried them into the Dart
  `messages.dart`, and that change is in this commit.
- **d9e1a58 (T070, B077).** No conflicts. B077's rank tests and this
  task's are both in `tests/application.rs`, and its `MoveNote` text and
  this task's section are both in `application-api.md`. B077 also added
  doc comments to `messages.rs` without regenerating. The regenerated
  Dart differs only in `///` lines and is in this commit.
- **8b7b5c6 (B086).** No conflicts. B086's tests in
  `application_sync.rs` and `application_view.rs` and its events
  paragraph in `application-api.md` sit beside this task's. No message
  changed, and the generator moved nothing.

## Gate, final

One commit, 43350c6, whose parent is 8b7b5c6.

```yaml
core:
  cargo fmt --check:                       clean
  cargo clippy --all-targets -D warnings:  clean
  cargo test:                              930 passed, 0 failed
generator:
  generate + collision check:              prints nothing
  second run:                              git status clean
mobile:
  packages/keepclone_core analyze:         No issues found
  fvm dart format .:                       0 changed
  fvm flutter analyze:                     No issues found
  fvm flutter test:                        1078 passed
grep lines:
  LabelsCarried in lib/src/rust:           3 files
  "^enum LabelCoverage":                   nothing
  "nothing the core|...":                  notes-list.md:475 only (the baseline hit)
```

The first `cargo clippy` after the vocabulary change failed in
`keepclone-flutter` on a non-exhaustive match over `Reply`. That was the
committed `frb_generated.rs` lagging behind the vocabulary, and the
generator closed it.
