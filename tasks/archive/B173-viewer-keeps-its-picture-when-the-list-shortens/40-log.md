# B173 log

## Execution, under the v2.1 lead

The lead's brief took over: the branch (cut from main's tip `ae5d984f`),
the status changes (none run), the commit (permission passed on) and the
review hand-off. The four veto rows were read by the lead on 2026-10-07
and are the lead's decision, taken as the plan defaults them.

Assumptions, at `ae5d984f`:

- `attachment_viewer.dart` unchanged since `77dfd0f6`: held. The only
  commit since on the three planned files is `ac9fc79f`, which touched
  `pictures.md`'s tile section only.
- The viewer is pushed only from `note_pictures.dart:openPictureViewer`,
  rebuilt by a `ListenableBuilder` on the editor: held (the one
  constructor call outside the class is `note_pictures.dart:93`).
- A hash appears at most once in `Note.attachments`: taken from the
  description (`core/doc/architecture/document.md`, D2a); not re-read.

The first zoom-out test passed on the base for the wrong reason: with
three pictures and the first left out, the base already showed the last
one, so a fling had nowhere to go and the expected page was the one
already up. It now uses four pictures, so the page after the moved
picture differs from the page the base lands on.

The plan's analysis named one cause for losing zoom (no
`findChildIndexCallback`). There is a second: `PageView` reports the
viewer's own `jumpToPage` through `onPageChanged`, which cleared
`_zoomed` for a picture still zoomed, so the pager was no longer held
and a fling turned the page away from it. `_turned` ignores a report of
the page already shown. Each of the two was removed in turn and the
suite run: without the callback both zoom tests fail (the second with
the pager stuck, as the plan predicted); without the guard the
"stays zoomed and holds the pager" test fails. Both are in the trap on
`pictures.md`.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran three mutations. Nits: the new trap heading states only the first claim (the pager reporting the viewer own jump is not in it); the result miscounts the viewer file tests (22, not 18; 17 before, not 13).
Lead: rebased onto main 86281367 (clean): tip f4628fca; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1850 passed.
