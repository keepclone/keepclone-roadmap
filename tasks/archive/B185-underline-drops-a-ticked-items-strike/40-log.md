# B185 — log

## Assumptions, checked at e30998e2

The plan was written at fee46e69; T096, D028 and D038 landed since and
touch nothing under `mobile/lib`. All five held:

```yaml
styleForRun only from _runSpans in mobile/lib; else only
  note_body_controller_test.dart:           held (grep -rn styleForRun)
_RowText.build the only lineThrough in mobile/lib:
                                            held (checklist_row.dart:210)
headlineSmall / titleMedium carry decoration none under the pin:
                                            held (3.41.9 typography.dart,
                                            e.g. 418-435)
_drawnWith, _composesIn, _ticked; lineSaying takes heading, underline,
  checked:                                  held
no test pins an underlined or heading run in a ticked row unstruck:
                                            held (grep for underline:
                                            true and Heading.one/two)
```

## Under a lead

The lead's brief took over: the branch name (`fix/` plus the task
directory's name), `roady task start` and `roady task review` (not
run; the lead moves the status and commits the store), and the commit
(made on the task branch, with the maintainer's permission passed on
by the lead).

## The tests, on the base

W1-W4 written first and run against the base `styleForRun`:

```yaml
W1 ticked, underlined word:      red   strike 'buy milk and ', not eggs
W2 unticked, underlined word:    green (the guard)
W3 ticked heading line:          red   strike '' (heading lost it)
W4a composing in the underlined
    word of a ticked row:        red   strike 'buy milk and '
W4b composing 'Weekend' in a
    ticked heading 'Weekend plans': red strike ''
```

W4 is two tests: the region ending before the row's end sits in the
heading case, where the row's text is plain past the region. In the
underlined-word case the run's own underline covers the region's end,
so an off-by-one there cannot show.

## Mutations, on the fix

```yaml
region end + 1 in _underlined:   W4b red ('Weekend ' underlined)
underline dropped from
  _decorationOf:                 W1 and W2 red (underline '')
heading merge dropped:           W3 red (font size 16, not 24)
```

`_drawnWith` now reads over a new `_drawn`, which returns each piece
with its resolved style, so W3 can read the heading's size the same
way the decorations are read.

## Frames

The throwaway frame test ran from outside the package (a file in the
session's scratch directory, importing the fixture and the fake by
absolute path), so nothing was written into the slot. Beside the pair
V4 asks for, a "before" pair was drawn on the base controller
(checked out for that run and restored): it shows the bug the after
pair fixes, at no cost.

## Rebase onto d7065f1f

At the lead's word, the branch was rebased from `e30998e2` onto
`d7065f1f` (D039, `doc/toolbox.md` only): no conflict, tip `14795aea`
became `adaf18e6`. Format (0 changed), analyze (no issues), the full
suite (+2287) and `cairn arch check` (no findings) ran again. The
frames' directory was renamed to the new tip, not redrawn: the code
and the tests are unchanged.
- 2026-10-13 review round 1 at adaf18e6: exit accept, 0 findings, 3 nits (two comment wordings in note_body_controller.dart: "Null where the base has none" reads as TextDecoration.none; the heading brings more than "only its size, weight and spacing"; the fourth ticked row is cut off in the frames), no RFC; the reviewer ran the base check and three mutations. The lead folds the two comment nits into round 2.

## Review round 2

The two comment nits, at the lead's word: `_decorationOf` now says
"where the base sets no decoration"; `styleForRun` says the heading's
merge brings its size, weight, spacing, height, family and colour, but
not its decoration. The frame nit (fourth row cut off) was not taken
up; the frames were not redrawn. Rebased onto `558094d1` (B184, no
overlap, no conflict) and folded into one commit: tip `cec38c62`.
Format (0 changed), analyze (no issues), the full suite (+2295; B184
added 8) and `cairn arch check` (no findings) ran on it. Frames'
directory renamed to `artifacts-cec38c62/`.
- 2026-10-13 review round 2 at cec38c62: exit accept, 0 findings, no RFC; the reviewer range-diffed the rebase and ran the Flutter gates (2295 passed).
