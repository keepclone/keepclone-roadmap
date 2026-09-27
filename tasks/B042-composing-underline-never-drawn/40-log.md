# B042 — log

Branch `fix/B042-composing-underline-never-drawn`, cut from 4f4693cf
(main at the start).

## Baseline

- `fvm flutter test` at 4f4693cf: 1645 passed, all green.
- `fvm flutter analyze`: not taken before the first edit (an omission);
  it is clean on the branch, so no hit the base had can be hiding in it.
- `grep -c withComposing` on the controller: 1 (declared, never read).
- `grep -rn "\.text = " mobile/lib/notes`: nothing.

## Seen red first, on today's `buildTextSpan`

Controller unit tests (`note_body_controller_test.dart`), each failing
on the spans (one `oat milk` span, no underline anywhere):

- inside one run: the composed characters, and no others
- across two runs: its part of each, each keeping its marks
- over a heading: the heading's size stays
- over a struck-through base: the strike stays under it
- around a character outside the basic plane: in whole characters
- runs shorter than the text: the rest plain, the region underlined
- runs longer than the text: clipped, the region underlined

Widget tests, red with `Expected: 'milk'` / `'ead'`, `Actual: an empty
string`:

- body: in the body, the composed characters and no others
- checklist: in an unticked row; in a ticked row, the strike kept

Guards that pass today by construction: over an underlined run (one
underline, inside and out); not asked for / empty / collapsed region;
a read-only field.

## Where the plan's test list did not hold

- **A region past the text's end, or reversed, cannot be put into a
  controller in a debug test.** `TextEditingController.value`'s setter
  asserts `!composing.isValid || isComposingRangeValid`, so both cases
  failed in the arrange step, not in the paint. They are dropped from
  the unit test (a comment says why); the paint still reads
  `value.isComposingRangeValid`, which is what covers a release build.
- **The read-only guard is not a screen test over a trashed note.** The
  editor's lock (`_putBackBody`) clears the region of a trashed note, so
  the controller never holds one there and the test could not fail for
  the reason it names. It is a bare read-only, focused `TextField` over
  a `NoteBodyController` holding a region, in the controller test.

## Done gate

- `fvm dart format --output=none --set-exit-if-changed .`: 0 changed.
- `fvm flutter analyze`: No issues found.
- `fvm flutter test`: 1660 passed (1645 + 15 new), all green.
- `grep -c withComposing` on the controller: 3.
- the heading `## The controller paints the region the keyboard is
  composing`: one line; `cairn context` lists it under traps.
- `git diff --stat 4f4693cf...HEAD -- core/ mobile/packages/ doc/adr/
  frontend/`: empty. `grep -rn "\.text = " mobile/lib/notes`: nothing.
- `cairn arch check`: the ten `may_depend_on` notices on core slices,
  none from this change.

## Emulator (E0-E4)

Debug APK of 58745c9f (the doc commit after it changes no code),
x86_64, `cargo ndk` into jniLibs from a touched core. E0 did not
compose:

- With the AVD's hardware keyboard, Gboard's "Show on-screen keyboard"
  gives a floating keyboard with **no suggestion strip**; `oat` typed
  into the title draws no underline.
- Retried once with `hw.keyboard=no` and a cold boot: the docked
  keyboard now offers suggestions (`oat`, `oatmeal`, `Pat`) but the
  title, a plain `TextField`, still draws no underline, and
  `dumpsys input_method` shows `mComposingTextStart=-1`. The body
  (E1, recorded only as what it was) shows none either.

So E1-E4 are not reached on this emulator; the widget tests and the
phone steps carry the claim. This agrees with the U009 sentence in
`editor.md`, so it is left as it stands.

Restored: `hw.keyboard=yes` back in the AVD's `config.ini` and the
emulator restarted as it was launched (`emulator -avd S23_API_36`);
the dcb097b APK reinstalled with `install -r`, still on the
golden-path account; `adb reverse tcp:8080 tcp:8080` re-made (a
restart drops it); `show_ime_with_hard_keyboard` 0 and Gboard's
"Show on-screen keyboard" off again. The one test note (`oat` / `Oat`)
was deleted and then deleted forever from the trash.

Branch tip: 4e1429ee.
