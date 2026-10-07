# B173 result

## Commit

Tip f62043b4 on ae5d984f; rebased by the lead onto main 86281367 as f4628fca.

```text
fix(notes): keep the picture viewer on its picture when the list moves

A picture added on another device, or one before the picture on screen
deleted, moved every later picture one page under a pager that stayed
on its index: the person was shown another picture with no word said.
The viewer now finds the hash it showed in the new list and jumps
there. Pages match by key, so a moved picture keeps its zoom, and the
viewer's own jump is not taken for a turn that clears it.

Closes B173
```

## Summary

`AttachmentViewer.didUpdateWidget` now follows the hash on screen: found
in the new list, the pager jumps there (only when the index changed, no
animation, no sentence); gone, today's step to the one in its place, or
the last one, unzoomed. Two further pieces keep zoom with a moved
picture: a `findChildIndexCallback` so the page's state follows its
hash, and `_turned` ignoring the pager's report of the viewer's own
jump. Look at `attachment_viewer.dart` `didUpdateWidget` to `_turned`.

Steps the lead's brief took over: the branch (cut from `ae5d984f`), the
status changes and `roady task review` (none run), the commit (made on
the lead's passed-on permission).

## Acceptance Criteria

| Criterion | Evidence |
|---|---|
| A picture before going keeps it on screen, one fewer | test "a picture before it going keeps it on screen, counting one fewer": m2 hit-testable, "Image 1 of 2". Red on the base: m2 not on screen |
| A picture added before keeps it on screen, one more | test "a picture added before it keeps it on screen, counting one more": m2 on screen, "Image 3 of 4". Red on the base |
| Zoomed stays zoomed; pager turns once zoomed out | test "...stays zoomed and holds the pager": scale > 1.01 and a fling does not turn it; "...turns the page once zoomed out": pinch closed, fling reaches m3, "Image 2 of 3". Both red on the base; both red without the `findChildIndexCallback`; the first red without the guard in `_turned` |
| Existing steps hold | the 13 tests before this task pass unchanged, among them "the list coming back without the picture on screen shows the one in its place" and "...without its only picture closes the viewer", and "the page after a zoomed picture that was deleted still turns" |
| `pictures.md` says the viewer follows the picture | "The viewer" gains the rule; the account-deleted paragraph says the step is only for the picture on screen; new trap "A `PageView` matches its pages by index, not by key", which `cairn context attachment_viewer.dart` now lists |
| Tests red first; checks clean | the 5 new tests failed on the base (`B173-red.txt` in the scratchpad: `+13 -5`); format, analyze, test, arch check below |

A fifth test, "a swipe after the list changed goes to the picture next
to the one on screen" (back from m2 reaches m1, "Image 2 of 4"), is red
on the base too.

## Changes

```yaml
mobile/lib/notes/pictures/attachment_viewer.dart:
  didUpdateWidget follows the hash; _indexOfHash, _showPage, _turned;
  PageView gets findChildIndexCallback by hash
mobile/test/notes/pictures/attachment_viewer_test.dart:
  _Note.putFirst; group "a list that changes before the picture on
  screen", 5 tests; _onScreen, _scaleOf, _pinchClosed helpers
mobile/doc/architecture/pictures.md:
  the viewer's rule, the account-deleted paragraph, a trap
```

## Tests

```yaml
fvm dart format .:      0 changed
fvm flutter analyze:    No issues found
fvm flutter test:       +1849, All tests passed (the viewer's file: 18)
cairn arch check:       no findings
```

## Device check

None required by the plan: the case needs a second device, and the
widget tests drive the rebuild the editor makes. Open: a second device
adding a picture to the note open in this device's viewer, seen on a
phone.

## Documentation

`mobile/doc/architecture/pictures.md` as above. The `_Broken` doc
comment ("the viewer steps to the one in its place") is about the
picture on screen and stays true.

## Follow-up

None.
