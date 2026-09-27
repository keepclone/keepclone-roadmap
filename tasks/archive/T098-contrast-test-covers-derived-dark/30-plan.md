# Plan — T098: the derived dark in the mobile colour test

Prepared at `44dc3fab`. Test-only: one test file changes, nothing in
`lib/`, no record, no core, no emulator.

## Held for the maintainer

The plan for the test is complete and needs no answer to run. What is
held is the colour: **`onSurface` on the control over a derived dark
misses 4.5:1 for yellow hues**, and the fix is a fill the maintainer
picks from a picture (ADR-0033 r4 is the rule the number would move
in; the maintainer chooses fills from a rendering, never a table).

On paper — WCAG luminance, `onSurface` taken as tone 90 of the amber
seed's neutral palette (luminance 0.761-0.765 across the plausible
chroma; the exact RGB is Flutter's and the executor's run is what
settles the digits), fills `HSL(hue, 1, 0.20)`, control the 0.07 blend
`controlSurfaceOf` takes:

```yaml
onSurface over the derived fill (r4's claim):
  worst: hue 60, 4.68-4.70:1        # r4 says 4.69: holds, test green
onSurface over controlSurfaceOf(derived fill):
  hue 55: 4.47-4.50    # borderline; the run decides
  hue 60: 4.10-4.12    # worst
  hue 65: 4.19-4.21
  hue 70: 4.30-4.33
  hue 75: 4.40-4.42
  hue 80: 4.48-4.49    # borderline; the run decides
  every other hue: clears
the knobs, worst control over all hues:
  _darkLightness 0.19: 4.39-4.43      # still misses
  _darkLightness 0.18: 4.72-4.75      # clears; text on the fill ~5.3
  _controlStep 0.035 at 0.20: 4.39-4.42  # a halved rung still misses
  _controlStep 0 at 0.20: 4.68        # clears only by having no rung
```

The shipped app shows it: an imported note in a saturated yellow or
amber, opened in the editor in dark, puts its pills and circles'
icons at about 4.1:1. The eleven swatches are unaffected.

The options, from the person's side — what an imported yellow note
looks like in dark:

| | What changes | For | Against |
|---|---|---|---|
| A | Every derived dark sits at 0.18, not 0.20 | One number; the control clears everywhere with margin; still inside Keep's own band (0.15-0.32) | Every imported colour is a shade darker, not only yellow; r4's number and its "largest value" reason change (an ADR-0033 revision) |
| B | 0.20 stays; the controls over a derived fill take no rung | The note's colour is exactly r4's | On an imported note the pills and circles vanish into it — the "one rung" ADR-0033 settles is lost there |
| C | Lightness per hue: lower only where yellow needs it | Blues and reds keep today's shade | A curve where a constant was; the clever kind of code this repo prefers not to own |
| D | Accept ~4.1:1 on derived yellows | No change | A known miss of `mobile/CLAUDE.md`'s 4.5:1 in the shipped app, recorded as a cost in ADR-0033 |

**Recommendation: A**, shown to the maintainer as a rendering (the
same saturated hues at 0.20 and 0.18 in dark, with a control over
each) before it is chosen. It is a separate task the lead files; this
one lands the test with the exception, and that task removes the
exception in the same change that moves the number — which the test
forces, because a hue in the set that starts clearing turns it red.

## Decisions (defaults taken; each open to veto)

| # | Decision | Default | Why |
|---|---|---|---|
| 1 | Hue grid | 0 to 355 in steps of 5, `HSLColor.fromAHSL(1, hue, 1, 0.5)` | The old client's grid; the worst hue (60) is on it, and the luminance of a fully saturated colour at fixed HSL lightness peaks exactly at 60, so a finer grid finds nothing worse |
| 2 | Saturation | Fully saturated only | For a fixed hue and HSL lightness, luminance rises with saturation, so saturation 1 is the worst case; a grey or pastel source lands darker |
| 3 | Path | hue → `NotePalette.hexOf` → `NotePalette.surfaceOf(hex, Brightness.dark)` | Exercises the stored-hex path an importer's value takes, and needs nothing private; `_darkLightness` stays private |
| 4 | Scheme | `AppTheme.dark.colorScheme`, not `Brightness.dark` alone | What the app paints; the old test did the same |
| 5 | Light brightness | Not tested for derived hexes | r4 is a claim about dark; light paints the hex verbatim and no rule in ADR-0033 bounds it (Findings, below) |
| 6 | The control pair | Tested, with a named exception set | The acceptance criterion's "if not implied": it is not implied, and on paper it fails |
| 7 | Shape of the exception | A named `const` set of hues whose comment gives the reason and measured ratios; hues outside it must clear, hues inside it must still miss | A `skip:` would stop checking the other 66 hues and would silently survive a fix; a two-way set checks both and forces its own removal |
| 8 | Membership | Whatever the run measures under 4.5, expected {55?,60,65,70,75,80?} | The borderline hues depend on Flutter's exact `onSurface` RGB, which is data the run produces, not a decision |
| 9 | Failure message | `because:` names the hue and the ratio to two places | The existing test's style; the AC asks for the hue |
| 10 | Structure | Two new `test`s beside the existing loop, sharing one helper that yields `(hue, fill)` | The file already has the contrast helper; no new file, no widget |

## Analysis (44dc3fab)

- `mobile/test/notes/colour/note_palette_contrast_test.dart:7-13` has
  `_contrast` (WCAG, opaque); `:20-38` loops `AppTheme.light` and
  `AppTheme.dark` and checks `onSurface` over `controlSurfaceOf(fill)`
  for the eleven. No hex outside the table appears.
- `mobile/lib/notes/colour/note_palette.dart:104-112`: `surfaceOf`
  takes a table hit first (upper-cased), then `parse`, then
  `_derivedDark` in dark. `:168-171`: `_derivedDark` sets HSL
  lightness to `_darkLightness = 0.20`, keeping hue and saturation.
  `:130-134`: `controlSurfaceOf` blends `onSurface` at `_controlStep =
  0.07` over any colour.
- `mobile/lib/app_theme.dart:35-40`: the dark scheme is
  `ColorScheme.fromSeed(amber, dark)` with `surface` and
  `outlineVariant` overridden; `onSurface` is the seed's own.
- `mobile/lib/notes/editor/note_editor_screen.dart:537-540`: the
  editor's controls wear `controlSurfaceOf(fill)` for any non-null
  fill, derived ones included — which is why the control pair is
  a real, shipped pair and not a hypothetical.
- `frontend/test/core/control_chrome_contrast_test.dart:169-186`: the
  old client's guarantee — `onSurface` over the derived fill, every 5
  degrees, `because: 'a note imported at hue $hue'`. It never checked
  the control over a derived fill; the eleven only (`:152-164`).
- `mobile/doc/architecture/editor.md:949-953` claims the 0.07 step
  holds over "all eleven swatches in both brightnesses": true, and
  stays true.

## Implementation Strategy

Two tests in the existing file, dark only:

1. **The derived fill.** For each hue on the grid, the derived dark
   through `surfaceOf`; `onSurface` over it is at least 4.5:1. This is
   the old client's guarantee, moved. Green today (4.69:1 worst).
2. **The control over the derived fill.** For the same hues,
   `onSurface` over `controlSurfaceOf(derived)`: at least 4.5:1 for
   every hue outside the exception set, below 4.5:1 for every hue in
   it. The set's comment says why it exists (the lightness was chosen
   for text on the fill, not for the control's rung; which of the two
   moves is held for the maintainer) and names the follow-up task by
   id if the lead has filed it by then.

Rejected on the way:

- **Reading `_darkLightness` or exposing it** (`@visibleForTesting`):
  a `lib/` change for a test, and it would test the number rather than
  the claim the number is for.
- **Folding the derived hexes into the existing per-scheme loop**: it
  would run them in light, where no rule holds (decision 5), and blur
  which claim failed.
- **Checking the eleven swatches' bare fill too**: in dark the control
  is lighter than the fill, so the existing control check over the
  eleven already bounds text on the fill there; it is not r4's claim
  and not this task's.

## Files to Modify

```yaml
mobile/test/notes/colour/note_palette_contrast_test.dart:
  two tests and the hue helper; the file's doc comment gains the
  derived dark as the second claim it checks
```

Nothing else. `mobile/doc/` and `doc/` are unchanged: the pages state
the eleven, which stays true; the exception is carried by the test and
by the follow-up task until the maintainer picks.

## Task Checklist

1. Baseline: run the file's tests and the mobile gate before the first
   edit; note the result.
2. Add the fill test; see it green.
3. Add the control test with an empty exception set; run it and record
   the hues and ratios that miss. If they differ from the on-paper
   table by more than the borderline hues (55, 80), stop and report:
   the on-paper model is wrong somewhere.
4. Fill the exception set from that run, with the ratios in its
   comment; see the test green.
5. Locally raise `_darkLightness` to 0.21: both tests red, the fill one
   naming hue 60. Revert. Locally lower it to 0.18: the control test
   red on the exception set (the set outlives no fix). Revert. Record
   both in the result; nothing under `lib/` is left changed.
6. Run the done gate.
7. Result: the measured table; the set; the recommendation that r4's
   evidence could point at the test (for the lead, not edited here);
   the Findings to file below.

## Tests (claims; the executor designs them)

- Every fully saturated hue, 5 degrees apart, derives a dark over
  which `onSurface` clears 4.5:1 (r4).
- Every such hue outside the named set gives a control over its
  derived dark on which `onSurface` clears 4.5:1.
- Every hue in the named set still misses — the set describes today,
  not a tolerance.
- A failure names the hue and the ratio.

## Boundaries

- **No file under `mobile/lib/` changes** — not `_darkLightness`, not
  `_controlStep`, not `app_theme.dart`. Moving either number is the
  held fork; a local edit in step 5 is reverted before the gate.
- **No record changes.** ADR-0033 (r4's number, its evidence line, its
  costs) is untouched; the evidence pointer is named in the result for
  the lead.
- **No doc changes** in `doc/` or `mobile/doc/` — the eleven-swatch
  sentences stay true.
- **The existing per-scheme test stays as it is** (its loop and its
  4.5:1 over the eleven); the new tests sit beside it.
- **No light-mode assertion for derived hexes** — there is no rule to
  hold them to (Findings).
- **No core, no bindings, no cargo, no emulator.**
- **`frontend/` is read, never touched.**

## Definition of done

```sh
cd mobile && fvm dart format .      # changes nothing
cd mobile && fvm flutter analyze    # no issues
cd mobile && fvm flutter test test/notes/colour/note_palette_contrast_test.dart
                                    # all green, the two new tests listed
cd mobile && fvm flutter test       # all green
git diff --stat main -- mobile/lib doc mobile/doc core frontend
                                    # prints nothing
grep -n "surfaceOf(" mobile/test/notes/colour/note_palette_contrast_test.dart
                                    # the derived-hex call site(s) appear
                                    # beside the existing one
grep -n "HSLColor.fromAHSL" mobile/test/notes/colour/note_palette_contrast_test.dart
                                    # one line
```

Plus, recorded in `50-result.md` rather than a command: step 5's two
local runs (red at 0.21 for both tests, red at 0.18 for the control
test), and the measured exception set with its ratios.

## Risks

- **The exact `onSurface` differs from the paper model** enough to
  change the set's borderline members (55, 80). Shown by step 3's run;
  it is data, and the set takes what the run says.
- **A Flutter bump moves `onSurface`** (a new dynamic-scheme spec) and
  a set member starts clearing: the test turns red. Intended — the set
  is then stale and the maintainer's fork may have resolved itself.
- **`HSLColor` rounding** differs from the paper's by one 8-bit step:
  a hundredth in the ratio, visible only on the borderline hues.

## Findings to file (for the lead; not this task)

1. **A derived hex paints verbatim in light, and nothing bounds it.**
   ADR-0033's table says "itself in light"; a dark or saturated hex an
   importer sends (`#0000FF`) puts `onSurface` at roughly 2:1 on the
   card and in the editor. r4 covers dark only.
2. **`onSurfaceVariant` over a coloured note is held to nothing.** The
   editor's checked items and quiet glyphs
   (`mobile/lib/notes/editor/widgets/checked_section.dart:31`,
   `checklist_row.dart:183, 275, 329, 365`, `dragging_row.dart:277`)
   paint it on the note's fill; on paper, tone 80 over Keep's darks
   and a derived yellow lands around 3.5-3.9:1 in dark. Whether a
   checked item is text held to 4.5:1 (Keep greys and strikes it
   through) is the question.
3. **`B110` puts picture tiles on `controlSurfaceOf`**: once it lands,
   whatever it draws on that tile over a derived yellow inherits this
   task's exception.
