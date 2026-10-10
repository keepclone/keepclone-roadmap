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

## Review round 1 — reviewer, 2026-10-10

Read at `2072fd21` detached, base `4e846639` (`git merge-base main
HEAD`); `git status` shows no untracked file. Exit: **accept**.

### Gates, run at the tip

| Command | Output |
| --- | --- |
| `fvm flutter analyze` | No issues found! |
| `fvm dart format .` | Formatted 248 files (0 changed) |
| `fvm flutter test` | +2170: All tests passed! |
| `cairn arch check` | no findings |

### Mutations, run against `attachment_grid_test`, `note_card_collage_test`, `note_card_metrics_test`; each restored

| Mutation in `measure` | Red |
| --- | --- |
| The base's `packed.take(maxRows)` back | 5: grid "seven draw the newest six", "four … sixty", "only the top row is ever short"; card "four … sixty", "a card of seven draws the newest six" |
| The limit taken before undrawable pictures are dropped (veto row 3's rejected shape) | 1: grid "a newest picture with no usable shape costs no box" |
| The oldest six kept instead of the newest | 2: grid "seven draw the newest six"; card "a card of seven draws the newest six" |
| Own probe: `picturesInCollageOrder` bounded at 2 rows | 1: grid "the editor draws seven with the newest alone on top" |

The editor's guard pins `[[7],[6,5,4],[3,2,1]]` at `maxRows: 7` (what
`note_pictures.dart` passes for seven) and the viewer's order 7 down to
1. Both editor and viewer pass `attachments.length`, so the room is
`3 × length` and never binds.

### Derivation from `measure` and `_newestFirst` at the tip

| Pictures | Rows drawn on a card |
| --- | --- |
| 1 / 2 / 3 | `[1]` / `[2,1]` / `[3,2,1]` |
| 5 | `[5,4]` over `[3,2,1]` |
| 6 | `[6,5,4]` over `[3,2,1]` |
| 7 | `[7,6,5]` over `[4,3,2]` |
| 13 | `[13,12,11]` over `[10,9,8]` |
| 60 | `[60,59,58]` over `[57,56,55]` |
| 7, newest 0 × 0 | `[6,5,4]` over `[3,2,1]` |

Only the top row can be short, and only under six drawable pictures.
`maxRows: 0` draws nothing, as on the base. The card and its height
prediction read the same plan, and `_rowOf` and `_stacked` are
untouched; the metrics matrix case "seven pictures, the oldest drawn
nowhere …" checks prediction equal to the laid-out card at two widths
and three text scales, and passes. It passed on the base too, so it is
a guard here, not evidence of the change.

### Criteria

| Criterion | Shown | By |
| --- | --- | --- |
| Newest six, newest first; 4, 5, 6, 7, 60 draw 4, 5, 6, 6, 6 | yes | the grid and card tests; red under mutations 1 and 3 |
| Only the top row partial, only under six | yes | the 1-to-13 sweep, red under mutation 1; the derivation |
| Editor's collage and viewer's order unchanged | yes | guard test, red under the own probe; `note_pictures.dart`, `attachment_grid.dart`, `_newestFirst` not in the diff |
| Metrics comment, `measure`'s doc, `pictures.md` true | yes | read at the tip; no "used to", "no longer" or "before" in the changed lines |
| Frames of 4, 5, 6, 7 | yes | four PNGs, light and dark: 4 `[4]` over `[3,2,1]`, 5 `[5,4]` over `[3,2,1]`, 6 and 7 two full rows, 7 `[7,6,5]` over `[4,3,2]` at the height of 6; the editor's 7 `[7]`, `[6,5,4]`, `[3,2,1]` |
| analyze and test clean | yes | gates above |

Boundaries hold: the diff is the six files the plan names;
`note_card.dart`, `_rowOf`, `_stacked`, `_titleHeight` untouched; in
`note_card_metrics.dart` only the `attachmentsFor` comment; no "+n"; no
core change. The work contradicts none of veto rows 1 to 6.

### Noticed (nits, none blocks)

- `pictures.md` "The collage": "The viewer swipes in the same order"
  now follows a passage that sets the card's order against the
  editor's, so "the same" can be read as the card's. It is the
  editor's.
- `measure`'s doc breaks its line early after "`[[7, 6, 5], [4, 3,
  2]]`, where".
- 2026-10-10 lead: review round 1 at 2072fd21, exit accept, 2 low doc nits (a sentence in pictures.md "The collage" reads as the card's order, it is the editor's; an early line break in measure's doc). Folded into one executor round with the rebase onto main. No RFC. The reviewer ran the gates, three mutations and a probe of its own in its worktree.
- 2026-10-10 executor: both nits fixed. `pictures.md` now says the
  viewer swipes in "the editor's order"; `measure`'s doc is re-wrapped.
  Folded into the one commit and rebased onto `d212fdda` with no
  conflict; new tip `75330a0b`. Gates at the tip: analyze clean, format
  0 changed, 2181 tests passed, `cairn arch check` no findings. The
  frames directory was renamed to `artifacts-75330a0b/` and not redrawn:
  since `2072fd21` the only changes in the diff are doc comments, and
  `git diff --stat 4e846639 d212fdda` shows nothing under
  `mobile/lib/notes/` or in `app_theme.dart`, which is all the frames
  draw from.
- 2026-10-10 reviewer, review round 2 at `f7f7c30f` (rebased onto
  `d0b92e99`): exit **accept**. `git diff 2072fd21 f7f7c30f -- mobile/lib/notes/pictures mobile/doc/architecture/pictures.md`
  shows only the two nits fixed ("the editor's order"; `measure`'s doc
  re-wrapped, no code line changed); `git diff d0b92e99 f7f7c30f` is the
  same six files. `fvm flutter analyze`: No issues found;
  `fvm flutter test`: +2193, all passed.
- 2026-10-10 lead: review round 2 at f7f7c30f (nits fixed at 75330a0b; the lead rebased onto d0b92e99, no conflict; the reviewer ran analyze and the suite again, 2193 passed), exit accept, 0 findings. No RFC. The frames under artifacts-75330a0b/ are open to veto on rows 1 and 2; the optional look at Keep's seven-picture card on a phone is in 50-result.md.
