# Plan — F129

## Analysis (main 2bf9507; F128 not yet landed)

```yaml
selection_app_bar.dart: onLabel nullable; null draws no control
notes_list_screen.dart:
  _selectionBar passes onLabel: null (506-509)
  _run (265): pause, actOnEach, resume in finally; not clean ->
    holdOnly(refused) + _say — a snackbar on the list's Scaffold,
    which a modal sheet covers
  _colourSelection (320): the modal-sheet precedent; each tap a _run
label_sheet.dart: List<Label> + Map<id, LabelCoverage> in, trashed
  dropped, ticks optimistically in its State, no create, title "Label"
core_notes.dart: add/remove/createLabel, labels; no read over a set
fake_core_client.dart: answers any command through `answering`
no_secret_is_rendered_test.dart: _walkTheBatchBar, bar + colour sheet
labels.md: create sentences; no name folded, trimmed or compared; the
  in-use sentence is the typed text, never the Failure's
```

**Rebase onto F128 before P1.** Once it lands the generated Dart has
`Command.labelsCarried(noteIds:)`, `Reply_LabelsCarried(:labels)`,
`CarriedLabel { id, name, coverage }` and `LabelCoverage.{all,some,
none}`, re-exported by `core_bindings.dart`; `label_sheet.dart` has lost
its enum; `notes-list.md` and `slices/list/list.md` say the core
answers the read and the wiring is F129's. Never hand-edit
`mobile/packages/keepclone_core/**`.

## SC — the sheet (veto the layout here)

```text
SC  the label sheet over three selected notes (modal bottom sheet)
 ┌──────────────────────────────────────────┐
 │  Label 3 notes                           │ "Label note" over one
 ├──────────────────────────────────────────┤
 │  [tag]  Work                        [✓]  │ All   tap -> RemoveLabel x3
 │  [tag]  Home                        [-]  │ Some  tap -> AddLabel x3
 │  [tag]  Ideas                       [ ]  │ None  tap -> AddLabel x3
 │   ...   scrolls; the reply's order       │
 ├──────────────────────────────────────────┤
 │  1 note could not be labelled. Try again.│ only after a refusal;
 ├──────────────────────────────────────────┤  the next tap clears it
 │  [+]    Create new label                 │ tap -> the field
 └──────────────────────────────────────────┘
 typing (the sheet rides the keyboard):
 │  [+]    [strasse__________________] [✓]  │ submit -> CreateLabel
 │  "strasse" already exists                │ in use: text kept
 no labels at all: "No labels yet" above the create row
 a tap: rows off -> paused run, one command per opened id -> resume
        -> LabelsCarried(opened ids) -> marks := reply -> rows on
```

## Implementation Strategy

A plain class, `label_sheet_actions.dart` in the list slice, holds what
a sheet does over a set of ids — read the marks, apply a label, create
one — each answering the sentence to show or none. The screen builds it
over the selected ids and a run that pauses its view; `showLabelSheet`
takes it and draws the latest reply, one notice line and the create
row, deciding nothing about labels. Sentences follow
`_sentenceForRefused` (`labelled` / `unlabelled`) and `labels.md`'s
create sentences. `F136` builds the same class over `[noteId]`.

Rejected: an optimistic tick; the drawer's `_labels` (misses a label
made elsewhere, filters trashed in Dart); a Dart "is this name taken"
check (`B076`'s trap); a snackbar for the sheet's refusals (under it).

## Files to Modify

```yaml
mobile/lib/core/core_notes.dart:            labelsCarried(noteIds)
mobile/lib/notes/list/label_sheet_actions.dart:  new; the class above
mobile/lib/notes/list/widgets/label_sheet.dart:  the actions object in;
  title, notice line, create row; no optimistic state
mobile/lib/notes/list/notes_list_screen.dart:  onLabel wired; a run
  answering its outcome without narrowing the selection or _say
mobile/doc/architecture/notes-list.md:  the label sheet's section (read
  on open, re-read per tap, ids at open, notice in the sheet, create
  as typed); the batch trap's prose if _run changes shape
mobile/doc/slices/list/list.md:             file map; "What is not here"
tests: core_client_test, label_sheet_test, notes_list_label_test (new,
  own fake), no_secret_is_rendered_test (_walkTheBatchBar)
```

## Task Checklist

- [ ] P0 Rebase onto F128 on main; baseline the gate, note the count
- [ ] P1 `labelsCarried` and its client test (seen red first)
- [ ] P2 the actions class over a fake: read, apply, create, sentences
- [ ] P3 the sheet: reply-driven rows, busy rows, notice, create row;
      its widget test moves to the new input
- [ ] P4 the screen: the bar wired, the read before opening, runs that
      neither narrow the selection nor snackbar; the screen tests
- [ ] P5 `_walkTheBatchBar` through the sheet; the docs; the gate, the
      grep lines, every mutation below repeated and seen red

## Load-bearing tests (each seen red first; the mutation to repeat)

The screen tests' fake records every command and answers
`LabelsCarried` from a scripted coverage that its writes change.

| claim | mutation |
| --- | --- |
| client: `labelsCarried` sends the ids, answers the reply's labels | match `Reply_Labels` |
| the bar offers Label while selecting; its press sends `LabelsCarried` with exactly the selected ids | `onLabel: null`; send `_labels`' ids |
| the rows are the reply's, in its order: one only `LabelsCarried` answers is drawn, one only `Labels` answers is not | build rows from `_labels` |
| All sends `RemoveLabel`, Some and None `AddLabel`, one per opened id | invert `Some` |
| a tap refused for all leaves the core's mark; the sheet says so | tick from the tap, skip the re-read |
| a tap refused for one of three shows Some; the next tap sends three | `holdRefused: true`, ids from `_selection` |
| a tap's run is paused: one ViewCount and one ViewWindow after it | drop the pause |
| a second tap while one is out sends nothing | drop the busy guard |
| create: `CreateLabel` as typed, `AddLabel(newId)` per note, then `LabelsCarried`; the field clears | skip the add |
| with `Straße` listed, `strasse` still sends `CreateLabel`; in use: `"strasse" already exists`, text kept, no `AddLabel` | a lowercase pre-check; render `failure.name` |
| an empty field sends nothing | send it |
| a failed read on the bar's press opens no sheet and says so | open on an empty reply |
| the walk renders nothing the core handed it, answered and refused | render `failure.name` |

## Boundaries

- `mobile/lib/notes/list/**`, `mobile/lib/core/core_notes.dart`, their
  tests, the no-secret walk, the two docs. Nothing in
  `mobile/lib/notes/editor/**` (the `#` picker is `B076`'s, the editor
  entry points `F136`'s), `mobile/lib/notes/labels/**`, `core/`,
  `mobile/packages/**`, `frontend/`.
- `test/support/fake_core_client.dart` unchanged: the scripted coverage
  lives in the new test file, as `F118`'s `_Keep` does.
- No label name folded, trimmed, compared or filtered; no filter field.
- Pin, colour, archive, trash and their narrowing stay as they are
  (`B057` owns the colour sheet's); `actOnEach` keeps its contract.

## Definition of done

```sh
cd mobile && fvm dart format .                # no changes
cd mobile && fvm flutter analyze              # no issues
cd mobile && fvm flutter test                 # all green, count > P0's
grep -n "onLabel: null" mobile/lib/notes/list/notes_list_screen.dart
                                              # nothing
grep -rn "toLowerCase" mobile/lib/notes/list  # nothing
grep -rln "labelsCarried" mobile/lib/notes/list   # label_sheet_actions.dart
```

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | a modal bottom sheet (F118's), the list visible under it | a pushed full screen, as Keep and the old client; F136 inherits either |
| V2 | re-read `LabelsCarried` after every tap and create | tick at once, correct on the read |
| V3 | Create for any non-empty name, as typed; `LabelNameInUse` is the labels screen's sentence | B076 shape A first (a message change); or attach the existing label (needs its id on the refusal) |
| V4 | the sheet acts on the ids it opened over; its runs never narrow the list's selection; refusals said inside the sheet | narrow as `_run` does and close the sheet |
| V5 | no filter field; the create row is a plain field | the old client's "Enter label name" filter — a Dart substring match, `B076`'s open question |
| V6 | read before opening; a failed read opens nothing | open with a trouble line and a retry |
| V7 | the create row pinned under the list, by the keyboard | at the top, as the old client |
| V8 | a failed re-read keeps the last marks and says so | close the sheet |
| V9 | the selection stays as it was when the sheet closes | clear it |

## Risks

- The field under the keyboard: `isScrollControlled` without the view
  insets hides it; the create test types into it on a small surface.
- A run outliving the sheet (closed mid-tap): its re-read lands only
  while the sheet is mounted.
- Seams: `B071` (ready) rewrites `build` and `_body` for a Trash
  destination with no selection, so no bar there; `F119` (review)
  moves `_MasonrySection` out and clears the selection on a drag. This
  task's hunks are `_selectionBar`, a method beside `_colourSelection`,
  and `_run`; all three edit `notes-list.md` — keep every section.
