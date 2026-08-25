# Log

## Baseline, before the first edit

Taken on the branch cut from `main` at `4373ea8`, with nothing changed yet.

```
cd frontend && fvm flutter analyze              No issues found! (4.4s)
cd frontend && fvm dart format --set-exit-if-changed .
                                                Formatted 301 files (0 changed)
cd frontend && fvm flutter test                 All tests passed! (+1684)
cairn arch check                                no findings
cairn adr check                                 no findings
```

Greps the done gate reads, at the baseline:

```
grep -rn "documentPlainTextPreview" frontend/   4 hits (the projection, its
                                                test, the repository, a doc)
grep -rn "_headingFontSizes" frontend/lib/      2 hits, both in
                                                note_editor_style.dart
```

### The timing figure

`_heights` over a 500-note account, measured by hand through a throwaway
widget test that is not committed: 500 items, titles of a realistic length,
previews of one to six paragraphs of lorem, a quarter of them carrying one
to three of eight labels. Three runs, `fvm flutter test`, debug build.

| | run 1 | run 2 | run 3 |
|---|---|---|---|
| cold, one column (380) | 146.8 ms | 143.8 ms | 141.7 ms |
| warm, same instance | 6.3 ms | 6.4 ms | 6.4 ms |
| cold, two columns (190) | 100.0 ms | 99.7 ms | 95.9 ms |
| back to one column | 81.6 ms | 77.6 ms | 79.8 ms |
| warm again | 3.9 ms | 3.8 ms | 3.8 ms |

"Back to one column" is lever two: the width has been seen before and the
account is measured again from nothing, because `_metricsFor` replaces the
instance whenever the width moves.

## A third reader of the preview the plan did not name

`presentation/conflict_review/conflict_review_screen.dart:280` draws
`item.preview` as an unbounded `Text` — the side-by-side comparison of two
versions of one note. *Files to Modify* named the two cards and not this
one, so changing the field's type broke it.

Its own doc comment already says what it wants: "the stored preview rather
than the document: this is a comparison of what the two say, not a rendering
of either, and the boundary this task drew is that there is no rich-text
comparison." So it keeps drawing plain text, through a `plainText` getter on
`NotePreview` — which the value needed anyway, since two tests read the
stored preview as words rather than as an encoded form.

## The gate's Checkbox grep could not fail on the code and did fail on it

```sh
grep -rn "Checkbox(" frontend/lib/notes/presentation/preview/   # nothing
```

`AppTheme.noteCheckbox(theme.colorScheme)` is the token the box's colour
comes from, and it matches — while `NoteCheckbox(` would match too. The line
means "no `Checkbox` **widget** here", so the plan's copy is now
`grep -rnE "\bCheckbox\("`, which matches `Checkbox(value: false)` and
neither of the other two. Checked against all three before the edit.

## What the plan left to the executor, and how it was settled

- **The ellipsis row's words are `…`.** The plan calls it "an ellipsis row"
  and the acceptance criterion says "an eleventh row says items were
  dropped". It cannot say *how many* were dropped: the write bound is lever
  one, and the count of what it dropped is exactly what is not stored.
- **Neither extra row is muted or styled.** The plan says only that they
  carry no box and no indent and are measured at the full width. A colour
  would not move a pixel of the prediction, and nothing asked for one.
- **The three bound constants are in `note_preview.dart`.** §1 says "the
  bound's two constants" and §2 "all three constants live beside the
  projection, in the domain". The checklist in step 2 asks for them with the
  value, and the projection imports the value anyway.
- **`_headingFontSize` is gone rather than moved.** The editor's
  `noteHeadingTextStyle` is now `noteHeadingStyleFor(level, bodyFontSize:
  noteBodyReferenceSize)` and `_fontSizeOf` reads `noteHeadingSize(level)`,
  so the clamp over the table exists once. The gate's
  `grep noteHeadingSizes <editor file>` therefore hits a doc comment rather
  than a statement: the code reads the table through the shared clamp, and
  saying so in the comment beats making the clamp exist twice to satisfy a
  grep.
- **`DuplicatedParentLine` reads `noteCheckboxGlyph` too.** It carried its
  own literal `20` because `NoteCheckbox._glyph` was private; the shared
  table makes that copy unnecessary, and the acceptance criterion asks for
  the glyph to come from one place.

## The trash's clip is load-bearing, and was checked to be

`_Preview` wraps the rows in `ClipRect` + `OverflowBox` rather than letting
the `Column` take the `Expanded`'s height. Removing it and running
`trash_screen_test.dart --plain-name "raised font scale"` gives
`A RenderFlex overflowed by 32 pixels on the bottom` — which is the risk the
plan named, at the scale it named. The `Text` this replaced clipped silently
in the same situation; the clip is what keeps that behaviour rather than
turning it into a thrown error.
