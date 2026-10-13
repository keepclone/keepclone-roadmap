# B185 — result

## Commit

Committed on `fix/B185-underline-drops-a-ticked-items-strike`, tip
`cec38c62`, one commit on `558094d1`:

```text
fix(editor): strike every word of a ticked item, underlined or heading

A ticked item drew an underlined word and a heading line without the
strikethrough, so the item read as partly ticked. A run's style set its
own decoration in place of the row's: the underline replaced it, and
the theme's heading style brought a decoration of none. The run now
keeps the row's decoration and adds its underline to it.

Closes B185
```

## Summary

`styleForRun` in `note_body_controller.dart` is where a run's style is
built over the row's base style. It replaced the base's `lineThrough`
in two ways: `copyWith(decoration: underline)` for an underlined run,
and `merge(headlineSmall / titleMedium)` for a heading, whose theme
style carries `decoration: none`. Now the decoration is set last, from
the base and the run alone: the base's decoration, with the run's
underline added by `TextDecoration.combine`. The composing underline
(`_underlined`, `B042`) already combines onto what `styleForRun`
returns, so it now keeps the strike too, with no change to its code.

## Steps the lead's brief took over

- `roady task start` and `roady task review`: not run; the lead sets
  the status and commits the store (40-log.md, this file and the
  `.gitignore`; the frames' directory is ignored).
- The commit in the worked repository: made by me on the task branch,
  under the permission the lead passed on.
- The branch name: `fix/` plus the task directory's name.

## Acceptance Criteria

All widget tests below are in
`mobile/test/notes/editor/note_checklist_body_test.dart` and drive the
real row (`NoteEditorScreen` over the fake core). Base = `e30998e2`
with the new tests and the fixture change, the old `styleForRun`.

```yaml
AC1 a ticked item's underlined run carries lineThrough and underline;
    unticked carries the underline alone:
  W1 group 'a ticked row is struck through whatever its marks',
     'an underlined word: struck through, and underlined as well'
     base: red   (strike drawn on 'buy milk and ', not 'eggs')
     fix:  green
  W2 same group, 'unticked, an underlined word is underlined and
     nothing struck through'
     base: green (the guard, as planned)
     fix:  green
  mutation 'underline dropped from _decorationOf': W1 and W2 red
AC2 a heading run in a ticked item carries lineThrough; size and
    weight unchanged:
  W3 same group, 'a heading line: struck through, at the heading's size'
     base: red   (strike drawn on '' of 'Weekend plans')
     fix:  green
  mutation 'heading merge dropped': W3 red (font size 16, not 24)
  existing note_body_controller_test.dart 'over a heading: the
     heading's size stays' passes unchanged
AC3 every character struck while composing, in an underlined word or
    a heading line; the composing underline stops at the region's end:
  W4a group 'the word a row is composing is drawn underlined',
     'in a ticked row, inside an underlined word: every character
     stays struck through'
     base: red   (strike 'buy milk and ')
  W4b same group, 'in a ticked heading row, ending before the row's
     end: every character struck through, the region alone underlined'
     (region 'Weekend' of 'Weekend plans')
     base: red   (strike '')
  mutation 'region end + 1 in _underlined': W4b red ('Weekend '
     underlined); the one widget test whose region ends before the
     row's end, which B042 found missing
AC4 doc comments and editor.md say a run keeps the base's decoration:
  note_body_controller.dart: _underlined's comment and styleForRun's
     comment (the false sentence about the title field and the markup
     strip is gone, V6); editor.md, trap 'The controller paints the
     region the keyboard is composing', first bullet. Read in the diff
     `git diff 558094d1 cec38c62 -- mobile/doc mobile/lib`: the old
     sentences ("carry none of the base's decoration", "shows the
     underline alone") are removed
```

Base run output: the four red tests above, from
`fvm flutter test test/notes/editor/note_checklist_body_test.dart
--plain-name struck` with the base `styleForRun`.

## Frames

Directory: `<store>/tasks/<this task>/artifacts-cec38c62/`, ignored by
the task's `.gitignore`. Drawn at `14795aea`, the same code and tests
before two rebases (onto `d7065f1f` and `558094d1`, neither touching
the editor) and the round-2 comment wording, and not redrawn. Each
frame is the editor with an unticked `tea`, and ticked `buy milk and
eggs` (eggs underlined), `Weekend plans` (heading one), `Packing list`
(heading two) and `bread`:

- {keepclone}/roadmap/tasks/B185-underline-drops-a-ticked-items-strike/artifacts-cec38c62/after-cec38c62-light.png
- {keepclone}/roadmap/tasks/B185-underline-drops-a-ticked-items-strike/artifacts-cec38c62/after-cec38c62-dark.png
- {keepclone}/roadmap/tasks/B185-underline-drops-a-ticked-items-strike/artifacts-cec38c62/before-e30998e2-light.png
- {keepclone}/roadmap/tasks/B185-underline-drops-a-ticked-items-strike/artifacts-cec38c62/before-e30998e2-dark.png

What they show: after the fix, every ticked row is struck; `eggs`
carries both the strike and its underline; the two heading lines are
struck at their own size, the strike the same colour as on the plain
rows. Before, `eggs` and both headings were drawn unstruck.

How to make them again: a throwaway widget test (not committed) pumps
`MaterialApp(theme: AppTheme.light, darkTheme: AppTheme.dark,
themeMode: ...)` around `NoteEditorScreen` over a `FakeCoreClient`
answering `Command_Note` with that note, at 1080 x 1400 physical
pixels and ratio 2.625, loads Roboto Regular/Medium/Bold and
MaterialIcons from the pinned SDK's `bin/cache/artifacts/material_fonts`
with `FontLoader` (as `largest_font_sideways_test.dart` does), and
writes `RepaintBoundary.toImage` as PNG inside `tester.runAsync`. Run
with `cd mobile && fvm flutter test <file>`; the "before" pair is the
same test with `note_body_controller.dart` checked out from `e30998e2`.

## Changes

```yaml
mobile/lib/notes/editor/note_body_controller.dart:
  styleForRun: decoration from the new _decorationOf(base, run): the
    base's, plus the run's underline; set after the heading's merge.
    Its doc comment says why, and that it is public for the tests
  _underlined: comment only
mobile/test/notes/editor/note_checklist_body_test.dart:
  W1-W3 in a new group, W4a/W4b in the composing group; fixtures
  _eggsUnderlined and _tickedHeading; _drawnWith now reads over a new
  _drawn, which returns each piece with its resolved style
mobile/test/notes/editor/note_fixture.dart:
  lineOfSpans takes `checked`
mobile/doc/architecture/editor.md:
  the composing trap's first bullet
```

Not touched, per the Boundaries: `buildTextSpan`, `_runSpans`, `_cut`,
`_withUnderline`, `writeValue`, `showRuns`, `checklist_row.dart`, the
markup strip, `open_note_editor.dart`, the card preview, the core and
the bindings, the theme.

## Tests

```yaml
at cec38c62, on 558094d1:
fvm dart format .:       0 changed
fvm flutter analyze:     No issues found
fvm flutter test:        +2295, All tests passed (5 new)
cairn arch check:        no findings
device:                  none (V5)
```

## Step for the maintainer (V5)

On the phone with SwiftKey (the emulator's Gboard opens no composing
region):

1. In a checklist, tick an item that has one word underlined, and tick
   an item whose line is a heading.
2. Put the caret at the end of each and type a word without a space.
3. Expect: the strike stays over the whole item, and the word being
   typed is underlined as well.
4. Tap elsewhere. Expect: the typing underline goes, the strike stays
   (and the underlined word keeps its own underline).

## Documentation

`mobile/doc/architecture/editor.md`, the composing trap's first
bullet, now says every run keeps the base's decoration and why
`styleForRun` sets it after the heading's merge. Left alone: the trap's
other paragraphs, still true.

## Follow-up

None.
