# B055 log

## Execution

Run under a milestone lead. The lead's brief took over: the status
changes (no `roady task start` / `roady task review` run here), the
commit in keepclone (permission passed on for this task), and the store
commit (none made here).

Branch `fix/B055-card-fills-two-rows-of-pictures`, cut from `4e846639`.

### The plan's assumptions, checked against the tree

- Three callers of `AttachmentBoxPlan.measure` — held: `attachmentsFor`
  passes `NoteCardGeometry.attachmentGridRows`; `note_pictures.dart` and
  `picturesInCollageOrder` pass `attachments.length` (grep for
  `AttachmentBoxPlan.measure`).
- The record is oldest first and `_newestFirst` reads it backwards —
  held: its doc's worked example, and the existing test "four pictures
  added in order draw newest first".
- No test asserts a card of seven draws four tiles — held: the only
  seven-picture case is the metrics matrix's "a seventh, drawn nowhere",
  which compares prediction to layout and pins no count. Its name stopped
  being true and is renamed.
- No in-flight task edits these files — held: of the store's plans, only
  archived ones name `attachment_box_plan.dart`, `pictures.md` or the two
  test files.

### Tests before the change

The new tests were run on the unchanged packing first. Five failed:
seven drawn as `[['7'], ['6','5','4']]`, the counts `[4, 5, 6, 4, 6]`,
the "only the top row is short" sweep, and the two card tests (four
tiles for seven; rows read off the screen). Three passed on the base and
are kept as guards, not as evidence of the change: the editor's seven
and the viewer's order (Boundaries), the card of five keeping its short
row on top, and "a newest picture with no usable shape costs no box" —
the base already drops undrawable pictures before it packs; the test
holds the bound on the right side of that drop (veto row 3's rejected
alternative would fail it).

### Frames

The plan's "real list at a two-column phone width": the real
`NotesListScreen` over a fake core holding four cards (4, 5, 6 and 7
pictures), at 412 × 915, then the editor opened on the seven by a tap.
Light and dark both, as the lead's brief asks (the plan said light
only). Pictures are 400 × 300 PNGs drawn in the test, each a colour by
its age with its number on it. Roboto and the Material icon font are
loaded from the machine for the run, so the text is legible; neither is
in the tree.

The scratch test sat in `mobile/test/` only for its run, because its
relative imports reach `test/support/`; it was never committed, was
removed after, and its copy is beside the frames.

Frames drawn from `2072fd21` into `artifacts-2072fd21/`. The thick black
ring round the new-note button in the list frames is `flutter_test`'s
own: it sets `debugDisableShadows`, which paints an elevation as a
solid outline. The app does not draw it.
