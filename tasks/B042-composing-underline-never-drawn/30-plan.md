# B042 — plan

## Analysis

**Where the composing region is kept, and where it is dropped, today.**
It is view state of the field (ADR-0039 r7, r12: composition is the
platform's own and stays in the shell), and it is kept everywhere but
the paint:

```yaml
kept:
  EditableText.updateEditingValue:      the platform's region lands in
                                        controller.value.composing
  NoteBodyController.writeValue:        carried through the change
                                        (carriedRegion), written as none
                                        where the caret does not touch it
  NoteBodyController.showRuns:          repaints; value untouched
  OpenNoteEditor._showBody:             body.writeValue, carried
  OpenNoteEditor._writeRow:             carried through the row's own text
  OpenNoteEditor._placeCaret, _splitRow: writeValue, carried (cleared only
                                        by the caret-touch rule)
  OpenNoteEditor._writeTitle:           carried (the title's own controller)
  a remote edit landing mid-composition: the reconcile's _show, through the
                                        writes above (B070, T068)
cleared on purpose:
  OpenNoteEditor._putBackBody/_putBackRow/_putBackTitle: the lock (trash,
                                        gone) clears it; nothing to finish
dropped:
  NoteBodyController.buildTextSpan (note_body_controller.dart:97-124):
    withComposing is never read; spans come from _runs and value.text
```

So the fix is the paint alone: one method of the one controller class
that draws the body's field and every checklist row's field
(`RowField.controller`). The title is a plain `TextEditingController`
and already draws the framework's underline. **No core change, no
bindings change, no ADR change.**

The framework's contract (Flutter 3.41.9, `editable_text.dart`):
`EditableTextState.buildTextSpan` passes `withComposing: !readOnly &&
_hasFocus`; the default controller draws nothing extra unless
`value.isComposingRangeValid` (valid, normalized, `end <= text.length`),
and then merges `TextStyle(decoration: underline)` into the inside span.
`merge` **replaces** a decoration, so the default would drop a checked
row's `lineThrough` (its base `style`, `widgets/checklist_row.dart`
`_RowText`) under the composing word; this task combines instead.

The spell-check path in `EditableTextState.buildTextSpan` bypasses the
controller entirely (and would drop the marks with it). No field here
configures spell check, so it is not reached; it is named under
Boundaries so it stays that way.

The old client (`frontend/`, AppFlowy 6.2.0) tracked the composing range
for input and painted nothing for it: nothing there to keep. Keep on
Android underlines the composing word (`B070`, phone step 6).

## Implementation Strategy

`buildTextSpan` keeps building the run spans exactly as now (clipped to
the text, remainder in the base style), and then, **only when
`withComposing` is true and the region is valid for `value.text`**,
splits each span that the region crosses at the region's ends and draws
the inside part with the underline added to that span's own decoration
(`TextDecoration.combine` of what the span's resolved style carries —
including the base style's — and `underline`). Outside the region, or
when the region is not drawn, the result is span-for-span what it is
today.

Keep it small and pure: the splitting is a private helper over
`(text, runs-as-segments, region)` in the same file, so the unit test
can drive it without a field. The method never asserts on the region
(the class's stated rule: clip, never crash in a span).

Rejected on the way:

```yaml
call super.buildTextSpan for the composing case:
  it draws value.text in one style and loses every mark
merge(TextStyle(decoration: underline)), as the framework does:
  replaces lineThrough on a checked row and would be the first frame
  where a composing word in a ticked item looks unticked
draw the region from open_note_editor.dart (a second style source):
  the controller is the one place a field is painted; the editor holds
  no paint
a WidgetSpan / overlay underline:
  costs a widget per keystroke and misaligns across line wraps
```

## Open to veto (defaults taken)

| # | Default | Why it is the default | The alternative |
|---|---|---|---|
| V1 | The composing underline is **added** to the span's decoration (`TextDecoration.combine`), never merged over it | Android draws its composing span on top of a strikethrough or underline span; Keep's checked item keeps its strike while you type in it | The framework's `merge`: a composing word in a checked row loses its strikethrough |
| V2 | A word already carrying the underline mark shows **one** underline while composing, indistinguishable from not composing | Same as Android/Keep: both underlines sit at the same place; no second style is invented | A distinct composing style (colour, thickness, dotted): a design decision the product reference does not make |
| V3 | The underline is the text colour's, default thickness and style — the framework's | It is what the title field and every other Android field draw; no theme token is added | A themed colour (e.g. `colorScheme.primary`) |
| V4 | Nothing is drawn while `withComposing` is false (unfocused, read-only) | The framework's own rule; a locked note has no word to finish | Draw whenever `value.composing` is valid |
| V5 | During the one-turn stale-runs window the region is still drawn, over the text as it stands | The region is the field's, not the core's; it is correct even when the runs are late | Hide it while runs and text disagree |

## Files to Modify

```yaml
mobile/lib/notes/editor/note_body_controller.dart:
  buildTextSpan reads withComposing and value.composing; a private
  helper splits the run spans at the region and adds the underline; the
  method's doc comment says it paints the region and why it combines
mobile/test/notes/editor/note_body_controller_test.dart (new):
  the controller's spans for a region inside one run, across two runs,
  over a heading run, over an underline-marked run, over a base style
  carrying lineThrough, with withComposing false, with an invalid or
  past-the-end region, and with runs out of step with the text
mobile/test/notes/editor/note_editor_screen_test.dart:
  the body field, focused, a composing value from the text input: the
  underline on the composed characters and on no others
mobile/test/notes/editor/note_checklist_body_test.dart:
  a row composing (the file's `_composingIn` helper exists): the
  underline on the composed characters; and in a checked row, the
  strikethrough kept under it
mobile/doc/architecture/editor.md:
  a new section "The controller paints the region the keyboard is
  composing", with a trap block binding
  mobile/lib/notes/editor/note_body_controller.dart: overriding
  buildTextSpan drops the framework's composing underline, what the
  framework does (withComposing, isComposingRangeValid, merge), and
  why this combines; placed after "A write keeps the keyboard's
  composition where its characters stand"
```

## Task Checklist

1. Baseline: `fvm flutter test` count and `fvm flutter analyze` on the
   branch's base, recorded in `40-log.md`.
2. Write the controller unit tests and the two widget tests first; each
   claim below that draws an underline is seen red on today's
   `buildTextSpan` (the draw-nothing claims pass today by construction:
   they guard the fix, they are not evidence of it):
   - the composed characters carry `TextDecoration.underline` and the
     characters around them carry exactly what they carry today;
   - a region crossing a run boundary underlines its part of both runs,
     and each part keeps its run's bold/italic/heading;
   - a composed word in a checked row carries both `lineThrough` and
     `underline`;
   - an underline-marked run stays underlined, inside and outside;
   - `withComposing: false`, an empty region and a region past the end
     draw the same spans as today, and nothing throws;
   - runs shorter or longer than the text still draw, region included;
   - a read-only (trashed) note's field draws no composing underline.
3. Implement `buildTextSpan` and its helper; tests green.
4. `editor.md`: the new section with its trap block; `cairn context
   mobile/lib/notes/editor/note_body_controller.dart` lists it.
5. Done gate below.
6. Emulator step (below), with an APK of the branch; record the frames
   and the verdict in `50-result.md`.
7. Phone steps for the lead's next check page, in `50-result.md`.

## Emulator step (the executor walks it)

Needs a device build: the core is unchanged, but the APK packs
`jniLibs/`, which a fresh worktree does not hold — run the toolbox's
`cargo ndk` row (main's core), then `fvm flutter build apk` (debug is
what the device batches install; release is fine) and `adb install -r`.
The emulator is signed in to the batch account; nothing here wipes it
(do not run `golden_path_check.py`, it `pm clear`s).

**`adb shell input text` commits without composing, and so may Gboard
itself**: `U009` saw `composing: [-1, -1]` on every value even while
tapping on-screen keys. Every letter below is a tap on Gboard's
on-screen key (`adb shell input tap x y`, coordinates read off a
screenshot), and step E0 is the control that says whether this emulator
composes at all.

```yaml
setup:
  - Gboard > Settings > Physical keyboard: "Show on-screen keyboard" on,
    so the keyboard is docked with the AVD's hardware keyboard present
  - Gboard > Text correction: "Show suggestion strip" on
  - frames: adb exec-out screencap -p > <scratch>/B042-<step>.png, read
    the PNG; crop to the field if the underline is thin
E0 control (title field, a plain TextField):
  new note, tap Title, tap o, a, t. Frame.
  underline under "oat": Gboard composes here; go on.
  no underline: this Gboard does not compose on this AVD. Try once with
    the AVD's hw.keyboard=no (cold boot); still none: E1-E4 are "not
    reached on the emulator", the widget tests carry the claim, and the
    phone steps decide. Not a failure of B042.
E1 body: tap the body, tap o, a, t. Frame: "oat" underlined, as the
  title's was. Tap space. Frame: no underline.
E2 checklist row: show checkboxes, tap into an item, tap o, a, t. Frame:
  underlined. Tap space. Frame: gone.
E3 checked row: tick an item, tap into its text in the checked section,
  tap o, a, t at its end. Frame: strikethrough over the whole item, and
  "oat" underlined as well.
E4 underline mark: in the body, caret at a new line, tap the strip's
  Underline, tap o, a, t. Frame: "oat" underlined (one line). Tap space,
  then o, a, t without the mark: the second word is underlined while
  composing and not after a space.
```

**Phone steps for the next check page** (Galaxy S23, SwiftKey; a build
of this change):

```yaml
P1: body, type "Wond" and stop, no space: underlined, and SwiftKey keeps
    it underlined until the caret moves; tap elsewhere: gone.
P2: the same in a checklist row, and in a ticked row (strike kept).
P3: F114 check 1 again: suggestions in a row still read back right.
P4 (reference, optional): E4 in Google Keep with the underline format on
    — one underline or two?
```

## Boundaries

```yaml
only the paint changes:
  NoteBodyController.buildTextSpan and a private helper beside it in
  note_body_controller.dart. writeValue, showRuns, _touches,
  isComposing, and every write path in open_note_editor.dart
  (_showBody, _writeRow, _placeCaret, _splitRow, _writeTitle, the
  _putBack* trio) do not change: the region they keep is already right,
  and their rules are B070's and T068's, pinned by tests.
not touched:
  input/composing_region.dart (carriedRegion is the write rule, not the
    paint);
  styleForRun's result for a run (the markup toolbar and the title read
    it) — the composing underline is added in buildTextSpan, after it;
  NoteTitleField and its plain controller (it already draws one);
  widgets/checklist_row.dart and note_body_field.dart (no field needs a
    new parameter; if one seems to, stop and log why);
  spell check: no field gains a spellCheckConfiguration — that path
    bypasses controller.buildTextSpan and would drop the marks;
  core/, the bindings, every ADR, frontend/.
no `.text =` anywhere in lib/notes (editor.md's standing rule).
```

## Definition of done

```sh
cd mobile && fvm dart format --output=none --set-exit-if-changed .  # exit 0
cd mobile && fvm flutter analyze          # No issues found
cd mobile && fvm flutter test             # all green; count = baseline + the new tests
grep -c "withComposing" mobile/lib/notes/editor/note_body_controller.dart
                                          # >= 2 (declared and read; today 1)
grep -n "^## The controller paints the region the keyboard is composing" \
  mobile/doc/architecture/editor.md       # one line
cairn context mobile/lib/notes/editor/note_body_controller.dart
                                          # lists that heading under traps
git diff --stat main...HEAD -- core/ mobile/packages/ doc/adr/ frontend/
                                          # empty (against the branch's base)
grep -rn "\.text = " mobile/lib/notes     # nothing
```

Plus: every drawing test in checklist step 2 seen red first (named in
`40-log.md`), and the emulator step's verdict with its frames in
`50-result.md` (E0's outcome stated whichever way it went).

## Risks

```yaml
the emulator never composes (U009):
  E0 says so; the step is then "not reached", the widget tests and the
  phone steps carry the claim. Shows as: no underline in the title.
a widget test that cannot fail:
  EditableText passes withComposing only with focus and not read-only;
  a test that pumps an unfocused field, or reads the controller's spans
  with withComposing: false, passes on today's code. Red first shows it.
a run split in the wrong place across a surrogate pair:
  the region is in units, as value.text is; runs are converted to units
  before the split (the existing _endOfRun). A region from the platform
  never splits a pair; the stale-runs clip could. Shows as: a RangeError
  or a broken glyph in the mixed-run tests with an emoji.
the combined decoration drops the checked row's lineThrough anyway:
  the base style's decoration must be read for spans whose own style
  does not carry one. Shows as: E3 or its widget test without strike.
```
