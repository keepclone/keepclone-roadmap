# B110 log

Branch `fix/B110-picture-tiles-on-the-notes-colour`, cut from
`dd978bfe` (main at the start).

## Baseline at dd978bfe

```yaml
fvm dart format .:      0 changed (221 files)
fvm flutter analyze:    No issues found
fvm flutter test:       +1678, All tests passed
cairn arch check:       no mobile finding; 10 core notices (unused
                        may_depend_on), unchanged by this task
grep import.*colour/ in lib/notes/pictures/:  nothing
```

The first baseline run was spoiled by the executor: the new tests were
being written while it ran, so it compiled three half-edited files and
reported them failing (+1643 -3). It was thrown away and the suite run
again on a detached checkout of `dd978bfe` with a clean tree, which is
the +1678 above.

## Red at the base

The new tests, over today's code (`B110-red-at-base*.txt` in the
executor's scratchpad):

```yaml
attachment_tile_test, attachment_grid_test:
  compile-red - `AttachmentTile` and `AttachmentGrid` take no surface
  at the base, so the new cases cannot be written against it
note_editor_colour_test:
  red:   coloured note, light and dark - a waiting and a broken tile
         wear the control step (fill was surfaceContainerHighest)
  green: Default note, light and dark (guards)
note_card_collage_test:
  red:   coloured card, light and dark (the same claim)
  red:   the clipping test - its expected picture colour now reads
         the tile's new fill on a coral card
  green: Default card, light and dark (guards)
```

## Notes

- The clipping test compares a rendered pixel with the tile's fill.
  `controlSurfaceOf` is an `alphaBlend` worked in fractions of a
  channel, so the expected colour is taken through `toARGB32()` — the
  eight bits the screen draws — rather than compared as a float.
- The card test's pump gained an optional picture source over
  `PictureCore` (the pictures slice's test fixture) so a broken tile
  can be drawn on a card; without one every tile waits, as before.

## Device step: the fallback, not the device

The plan's device step was not run: the emulator was held by another
agent's walk and this execution was told not to touch it or adb. Every
frame in `screenshots/B110-941f06ac/` came from a throwaway widget test
(the plan's own fallback) over the real `NoteCard` and
`NoteEditorScreen`, with Roboto and Material Icons loaded from the
pinned SDK; the test was deleted after the run and never committed.
No cargo build was needed. The two-emulator walk is written into
`50-result.md` as owed to the next device batch.

## Gate at the tip

```yaml
format: 0 changed; analyze: No issues found
test:   +1693, all passed (base +1678; 15 new)
arch:   no mobile finding
greps:  as the plan expects
```

Branch tip: `941f06ac`.

## Review round 1 (on 941f06ac)

A fresh reviewer, in its own worktree detached at `941f06ac`. Outputs
under the reviewer's scratchpad, `B110-review-*.txt`.

### Gate, re-run

```yaml
fvm dart format .:    0 changed (221 files)
fvm flutter analyze:  No issues found
fvm flutter test:     +1693, All tests passed
cairn arch check:     no mobile finding (the 10 core notices)
boundaries:           git diff --stat dd978bfe..941f06ac -- core
                      mobile/packages mobile/lib/notes/colour/note_palette.dart
                      doc/adr frontend -> empty
slices:               only mobile/doc/slices/colour/colour.md, line 3
                      (prose); no meta.yml touched
imports:              grep colour/ under lib/notes/pictures/ -> nothing
construction sites:   AttachmentTile is built only by AttachmentGrid and
                      ReservedAttachmentBoxes; AttachmentGrid only by
                      NoteCollage; NoteCollage only by _note. Every one
                      hands the surface
untouched:            the box, AttachmentBoxPlan, NoteCardMetrics, the
                      height prediction, DeliveryBadge, reportBroken,
                      drawsBroken
```

### Every path that draws a box

| Path in `attachment_tile.dart` | Carries `surface` | A test that goes red without it |
|---|---|---|
| no source (`build`, `_Placeholder`) | yes | tile "waits on it with nothing to reach"; card clipping test |
| frame not yet decoded (`frameBuilder`, `_Placeholder`) | yes | **none** (survives the full suite, +1693) |
| refused, not stored / unreadable / offline / `blobDeleted` (`errorBuilder`, `_Placeholder`) | yes | tile "waits on it"; grid; card coloured x2; editor coloured x2 |
| mismatch (`errorBuilder`, `_Broken`) | yes | tile broken; card coloured x2; editor coloured x2 |
| null (Default) | `surfaceContainerHighest`, glyph `onSurfaceVariant` | tile guards; card and editor Default x2 each |

The editor hands `_note` the `control` `_scaffold` already resolves
(null on Default); the card resolves `controlSurfaceOf(fill)` only when
`fill` is not null. The contrast test's existing test is renamed to
name the broken glyph as the pair's second reader, with a doc line; no
new loop.

### Mutations (each reverted with `git checkout --`)

| # | Mutation | Caught by |
|---|---|---|
| 1 | no-source `_Placeholder` drops `surface` | tile "with nothing to reach"; card clipping test |
| 2 | `frameBuilder` `_Placeholder` drops `surface` | **nothing** in the five files, nothing in the full suite |
| 2' | the same, with a throwaway probe: bytes held (`threeByTwoPng`), `pumpUnderSource` without `runAsync`, fill checked | the probe goes red (green at the tip); probe deleted |
| 3 | `errorBuilder` `_Broken` drops `surface` | tile broken; card coloured light+dark; editor coloured light+dark |
| 4 | `errorBuilder` `_Placeholder` drops `surface` | tile "waits on it"; grid; card coloured x2; editor coloured x2 |
| 5 | glyph `onSurfaceVariant` on a handed surface | tile broken; card coloured x2; editor coloured x2 |
| 6 | the card passes `fill`, not the rung | card clipping test; card coloured x2 |
| 7 | the rung on Default (card and editor, `controlSurfaceOf(surface)`) | card Default x2; editor Default x2 |
| 8 | the editor passes `fill`, not `control` | editor coloured x2 |
| 9 | clipping test compares the float `controlSurfaceOf` to the pixel | red: expected red 0.9203, actual 0.9216 (235/255). The blend is worked in fractions of a channel and the screen holds eight bits, so `toARGB32()` is the honest expectation, not a loosening |

### What the frames show

The 12 frames are from a throwaway widget test, not a device (the log
says so; the device walk is owed).

- **The fill does its job.** On Coral and Fog, light and dark, the two
  tiles are a shade of the note, not a grey block: lighter than the
  note in dark, darker in light, the same step the pills and circles
  stand off with. Default is the grey it was, identical to before.
- **Flush to the card's top, it reads as tiles here — because there are
  two.** The 4px gap between them and the hard edge above the title
  make two boxes; with the glyph in one, it reads as "pictures to
  come". On Fog dark the step is the smallest but still visible. The
  frames do not show the case the executor's doubt is really about:
  **one** waiting picture spanning the card's width, with no gap and no
  glyph. That would read as a lighter header band of the note, not a
  picture — it has nothing but a bottom edge to say otherwise. Keep's
  answer is the same (a flat shade), so this is the V1 veto, not a
  defect; the maintainer should ask for that frame before vetoing.
- **The glyph against the pill icons.** In light the glyph is near-black
  (`onSurface`) while the pin/archive/add/palette/more icons are a
  softer brown-grey (`onSurfaceVariant`); in dark it is a touch whiter
  than them. Side by side on one screen it is noticeable once pointed
  out, not jarring: the tile sits a hand's width from the pills. It is
  the icons that are off the pinned pair, not the glyph — B198's
  subject, correctly filed.

### Defects

1. **The in-flight wait is untested.** `frameBuilder`'s `_Placeholder`
   (bytes arriving or decoding: "nothing yet, in flight", the first
   row of `pictures.md`'s table and the waiting state a person sees
   most) can drop `surface` and all 1693 tests stay green. Every new
   "waiting" test reaches the box through `errorBuilder` (a refusal)
   or through no source. One tile test closes it: bytes held, pumped
   without `runAsync`, the fill is the handed surface (mutation 2'
   shows it goes red).

### Nits

- `pictures.md`: "The grey box on a coloured note **was** a hole cut out
  of the colour" narrates the change (no history narration before
  release). "A grey box on a coloured note would be a hole cut out of
  the colour" says the same as a reason, as the Dart doc already does.
- The second commit's subject is 93 characters (the first 74); the lead
  may reword at landing, e.g. `fix(notes): draw a waiting or broken
  picture on the note's rung`.
- `pictures.md`'s "handed ... through `AttachmentGrid` and the card's
  `ReservedAttachmentBoxes`" leaves out `NoteCollage` on the editor's
  side; harmless, the chain is one hop.

### Verdict

**accept after fixes**, smallest first:

1. `pictures.md`: "was a hole" -> "would be a hole".
2. One test in `attachment_tile_test.dart`: a tile handed a surface
   whose bytes are held but not yet decoded waits on it.

### Findings to file

- None new. B196, B198, B199 exist in the backlog and cover what the
  frames raise.

## Round 2 (on ac9fc79f)

```yaml
fix_1: pictures.md - "was a hole" -> "would be a hole"; the hand-off
       names NoteCollage beside AttachmentGrid and
       ReservedAttachmentBoxes
fix_2: attachment_tile_test - "a tile handed a surface waits on it while
       its bytes decode": bytes held (threeByTwoPng), pumpUnderSource
       without runAsync, no RawImage, the fill is the handed surface.
       Red under the reviewer's mutation 2 (frameBuilder's _Placeholder
       with surface: null): only this test failed, +20 -1, expected
       the handed 0xFF3A7486, actual the scheme's surfaceContainerHighest.
       Green with the mutation reverted
fix_3: the second commit's subject is now
       "fix(notes): draw a waiting or broken picture on the note's rung"
```

Folded rather than appended: the three commits were replayed onto
`dd978bfe` by cherry-pick, the test amended into the tile commit and
the page wording into the docs commit; the rebuilt tree is identical
to the fixed one (`git diff` empty). Only the last commit carries
`Closes B110`.

```yaml
commits: 571ed255 (tile), 2390eb09 (editor and card), ac9fc79f (docs)
format:  0 changed; analyze: No issues found
test:    +1694, all passed (base +1678; 16 new)
arch:    no mobile finding
```

Branch tip: `ac9fc79f`.

## Review round 2 (on ac9fc79f)

Same reviewer, worktree detached at `ac9fc79f`.

```yaml
diff 941f06ac..ac9fc79f:  pictures.md (wording) and attachment_tile_test
                          (one test); nothing else in the tree moved
format:   0 changed (221 files)
analyze:  No issues found
test:     +1694, All tests passed (round 1 +1693; one new)
mutation_2: frameBuilder's _Placeholder with surface: null -> red, only
            "a tile handed a surface waits on it while its bytes
            decode" (+20 -1); reverted, green (+21)
pictures.md: "would be a hole" reads as a reason, no narration left;
             the hand-off names NoteCollage; every line within 80
subjects: 74, 63, 66 characters; only the docs commit closes B110
```

The new test also pins what it relies on (`asked == 1`, no
`RawImage`), so it cannot pass by drawing the error path instead.

**accept.** No defects; no findings to file.
