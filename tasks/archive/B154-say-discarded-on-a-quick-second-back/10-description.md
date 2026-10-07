# Still say "Empty note discarded" when back is pressed twice quickly

# Abstract

On an empty new note, back can take a moment while the app checks
whether the note holds anything or waits for a picture being picked. A
second back in that moment closes the editor at once; the note is then
discarded behind it and "Empty note discarded" is never shown, where
Keep says it however fast back is pressed. A related case is a sign-out
closing the editor while a move to the trash is still running, which
could show "Note moved to trash" on the connect screen; it is thought
unreachable but not proven.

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
short. The old client's discard was local and immediate. (Keep's
behaviour is as reported in filing; nothing in this repository records
it.)

## Decided (defaults, open to veto in `30-plan.md`, 2026-10-07)

- **The second back still pops at once**, as today, and the first
  leave's "Empty note discarded" is said over a messenger `_leave`
  takes before it waits — the way `B132` already says the pick's
  sentence. A stuck first leave (a picker that never answers) still
  lets the person out, which `B132` and `B153` rely on. Rejected:
  handing every caller the first call's future, and ignoring the
  second back; either holds the screen for good behind a stuck pick.
- Re-read at 688e613c: `leave()` is `open_note_editor.dart:444-470`,
  `_leave` is `note_editor_screen.dart:218-234`; the problem is as
  described.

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
is reached only from the list's drawer. Re-read at 688e613c:
`account_screen.dart:215` is still the only pop of every route, the
account screen is pushed only from the list's drawer (`main.dart:218`),
and the editor pushes only the picture viewer
(`note_pictures.dart:85`), so the editor is never beneath it. Decided
(default, open to veto): shown unreachable in the result and said in
`editor.md`; no code. Folded here rather than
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
