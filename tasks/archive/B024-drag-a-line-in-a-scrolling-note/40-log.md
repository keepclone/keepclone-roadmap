# Log — B024

## Baseline, before any edit

```text
cd frontend && fvm flutter analyze   → No issues found! (ran in 3.7s)
cd frontend && fvm flutter test      → 01:20 +1820: All tests passed!
```

Nothing in the tree was already failing, so every hit after this point is
this branch's.

## The plan's one-line snippet does not compile

The Implementation Strategy shows the cascade as

```dart
(recognizer) => recognizer
  ..onStart = (globalPosition) => _take(context, editorState, globalPosition)
  ..gestureSettings = const DeviceGestureSettings(touchSlop: 0),
```

and Dart binds the second cascade to the *arrow body's* expression, not to
`recognizer`: `The setter 'gestureSettings' isn't defined for the class
'Drag?'`. `gestureSettings` goes first, so the closure is last and swallows
nothing. A fact in the plan that turned out false, and nothing about the
task's shape.

## A downward pull from the top of a note cannot witness the scroll

The first shape of the regression case pulled line 0 down, which is the
gesture the report describes — and it failed on the order while the scroll
offset stayed at 0, so it read as "the drag did nothing" rather than as
"the scroll took it". A note standing at `minScrollExtent` has nowhere to
go downwards: the scroll view still *accepts* the gesture and still rejects
the handle, and then clamps its own delta to nothing.

So the case that carries the diagnosis pulls **up** on a line in the middle,
where the scroll view has somewhere to go. On today's code it fails at
`pixels == 50.4` — 58.4 pixels of pull less the 8-pixel platform slop —
which is the defect by its own arithmetic. The downward pull is kept beside
it, because it is the gesture that was reported.

## What the reproduction needed that was not obvious

A pull delivered as one `moveBy` cannot fail. Both recognizers are offered
the same event, and the innermost route — the handle's — is offered it
first, so at 18 against 8 the handle still resolves first and wins. The
defect needs the pull to *accumulate*: only then does the scroll view reach
8 while the handle is still short of 18. The helper moves six pixels at a
time for that reason alone, and it is written into the trap.

## The device check, and what it cost

Run on the emulator the maintainer started mid-session (sdk_gphone16k_x86_64,
Android 16, 1080x2400 at density 480), driven through `adb` with the
golden-path check's own plumbing. The four gestures pass with the fix, and
the decisive half is the counterfactual: the *same* gesture on a build with
the one line taken back out leaves the line at slot 7 and scrolls the note
118 pixels under the finger. That is the report, on Android, and it is what
the fix repairs.

Five things got in the way, none of them about the change:

- **A release build cannot reach the network.** `INTERNET` is in the debug
  and profile manifests only, and the failure surfaces as
  `SocketException ... Operation not permitted, errno = 1`. The golden path
  builds `--debug` for this reason and does not say so; the reason is worth
  having beside the flag.
- **Android 16 refuses an app the local network.** The same
  `errno = 1` for a LAN address from the app while `adb shell curl` reaches
  it fine. On the emulator `10.0.2.2` is the host and the question does not
  arise; a real phone needs `adb reverse` — and, for enrolment, a debug
  build first.
- **`input keyevent ENTER` does not split a line.** Gboard holds what
  `input text` typed as a *composition*, and a hardware ENTER arriving over
  one commits it as a newline **inside** the paragraph. Forty typed lines
  come out as one line with thirty-nine newlines in it, carrying one handle
  and one checkbox — a note that looks right in a screenshot and has nothing
  to drag. A space commits the composition first; ENTER after it splits.
- **A sideways swipe from the handle column is the system's back gesture.**
  The handle sits at x=84, inside the left edge gesture-navigation claims,
  so every sideways pull left the note instead of nesting a line. Three-button
  navigation for the duration.
- **The accessibility tree shows what is built, not what is on screen**, and
  it merges: while the whole note was one paragraph there was one node for
  all of it, and once the lines were real blocks every line and every handle
  came back separately with bounds. Whether the note scrolled is read from a
  row's `y`, not from which rows are listed.

Also, with the backend up the note re-renders while the drop is syncing, and
the reading right after a gesture is of a note that has scrolled and will
come back on its own. The check stops the backend for the gestures, or waits
for two readings to agree.
