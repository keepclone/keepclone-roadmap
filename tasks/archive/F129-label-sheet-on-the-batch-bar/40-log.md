# Log — F129

## Setup

Branch `feat/F129-label-sheet-on-the-batch-bar` cut at `43350c6` (main,
carrying F128's `LabelsCarried`, `CarriedLabel`, generated
`LabelCoverage`, and B051), per the lead — not from `main` by name,
since the worktree's `main` was stale. The plan's analysis was written
before B071, F119, B072/B073 landed; `notes_list_screen.dart` was read
as it is at `43350c6`. The plan's hunks (`_selectionBar`, a method
beside `_colourSelection`) still applied; `_run` was left unchanged and
the sheet got its own run beside it.

The lead's addition to the plan's Risks (the per-note read cost,
re-read per tap) is in `30-plan.md`.

## Baseline (43350c6, before the first edit)

```yaml
fvm dart format .:     0 changed (172 files)
fvm flutter analyze:   No issues found
fvm flutter test:      +1078, All tests passed
cairn arch check:      exit 0; 10 notices, all "no import goes through
                       any of its via" (unused), none under mobile/
```

## Plan corrections

- **The sheet's run does not go through `_run`.** `_run` narrows the
  selection and snackbars (both V4 rejects); the plan said "a run
  answering its outcome without narrowing the selection or _say". It is
  `_runForTheSheet`, the same pause/actOnEach/resume in a `finally`,
  answering `outcome.refused`. The injected type is `RunOverNotes`
  (`Future<Map<String, Failure>> Function(ids, act)`), declared in
  `label_sheet_actions.dart`, so `BatchOutcome` stays in `list`.
- **Create sentences are duplicated, not shared.** `labels_screen.dart`'s
  `_sentenceFor` is private and the Boundaries keep that file
  untouched, so `LabelSheetActions._createRefused` repeats its
  sentences (`labels.md` lists them once for both surfaces).
- **The in-use test gained a case-only collision.** With only
  `Straße`/`strasse`, the plan's mutation "a lowercase pre-check" does
  not go red: `'Straße'.toLowerCase()` is `straße`, not `strasse`. The
  test also types `work` beside `Work`; a lower-casing pre-check blocks
  that send, so the mutation is seen.
- **The core doc (`application-api.md`) was not touched**: it is under
  `core/`, outside this task.

## Load-bearing tests, each seen red

Every mutation was applied, the named test run alone, the red recorded
and the file restored (scratch script `F129-mutate.py`, not shipped).

| # | test (file: name) | mutation | red |
| --- | --- | --- | --- |
| M1 | core_client_test: which labels a set of notes carries is asked by their ids | `core_notes.dart` matches `Reply_Labels()` instead of `Reply_LabelsCarried` | CoreAnsweredOtherwise |
| M2a | notes_list_label_test: the bar offers Label, which asks LabelsCarried over exactly the selected notes | `onLabel: null` | no `Label` tooltip to tap |
| M2b | same | `noteIds: _view.cards.map((card) => card.id).toList()` | ids `[a, b, c]`, unexpected `b` |
| M3 | the rows are what LabelsCarried answered, in its order, and not the drawer's labels | `openLabelSheet` builds the rows from `core.labels()` | `Drawer only` drawn |
| M4 | All takes the label off every opened note, Some and None put it on every one | `removing = coverage != LabelCoverage.none` | no AddLabel for Home |
| M5 | a tap refused for every note leaves the mark the core answers and says so inside the sheet | `_tap` sets the row to `All` before sending; `_labelEach` skips the re-read | Ideas ticked (`true`, expected `false`) |
| M5b | label_sheet_test: a tapped row keeps its mark until the core answers | the same two edits | `true`, expected `false` |
| M6 | a tap refused for one of three shows Some, and the next tap still acts on all three | `_runForTheSheet` acts on `_selection.ids` and calls `holdOnly(refused)` | second tap sends only `b` |
| M7 | a tap is one run with the view paused, drained once | pause/resume dropped from `_runForTheSheet` | 3 ViewCount, expected 1 |
| M8 | a second tap while one is out sends nothing | `_busy = true` removed from `_send` | AddLabel ids `l-ideas, l-home, l-new` |
| M9 | typing narrows the rows to names containing it, case ignored, each keeping its mark, and offers to create it | the `contains` condition dropped | `Work` drawn |
| M10 | create sends the name as typed, puts the new label on every note, reads the marks again and clears the field | `create` re-reads without `_labelEach` | no AddLabel(`l-new`) |
| M11a | a name the core calls in use is sent anyway, said with what was typed, kept in the field, and nothing else is sent | `_create` returns when a listed name `toLowerCase() ==` the typed one | no CreateLabel (`Bad state: No element` on `.single`) |
| M11b | same | the in-use sentence renders `failure.name` | `"strasse" already exists` not found |
| M12 | an empty field offers no create and its submit sends nothing | the `typed.isEmpty` return dropped | `CreateLabel(name: )` sent |
| M13 | a read that fails on the bar's press opens no sheet and says so on the list | `openLabelSheet` catches the read and opens on `const []` | a BottomSheet found |
| M14 | no_secret_is_rendered_test: and a list whose writes were refused renders nothing either | `_createRefused`'s fallback renders `failure.toString()` | the poison in a Text |

M13's first attempt did not compile (a `final` local assigned in the
`catch`); the mutation was corrected to a non-final local and re-run.

## Review: fix first (the coordinator's verdict)

The code was right; one doc claim was false and four guards had no test
pinning them.

- **The selection claim was false.** `labels.md` and `notes-list.md`
  said the sheet neither narrows nor clears the selection. In a label's
  own view, taking that label off every note takes them out of the view,
  and `_redraw`'s `keepOnly` empties the selection while the sheet is
  still open. That behaviour is right (a note leaving the view leaves
  the selection); both pages now say so.
- **A second press on `Label` while the read was out opened a second
  sheet.** The screen now holds `_labelling` across `openLabelSheet`.
- The branch was rebased onto `b48d854` (B082, core only) and is still
  one commit.

New tests, each seen red (notes_list_label_test):

| # | test | mutation | red |
| --- | --- | --- | --- |
| R2a | a tap under a filter applies the row tapped, not the one at its place in the whole answer | `apply(_labels[_drawn.indexOf(label)])` | no AddLabel(`l-ideas`); Work (All) removed instead |
| R2b | after a refused tap the list is drawn again when the view changes | `_runForTheSheet` resumes only when nothing was refused | no ViewWindow after the ViewChanged |
| R2c | after a tap the core did not answer the list is drawn again when the view changes | resume moved out of the `finally` | no ViewWindow after the ViewChanged |
| R2d | the keyboard's submit while a tap is out sends nothing | `if (_busy) return;` dropped from `_send` | 2 CreateLabel, expected 1 |
| R3 | a second press on Label while the read is out opens one sheet | `if (_labelling) return;` dropped | 2 LabelsCarried, expected 1 |

The duplicated create sentences stay as they are (a tidy follow-up).
