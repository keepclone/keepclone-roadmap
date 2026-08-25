# Result — B024

## Commit

```text
fix(editor): let a handle win the pointer on a note that scrolls

A `RawGestureDetector` never hands its recognizers the device's gesture
settings, so the handle's recognizer asked for `kTouchSlop` — 18 pixels —
while `Scrollable` gives the drag recognizer it installs the platform's
own 8. On a note long enough to have a scroll recognizer at all, the
scroll accepted ten pixels first and the arena rejected the handle: the
line never lifted, no preview appeared and the drop wrote nothing. A note
that fits was fine, because a zero extent installs no competitor, and
sideways was fine, because a vertical recognizer never reaches its
threshold on a horizontal pull.

The handle now asks for no distance at all, so it claims the gesture on
the first movement of any size rather than winning a tie on hit-test
order. The cost is named where it is paid: a tap that drifts a pixel
lifts the row, which draws its shadow where the row already sits and
writes nothing, because the axis still needs `kTouchSlop`.

The class comment and the architecture page both claimed the pointer was
taken "on the way down". Nothing in the framework does that; both now say
what actually decides it, and the framework fact is a trap bound to the
handle.

Closes B024
```

## Summary

One line of behaviour: `note_drag_handle.dart` gives its
`ImmediateMultiDragGestureRecognizer` a `DeviceGestureSettings(touchSlop: 0)`.
Everything else in the change is the test that proves it and the two
documents that described the old mechanism wrongly.

A reviewer looking for the risk should look at the accepted consequence —
a tap on a handle that drifts a pixel now lifts the row — which is pinned
by a test and checked on the device.

## Changes

```yaml
frontend/lib/notes/presentation/note_editor/widgets/note_drag_handle.dart:
  - the recognizer's factory initializer sets `gestureSettings` to
    `_claimsAtOnce`, a `DeviceGestureSettings(touchSlop: 0)` carrying why
    the number is zero and why it has to be set here at all
  - the class doc comment no longer claims the pointer is taken "on the way
    down"; it says the handle wins the arena by asking for less movement
    than anything else in it, and that claiming is not lifting

frontend/test/notes/note_line_reorder_test.dart:
  - `showNote` takes optional `DeviceGestureSettings`, so a case can say
    what a device would have said; a test window carries none
  - `aLongList` — 40 lines, under an Android touch slop of 8
  - `pullFrom`/`pullLine` — a pull delivered in 6-pixel steps, which is what
    lets a lower threshold arrive first; a single `moveBy` past every
    threshold at once is resolved by the innermost recognizer and cannot
    reproduce anything
  - group `a note long enough to scroll`, five cases: a pull up on a handle
    moves the line and leaves the scroll offset at zero, the same pull down
    (the reported gesture) reorders, a pull anywhere else in a line still
    scrolls, a sideways pull still nests, and a press that drifts one pixel
    writes nothing

frontend/doc/architecture/editor-screen.md:
  - "A checklist line is dragged by its handle" says what decides the
    pointer, and names the cost of a zero slop
  - new trap, "A `RawGestureDetector` hands its recognizers no gesture
    settings", bound to the handle and to the test file: the two framework
    call sites, why only a scrolling note shows it, why sideways survives,
    what Flutter's own `ReorderableDragStartListener` does instead, and what
    a widget test has to arrange to see any of it
```

## Tests

```yaml
baseline:
  fvm flutter analyze: No issues found!
  fvm flutter test:    01:20 +1820: All tests passed!

the new case, on today's code (before the fix):
  a pull on a handle moves the line, not the note under it
  → scroll offset 50.4, expected 0 — the note scrolled 58.4 pixels of pull
    less the 8-pixel platform slop, and the order was untouched. The defect,
    by its own mechanism.

after the fix:
  fvm dart format --output=none --set-exit-if-changed .: clean
  fvm flutter analyze:                                    No issues found!
  fvm flutter test:                                       01:25 +1825: All tests passed!
  cairn arch check:                                       no findings
  cairn context <handle>:  lists the new trap among the traps aimed at it

on a device, on the emulator the maintainer started (Android 16,
1080x2400 at density 480), driven through `adb` with the golden-path
check's plumbing, on a 25-line checklist the note builds only 22 of:

  a pull on a handle, up two rows   the line moved from slot 7 to slot 5,
                                    no other line changed places, and the
                                    note's first row stayed at y=505
  a pull in the text of a line      the note scrolled, y=505 -> 304, and
                                    nothing was reordered
  a sideways pull on a handle       the line's box moved from x=120 to
                                    x=210, the order untouched
  a tap on a handle, drifting 1px   nothing moved and nothing scrolled

  the same pull, on a build with    the line stayed at slot 7 and the note
  the one line taken back out       scrolled 118 pixels under the finger
```

## Documentation

- `frontend/doc/architecture/editor-screen.md` — the wrong sentence, and the
  trap under it.
- The handle's own class comment.
- Deliberately left alone: `line_reorder_drag.dart` and
  `line_reorder_controller.dart`, whose comments describe the axis, the
  units and the drop, none of which this touches; `notes-list.md`, whose
  card drag beats a scroll on time rather than on distance and is unaffected.

## Follow-up

- No other `RawGestureDetector` in `frontend/lib` competes with a scroll
  view, so nothing else needs the same line today. The trap is what a new
  one would be caught by.
- **Four facts about driving this app on a device are written only in this
  task's log**, and the plan drew no file for them, so they were not filed:
  a release build has no `INTERNET` permission and fails with
  `errno = 1`; Android 16 refuses an app a LAN address, so a real phone
  needs `adb reverse`; `input keyevent ENTER` commits Gboard's composition
  as a newline *inside* the paragraph instead of splitting the line, so a
  typed note comes out as one block with one handle; and a sideways swipe
  from the handle column is the system's back gesture. Each would cost the
  next person the same hour. They belong beside
  `frontend/tool/golden_path_check.py` — a trap on
  `frontend/doc/architecture/testing.md` — and that is a task, not this one.
