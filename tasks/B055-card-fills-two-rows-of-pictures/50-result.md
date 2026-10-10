# B055 result

## Commit

Committed on `fix/B055-card-fills-two-rows-of-pictures` as `75330a0b (accepted as f7f7c30f, the lead's rebase onto d0b92e99, no conflict)`,
one commit on `d212fdda`, under the permission the lead passed on:

```text
fix(notes): fill a card's two rows of pictures, whatever their number

A card kept the first two rows of the editor's packing. The packing
puts the short row on top, so a note with seven pictures drew four,
on a card taller than one with six; any count above six that is not
a multiple of three lost part of a row.

The bound now keeps the newest six drawable pictures and packs those
by the same rule: only the top row can be short, and only under six.
The editor and the viewer pass a bound that never binds and are
unchanged.

Closes B055
```

Steps the lead's brief took over: `roady task start` and
`roady task review` were not run, and nothing was committed in the
store; the commit in keepclone was made here.

## Summary

`AttachmentBoxPlan.measure` now applies its bound to pictures, not to
packed rows. It drops the pictures it cannot draw, keeps the newest
`maxRows × 3` of the rest, and packs those with the unchanged
`_newestFirst`. A card (bound two rows) of seven draws
`[[7,6,5],[4,3,2]]` instead of `[[7],[6,5,4]]`. The editor and the
viewer pass `attachments.length` as the bound, which never binds, so
they draw exactly as before. The card's height prediction follows with
no edit, because the card and its prediction read the same plan.

Where to look: the five changed lines in `measure` and its doc.

## Acceptance criteria

| Criterion | Evidence | Result |
| --- | --- | --- |
| A card draws the newest six drawable pictures, newest first; 4, 5, 6, 7, 60 draw 4, 5, 6, 6, 6 | `note_card_collage_test.dart`: "a card of four, five, six, seven and sixty pictures draws four, five, six, six and six" and "a card of seven draws the newest six, newest first, in two full rows" (rows read off the screen by tile position). Packing level in `attachment_grid_test.dart`: "seven draw the newest six, both rows full", "four, five, six, seven and sixty draw …". On the base all four failed: counts `[4, 5, 6, 4, 6]`, seven drawn `[['7'], ['6','5','4']]` | pass |
| Only the top row can be partial, and only under six | `attachment_grid_test.dart` "only the top row is ever short, and only under six" sweeps 1 to 13 pictures (failed on the base); `note_card_collage_test.dart` "a card of five keeps its short row at the top" (guard, passes on both) | pass |
| Editor's collage and viewer's order unchanged | `attachment_grid_test.dart` "the editor draws seven with the newest alone on top": `[[7],[6,5,4],[3,2,1]]` and viewer order 7..1 (passes on base and branch: a guard). `note_pictures.dart`, `attachment_grid.dart` and `_newestFirst` are not in the diff. The existing editor and viewer tests pass | pass |
| Metrics comment, the plan's doc and `pictures.md` say what is true | Diff of `note_card_metrics.dart` (comment only), `attachment_box_plan.dart` (`measure`'s doc, class doc's first line) and `mobile/doc/architecture/pictures.md` "The collage" | pass |
| Frames of 4, 5, 6, 7 for the veto | `artifacts-2072fd21/` in the task directory, below | pass |
| `fvm flutter analyze` and `fvm flutter test` clean | analyze: "No issues found!"; test: "+2181: All tests passed!" | pass |

Also held: "a newest picture with no usable shape costs no box" (seven
pictures, the newest declared 0 × 0, draw `[[6,5,4],[3,2,1]]`). It
passes on the base too: the base already drops such pictures before
it packs. It is kept as a guard against veto row 3's rejected
alternative (trimming in `attachmentsFor`), which would fail it. The
metrics matrix's seven-picture case still predicts the laid-out height
exactly.

## Frames

In the task directory, `artifacts-75330a0b/` (ignored by the store's
git through the task's `.gitignore`). They were drawn at `2072fd21`;
nothing they draw from changed since (40-log.md, review round 1):

- `B055-list-light.png`, `B055-list-dark.png`: the real notes list at
  412 × 915, two columns, cards with 4, 5, 6 and 7 pictures
- `B055-editor-seven-light.png`, `B055-editor-seven-dark.png`: the
  editor opened on the seven-picture note
- `B055_frames_test.dart`: the throwaway test that drew them

Each picture is a 400 × 300 PNG with its number on it (1 is the
oldest), coloured by age. The thick black ring round the new-note
button is `flutter_test`'s way of painting a shadow, not the app's.

## Changes

| File | What it does now |
| --- | --- |
| `mobile/lib/notes/pictures/attachment_box_plan.dart` | `measure` keeps the newest `maxRows × maxPerRow` drawable pictures, then packs them; its doc says why |
| `mobile/lib/notes/list/layout/note_card_metrics.dart` | `attachmentsFor` comment only |
| `mobile/doc/architecture/pictures.md` | "The collage": what the card takes, and how it differs from the editor past six |
| `mobile/test/notes/pictures/attachment_grid_test.dart` | packing claims: bounded counts, row shapes, the unusable newest picture, the editor's and viewer's seven |
| `mobile/test/notes/list/note_card_collage_test.dart` | card claims through the real card: tile counts and rows read off the screen |
| `mobile/test/notes/list/note_card_metrics_test.dart` | the seven-picture case renamed: "seven pictures, the oldest drawn nowhere and said nothing about" |

## Tests

At the tip `75330a0b`:

- `cd mobile && fvm dart format .` — 0 changed
- `cd mobile && fvm flutter analyze` — No issues found
- `cd mobile && fvm flutter test` — 2181 passed, 0 failed
- `cairn arch check` — no findings
- No device step. The plan's optional handset comparison with Google
  Keep is the maintainer's and was not done.

## Documentation

Updated: `measure`'s doc, the class doc's first line, the
`attachmentsFor` comment, `pictures.md` "The collage". Left alone:
`NoteCardGeometry.attachmentGridRows` and its comment in
`note_card.dart` ("three to a row, so six"; "no +n"), which are now
true and are B056's file.

## Follow-up

- The maintainer's veto on rows 1 to 6 of the plan, against the
  frames. Row 5's optional handset check of Keep with seven or more
  pictures is still open; a veto becomes a follow-up task.

## Noticed

- In the frames, a card of four is taller than a card of seven: four
  puts its newest picture alone across the full width. That is the
  packing rule the plan keeps (Keep's), not this change.
