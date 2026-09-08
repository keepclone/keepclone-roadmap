# Result

## Commit

```
fix(editor): line the editor's controls up with the note, and colour them with it

The app bar's actions ran to the screen edge while the body and the
bottom strip both stopped on 16, so the archive button looked pushed off
the side: `AppBar.actionsPadding` defaults to `EdgeInsets.zero`, and the
12 it wanted is the 16 less the 4 an M3 `IconButton` leaves inside its
own box.

On a coloured note every control stayed grey and a lit style toggle wore
the app's amber, while both bars painted a band the note was not wearing.
There is room over a swatch for exactly one rung -- 0.08 puts Fog's glyph
under 4.5:1 and 0.035 puts Peach's step under the gap this project
already calls invisible -- so the rung moves. The bars paint nothing at
all on a coloured note, which is also what a background image will need
of them, and the step becomes the control's: one fill for the app bar's
actions, the strip's circles and a toggle that is on, derived from the
note's colour when it has one.

A disabled control keeps that fill and dims its glyph, because there the
fill is derived from what is behind it. On an uncoloured note it still
paints none, for the reason it always did: the strip under it is two
colours depending on the scroll.

Closes B025
```

## Summary

Three defects on one piece of chrome, and the third is what made the
other two soluble.

```yaml
the ruler:  the app bar's trailing action's fill now ends on the same
            vertical line the note's body and the strip's last control
            end on -- actionsPadding of 12, directional
the rung:   both bars paint nothing on a coloured note, in either scroll
            state; the 0.07 step they were spending is now the control's
the colour: every filled control in the editor resolves one fill, off the
            note when it has a colour and off the scheme when it does not
```

`NotePalette.barSurfaceOf` is `controlSurfaceOf` — same formula, same
0.07, same ceiling argument, different subject. `AppTheme.barSurface`
lost its `noteColour` parameter because it is now only ever asked about
an uncoloured note. Nothing about the colour maths is new; what changed
is who calls it.

The uncoloured screen is untouched but for one thing the acceptance
criteria name: a lit style toggle is the neutral control fill rather
than `secondaryContainer`, so the editor's chrome no longer reaches for
the app's amber accent anywhere.

## Changes

```yaml
frontend/lib/core/theme/note_palette.dart:
  barSurfaceOf -> controlSurfaceOf, _barStep -> _controlStep. The doc
  comment's subject moves from a bar over a note to a control on one, and
  gains why the bars gave the rung up.

frontend/lib/core/theme/app_theme.dart:
  barSurface is `colours.surfaceContainerHigh` and takes no note colour.
  controlSurface is new and public beside it: the one fill every filled
  control wears. editorAppBarBackground answers transparent in both
  states on a coloured note. The four IconButtonThemeData builders each
  take {Color? noteColour}. _actionStyle keeps its fill when disabled on
  a coloured note and drops it on an uncoloured one; _toggleStyle fills
  from controlSurface and states one foreground for both states.

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  actionsPadding: EdgeInsetsDirectional.only(end: 12). noteColour handed
  to _PinAndArchive, ChecklistMenu, EditorBottomBar and MarkupToolbar.
  _StripSurface paints transparent whenever the note has a colour.

frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart,
frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart:
  a noteColour parameter, passed to the chrome builder. On the bar it
  sits beside the existing `colour` hex, which keeps its own job -- the
  tile the palette opens on.

frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart:
  a noteColour parameter, threaded to _MarkupButtons for the two
  _FlashOnPress controls, which build a theme of their own.
  _BlockStyleButton's label is onSurface in both states, which is what
  removes the pair it was restating by hand.
```

## Tests

```yaml
baseline:  fvm flutter analyze -> clean
           fvm flutter test    -> +1845, all passed
after:     fvm flutter analyze -> clean
           fvm flutter test    -> +1851, all passed
rebased onto B026 (b205cf3), which touched five of the same files:
           fvm flutter analyze -> clean
           fvm flutter test    -> +1857, all passed
           the rebase was textually clean, and the mechanical gate lines
           still return what they should
```

New and changed claims:

```yaml
control_chrome_contrast_test.dart:
  - an icon on a control clears 4.5:1 against its own fill, for all
    eleven swatches in both brightnesses
  - that fill is a visible step over the note -- a bigger luminance gap
    than surface-to-surfaceContainerLow, the band this project already
    calls invisible -- and a step of the usual size against the
    uncoloured one
  - a lit style toggle's pair is no longer secondaryContainer

note_editor_screen_test.dart:
  - the trailing app bar action's fill ends where the note's body and the
    strip's last control end (failed on the old code: 796 against 784)
  - neither bar paints anything on a coloured note, at rest, with the
    note running below the strip, and scrolled under the app bar -- each
    checked together with the screen still wearing the colour, because a
    transparent bar over a bare screen is a black band either half alone
    would pass for
  - every control on the screen, both ends, is derived from the colour
    and is not the scheme's grey

editor_bottom_bar_test.dart:
  - the strip's controls on a coloured note wear the note's step
  - a disabled one keeps its fill and dims only its glyph, while the more
    button beside it keeps both

markup_toolbar_test.dart:
  - a lit toggle, and a flash, wear the control fill
  - the H1/H2/Aa labels wear the same foreground as the glyphs beside
    them, in both states
```

Untouched and still green: the uncoloured scrolled-under band at both
ends, the uncoloured control fills, the shapes, the disabled behaviour on
an uncoloured note.

On a device (Android 16 emulator, debug build of this branch, backend on
:8080), a Mint note in both brightnesses:

```yaml
the ruler:  the archive pill's fill and the more circle's fill both end on
            x=1031 of 1080, an inset of 48px = 16dp at this density, and
            the strip's left inset measures the same 48
no band:    with the note running under both bars, the pixel inside the app
            bar and the pixel in the body below it are identical --
            (226,246,211) in light, (38,77,59) in dark -- at rest and once
            the note is scrolled under. Same at the other end.
the step:   the control fill measures (212,231,198) against the note's
            (226,246,211): visible, and every glyph reads clearly
the accent: the lit H1 toggle wears that same fill. A hue scan of the whole
            formatting strip finds nothing but the note, the fill and the
            antialiasing between them -- no amber anywhere
```

`cd frontend && python3 tool/golden_path_check.py` also passed end to end
on the same build, which is what says this chrome change did not disturb
the path a person actually walks.

That look was taken before the rebase onto `B026`. What re-ran on the
merged tree is the suite, not the device.

Not seen by hand: the `_StripSurface` flicker the plan flagged as worth a
look — applying and clearing a colour while watching the foot of the note.
The transition is `kThemeChangeDuration` between two colours that are the
same at both ends, and nothing was visible at the frame rate a screenshot
run samples at, which is not the same as having watched it.

## Documentation

```yaml
doc/adr/0033-...-per-brightness.md:
  the paragraph under "The palette, and how far the colour reaches" said
  the bar's step is derived off the note's colour. That is what this
  reverses, so it now carries the arithmetic that forces one rung and
  says the rung is the control's. r7 -- the colour reaches the whole
  editor screen -- is unchanged and more true afterwards.

frontend/doc/architecture/editor-screen.md:
  the heading "Each bar paints a surface exactly while the note runs
  under it" was false for a coloured note; it is now about an uncoloured
  one, and the section carries why the bars gave the rung up, that the
  transparency is what an image will need, and that a test has to hold
  both halves. The chrome paragraphs under "The editor's bottom bar" now
  say there is one fill, when it is derived from the note, and when a
  disabled control keeps it. "Three IconButtonThemeData builders" is
  four, and says the colour travels as a parameter because ADR-0033
  rejected a scoped Theme by name. "_BlockStyleButton colours its own
  label" follows one role rather than two.

deliberately left alone:
  doc/adr/00-RULES.md and the ADR index -- this edits a record's prose
  where the code it described changed, and creates no decision. The
  notes list, labels and settings docs: nothing has been decided about
  how those should look on a colour.
```

## Follow-up

- **An imported hex outside the eleven is not covered.** A bar over a
  hue-60 derived dark already read 4.121:1 before this change and nothing
  tested it; the control fill inherits the same gap. Pre-existing, out of
  scope here, and worth its own task.
- **`F053`'s comment in `editor_bottom_bar.dart`** still says the strip
  will get a surface that appears while the note scrolls under it. That
  is now true only for an uncoloured note.
