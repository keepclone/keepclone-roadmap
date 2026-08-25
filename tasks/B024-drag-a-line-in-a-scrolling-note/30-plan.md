# Plan — B024

# Analysis

Four facts, and the bug is the arithmetic between them.

```yaml
the handle:
  file: frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart
  builds: RawGestureDetector -> ImmediateMultiDragGestureRecognizer
  slop:   kTouchSlop, 18 - RawGestureDetectorState._syncAll constructs the
          recognizer and runs the factory's initializer and never assigns
          gestureSettings, so the recognizer's is null and computeHitSlop
          falls back

the note's scroll view:
  what:  the ListView inside appflowy_editor's ScrollablePositionedList
         (page_block_component.dart), which is the one Scrollable the whole
         note is rendered in
  slop:  ScrollableState.setCanDrag installs its drag recognizers with
         '..gestureSettings = _mediaQueryGestureSettings' - on Android the
         platform's own, around 8 logical pixels

why a short note is fine:
  ScrollPhysics.shouldAcceptUserOffset is false while pixels == 0 and
  minScrollExtent == maxScrollExtent, so setCanDrag(false) installs no drag
  recognizer at all and the handle is the arena's only member

the arena:
  routes are registered in hit-test order, innermost first, so at equal
  thresholds the handle resolves first and wins. At 18 against 8 it never
  gets to try: the scroll accepts ten pixels earlier and the handle is
  rejected
```

The rest of the drag is not implicated. `LineReorderController.grab` is
never called, so nothing it measures can be at fault, and a horizontal pull
still reorders because `VerticalDragGestureRecognizer` accumulates only the
vertical component and never reaches its own threshold.

Two things the change has to keep in view:

- **`LineReorderDrag.decidedAt` reads `kTouchSlop` directly** and is what
  gives a drag its axis. It is a different question from claiming the
  pointer, and it is what keeps a claimed-but-tiny drag from drawing
  anything: with no axis, `topLeftAt` answers `origin`.
- **A lifted row is visible without moving.** `ReorderingLine` paints it on
  a full-width surface with `AppTheme.liftedLine`'s shadow, so a claim is
  seen even when the row stays put. That is the whole cost of claiming at
  zero, and the task accepts it.

`note_line_reorder_test.dart` is blind to this on both counts: its notes are
three lines, so the list never overflows and no scroll recognizer exists,
and a widget test carries no gesture settings, so both recognizers would
fall back to the same 18 anyway.

# Implementation Strategy

One line, in the factory's initializer:

```dart
(recognizer) => recognizer
  ..onStart = (globalPosition) => _take(context, editorState, globalPosition)
  ..gestureSettings = const DeviceGestureSettings(touchSlop: 0),
```

`ImmediateMultiDragGestureRecognizer` reads `gestureSettings` when it builds
the pointer's state, so the value has to be on the recognizer before the
pointer arrives — the initializer runs at build, which is early enough, and
runs again on every rebuild, which is harmless.

Shapes rejected on the way:

- **`MediaQuery.maybeGestureSettingsOf(context)`**, the line Flutter's own
  `ReorderableDragStartListener` carries. It fixes the defect, and leaves
  the handle winning a tie on hit-test order. The maintainer chose the
  claim that does not depend on the tie.
- **A recognizer that resolves on the pointer-down event.** Nothing in the
  framework offers it without reimplementing `MultiDragPointerState`, and a
  handle that swallowed a press before any movement would take a tap with
  it.
- **Suppressing the scroll while a handle is pressed** — a second widget
  fighting the scroll view is exactly what a recognizer in the arena exists
  to avoid, and it would have to know when to stop.

# Files to Modify

```yaml
frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart:
  the recognizer's gesture settings, and the doc comment above the class,
  which today claims the pointer is taken "on the way down, ahead of the
  scroll view's slop" - neither half is true

frontend/test/notes/note_line_reorder_test.dart:
  a note that overflows its viewport and a MediaQuery carrying a touch slop
  below Flutter's default, and the case that fails without the fix

frontend/doc/architecture/editor-screen.md:
  the same wrong sentence under "A checklist line is dragged by its handle",
  and a new trap heading with a `trap:` block binding the handle
```

# Task Checklist

1. Establish the baseline: `fvm flutter test` green before anything changes.
2. Add the failing case. It has to hold two things at once that the existing
   harness holds neither of — a note long enough that the editor's list
   reports a non-zero `maxScrollExtent`, and gesture settings whose touch
   slop is below Flutter's default. The claim: a vertical drag on a handle
   reorders the note and leaves the scroll offset where it was.
3. Confirm it fails on today's code, and that it fails by scrolling rather
   than by the harness not building the note it meant to.
4. Set the recognizer's gesture settings. The new case passes; every
   existing group in the file still does.
5. Correct the class doc comment to say what decides the pointer: a zero
   touch slop against the scroll view's platform one, and why that is not
   the same as claiming on the way down.
6. Correct the sentence in `editor-screen.md` and add the trap beside it —
   a heading stating the claim, a `trap:` block binding the handle, then
   the prose. The claim is that a `RawGestureDetector` never hands its
   recognizers the device's gesture settings while `Scrollable` does.
7. Check by hand on Android, on a checklist longer than the screen: a pull
   on a handle reorders, a pull anywhere else in a line scrolls, a sideways
   pull indents, and a tap on a handle leaves the note alone.
8. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.

# Boundaries

- **`LineReorderDrag.decidedAt` keeps `kTouchSlop`.** The axis threshold is
  not the claim threshold, and lowering it would let a twitch decide whether
  a drag means order or nesting.
- **Nothing in `line_reorder_controller.dart`, `line_reorder_drag.dart`,
  `reordering_line.dart`, `checklist_view.dart` or `checklist_order.dart`
  changes.** The drop rules `F065` settled, the units a drag moves among and
  the auto-scroll are all out of scope.
- **The editor's scrolling is not touched** — not `_NoteScroll`, not
  `_readScrollExtent`, not AppFlowy's `EditorScrollController`. The defect
  is in what the handle asks for, not in how the note scrolls.
- **The recognizer stays an `ImmediateMultiDragGestureRecognizer` behind a
  `RawGestureDetector`.** Do not swap in `ReorderableDragStartListener` or
  a `GestureDetector`: the first drags a list item and the second would
  enter the arena for taps and long presses too.
- **The notes list's card drag is not in scope.** It starts from
  `onLongPressStart` on an ordinary `GestureDetector` and beats a scroll on
  time, not on distance.
- **Existing tests keep their notes and their expectations.** Add a group;
  do not lengthen the three-line notes the other cases are written against.
- **No backend, no wire, no record.** Nothing here reaches `content_json`
  (ADR-0001), and no snapshot changes shape.

# Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                        # no issues
cd frontend && fvm flutter test                           # all green
cd frontend && fvm flutter test test/notes/note_line_reorder_test.dart
grep -n "DeviceGestureSettings" \
  lib/notes/presentation/note_editor/widgets/note_drag_handle.dart
cairn context \
  frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart
```

The `grep` returns the recognizer's one line. `cairn context` lists the new
trap among the traps aimed at the handle — a trap the tool cannot see is one
the next reader will not be handed.

By hand, and not otherwise provable: on Android, with a checklist longer
than the screen, a pull on a handle reorders and does not scroll, and the
three gestures around it — a pull elsewhere in the line, a sideways pull, a
tap on the handle — each still do what they did.

# Risks

```yaml
- risk:  a jittered tap on a handle flashes the lifted row's shadow
  shows: the device check in step 7
  note:  accepted with the maintainer, and named in the description. If it
         reads badly on the device the fallback is the platform slop, and
         that is the maintainer's call, not the executor's

- risk:  a widget test written without the gesture-settings override cannot
         fail - both recognizers default to 18 and the handle wins on order
  shows: step 3, which requires seeing the new case fail first

- risk:  pumpAndSettle never returns, because a drag held near an edge keeps
         the auto-scroller running
  shows: the test hangs; keep the drag inside the viewport

- risk:  the note builds lazily, so a line far outside the viewport has no
         measured centre and a drop aimed at it lands elsewhere
  shows: an assertion on the resulting order that does not match; aim the
         case at a line the note has built

- risk:  the trap block is written where cairn cannot read it
  shows: the `cairn context` line in the done gate does not name it
```
