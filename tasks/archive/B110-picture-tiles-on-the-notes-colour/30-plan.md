# B110 plan: a waiting or broken picture tile on the note's colour

Side: **mobile only** (`mobile/lib/notes/`). No core change, no
`api.rs` change, no bindings regeneration. The device step needs an
APK, so the executor runs the `cargo ndk` row of `doc/toolbox.md` to
pack the release library the branch already has (a build, not a Rust
edit).

## Analysis

```yaml
tile:  mobile/lib/notes/pictures/attachment_tile.dart
  _Placeholder (147-161)  ColoredBox(surfaceContainerHighest)
  _Broken      (168-199)  ColoredBox(surfaceContainerHighest)
                          + Icons.broken_image_outlined in onSurfaceVariant
  both are drawn from AttachmentTile.build (no source), and from
  _Loaded's frameBuilder / errorBuilder (waiting, refused, mismatch)
editor path:
  note_editor_screen.dart _scaffold 535-540 resolves `fill` and
  `control` (controlSurfaceOf) once per draw; _note(context, fill:)
  578 builds NoteCollage (note_pictures.dart:26), which builds
  AttachmentGrid (pictures/attachment_grid.dart:14) -> AttachmentTile
card path:
  note_card.dart build 299 resolves `fill`; ReservedAttachmentBoxes
  (398-428) builds AttachmentTile (416)
not on the path:
  AttachmentViewer draws on its own black page; DeliveryBadge has its
  own fixed fills (black54, error) and is unchanged
slices: pictures may reach core only; list and editor may reach
  colour/note_palette.dart. Handing the colour down adds no edge.
```

Measured on paper with the scheme values F143 printed for `AppTheme`
(amber seed, SDK 3.41.9) and the eleven swatches:

```yaml
tile (controlSurfaceOf) over its note:  1.13-1.20 luminance ratio, every
                                        swatch, both brightnesses - the
                                        same step the pills and circles
                                        stand off the note with
onSurface on the tile:        min 4.53 (Fog, dark)  - pinned today
onSurfaceVariant on the tile: min 3.44 (Fog, dark), 3.69 Sage dark,
                              3.75 Sand dark, 3.95 Peach light
```

`B110-tiles.png` beside this file draws today against B110 on all
eleven and Default, light and dark (a drawing of the rule, rendered by
`B110-tiles.py`; the device frames below are what the veto reads).

## Implementation Strategy

1. **The tile takes the fill it is handed.** `AttachmentTile` gains an
   optional surface — the fill a waiting or broken tile wears over a
   coloured note, null for the scheme's `surfaceContainerHighest` — and
   passes it to `_Placeholder` and `_Broken` on every path that draws
   them (no source, frame not yet decoded, refused, mismatch). Its doc
   says why: a coloured note has one rung (ADR-0033) and a tile that
   is not a picture yet stands on it, as Keep's shade of the note does.
2. **The glyph follows the fill.** On a handed surface the broken
   glyph is `onSurface`; on null it stays `onSurfaceVariant`.
3. **Thread it down, pictures side**: `AttachmentGrid` takes the same
   optional surface and hands it to every tile.
4. **Editor**: `_note` receives `control` alongside `fill`;
   `NoteCollage` takes it and hands it to `AttachmentGrid`.
5. **Card**: `build` resolves `controlSurfaceOf(fill, scheme)` when
   `fill` is not null and hands it to `ReservedAttachmentBoxes`, which
   hands it to each tile.
6. **Colour test**: `note_palette_contrast_test.dart`'s existing test
   names the broken glyph as the second reader of the pair it pins
   (name and doc), so a change to the step reports the tile as well as
   the controls. No second loop computing the same numbers.
7. **Docs**: `mobile/doc/architecture/pictures.md` (the tile table and
   a sentence of why), `mobile/doc/architecture/editor.md` (a row in
   "The note's colour" table; the "one rung ... the controls'"
   sentence names the tile too), `mobile/doc/slices/colour/colour.md`
   line 3 if it still says the rung is only a control's.

Rejected on the way: the pictures slice reading the colour (a new
edge for one expression; the tile would still be told the colour);
a scoped `Theme` over the collage (ADR-0033 rejects it for the editor,
and it would recolour the badge's `error` too); a new derived shade
for tiles (a second rung ADR-0033 says there is no room for).

## Open to veto (defaults taken)

| # | Default | Alternative | Why the default |
|---|---|---|---|
| V1 | The tile wears `controlSurfaceOf(fill)`, the same rung as the editor's controls | a shade of its own; the note flat (the tile vanishes); keep the grey | ADR-0033 leaves one rung and a tile sits on the note directly, so it stacks no third surface; in the editor a tile is a control (a tap opens the viewer). Inside the ADR's rule, no ADR edit. The maintainer vetoes from the device frames |
| V2 | The surface is handed in (port A) | pictures -> colour edge (B) | no new slice edge; the bars already take `surface ?? ...` |
| V3 | Broken glyph `onSurface` on a coloured note, `onSurfaceVariant` on Default | `onSurfaceVariant` everywhere (min 3.44:1, clears 3:1 for a graphic, and is what the editor's control icons actually draw — see Risks) | the pair `controlSurfaceOf` is sized for and the test already holds at 4.5:1 |
| V4 | The card's play mark (`_PlayIcon`, note_card.dart:475) is not in B110 | fold it in (same shape, same file) | not a picture tile; filed as its own finding, visible in `B110-tiles.png` |
| V5 | Default is unchanged: `surfaceContainerHighest`, glyph `onSurfaceVariant` | — | the goal says so |

## Files to Modify

```yaml
mobile/lib/notes/pictures/attachment_tile.dart:   the surface, both boxes, the glyph
mobile/lib/notes/pictures/attachment_grid.dart:   hands the surface to each tile
mobile/lib/notes/editor/note_pictures.dart:       NoteCollage takes and passes it
mobile/lib/notes/editor/note_editor_screen.dart:  _note receives control
mobile/lib/notes/list/widgets/note_card.dart:     resolves it; ReservedAttachmentBoxes
mobile/test/notes/pictures/attachment_tile_test.dart
mobile/test/notes/pictures/attachment_grid_test.dart
mobile/test/notes/editor/note_editor_colour_test.dart
mobile/test/notes/list/note_card_collage_test.dart
mobile/test/notes/colour/note_palette_contrast_test.dart:  name and doc
mobile/doc/architecture/pictures.md
mobile/doc/architecture/editor.md
mobile/doc/slices/colour/colour.md:               only if its line 3 needs it
```

## Task Checklist

1. Baseline: the gate below at the branch point, recorded in `40-log.md`.
2. Tests first, each seen red on today's code:
   - a tile handed a surface fills its waiting box and its broken box
     with it, and the glyph is `onSurface`; a tile handed none keeps
     `surfaceContainerHighest` and `onSurfaceVariant` (guard, green
     before and after);
   - the grid hands its surface to every tile it draws;
   - the editor, on a coloured note, light and dark: a waiting tile and
     a broken tile fill with `controlSurfaceOf` of the note's fill; on
     Default they keep `surfaceContainerHighest`;
   - the card, the same claims, light and dark.
3. Strategy 1-5.
4. Strategy 6, then 7.
5. Gate.
6. Device frames (below) into the screenshots folder; the paths go in
   `50-result.md`.

### Device step (for the veto)

Claim: on a real phone, a coloured note's waiting tile and broken tile
wear the note's shade, on the card and in the editor, in light and
dark, and a Default note's are the grey they are today.

```yaml
build:  the cargo ndk row, then `fvm flutter build apk --release`
        (doc/toolbox.md, "The shell on the emulator")
setup:  a stack of the executor's own (backend/README.md), two
        emulators A and C on one account, as B171's step
state:  on A, a note with pictures, synced; C then holds the note while
        the account answers one picture as not yet stored (a waiting
        tile that stays) and one with bytes that are not the ones named
        (the broken glyph). Tampering the executor's own stack is fine;
        a removal that reads as a deletion draws no tile at all (B171)
        and is not the state wanted
frames: on C, card and editor, Coral and Fog (the binding contrast
        swatch) in light and dark, and Default in both; adb screencap
out:    {keepclone}/screenshots/B110-<short sha>/
```

If a state cannot be reached on the device, the frames for it come
from a throwaway widget test over the real screens (as F143's did),
the log says which frame came from where, and the test is not
committed.

## Boundaries

- **`NotePalette` does not change**: not `controlSurfaceOf`, not
  `_controlStep`, not `_darkLightness`, not the swatch table. The
  derived-dark lightness is `T098`'s fork, held for the maintainer.
- **No new slice edge**: nothing under `mobile/lib/notes/pictures/`
  imports `notes/colour/`; `mobile/doc/slices/*/meta.yml` unchanged.
- **Default is untouched**: every null path keeps
  `surfaceContainerHighest` and `onSurfaceVariant`.
- **The tile's box never moves**: sizes, `AttachmentBoxPlan`,
  `NoteCardMetrics` and the card's height prediction are not touched;
  a colour is not a term in the height (ADR-0033, ADR-0031).
- **The delivery mark is unchanged**: `DeliveryBadge`, its fills and
  words, `delivery_mark.dart`.
- **What a tile draws for which load answer is unchanged**
  (`reportBroken`, `drawsBroken`, `blobDeleted` drawing the box, the
  eviction in `RedrawnOnArrival`): only the colours of the two boxes
  and the glyph move.
- **Not in scope**: `_PlayIcon` on the card, the editor's pill and
  circle icon colour, `AttachmentViewer`. Each is a finding (see the
  report), not an edit here.
- No core, `api.rs` or `mobile/packages/keepclone_core/` change; no
  ADR edit. `frontend/` is read-only.
- Neighbour: `B055` (backlog) also edits the card's collage in
  `note_card.dart`; whichever lands second rebases.

## Definition of done

```sh
cd mobile && fvm dart format .                 # 0 changed
cd mobile && fvm flutter analyze               # No issues found
cd mobile && fvm flutter test                  # all green
cd mobile && fvm flutter test test/notes/pictures/attachment_tile_test.dart \
  test/notes/pictures/attachment_grid_test.dart \
  test/notes/editor/note_editor_colour_test.dart \
  test/notes/list/note_card_collage_test.dart \
  test/notes/colour/note_palette_contrast_test.dart   # green; the new
                                                      # cases were red at base
cairn arch check                               # no mobile finding beyond baseline
grep -rn "import.*colour/" mobile/lib/notes/pictures/        # nothing
grep -n "controlSurfaceOf" mobile/lib/notes/list/widgets/note_card.dart   # >= 1 line
grep -n "controlSurfaceOf" mobile/doc/architecture/pictures.md    # >= 1 line
ls {keepclone}/screenshots/B110-*/                 # the frames
```

## Risks

- **A derived yellow in dark.** `T098`'s preparation finds that
  `onSurface` over `controlSurfaceOf(surfaceOf(hex))` fails 4.5:1 in
  dark for derived hues around 55-80 (worst, hue 60, about 4.1:1) at
  today's `_darkLightness` 0.20, and lands its test with a named
  exception set for them. A broken glyph drawn on a waiting tile of such
  a note inherits that exception unchanged. B110's contrast claim
  iterates the eleven swatches only, which all clear, so it needs no
  exception set of its own; the lightness fix is not B110's (Boundary).
- **The controls' icons are not the pair the test pins.** The editor's
  pills and circles take `IconButton`'s default foreground, which in
  the pinned SDK is `onSurfaceVariant`
  (`flutter/lib/src/material/icon_button.dart:1083`), while the test
  and `controlSurfaceOf`'s doc speak of `onSurface`. With V3 the tile's
  glyph stands out more than the pill icons on the same fill; the frames show whether that reads as a mismatch. Filed as a
  finding, not fixed here.
- **A step too small to read as a tile.** 1.13 is the step the pills
  stand off the note with; on a card, a waiting tile flush to the
  card's top with no hairline may read as a lighter band rather than a
  picture to come. The device frames are what show it; V1 is the veto.
- **The device state is hard to hold.** A waiting tile that fills
  before the frame is taken shows nothing; the fallback above covers
  it, and the log says so.
