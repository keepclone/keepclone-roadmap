# B185 — plan

## Open to veto (defaults taken)

Prepared under a lead, with the maintainer away. Each row is a default
taken without asking.

| # | Default | Why it is the default | The alternative |
|---|---|---|---|
| V1 | A ticked item is struck on every character, and a word's own underline and a line's heading are kept under the strike | Keep strikes a ticked item's whole text; its editor is Android's own text, where a strike span and an underline span are both drawn on the same characters. Not checked on a device whether Keep lets a list item carry an underline or a heading | Drop the underline or the heading in a ticked item (the strike alone): loses formatting the person set, and comes back when they untick |
| V2 | The fix is in `styleForRun`: a run's decoration is the base's combined with the run's underline, and a heading brings no decoration | `styleForRun` is where the base is replaced, and it has one caller; the composing underline already combines one step later | Combine in `_runSpans` after `styleForRun`, or pass the strike separately from the row: two places deciding one decoration |
| V3 | The markup strip is not touched | It asks the core which marks are on (`Command.marksOn`) and never reads `styleForRun` | Make the strip test "contains underline": there is no such test to change |
| V4 | One frame pair from a throwaway widget test (a ticked "buy milk and eggs" with "eggs" underlined, and a ticked heading row; light and dark) goes into the task's `artifacts-<tip>/` | The maintainer sees strike and underline together, and the strike across a heading's larger letters, without a device; a widget test cannot judge the look | No frame: the widget tests prove the decorations, not how they read |
| V5 | The composing case is proven by a widget test only; the phone check is a step for the maintainer in the result | The emulator's Gboard opens no composing region (`B042`'s result, E1-E4), so no device run here can show it | Block on a phone run: the maintainer is away |
| V6 | The doc comment on `styleForRun` that says the title field and the markup strip read it is corrected in this task | It is false today (one caller), the comment is in the function this task changes, and a wrong reason is what made `B042`'s preparation leave `styleForRun` alone | File it separately: a one-line fix in a line already changing |

## Analysis

What the person sees today, in a ticked checklist item (struck, dimmed
by the row's `Opacity`):

```yaml
plain, bold or italic word:   struck                     right
underlined word:              underlined, NOT struck     wrong
heading line (one or two):    heading size, NOT struck   wrong
word the keyboard composes:   struck and underlined      right
  ... inside an underlined word or a heading line:
                              underlined, NOT struck     wrong
the card in the notes list:   draws no ticked item, only "+N checked
                              items" (card_preview_view.dart, checked:
                              false); not affected
```

Why, in the code (at fee46e69):

```yaml
mobile/lib/notes/editor/widgets/checklist_row.dart, _RowText.build:
  base style = bodyLarge.copyWith(height: 1.25,
                 decoration: checked ? lineThrough : null)
  unticked: copyWith(null) keeps bodyLarge's TextDecoration.none
mobile/lib/notes/editor/note_body_controller.dart:
  _runSpans:   every run's span style = styleForRun(context, base, run);
               text past the runs keeps the base
  styleForRun: (base ?? TextStyle()).merge(heading).copyWith(
                 decoration: run.underline ? underline : null)
    heading:   textTheme.headlineSmall / titleMedium; every theme text
               style carries decoration: TextDecoration.none (Flutter's
               typography.dart), and merge takes the argument's
               non-null decoration -> the base's lineThrough is gone
    underline: copyWith(decoration: underline) REPLACES the base's
               lineThrough instead of adding to it
  _underlined / _cut / _withUnderline: the composing region adds
               underline to the span's own decoration (combine), so it
               keeps whatever styleForRun left, and inherits the loss
```

Both are one decoration replaced where it should be combined. Who else
reads `styleForRun`: nobody in `mobile/lib` (only `_runSpans`); the
tests in `note_body_controller_test.dart` use it as the expected style.
The markup strip asks the core (`OpenNoteEditor.markIsOn`), and the
title field paints `headlineSmall` itself.

**No core, message or binding change.** The runs, the heading and the
checked flag already reach the shell; this is paint.

## Implementation Strategy

In `styleForRun`, the run's decoration is worked out from the base and
the run alone, and set after the heading is merged:

```yaml
decoration:
  run underlined:  TextDecoration.combine([base's decoration if any,
                                           underline])
  otherwise:       the base's decoration
the heading:       still merged for its size, weight and spacing; the
                   decoration set afterwards overrides the none it
                   brings
```

With no base decoration and no underline, the result keeps the
heading's or the base's `none`, which draws the same as no decoration.
`TextDecoration.combine([none, underline])` equals `underline`, so an
unticked item's underlined run is unchanged, value for value.

`_underlined` and `_withUnderline` stay as they are: they combine onto
what `styleForRun` returns, which now carries the strike.

Rejected on the way:

```yaml
combine in _runSpans after styleForRun:
  two places deciding one span's decoration, and styleForRun keeps
  returning a style that is wrong for a ticked base
strip the heading's decoration (heading.copyWith(decoration: ...)):
  fixes the heading but not the underline; the explicit decoration
  covers both
draw the strike outside the spans (a line painted over the row):
  misaligns across wrapped lines and heading sizes
```

## Files to Modify

```yaml
mobile/lib/notes/editor/note_body_controller.dart:
  styleForRun: the decoration as above; its doc comment says why it
    combines and drops the false sentence about the title field and
    the markup strip
  _underlined: its doc comment no longer says a heading or an
    underline-marked run carries none of the base's decoration
mobile/test/notes/editor/note_checklist_body_test.dart:
  the widget tests below, in or beside the group "the word a row is
  composing is drawn underlined"; _drawnWith already reads a row's
  drawn spans
mobile/test/notes/editor/note_fixture.dart:
  only if a ticked line of several spans needs it: lineOfSpans takes
  a checked flag (it is fixed to false today)
mobile/doc/architecture/editor.md:
  the trap "The controller paints the region the keyboard is
  composing", its first bullet: a run keeps the base's decoration
  whatever marks or heading it carries, so a ticked row composing in
  an underlined word or a heading shows both strike and underline
```

The claims the widget tests in `note_checklist_body_test.dart` prove,
each through the real row (`NoteEditorScreen` over `_Checklist`):

```yaml
W1: in a ticked item with one word underlined, every character is
    drawn struck through, and the underlined word also underlined
W2: in an unticked item with one word underlined, that word is drawn
    underlined and no character struck through
W3: in a ticked item whose line is a heading, every character is
    drawn struck through, at the heading's size
W4: in a ticked item, a composing region inside an underlined word or
    a heading line leaves every character struck through, and a
    region ending before the item's text ends is underlined up to its
    end and not past it (the off-by-one B042 found no widget test
    covers)
```

Each must fail on today's `styleForRun`, W2 excepted, which guards the
unticked case. The executor picks the mutation that shows it.

## Task Checklist

1. Check the assumptions below against the tree.
2. Write W1-W4; run them on today's code and record which fail.
3. Change `styleForRun` as in the strategy; W1-W4 pass, and the
   existing controller tests pass unchanged.
4. Doc comments on `styleForRun` and `_underlined`; the `editor.md`
   trap bullet.
5. Frames for V4 from a throwaway widget test (not committed, deleted
   after): into `artifacts-<tip>/` in the task directory (`<tip>` the
   branch tip's short hash), and a `.gitignore` in the task directory
   holding `artifacts-*/`; the result says how to make them again.
6. The product checks below.
7. In the result, the phone step for the maintainer (V5): on the
   phone with SwiftKey, a ticked item with an underlined word, and a
   ticked heading item; type a word at the end of each without a
   space: the strike stays over the whole item and the word is
   underlined as well; tap elsewhere: the underline goes, the strike
   stays.

## Boundaries

- **Only `styleForRun` changes in behaviour.** `buildTextSpan`,
  `_runSpans`, `_underlined`, `_cut`, `_withUnderline`, `writeValue`
  and `showRuns` keep their code; `_underlined` changes its comment
  only. The composing region's paint is `B042`'s and is right.
- **`checklist_row.dart` is not touched.** The row's base style
  (`lineThrough` when ticked) and its `Opacity` stay; how a ticked
  item is dimmed is `T108`'s question, not this one.
- **The markup strip and `open_note_editor.dart` are not touched.**
  The strip's marks are the core's answer.
- **The card preview (`mobile/lib/notes/list/preview/`) is not
  touched.** It draws no ticked item.
- **No change in `core/`, the commands, the replies or the generated
  bindings** (`mobile/packages/keepclone_core/`).
- **No theme change**: no decoration colour, thickness or style is
  added; the strike and the underline are the text colour's, as now.
- The title field keeps its own style.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

No device run: the emulator opens no composing region (V5), and the
rest is proven by the widget tests and the frames.

Assumptions about the tree, to check before the first edit:

- `styleForRun` is called in `mobile/lib` only from
  `NoteBodyController._runSpans`; elsewhere only from
  `test/notes/editor/note_body_controller_test.dart`.
- `_RowText.build` in `checklist_row.dart` is the only place a ticked
  item's `lineThrough` is set.
- The theme's `headlineSmall` and `titleMedium` carry
  `decoration: TextDecoration.none` under the pinned Flutter.
- `note_checklist_body_test.dart` has `_drawnWith`, `_composesIn` and
  `_ticked`, and the fixture's `lineSaying` takes `heading`,
  `underline` and `checked`.
- No existing test pins an underlined or heading run in a ticked row
  as drawn without the strike.

## Risks

```yaml
the existing controller tests compare against
  styleForRun(...).copyWith(decoration: underline): with a null base
  that still equals combine([underline]); a failure there means the
  decoration came out other than the base's plus the run's
a heading's merge brings a decorationColor of its own: the strike on
  a heading line drawn in another colour than on the rest of the row.
  Shows in the V4 frame; both come from the same theme today
the frames' fonts: a widget test draws Ahem boxes unless real fonts
  are loaded (B110 loaded Roboto from the pinned SDK); boxes show the
  strike's position but not how it reads
```
