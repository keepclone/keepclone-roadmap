# B070 — plan

## Analysis

`10-description.md` has the lines. The reconcile returns while any field
composes (`open_note_editor.dart:446`), because every write clears the
region (`note_body_controller.dart:71`, `open_note_editor.dart:666`),
which restarts the IME. The engine restarts it only when an open region's length or
characters change (`TextInputPlugin.java:488-528`).

```text
SD  before: a remote edit while SwiftKey holds "Wond"

phone field     editor              core            emulator
  │ "Wond" composing 0..4             │                 │
  │──value──────▶│──edit ops─────────▶│                 │
  │              │                    │◀──"REMOTE " at 0│
  │              │◀──NoteChanged{Remote}                │
  │              │ _wants(remote); _anyComposing → return
  │  nothing drawn; typing stops; SwiftKey keeps 0..4 open
  │  ...until the caret moves → region empty → reconcile runs
```

```text
SD  after

phone field     editor              core            emulator
  │ "Wond" composing 0..4             │                 │
  │              │◀──NoteChanged{Remote}────────────────│
  │              │──note(), resolveCaret──▶│             │
  │              │◀──"REMOTE Wond", caret 11             │
  │◀─value "REMOTE Wond", caret 11, composing 7..11 (carried)
  │  engine: same length, same characters → no restart
  │  IME: updateSelection(11, 11, 7, 11); the word still composes
  │  an indent: same path; no row's text differs, so no field is
  │  written; _note taken, the row drawn nested, region untouched
```

## Implementation Strategy

One rule, applied where a value is written: **a write carries the
field's open region into the new text when the region's characters
stand there unchanged, and clears it otherwise.** "Stand there" is the
engine's own predicate, so a carried region never restarts the IME. The
hold goes, and the re-ask after the awaits goes with it. The generation
guard stays, because it keeps a late answer from rewinding typing.

- A pure function in the input layer maps a region through the change
  between the field's text and the core's, using the single delta
  `diffTexts` finds (`input/text_delta.dart`). The region shifts when
  the delta ends at or before its start. It is kept as it is when the
  delta starts at or after its end. It is cleared on overlap, and
  whenever the characters at the mapped range differ. That last check is
  the backstop: a prefix/suffix diff can misplace an ambiguous change.
- `NoteBodyController.writeValue` applies it to its own current value,
  so every write path gets it: body, row, `_placeCaret`. The caret stays
  the reconcile's (the anchor's or the answered one).
- `_writeTitle` uses the same function. Its caret is mapped through the
  same delta; today it jumps to the end.
- An indent needs nothing of its own. Its reconcile now runs, no row's
  text differs, `_writeRow` (`:625`) writes nothing, and `_show` takes
  the `Note` and notifies.

Rejected: clearing the region on every write (a restart per remote
edit; F113 D2); taking `_note` early for an indent only (two paths, and
`_note` and `_shown` disagree mid-hold); ending the composition from the
shell (Android has no framework-side finish; unfocusing restarts too).

## Open to veto

| # | Default | Alternative |
|---|---|---|
| V1 | Carry the region where its characters still stand; else clear it | Hold as today while the change overlaps the region |
| V2 | A change to the composed word itself: the core's text drawn, region cleared, IME restarts (its suggestion is lost; the characters are kept) | Hold that case until the caret moves |
| V3 | A line added or removed above a composing row: fields and row widgets are keyed by line, so the region is cleared and the IME restarts; the anchor keeps the caret on the word | Key fields and row widgets by row identity (needs a line identity from the core, and touches the drag's keys). Out of scope; reported to the lead |
| V4 | The carry lives in `writeValue`, not in the reconcile, so every write path keeps it | Carry only in the reconcile |
| V5 | The hold goes whole: the re-ask after the awaits (`:479-485`) and `rows.anyComposing` go with it | Keep the re-ask as a guard |
| V6 | The title's caret is mapped through the change | Keep the caret at the end |
| V7 | No logging or instrumentation of SwiftKey's region is added | A debug log of the pushed regions for the phone check |

## Files to Modify (under `mobile/`)

```yaml
lib/notes/editor/input/composing_region.dart:  new; the pure carry
lib/notes/editor/note_body_controller.dart:    writeValue carries
lib/notes/editor/open_note_editor.dart:  hold removed (:436-457, :479-485);
                                         _writeTitle carries; doc :55-59
lib/notes/editor/checklist_fields.dart:  anyComposing goes
test/notes/editor/input/composing_region_test.dart:  new
test/notes/editor/open_note_editor_test.dart:  the hold's tests (:102-145,
                                  ~:320-365) restated; checklist_editor_
                                  test.dart:118-145 likewise
test/notes/editor/note_checklist_body_test.dart, note_editor_screen_test:
                                  the widget tests
doc/architecture/editor.md:  :96 and :517 rewritten to the rule, trap
                             blocks kept; a restart's cost stated as the
                             IME's state, not the text
```

## Task Checklist

- [ ] 0. Baseline: the gate on a clean tree, counts noted.
- [ ] 1. L1, L4, L5 written against the unchanged code, each seen red.
- [ ] 2. The pure carry and its unit tests (L3 among them).
- [ ] 3. `writeValue` and `_writeTitle` carry; L2 green, red under its
      mutation.
- [ ] 4. The hold removed; L1, L4, L5 green; the tests that pinned the
      hold restated as the rule (a change after, before, inside).
- [ ] 5. Comments and `editor.md` state the rule, with no history.
- [ ] 6. The gate; the phone check handed to the lead.

## Load-bearing tests

Each is seen red before it is green. The reviewer repeats the mutation.

| | Claim | Mutation that must turn it red |
|---|---|---|
| L1 | Widget, body: with `composing` set through `tester.testTextInput.updateEditingValue` and no keystroke after, a remote change before the word is drawn, the region names the same word shifted, and the caret is the anchor's. A change after the word leaves the region and the caret as they were | Put back `if (_anyComposing) return;` in `_reconcileWhenReady` |
| L2 | Widget: no `TextInput.setEditingState` in `tester.testTextInput.log` changes an open region's length or characters (the engine's `composingChanged`, restated in the test), across a remote change before and after the word | `writeValue` writes `TextRange.empty` again |
| L3 | Unit: a change inside the composed word, or one whose mapped range holds other characters, clears the region; the text is the core's | Drop the character check from the carry |
| L4 | A remote change to row 0 lands while row 2 composes; row 2's region is unchanged | Put back `rows.anyComposing` in the hold |
| L5 | Widget, screen: the note is made through `createNote` then `NoteEditorScreen(justCreated: true)`, boxes shown, two rows typed, the second left composing. `Indent` from the handle draws the row nested within the next pumps, region unchanged; the same for `Outdent` and a sideways drop | Put back the hold (as in L1) |

## Boundaries

- `mobile/` only, and in it the editor's input layer: the files above.
  Nothing changes in `core/`, `mobile/packages/`, the checklist drag
  (`drag/**`, the row `GlobalKey`s in `note_checklist_body.dart`), the
  notes list, or `note_editor_screen.dart` (beyond tests).
- `frontend/` is read-only.
- `TextEditingController.text` stays unassigned; every write is a value.
- The generation guard (`_generation`, `:486-494`) and the anchor
  (`_holdCaret`, `_resolvedCaret`) do not change. They keep typing from
  being rewound and the caret on its character.
- The four `ReconcileReason`s stay four: no new reason, no debounce.
- `_rowKey`'s refusal of return and backspace while a row composes
  (`:1011`) stays.
- `B042` (the composing underline) is not fixed here.

## Definition of done

```sh
cd mobile && fvm dart format .                       # nothing changed
cd mobile && fvm flutter analyze                     # No issues found
cd mobile && fvm flutter test                        # all green
grep -rn "\.text = " mobile/lib/notes | wc -l        # 0
grep -rn "anyComposing" mobile/lib | wc -l           # 0
grep -c "Composition holds every row" mobile/doc/architecture/editor.md  # 0
```

L1-L5 each seen red first under its mutation, noted in `40-log.md`.

**By hand, run by the lead**: a Galaxy S23 with SwiftKey, a release APK
of the change, the emulator as the second device. SwiftKey's suggestion
strip is what shows a live composition (`B042`: no underline is drawn).

1. A plain note open on both. Phone: type `Wond`, stop, no space.
   Emulator: insert `REMOTE ` at the start. The phone shows it within
   seconds and the strip still offers for `Wond`. Finish the word from
   the strip; the note reads `REMOTE Wonder`.
2. The same with the emulator's insert at the note's end.
3. The emulator edits the word the phone is composing. The phone shows
   the emulator's result, nothing typed is lost, and typing carries on.
4. Checklist: the phone composes in row 3, the emulator edits row 1.
5. The indent repro, then an outdent, a sideways drag: each at once.
6. Reference: step 1 in Google Keep (a browser as the second device).
   Does the edit land, and does the strip survive?
7. If Gboard is on the phone: repeat steps 1 and 5.

## Risks

- SwiftKey may end its composition when `updateSelection` shifts it
  (step 1 shows it). The cost is the word's suggestion: nothing
  restarts, nothing is lost, and the shell cannot prevent it.
- With the hold gone, reconciles run between keystrokes mid-word. The
  ordered bridge answers the newest `holdCaret` before the note read, so
  the anchor is the newest caret; a caret that jumps a character in L1
  or step 1 says otherwise.
- A restated hold test must assert the drawn text, not only the region.
