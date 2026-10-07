# B173 plan

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| A list that grows before the page | In scope | Newest first: every add from another device lands at index 0, before every page | Shrink only; adds keep moving the page |
| What the viewer shows when the list changes | The picture the person is looking at, wherever it now is | The obvious reading of the Goal; Keep's behaviour is not checked | - |
| Zoom of a picture that stays but moves index | Kept | The person did not change anything; losing a zoomed detail to another device's edit is the same surprise in small | Reset on any move: simpler, no change to how pages are matched |
| A sentence when the list changes under the viewer | None; the count changes | Today's step says nothing either, and the picture on screen no longer changes | A snackbar |

## Analysis

`_AttachmentViewerState` (`attachment_viewer.dart:40-72`) keeps the
page as an index in two places, `_at` and the `PageController`.
`didUpdateWidget` reads the hash that was at `_at`, clamps `_at` when
the list shrank below it, and clears `_zoomed` when the hash at `_at`
changed. It never looks for the shown hash in the new list.

The pages are `PageView.builder` children keyed by hash
(`ValueKey(hash)`, ~line 124), but **without a
`findChildIndexCallback` the sliver matches children by index, not
key**: a picture that moves index gets a new `_Page` state, so its
`TransformationController` (the zoom) is lost while the parent's
`_zoomed` may still hold the pager still. Keeping zoom needs the page
state to follow its hash; resetting it needs `_zoomed` cleared in the
same update. Either way the two must agree, or the pager never turns
again (the reason the comment at ~66-68 exists).

## Implementation Strategy

In `didUpdateWidget`, find the hash that was on screen in the new list.
Found: set `_at` to its index and jump the pager there, with no
animation, only when the index changed. Not found: today's fallback
(clamp, step to the one in its place, zoom reset). Give the
`PageView.builder` a `findChildIndexCallback` by hash so the page's
state, and its zoom, move with it. Then `pictures.md`, "The viewer"
(~283-300) and the "account deleted" paragraph (~160-168): the viewer
follows the picture, not the position. If the `findChildIndexCallback`
point bit, it is a trap for that page (`doc/architecture/traps/schema.yml`).

Rejected: keying the controller's page from the hash at build time
(the pager's position is the controller's, and a second source of truth
for the page is what this task removes).

## Files to Modify

```yaml
mobile/lib/notes/pictures/attachment_viewer.dart:   follow the hash
mobile/test/notes/pictures/attachment_viewer_test.dart: new cases; _Note
  gains an add before the page beside leaveOut
mobile/doc/architecture/pictures.md:                the viewer's rule
```

## Task Checklist

1. Check the assumptions below.
2. Red tests, each claim able to fail on today's code. "On screen" means
   the page a tap reaches (`hitTestable`), since a `PageView` can build
   a neighbour:
   - the second of three on screen, the first left out: the same
     picture on screen, "Image 1 of 2";
   - the second of three on screen, a new picture put first: the same
     picture on screen, "Image 3 of 4";
   - a zoomed picture whose index moves stays zoomed, and after zooming
     out a fling turns the page;
   - a swipe after the move goes to the picture next to the one on
     screen in the new list.
3. The existing tests pass unchanged, above all 229-240 (the picture on
   screen going) and 242-252 (the last one going).
4. The change, then `pictures.md`, then the Definition of done.

## Boundaries

- `note_pictures.dart` and `picturesInCollageOrder` do not change: the
  viewer is still handed the list in collage order.
- The Delete path (`_remove`, the question) does not change; it already
  picks the picture before it asks.
- No sentence, no animation on the jump.
- No core or message change.
- Shared files: none with `B096` or `B097`. `T063` (no milestone)
  names this file for its shared dialogs; nothing to order.

## Definition of done

From `mobile/` (`doc/toolbox.md`):

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
cairn arch check      # from the repository root
```

No device step is required: the case needs a second device, and the
widget test drives the rebuild the editor makes.

Assumptions about the tree at `eeff67e3`:

- `attachment_viewer.dart` is as at `77dfd0f6` (no commit since).
- The viewer is pushed only from `note_pictures.dart:openPictureViewer`,
  rebuilt on every editor change.
- A hash appears at most once in `Note.attachments`.

## Risks

- A jump while the person is mid-swipe: `jumpToPage` ends the drag.
  Acceptable; say so in the code if a test shows it.
- `didUpdateWidget` runs on every editor change: a jump when the index
  did not change would cancel a swipe for nothing.
- Both the picture on screen and one before it removed in one update:
  the fallback's "one in its place" is by the old index; no new rule.
