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
