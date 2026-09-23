# Plan — F129

## Analysis (main 2bf9507, line numbers refreshed at 870cd9f; F128 not yet landed)

```yaml
selection_app_bar.dart: onLabel nullable; null draws no control
notes_list_screen.dart:
  _selectionBar passes onLabel: null (618)
  _run (340): pause, actOnEach, resume in finally; not clean ->
    holdOnly(refused) + _say — a snackbar on the list's Scaffold,
    which a modal sheet covers
  _colourSelection (395): the modal-sheet precedent; each tap a _run
label_sheet.dart: List<Label> + Map<id, LabelCoverage> in, trashed
  dropped, ticks optimistically in its State, no create, title "Label"
core_notes.dart: add/remove/createLabel, labels; no read over a set
fake_core_client.dart: answers any command through `answering`
no_secret_is_rendered_test.dart: _walkTheBatchBar, bar + colour sheet
labels.md: create sentences; no name folded, trimmed or compared; the
  in-use sentence is the typed text, never the Failure's
slices: list -> labels via labels_screen.dart only; labels -> core;
  editor -> core. No editor -> list edge, and arch check reports
  undeclared imports, not cycles (F136's plan, Placement)
old client labels_screen.dart 318-338: "Enter label name" filter in
  the app bar, not autofocused, rows = LabelIndex.matching(_filter)
  (case and accents folded); 353-357 Create "<name>" under it
inline_label_picker.dart _matches: toLowerCase().contains — the
  shell's display filter already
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
 │  [Enter label name__________________]    │ the one field; not
 ├──────────────────────────────────────────┤  autofocused
 │  [tag]  Work                        [✓]  │ All   tap -> RemoveLabel x3
 │  [tag]  Home                        [-]  │ Some  tap -> AddLabel x3
 │  [tag]  Ideas                       [ ]  │ None  tap -> AddLabel x3
 │   ...   scrolls; the reply's order       │
 ├──────────────────────────────────────────┤
 │  1 note could not be labelled. Try again.│ only after a refusal;
 └──────────────────────────────────────────┘  the next tap clears it
 typing "ho" (the sheet rides the keyboard):
 │  [ho________________________________]    │ rows: name contains
 ├──────────────────────────────────────────┤  "ho", case ignored
 │  [+]    Create "ho"                      │ tap/submit -> CreateLabel
 │  [tag]  Home                        [-]  │ mark as the reply said;
 │                                          │  Work, Ideas not drawn
 typing "strasse" with Straße listed:
 │  [+]    Create "strasse"                 │ offered anyway (V3)
 │  "strasse" already exists                │ in use: text kept
 no labels at all: "No labels yet" under the field
 a tap: rows off -> paused run, one command per opened id -> resume
        -> LabelsCarried(opened ids) -> marks := reply -> rows on;
        the filter text stays
```

## Implementation Strategy

Everything the sheet is lives in the `labels` slice, which reaches only
`core`: `F136` opens it from the editor, and an editor -> list edge
would be a cycle `arch check` cannot see (F136's plan, Placement).

A plain class, `labels/label_sheet_actions.dart`, holds what a sheet
does over a set of ids — read the marks, apply a label, create one —
each answering the sentence to show or none. It takes a `CoreClient`
for the read and the create, and the per-note writes as an injected
run (a function type declared there), so no list type enters `labels`.
`labels/open_label_sheet.dart` is the read-then-open both callers
call (the old client's `openLabelSelection`): read `LabelsCarried`,
answer the failure to say, or show `labels/widgets/label_sheet.dart`,
which draws the latest reply, the filter field, one notice line and
the create row, deciding nothing about labels. The filter is
`name.toLowerCase().contains(typed.toLowerCase())` over the reply's
entries, the `#` picker's; it only hides rows. Sentences follow
`_sentenceForRefused` (`labelled` / `unlabelled`) and `labels.md`'s
create sentences.

The list calls the open function over its own `widget.core` — not a
wrapped client — and a run that pauses its view. `F136` calls it over
the editor's `widget.core` and `[noteId]`, so each write raises a
`NoteChanged` the editor did not send and its chips re-read.

Rejected: an optimistic tick; the drawer's `_labels` (misses a label
made elsewhere, filters trashed in Dart); a Dart "is this name taken"
check (`B076`'s trap); the old client's accent fold in the filter (a
second fold in Dart, beside `name_order`'s); a snackbar for the
sheet's refusals (under it); building in `list` and moving in `F136`.

## Files to Modify

```yaml
mobile/lib/core/core_notes.dart:            labelsCarried(noteIds)
mobile/lib/notes/labels/label_sheet_actions.dart:  new; the class above
mobile/lib/notes/labels/open_label_sheet.dart:     new; read, then open
mobile/lib/notes/labels/widgets/label_sheet.dart:  moved from
  list/widgets/ (git mv); the actions object in; title, filter field,
  notice line, create row; no optimistic state
mobile/lib/notes/list/notes_list_screen.dart:  onLabel wired through
  openLabelSheet over widget.core; a run answering its outcome
  without narrowing the selection or _say
mobile/doc/architecture/labels.md:  the label sheet's section (read on
  open, re-read per tap, ids at open, notice in the sheet, the filter
  a display match and not a fold, create as typed)
mobile/doc/architecture/notes-list.md:  "The label sheet has nothing
  to seed it from" replaced by the bar opening it and the paused run;
  the batch trap's prose if _run changes shape
mobile/doc/slices/labels/labels.md:  title and file map gain the sheet,
  its actions and the open; "What is not here" loses the list's
  sheet; "The one edge" names both ports the list reaches
mobile/doc/slices/labels/meta.yml:  title gains the sheet; core stays
  the one edge
mobile/doc/slices/list/meta.yml:  the labels edge's via gains
  open_label_sheet.dart; no new edge
mobile/doc/slices/list/list.md:  file map loses label_sheet.dart;
  "What is not here"
tests: core_client_test; test/notes/labels/label_sheet_test (moved)
  and label_sheet_actions_test (new); test/notes/list/
  notes_list_label_test (new, own fake); no_secret_is_rendered_test
  (_walkTheBatchBar)
```

## Task Checklist

- [ ] P0 Rebase onto F128 on main; baseline the gate, note the count
- [ ] P1 `labelsCarried` and its client test (seen red first)
- [ ] P2 in `labels`: the actions class over a fake (read, apply,
      create, sentences) and the open function; registry and slice
      pages, `cairn arch check` as P0's
- [ ] P3 the sheet moved into `labels`: reply-driven rows, the filter
      field, busy rows, notice, create row; its widget test moves with
      it to the new input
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
| typing "ho" over Home (Some) and Work (All) draws Home and not Work, Home still Some; the create row offers `Create "ho"`; clearing the field draws Work again with its mark | filter dropped (Work drawn) |
| create: `CreateLabel` as typed, `AddLabel(newId)` per note, then `LabelsCarried`; the field clears | skip the add |
| with `Straße` listed, `strasse` still sends `CreateLabel`; in use: `"strasse" already exists`, text kept, no `AddLabel` | a lowercase pre-check; render `failure.name` |
| an empty field offers no create row and its submit sends nothing | send it |
| a failed read on the bar's press opens no sheet and says so | open on an empty reply |
| the walk renders nothing the core handed it, answered and refused | render `failure.name` |

## Boundaries

- `mobile/lib/notes/list/**`, `mobile/lib/core/core_notes.dart`, the
  three new or moved files in `mobile/lib/notes/labels/`, their tests,
  the no-secret walk, the docs and registry files listed above.
  `labels_screen.dart` and `labels/widgets/label_rows.dart` untouched.
  Nothing in `mobile/lib/notes/editor/**` (the `#` picker is `B076`'s,
  the editor entry points and its edge to `labels` `F136`'s), `core/`,
  `mobile/packages/**`, `frontend/`.
- `mobile/lib/notes/labels/**` imports nothing of `notes/list` or
  `notes/editor`; `labels`' meta keeps `core` as its one edge, and the
  list gains no edge, only the port.
- `test/support/fake_core_client.dart` unchanged: the scripted coverage
  lives in the new test file, as `F118`'s `_Keep` does.
- No label name folded, trimmed or compared for sameness; the filter
  field's lower-cased containment only chooses which rows are drawn.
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
grep -rn "toLowerCase" mobile/lib/notes/labels
                                    # the filter in label_sheet.dart only
grep -rln "labelsCarried" mobile/lib/notes   # label_sheet_actions.dart
grep -rnE "import .*(list|editor)/" mobile/lib/notes/labels  # nothing
ls mobile/lib/notes/list/widgets/label_sheet.dart  # no such file
cairn arch check                              # as P0's; nothing new
```

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | a modal bottom sheet (F118's), the list visible under it | a pushed full screen, as Keep and the old client; F136 inherits either |
| V2 | re-read `LabelsCarried` after every tap and create | tick at once, correct on the read |
| V3 | Create for any non-empty name, as typed; `LabelNameInUse` is the labels screen's sentence | B076 shape A first (a message change); or attach the existing label (needs its id on the refusal) |
| V4 | the sheet acts on the ids it opened over; its runs never narrow the list's selection; refusals said inside the sheet | narrow as `_run` does and close the sheet |
| V5 | **decided (maintainer, 2026-09-23), flipped:** the old client's "Enter label name" filter, a case-insensitive substring match over the reply's names, display only | no filter field, the create row a plain field (the default first taken) |
| V6 | read before opening; a failed read opens nothing | open with a trouble line and a retry |
| V7 | follows V5: the one field above the rows and `Create "<typed>"` under it, as the old client | the create row pinned under the list, by the keyboard |
| V8 | a failed re-read keeps the last marks and says so | close the sheet |
| V9 | the selection stays as it was when the sheet closes | clear it |

## Risks

- The field under the keyboard: `isScrollControlled` without the view
  insets hides it; the create test types into it on a small surface.
- A run outliving the sheet (closed mid-tap): its re-read lands only
  while the sheet is mounted.
- The read costs one document read per named note (`F128`'s
  measurement: the same as opening a view), and the sheet re-reads it
  after every tap and create — a large selection pays that per tap.
- The run is list-shaped (`BatchOutcome`, the paused view): its type
  stays in `list`, and `labels` sees only the injected function type;
  a run leaking a list import into `labels` fails the grep above.
- Seams: `B071` (ready) rewrites `build` and `_body` for a Trash
  destination with no selection, so no bar there; `F119` (review)
  moves `_MasonrySection` out and clears the selection on a drag. This
  task's hunks are `_selectionBar`, a method beside `_colourSelection`,
  and `_run`; all three edit `notes-list.md` — keep every section.
  `F136` (ready) builds on the open function and the actions class in
  `labels` and opens them over the editor's `widget.core`; with them
  there it moves nothing (its V2 alternative) and adds only its edge.
