# Log

## Baseline, before the first edit

Branch `feat/F008-show-and-hide-checkboxes`, cut from `main` at `19bb2ce`.

```
cd frontend && fvm flutter analyze        No issues found!
cd frontend && fvm flutter test           All tests passed!  (1392)
grep -rn "TodoListBlockKeys" frontend/lib/                    nothing
grep -rn "ChecklistView" .../note_editor_screen.dart          nothing
grep -n "showNotYetImplementedDialog" .../editor_bottom_bar.dart
                                                              3 hits (43, 198, 339)
```

The tree already satisfies the `TodoListBlockKeys` line, so that gate is a
guard against introducing the node type rather than a hit to remove.

## The plan's one wrong fact: Enter does not carry `checked`

Preparation's *What Enter carries onto the next line* says
`insertNewLineInType` rebuilds the node with `{...node.attributes}` and so
hands `checked: true` to the line below a ticked bulleted one. It does not.
The `node` in that closure is the argument `insertNewLine` passes its
`nodeBuilder`, which is the freshly built `paragraphNode` carrying the
sliced delta and at most a text direction — not the source line. Measured
before writing anything, by putting a ticked `bulleted_list` line in a bare
editor and calling `insertNewLineInType`: the new node came back
`{type: bulleted_list, data: {delta: []}}`.

So step 10 had nothing to stop and no wrapper was written. The two tests it
named are in `note_typing_test.dart` and pin the behaviour rather than a
fix. `30-plan.md` is corrected in both places.

## Three surprises worth the next reader's time

Each is a `trap:` block in `frontend/doc/architecture/editor-screen.md`;
what they cost is here.

- **A `blockWrapper` is applied outside the block's own `Consumer`.** The
  dim over a ticked line goes in `AppFlowyEditor`'s `blockWrapper`, which
  the plan chose so the box and the bullet fade with the words. It looks
  per-block and is not rebuilt like one: `PageBlockComponent` wraps what
  `renderer.build` returns, and `BlockComponentContainer` puts the
  `ChangeNotifierProvider<Node>` *inside* that — so ticking a line notifies
  the line, repaints the block, and leaves the wrapper holding whatever it
  decided when the page was last built. `dimCheckedLines` therefore listens
  to the node itself.
- **`ThemeData.textTheme` has no font sizes until `Theme.of` localises
  it.** `AppTheme.light().textTheme.bodyLarge` comes back with a colour, a
  family and no `fontSize` and no `height`; the geometry is merged in per
  script by `Theme.of`. It cost a null-check crash in the style test and
  would have cost more: `note_editor_line_pitch_test.dart` was building its
  editor from a bare `AppTheme.light()`, so the note laid out at Flutter's
  fallback 14px while a checkbox sized from the theme measured 24 — a boxed
  line taller than a plain one, in the one test written to catch exactly
  that. That helper now takes its theme from a `BuildContext`, which is
  what the screen does.
- **`actionTrailingBuilder`, never `actionBuilder`.** Named in the plan and
  confirmed: the first slot is hover-gated and a box in it is invisible on a
  phone.

## What was added beyond the plan's file list

- `frontend/test/notes/note_checkbox_test.dart` and
  `frontend/test/notes/note_typing_test.dart`. The plan put the rendered
  assertions in `note_editor_style_test.dart`, whose own doc is that none of
  it needs a widget tree — a property worth keeping — and the typed-character
  assertions in `note_editor_screen_test.dart`, where they would have had to
  drive the IME. Both are their own subject; both are their own file.
- `ChecklistView._delete` leaves one empty line behind when every line was
  ticked. A document with no line in it has nowhere for a caret to go — the
  defect `Document.blank(withInitialText: false)` is already recorded for —
  and the insertion is added to the same transaction, before the deletions,
  so one undo still takes all of it back.

## Where a decision was taken that the plan left open

- **The menu button is disabled on a note that refuses edits, rather than
  opening with three greyed entries.** The plan says all three are disabled
  "answering a tap through the screen's `_sayItCannotBeEdited` the way the
  bottom bar's controls do", and a disabled `PopupMenuItem` cannot answer a
  tap at all — it registers no recognisers. The bar's own idiom is a
  disabled `IconButton` inside `SayWhyDisabled`, so that is what this wears.
- **The menu's glyph is `Icons.checklist`, not `more_vert`.** The bottom
  strip's overflow already wears `more_vert`, and two identical glyphs at
  opposite ends of one screen read as one control that moved.
