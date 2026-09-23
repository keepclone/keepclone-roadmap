# Result — F128

## Commit

On `feat/F128-a-cards-label-ids`, one commit, `a416a0b`, on `870cd9f`:

```text
feat(labels): say which labels a selection carries, all, some or none

The label sheet over a selection ticks, dashes or empties a row per
label, and no answer from the core said which notes carry a label by
id: cards and notes carry names. Matching those against Labels in Dart
is the comparison ADR-0038 leaves to the core, and it parts from the
alias chain exactly at a merged label.

LabelsCarried { note_ids } lists every active label in Labels' order
with its coverage, counted in notes through the rule the card's strip
draws by, factored so both call one function. A note the device does
not hold is not counted. It is a read: nothing written, no event. The
bindings are regenerated and the shell's hand-written LabelCoverage
gives way to the generated one.

Closes F128
```

## Summary

The core answers the label sheet in one read (option C, V1-V8 as
written). `Command::LabelsCarried { note_ids }` returns
`Reply::LabelsCarried { labels: Vec<CarriedLabel { id, name, coverage }> }`
with `LabelCoverage { All, Some, None }`. It lists every active label in
`Labels`' order. The count is in notes, using the rule the card's label
strip uses: an id counts when it resolves to an active label, and the
two ids of a merged label count once. A named note the device does not
hold is skipped, a note named twice counts once, and an empty set
answers every label `None`. It writes nothing and raises no event. It is
routed like `Labels` in every phase.

Where to look: `active_carried` and `resolve_each` in `application.rs`
(the rule, shared), and `carried_by_each` and `coverage` in
`application/labels.rs` (the read).

## Changes

```yaml
core:
  application/messages.rs:   Command::LabelsCarried, Reply::LabelsCarried,
                             CarriedLabel, LabelCoverage — documented
  application.rs:            dispatch arm; active_carried (the rule
                             names_of applied, factored) and resolve_each
                             (the editor's per-note resolve, moved);
                             re-exports the two types
  application/editor.rs:     label_names calls resolve_each
  application/labels.rs:     labels() over listed_labels(); the read
                             labels_carried / carried_marks /
                             carried_by_each; coverage()
  tests/application.rs:      8 tests (7 claims, the B051 assertion, the
                             read writes nothing and raises no event)
  tests/session.rs:          account_commands() lists LabelsCarried
bindings:
  core/bindings/flutter/src/third_party/.../application/messages.rs:
                             #[frb(non_opaque)] stub for LabelCoverage
                             (hand-written; the plan's list missed it)
  core/bindings/flutter/src/frb_generated.rs,
  mobile/packages/keepclone_core/lib/src/rust/**:  regenerated only
mobile:
  lib/notes/list/widgets/label_sheet.dart:  hand-written enum removed;
                             the doc names LabelsCarried as the source
docs:
  core/doc/architecture/application-api.md: vocabulary line, the labels
                             table row, "Which labels a selection carries
                             is answered, not compared" (and why it is
                             not T061's batch); B068's and F125's entries
                             kept
  mobile/doc/architecture/notes-list.md:    "The label sheet's marks are
                             the core's answer"; wiring is F129's
  mobile/doc/slices/list/list.md:           the same, one sentence
```

## Tests

```yaml
cd core && cargo fmt --check:                         clean
cd core && cargo clippy --all-targets -D warnings:    clean
cd core && cargo test:                                907 passed, 0 failed
generate:                                             only generated files moved
collision check:                                      prints nothing
second generate:                                      nothing moved
packages/keepclone_core fvm flutter analyze:          No issues found
cd mobile && fvm dart format .:                       0 changed
cd mobile && fvm flutter analyze:                     No issues found
cd mobile && fvm flutter test:                        1070 passed
grep LabelsCarried lib/src/rust:                      3 files
grep "^enum LabelCoverage" label_sheet.dart:          nothing
grep "nothing the core|nothing to seed it from":      notes-list.md:474 only,
                                                      a baseline hit not this task's
```

Every load-bearing test was seen red, and 40-log.md names each mutation.
Two differences from the plan's table:

- The plan's mutation for claim 4, dropping the Active filter in the
  shared rule, turns the existing strip test red and not claim 4's.
  Claim 4's own red comes from the read's `!trashed` listing filter.
- Claim 6's no-account half passed from the start, because the session
  routes by phase.

Nothing was checked on a device: the sheet is not wired.

## Documentation

Updated: the three pages listed above. Left alone:
`notes-list.md:474`, a sentence about batch refusals that the gate's
grep also matches; `bindings.md`, whose traps already describe the stub
file and the serial merge point.

## Follow-up

- F129 adds the `CoreClient` method and wires the sheet (V7).
- T061 should reuse the `note_ids: Vec<String>` spelling for a write
  over a set.
