# B042 — result

## Commit

Two commits on `fix/B042-composing-underline-never-drawn`, from
4f4693cf; the tip is 4e1429ee.

```text
fix(editor): underline the word the keyboard is still composing

The body's controller paints the core's marks in its own buildTextSpan
and never read withComposing, so the region an input method is still
composing was drawn like settled text, in the body and in every
checklist row, on every keyboard. The region itself was kept right.

The run spans are now cut at the region's ends and the part inside
drawn with the underline added to its own decoration, not merged over
it as the framework does: a merge would drop a ticked row's
strikethrough under the composing word.
```

```text
doc(mobile): say that the body's controller paints the composing region

Overriding buildTextSpan silently drops the framework's composing
underline, and the framework's own version merges it over a checked
row's strikethrough; the editor page now carries both as a trap on the
controller, so the next change to its paint keeps them.

Closes B042
```

## Summary

`NoteBodyController.buildTextSpan` now reads `withComposing`. When it
is true and `value.isComposingRangeValid`, the run spans it already
built are cut at the region's ends and the inside part gets
`TextDecoration.combine([its own decoration, underline])`. Outside the
region, or when nothing is to be drawn, the spans are what they were.
The veto table's five defaults are taken as written (V1-V5).

Where to look: `_underlined` and `_cut` in the controller. They rely
on every span's style already carrying the field's base decoration:
`styleForRun` starts from the base, and the remainder span *is* the
base. That is why a checked row keeps its strikethrough under the
composing word in a plain, bold or italic run and in the remainder; a
heading run and an underline-marked run carry none of the base's
decoration (`styleForRun` replaces it there), so the strikethrough is
not drawn under those, composing or not (the review found the heading
case; B185 covers the underline-marked one).

## Changes

```yaml
mobile/lib/notes/editor/note_body_controller.dart:
  buildTextSpan builds the run spans (_runSpans, unchanged logic), then
  underlines the region over them (_underlined, _cut, _withUnderline).
  Nothing else in the file changes; styleForRun's result is untouched.
mobile/test/notes/editor/note_body_controller_test.dart (new, 12 tests):
  one run, across two runs, over a heading, over a struck base, over an
  underlined run, around a non-BMP character, runs shorter and longer
  than the text; not asked / empty / collapsed region; a read-only
  focused field
mobile/test/notes/editor/note_editor_screen_test.dart (+1):
  the body field, composing 4..8 of "oat milk": underlined "milk" only
mobile/test/notes/editor/note_checklist_body_test.dart (+2):
  an unticked row composing 2..5 of "bread": underlined "ead" only, and
  none in the other rows; a ticked row: "ead" underlined and all of
  "bread" still struck
mobile/doc/architecture/editor.md:
  "The controller paints the region the keyboard is composing", a trap
  bound to the controller, after the composition section
```

## Tests

```yaml
baseline (4f4693cf): fvm flutter test 1645 passed
after:               fvm flutter test 1660 passed (+15), analyze clean,
                     format unchanged
red first: every drawing test (7 unit, 3 widget) failed on today's code
  on its spans — no underline anywhere (names in 40-log.md)
guards, green before and after: underlined run, not asked, empty,
  collapsed, read-only
mechanical lines: withComposing count 3; the heading once, listed by
  cairn context under traps; no core/ packages/ adr/ frontend/ diff;
  no ".text =" in lib/notes
```

Two cases in the plan's list are not tests, and why is in the log:
a region past the text's end or reversed cannot be put into a
controller in a debug build (the value setter asserts it away), and
a trashed note's field never holds a region because the lock clears
it — the read-only guard is a bare read-only `TextField` instead.

### Emulator (E0-E4)

Frames in `{keepclone}/screenshots/B042-4e1429ee`.
Debug x86_64 APK of 58745c9f.

| Step | Outcome | Frames |
|---|---|---|
| E0, hardware keyboard on | Gboard floats, no suggestion strip; title `oat` not underlined | `E0-a-floating-gboard-hw-keyboard.png` |
| E0, retry `hw.keyboard=no`, cold boot | Suggestions offered, but the title (plain `TextField`) draws no underline; `dumpsys input_method`: `mComposingTextStart=-1` | `E0-b-title-oat-hw-keyboard-no.png`, `E0-b-title-oat-crop.png` |
| E1-E4 | **Not reached on the emulator**: its Gboard opens no composing region, so no field can draw one. The widget tests and P1-P4 carry the claim | `E1-body-oat-not-composing.png`, `E1-body-oat-crop.png` (for the record only) |

End state: dcb097b APK reinstalled (`install -r`), on the golden-path
account (`end-dcb097b-list.png`, the same list as before);
`adb reverse tcp:8080 tcp:8080` in place; `hw.keyboard=yes` again,
`show_ime_with_hard_keyboard` 0, Gboard's "Show on-screen keyboard" off
(`end-gboard-physical-keyboard.png`); the test note deleted forever.

### Phone steps for the next check page (Galaxy S23, SwiftKey, a build of 4e1429ee)

```yaml
P1: body, type "Wond" and stop, no space: "Wond" underlined, and it
    stays underlined while SwiftKey keeps it composing; tap elsewhere
    in the text: the underline goes.
P2: the same in an unticked checklist row; then in a ticked row: the
    strikethrough stays over the whole item and "Wond" is underlined
    as well.
P3: F114 check 1 again: a suggestion taken in a row reads back right,
    and the underline goes when it is taken.
P4 (reference, optional): Google Keep, underline format on, type a
    word: one underline or two while composing?
```

## Documentation

`mobile/doc/architecture/editor.md` has the new trap section. Its
sentence that `U009`'s emulator never opened a composing region is
left alone: this run agrees with it.

## Findings

- **An underlined word in a ticked row is still not struck while it
  composes.** Its run style already carries `underline` alone (B185);
  combining the composing underline into it keeps that. B185 fixes it
  one layer down, and nothing here stands in its way.
- **This AVD's Gboard offers suggestions without opening a composing
  region**, even without a hardware keyboard. Any future check of a
  composing behaviour on emulator-5554 is not reached there; it needs
  the phone.
- **A cold boot of emulator-5554 drops `adb reverse`, and the launcher
  can take the foreground from an app started during boot.** Both came
  up while restoring; the reverse was put back.

## Follow-up

None beyond the phone steps P1-P4.
