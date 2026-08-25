# Drag a line in a note long enough to scroll

# Abstract

The scroll view wins the handle's drag once the note overflows.

# Context

`F009` gave every checklist line a grip and `F065` gave a drop its level.
Both work — on a note that fits the screen. On a note with more lines than
the viewport, a press on the handle and a pull downwards scrolls the note
and moves nothing: the line is never lifted, no preview appears, and the
drop writes nothing. Sideways on the same handle still indents, and on a
short note the same grip still reorders.

That split — vertical broken, sideways intact, and only once the note
overflows — is the whole diagnosis, and both halves are in Flutter's source:

```yaml
why only when it scrolls:
  ScrollPhysics.shouldAcceptUserOffset: false while pixels == 0 and
    minScrollExtent == maxScrollExtent
  ScrollableState.setCanDrag(false): installs no drag recognizer at all
  so: on a short note the handle's recognizer is the only member of the
    arena and cannot lose it

why the scroll wins once it does:
  RawGestureDetectorState._syncAll: constructs the recognizer and runs the
    factory's initializer, and never assigns gestureSettings - so
    ImmediateMultiDragGestureRecognizer falls back to kTouchSlop, 18
  ScrollableState.setCanDrag: '..gestureSettings = _mediaQueryGestureSettings'
    on the VerticalDragGestureRecognizer it installs - on Android that is
    the platform's own slop, 8 logical pixels
  so: the scroll view accepts the gesture ten pixels before the handle does,
    every time, and the arena rejects the handle

why sideways survives:
  VerticalDragGestureRecognizer accumulates only the vertical component, so
  a horizontal pull never reaches its threshold and the handle gets to 18
  unopposed
```

Flutter's own `ReorderableDragStartListener` — the widget
`note_drag_handle.dart` says it is copying, and copies correctly in every
other respect — has the missing line:

```dart
recognizer: createRecognizer()..gestureSettings = gestureSettings,
```

read from `MediaQuery.maybeGestureSettingsOf(context)`. Without it the two
recognizers race on different thresholds; with it they race on the same one,
and the handle wins on hit-test order because its route is registered first
— which is exactly how `ReorderableListView` reorders inside a scroll view.

Two documented claims are wrong as a consequence, and are the reason this
was not caught: `note_drag_handle.dart`'s own doc comment and
`frontend/doc/architecture/editor-screen.md`'s "A checklist line is dragged
by its handle" both say the recognizer "claims the pointer on the way down,
ahead of the scroll view's slop". It claims nothing on the way down. It
wins a race it is currently entering with a handicap.

`note_line_reorder_test.dart` cannot see any of this and passes: its notes
are three lines in a `SizedBox` that never overflows, so no scroll recognizer
is ever installed, and a widget test carries no gesture settings, so both
recognizers would fall back to the same 18 anyway. The regression test has
to arrange both.

Only this handle is affected. The notes list drags a card from
`onLongPressStart` on an ordinary `GestureDetector`, which beats a scroll on
time rather than on distance, and no other recognizer in `frontend/lib` is
built through a `RawGestureDetector`.

# Goal

**A checklist line is dragged by its handle whether or not the note
scrolls**, and the handle wins the pointer outright rather than by the
narrowest of margins: its recognizer is given a touch slop of zero, so it
claims the gesture on the first movement of any size while the scroll view
still waits for the device's own threshold.

The maintainer chose that over the line Flutter's own
`ReorderableDragStartListener` carries — reading
`MediaQuery.maybeGestureSettingsOf(context)`, which would leave the two
racing on the same number and let hit-test order decide. A grip that exists
for one gesture should not be racing at all.

One consequence, accepted: **a tap on the handle that drifts by a pixel now
lifts the line.** The row is claimed at once, but nothing else about the
gesture starts sooner — `LineReorderDrag.decidedAt` still needs
`kTouchSlop` before an axis exists, so the row is drawn exactly where it
sits and a drop that never moved writes nothing. What is briefly visible is
the lifted row's own shadow.

Nothing else about the drag changes: the axis lock, the units it moves
among, the level a drop writes, the auto-scroll at the edges and the
preview are all as `F009`, `F010` and `F065` left them. Mouse pointers are
untouched — `computeHitSlop` answers `kPrecisePointerHitSlop` for a mouse
whatever the gesture settings say — so desktop and web keep the behaviour
they have.

The claims the code and the architecture page make about *how* the handle
takes the pointer are corrected in the same pass, and the framework fact
under them is written where the next reader will look: a
`RawGestureDetector` does not hand its recognizers the device's gesture
settings, and a recognizer that competes with a scroll view without them
loses on Android.

# Acceptance Criteria

```yaml
- given: a checklist with more lines than the viewport, on Android
  when:  a handle is pressed and pulled down
  then:  the line lifts, the note does not scroll under it, and the drop
         reorders - the same as on a note that fits

- given: the same note
  when:  the lifted line is held against the bottom edge
  then:  the note auto-scrolls and the drop lands where the finger is,
         unchanged from today

- given: the same note
  when:  a press lands anywhere in a line other than its handle and pulls
  then:  the note still scrolls

- given: the same note
  when:  a handle is pulled sideways
  then:  the line still indents or outdents, and still does not scroll

- given: a handle
  when:  it is tapped, with or without a pixel of drift
  then:  the note is not reordered, no level is written, and the caret and
         the keyboard are where they were

- given: a note that fits the screen, or a mouse on desktop
  when:  any of the above
  then:  nothing changed
```

- A widget test reproduces the defect and fails without the fix: a note long
  enough that the editor's list reports a non-zero `maxScrollExtent`, under
  gesture settings whose touch slop is below Flutter's default, where a
  vertical drag on a handle must reorder and must leave the scroll offset
  where it was.
- `frontend/doc/architecture/editor-screen.md` says what actually decides
  the pointer, and carries the trap under the code paths it binds.
- Verified by hand on Android, which is the only place the real thresholds
  exist.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- User report against the shipped app, 2026-08-25: reordering works until
  the note has enough rows to scroll, and then a vertical drag on the handle
  only scrolls the content
- User decisions, 2026-08-25: the handle claims the gesture at zero slop
  rather than matching the platform's, and the device check is part of done
- `flutter/lib/src/widgets/gesture_detector.dart`,
  `RawGestureDetectorState._syncAll` - constructs the recognizer and runs
  the factory's initializer, and never assigns `gestureSettings`
  (Flutter 3.32.0)
- `flutter/lib/src/widgets/scrollable.dart`, `setCanDrag` - the drag
  recognizers it installs each take `..gestureSettings =
  _mediaQueryGestureSettings`
- `flutter/lib/src/widgets/reorderable_list.dart`,
  `ReorderableDragStartListener._startDragging` - reads
  `MediaQuery.maybeGestureSettingsOf(context)` and passes it to the
  recognizer it creates
- `flutter/lib/src/widgets/scroll_physics.dart`,
  `shouldAcceptUserOffset` - false while the extent is zero, which is why a
  short note has no competitor
- `flutter/lib/src/gestures/events.dart`, `computeHitSlop` - a mouse reads
  `kPrecisePointerHitSlop` and ignores the settings
- `frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart`
  - the `RawGestureDetector` and the doc comment that describes it wrongly
- `frontend/doc/architecture/editor-screen.md`, "A checklist line is dragged
  by its handle"
- `frontend/test/notes/note_line_reorder_test.dart` - three-line notes in a
  `SizedBox`, which is why the suite is green
