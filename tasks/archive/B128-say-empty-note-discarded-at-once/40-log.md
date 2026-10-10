# Log: B128

## Execution, 2026-10-10

Under a lead: branch `fix/B128-say-empty-note-discarded-at-once`, cut
from main 7a590648. The lead runs `roady task start` and
`roady task review`.

Assumptions under Definition of done, checked at 7a590648:

- `showSnackBar` without `removeCurrentSnackBar` before it, in
  `mobile/lib/notes/`: only `_leave` (277) and `_openLabels` (611-613)
  of `note_editor_screen.dart` (grep with three lines of context).
  Held.
- `_labelTheNewNote` says its refusal through `_say` before
  `_pushAndDrainOnReturn` pushes the editor (`notes_list_screen.dart`
  403-412, 421-429). Held.
- Only the two pick tests assert a sentence and then the discard in
  order: of the 18 `Empty note discarded` assertions under `test/`,
  only `note_pictures_test.dart` 1152 and 1179 follow another
  sentence. Held; the full run confirms it (no other test changed).
- `run: _sendEach` is still in `_openLabels` (605). Held.

The plan left open whether the pick's sentence is seen for a frame
before the discard replaces it. A temporary probe (30 frames of 16 ms
after the pick answers, each asserting the sentence is absent) passed:
the pick's sentence is replaced in the frame it is said and is never
drawn. The two pick tests assert that, and `editor.md` says it. V2's
cost is then "not seen", not "may not be read"; noted in the result.

The editor's label-read test puts a snackbar up on the app's messenger
itself. No editor path puts a sentence up and then lets the label
sheet be opened over it without the list, so the test stands in for
the list's sentence directly.

- 2026-10-10 hand-back at f122500c. The executor reported V2 costs more than the plan said: the pictures refusal is never drawn when back is pressed during a pick on an empty note. Lead decision, open to veto: V2 stands, since the note is discarded and the refusal has no note to be about. Review round 1 opened.
- 2026-10-10 review round 1 at f122500c: exit back, 1 finding (editor.md 708-709 and the result say the pick sentence is never seen; it shows while three core calls run). No RFC. The reviewer ran its own probes.

## Review round 1

- Finding accepted. My probe ran over a fake core that answers at
  once, so it could not see the three core calls between the pick's
  sentence and the discard. `editor.md` and `50-result.md` now say the
  discard replaces the pick's sentence once the core has answered the
  read, `CloseNote` and the trash, so it may show briefly. The
  paragraph above on the probe is wrong for the same reason. No test
  name or comment said "never drawn"; no code change. Format, analyze
  and the full test run (2245) are clean. New tip: adbb5139.
- 2026-10-10 review round 2 at adbb5139: exit accept, 0 findings. The reviewer re-read the doc diff and skipped the full suite (docs only).
