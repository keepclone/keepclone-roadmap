# Hold a second back while the first is still leaving, so a discard or a pick's end is still said

# Abstract

A back on the editor starts `leave()`, which can wait: on a wordless
new note it reads the note before deciding to discard it, and after
`B132` it waits for a pick in flight. A second back during that wait
pops the route at once, because `leave()` answers `false` to any call
after the first (`_left`). The first leave then finishes behind the
popped route: an empty new note is trashed with no "Empty note
discarded", since the screen that would say it is no longer mounted.
Keep says the discard however fast the person presses back.

# Context

## At e185e52

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  305-322 leave(): `if (_left) return false;` - the second call answers
    "nothing discarded" at once, while the first is still in
    _readHoldsNothing (356: it waits for _picturesInFlight, then reads)
mobile/lib/notes/editor/note_editor_screen.dart:
  471-477 PopScope(canPop: false): every back calls _leave
  199-215 _leave: `final discarded = await _editor.leave();` then
    `if (!mounted || _closingGone) return;` - the first call's true
    comes back to an unmounted screen and says nothing; the second
    call's false pops
```

After `B132` (ready) back also waits for a pick the person made; its
plan keeps the second back's answer unchanged and files it: "the pick
then finishes behind the pop and its sentence still reaches the
messenger" (a refused picture's sentence is said, the messenger being
taken before the wait), while the discard's snackbar still goes
unsaid, since `_leave` reads `mounted` and not a messenger taken
beforehand.

## Keep and the old client

Keep's back on an empty new note leaves and says "Empty note
discarded" every time; there is no wait for a second press to cut
short. The old client's discard was local and immediate.

## Shapes (for preparation)

- **The second back waits for the first**: `leave()` hands every
  caller the first call's future, so the second back pops with the
  first's answer and the snackbar is said once, by whichever caller is
  still mounted (or by a messenger taken before the wait, as `B132`
  does for the pick's sentence).
- **The second back is ignored while the first is out**: the route
  stays until the first leave pops it. Simpler; a stuck first leave
  (a picker that never answers, `B132`'s risk) then holds the screen
  for good, which is the reason `B132` kept the second back popping.
- `B153` (the core stopped) relies on the second back popping today;
  whichever lands second keeps both behaviours.

# Goal

## A pop that is not the editor's own, while the Trash is out (F148)

The same family on the editor's other way out: something pops the
editor's route while a command of the editor is still out. `F148`
made `_trash` pop only while its route is still current, and say
"Note moved to trash" whoever popped, over the messenger it took
first. So a sign-out that pops every route while the `Trash` is out
would be followed by the notice over the connect screen, where its
Undo meets a signed-out core (after `B174`, the signed-out sentence;
before it, "Try again"). `F148`'s plan's last Risk reads the
opposite ("the pop is not _trash's, so no notice lands on the
connect screen"); its result's finding 6 corrects it.

```yaml
mobile/lib/auth/account_screen.dart:212 (2f34edc0): after signOut,
  navigator.popUntil((route) => route.isFirst) - the only pop of
  every route in mobile/lib
mobile/lib/notes/editor/note_editor_screen.dart:814-846 _trash:
  838 `if (route != null && route.isCurrent) navigator.pop();`, then
  _sayMovedToTrash whether it popped or not
```

`F148`'s reviewer judged it unreachable in practice: while the
`Trash` is out the editor is the top route, and the account screen
is reached only from the list's drawer. Folded here rather than
filed alone, because the question is the same as this task's — what
the editor still says after a pop it did not make — and the answer is
likely a sentence in the editor doc and a test, not a change.

# Goal

However many times back is pressed, a leave that discards the note
says so, and the screen leaves once. A pop the editor did not make
while its `Trash` is out is either shown unreachable or followed by
nothing that misleads.

# Acceptance Criteria

- A wordless new note, back pressed twice while the first leave's read
  is held (a withholding fake): the route pops once, the note is
  trashed once, and "Empty note discarded" is shown. A widget test
  drives it and fails at the base.
- After `B132`: the same with a pick held — the pick's refused picture
  is still said, and a note left empty by the pick still says
  "Empty note discarded". Tested.
- `CloseNote` is still sent once (`T082`'s pin, if landed, stays
  green).
- A leave that never answers still lets the person out (the behaviour
  `B132`'s risk relies on), or the result says why not.
- The notice after a pop the editor did not make while its `Trash` is
  out (a sign-out's `popUntil`): either the result shows no route can
  run it with the `Trash` out, or the notice stays off a screen where
  its Undo cannot succeed (the connect screen), with a widget test.
  `mobile/doc/architecture/editor.md`'s Delete section says which.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- `B120`'s `50-result.md`, Follow-up: "A second back during the wait
  pops at once ... it then trashes an empty note unmounted, without the
  snackbar." Not filed until now.
- `B132`'s `30-plan.md`, Boundaries: "`leave()`'s answer to a second
  call ... unchanged ... Filed as a finding, not fixed here."
- Re-read at e185e52 in filing (lines above); not seen on a device.
- Widened 2026-09-26: `F148`'s `50-result.md`, "Findings to file", 6
  (the sign-out's pop while the `Trash` is out), and its `30-plan.md`
  Risks, last entry; read at 2f34edc0.
