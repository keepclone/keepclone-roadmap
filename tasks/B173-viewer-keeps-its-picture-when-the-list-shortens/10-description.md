# Keep the picture viewer on its picture when one before it goes

# Abstract

When a picture earlier in the note is removed, for instance deleted on
another device, while the person looks at a later one in the picture
viewer, the viewer silently moves on to the next picture: with the
second of three on screen and the first deleted, it now shows the third,
"Image 2 of 2". A picture added on another device does the same the
other way, since the newest picture comes first. Nothing tells the
person the picture changed under them.

# Context

Found in `B171`'s execution (its `50-result.md`, Findings to file, 5).
Since `B171` the list can shorten without anyone on this device
touching the viewer: the core leaves a picture the account deleted
out of `Note.attachments` once this device learns the deletion. The
plan there left the shortening logic unchanged, and a widget test
pins the step as it is.

Read at main `77dfd0f6`, unchanged at `eeff67e3`:

```yaml
mobile/lib/notes/pictures/attachment_viewer.dart:
  40-44  _pages (PageController) and _at, both an index
  56-72  didUpdateWidget: reads the hash that was at _at, clamps _at
         when the list got shorter than it, and resets zoom when the
         hash at _at changed - it never looks for where the shown hash
         went, so a removal before _at moves every later picture one
         page down under a page that stays put
mobile/lib/notes/editor/note_pictures.dart:88-99
  the viewer is rebuilt from picturesInCollageOrder(editor.attachments)
  on every change of the editor
mobile/lib/notes/pictures/attachment_box_plan.dart:136-155
  the collage order, flattened, is the add order reversed: a picture
  added anywhere lands at index 0, before every page
mobile/test/notes/pictures/attachment_viewer_test.dart:
  229-240 'the list coming back without the picture on screen shows
          the one in its place, counting one fewer' - the intended
          step when the picture ON screen goes
```

What is intended, and stays: the picture on screen going (deleted
here from the viewer, or learnt deleted) steps to the one in its
place; the last one going closes the viewer.

What is wrong: a picture before the one on screen going or arriving
changes the picture on screen.

Decided in preparation, by default (open to veto, `30-plan.md`):

- A list that grows is in scope (was open question 1). The collage is
  newest first, so every picture another device adds while the viewer
  is up lands before the page on screen; it is the commoner case.
- The viewer stays on the picture the person is looking at (was open
  question 2). How Keep's viewer behaves when a picture changes on
  another device is not checked; nothing in the repository records it.
- A picture that stays on screen keeps its zoom when its position
  changes.

A picture's hash is unique within a note: a hash added twice is one
member (`core/doc/architecture/document.md`, D2a).

## Placement: v2.1

It needs a second device adding or deleting a picture of the very note
open in the viewer. Nothing is lost - the person pages back - and the
count changes, so it is not silent about the list, only about the page.

# Goal

A picture the person is looking at in the viewer stays on screen
while it is still in the note, whatever else the list gains or loses.

# Acceptance Criteria

- The list coming back without a picture before the one on screen
  keeps the same picture on screen, and the count reads one fewer
  ("Image 1 of 2" for the second of three when the first goes).
- A picture added before the one on screen keeps it on screen, the
  count one more.
- A zoomed picture that stays on screen stays zoomed, and the pager
  still turns once it is zoomed out.
- The existing steps hold: the picture on screen going shows the one
  in its place; the last one going closes the viewer; zoom resets
  when the picture on screen changed.
- `mobile/doc/architecture/pictures.md` says the viewer follows the
  picture, not the position.
- Widget tests for each new case, red first; `fvm dart format .`,
  `fvm flutter analyze`, `fvm flutter test` and `cairn arch check` are
  clean.

# Evidence

- `B171`'s `50-result.md`, Findings to file, 5
- The lines above, at `eeff67e3`
