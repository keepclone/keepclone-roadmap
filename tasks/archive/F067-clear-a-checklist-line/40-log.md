# Log — F067

## Baseline, before the first edit

The gate's mechanical lines, run on a fresh branch cut from `main`
(`b205cf3`), before anything was touched.

`fvm flutter analyze` first answered **80 issues**, every one of them a
missing member on a `freezed` or `drift` type — `copyCause`, `forkedFrom`,
`rank`, `Value<String?>`. `frontend/.gitignore` ignores `_gen/` and nothing
under `lib/_gen` is tracked, so this is a checkout without its generated
output rather than a defect on the branch. `fvm dart run build_runner build`
wrote 410 outputs; nothing entered the diff.

```yaml
after_regenerating:
  fvm flutter analyze: No issues found
  fvm flutter test:    All tests passed  (1851)
  grep -c "class AddListItemRow" .../drawn_rows.dart: 0     # 1 afterwards
  grep -rl "AddListItemRow" lib/:                     none  # 3 files afterwards
  grep -c "paragraphNode()" checklist_view.dart:      1     # stays 1
  grep -rl "selectionNotifier" .../note_editor/:
    - note_editor_screen.dart
    - widgets/hashtag_label_picker.dart
    - widgets/markup_toolbar.dart
    # note_editor_style.dart is absent, and has to stay absent
```

## Step 2: the empty document, proved before anything was built

The plan's first risk — that `AppFlowyEditor` might not survive a root with
no children — does not hold. A checklist note stored as
`{"type":"page","children":[],"data":{"checkboxes":true}}` opens, renders
its header and its footer, tolerates a tap in the body, and round-trips.
`PageBlockComponent` builds `children.length + extentCount` items, so both
the header and the footer still render over an empty root. The fallback in
Risks was not taken and the guard was narrowed as planned.

## The plan was wrong about two things, and both were corrected

**`addItem` writes no rank.** The plan says "with a minted rank". Writing one
would give a note nobody has ticked a line in its first `order` attribute,
which contradicts the rule the whole ordering runs on — "ranks are minted
lazily and never eagerly", stated in `checklist_order.dart` and in
`editor-screen.md`. The line is inserted right after the last unticked line
the *document* holds, and `_mintTheRanksThatAreMissing` then gives it exactly
the rank it reads at: `rankBetween(largest unticked rank, smallest rank above
it)`. A unit test asserts where that lands by unticking everything afterwards.

**The accessible-name guard did not cover the two new controls.** The done
gate says `test/notes/button_names_test.dart` walks them "without a line
being added there". It does not: its editor case opens a note made by
`createNote()`, which shows no checkboxes, so neither control is on screen
and the guard passes by finding nothing. A case was added there that turns
the boxes on, puts the caret in a line, asserts both controls are present,
and then runs the same walk.

## `Transaction.insertNode` deep-copies by default

`insertNode(path, node)` inserts `node.copyWith()`, so the caller does not
hold the node the document ends up with and cannot ask it for its path.
`addItem` passes `deepCopy: false`, which is also what `_sortInto` already
relies on when it adds an `InsertOperation` by hand.

## The editor's footer drops the caret, one frame after any touch in it

The row that a note cleared to nothing draws rides in the editor's `footer`,
and `PageBlockComponent` wraps a footer in `IgnoreEditorSelectionGesture`.
Its documented half is a `SelectionGestureInterceptor`; its undocumented half
is a `Listener` whose `onPointerDown` schedules
`updateSelectionWithReason(null)` in a **post-frame callback**. So the caret
`addItem` places on the tap that follows is cleared one frame later, and the
same tap on the same row drawn inside a line's wrapper keeps its caret. Found
by probe: a caret set by hand after the tap survives, one set during it does
not.

The repair is a post-frame callback of our own, registered after theirs. It
had to move from the row to `_NoteEditorScreenState`: the note gaining its
first line moves the footer one slot down a `ScrollablePositionedList` that
builds by index, so the row's own `BuildContext` is already unmounted when
the callback runs — the first attempt guarded on `context.mounted` and did
nothing at all. Written up as a trap in `editor-screen.md`.

## Behaviour the wrapper gained, beyond what the plan named

`_rowsAround` used to return early for a ticked line under a collapsed
section, which would have dropped the `+` row on an all-ticked note whose
section is folded — Keep shows the row there. The early return is now a
`folded` flag over the same five slots, so the row and the header both stand
and the slot count no longer changes with the state. An acceptance criterion
was added for it.

## The `+` row cannot ride inside `NoteLineRow`

Caught by `note_line_reorder_test.dart`, "a line dropped into one comes out
nested", on the full suite — a drop landing one slot out.

`NoteLineRow` marks the slot a line occupies, and `LineReorderController`
stacks every unit a drop could land between from the height of that row
(`NoteLineRow.around`). The plan's fourth slot put the `+` row inside the
wrapper the way the checked-section header and the drawn parent already sit
there, and that made the **last unticked line** measure 48dp taller than a
line. Those two rows have never had the problem because both head a *ticked*
line, and `dragUnitsFor` is confined to the unticked run — no drag ever
measures a ticked line's row. The `+` row is the first drawn row to follow an
unticked one.

So the wrapper is now `Column[ + row, NoteLineRow[header, parent, line],
+ row ]` rather than `NoteLineRow[ + row, header, parent, line, + row ]`. The
header and the copy stay inside, where they were. Written into
`_rowsAround`'s own comment, because the next drawn row will face the same
question.
