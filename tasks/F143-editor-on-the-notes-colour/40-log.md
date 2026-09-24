# F143 log

## Baseline, at 6a34cb1 before the first edit

```text
fvm dart format .     Formatted 204 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      01:01 +1352: All tests passed!
cairn arch check      10 findings (unused), all core/ notices
```

The background baseline run printed `13 findings (coverage, unused)`:
it ran after the palette's `git mv` had started, so three of the
thirteen were the moved files not yet owned. Re-read with the registry
in place: the same ten core notices, nothing under mobile/.

## Where the plan was stale (lead's seam addendum)

- P0's rebase is moot: F132, F129 and F136 are on main at 6a34cb1.
- `readOnly` is gone from the screen (F140: `acceptsEdits`,
  `_onDisabledTap`); the bottom bar still takes `readOnly`, so the
  "drop readOnly ?" mutation is on `EditorBottomBar`'s Colour.
- The lifted row paints `theme.scaffoldBackgroundColor` in `RowInHand`,
  not `colorScheme.surface`, and the overlay is outside the Scaffold:
  the fill travels `NoteChecklistBody -> DraggingRow -> _InTheOverlay
  -> RowInHand`, each an optional `surface`, null on Default.

## The chip canvas trap holds on Flutter 3.41.9

A probe showed `ActionChip` under a `Material(type: canvas, color:
null)` with `canvasColor` = the scheme's surface; the transparent
`backgroundColor` reaches only the `Ink`. The first draft of the chip
test read `Material.color` only and passed with or without the fix;
it now resolves a canvas-type Material to the theme's `canvasColor`
and reads the `Ink`'s decoration, and goes red when the override is
dropped. A trashed (disabled) chip paints no fill either.

## The contrast test imports `app_theme.dart`

The claim is over the app's own two schemes, so the test takes
`AppTheme.light` / `.dark`. `cairn arch check` does not flag a test
under `test/notes/colour/` importing `lib/app_theme.dart` (the list's
hairline test already does the same); the `colour` slice's `lib/`
reaches nothing.

## Mutations, each seen red (then restored)

```text
_controlStep = 0.08                   contrast: Fog at 4.46:1 (dark)
surfaceOf(.., Brightness.light)       coral in dark; control step
pills keep surfaceContainerHighest    control step
circles keep surfaceContainerHighest  control step
app bar on the control step           app bar paints nothing
sheet seeded selected: null           colour ticked
send on pick and again on close       one SetColour per pick
paint the tapped value                paints the core's read-back
read the colour once at open          remote change; read-back; stays up
drop readOnly on onColour             trashed: no palette, sends nothing
RowInHand keeps scaffoldBackground    lifted row carried on the note
drop the chip canvas override         chip paints no fill (live, trashed)
```

## Frames

Rendered by a throwaway widget test (real `NoteEditorScreen` over the
shared fake, `AppTheme` light/dark, Roboto and Material Icons loaded
from the host, `debugDisableShadows = false` so the lifted row's
shadow is a shadow). The test was removed before the commit's tree was
final and is not in the diff. Its runs report failures only because it
flips `debugDisableShadows`, which the framework's invariant check
catches after each frame was written.

## Gate, at 4b82d19

```text
fvm dart format .     Formatted 206 files (0 changed) in 1.27 seconds.
fvm flutter analyze   No issues found! (ran in 6.5s)
fvm flutter test      01:06 +1369: All tests passed!
cairn arch check      10 findings (unused). — the core notices; no
                      mobile finding
grep notes/list/theme|list/widgets/note_colour_sheet mobile/   nothing
grep "sayItIsNotBuiltYet(context, 'Colour')" mobile/lib        nothing
grep -rln controlSurfaceOf mobile/lib/notes/editor
                      mobile/lib/notes/editor/note_editor_screen.dart
```

## Review round 1

Rebased onto 9b01edf (B103) with `git rebase --onto 9b01edf 6a34cb1`,
clean. Folded into the one commit, now `258c3c1`:

- New prose lines over 80 columns reflowed: `architecture/editor.md`
  (the pick-and-repaint paragraph), `slices/editor/editor.md:39`,
  `slices/list/list.md:84`. `slices/editor/editor.md:5` predates this
  task (c1af3be) and is left; the README's table row and the slice's
  `meta.yml` title are single-line by format, as their siblings are.
- The role table's Default app bar reads "the scheme's", without
  "as before".
- Added "a Default note is the scheme's surface in light" beside the
  dark one; forcing a fill on Default (`fill ?? 0xFF00FF00`) turns both
  red.

```text
fvm dart format .     Formatted 206 files (0 changed) in 4.10 seconds.
fvm flutter analyze   No issues found! (ran in 10.2s)
fvm flutter test      01:21 +1378: All tests passed!
cairn arch check      10 findings (unused) - the core notices only
```
