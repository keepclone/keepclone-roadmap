# Execution log — F050

## 2026-08-15 — agent — context read, execution started

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`, the
card, the list screen, the list cubit and the list test.

Dependency check: `F053` is `done`, and `NoteCard` already takes a
`NoteListItem` with a stored preview — no `FutureBuilder` to reinstate.

Callers verified before deleting anything:

- `NoteCard` is built in exactly one place, `notes_list_screen.dart:241`.
  `TrashedNoteCard` is a separate widget and is out of scope.
- `NotesListCubit.togglePinned` / `toggleArchived` are called only from
  `notes_list_screen.dart:256-257`. Every test drives pinning and archiving
  through `NoteService` or `EditorSession`, so deleting the two cubit
  methods breaks no test.

Branch `feat/F050-what-the-card-shows`, cut from local `main` at `d7d31a1`.

Next: write the overflow regression test and watch it fail against the
unchanged card.

## 2026-08-15 — agent — the prompt's label example disagrees with the AC

`20-prompt.md` asks for `two chips and the text 'and 2 more' for five
labels`. `10-description.md` settles the rule as "the first two are shown as
chips and the third is the text `and N more`, where `N` is the number not
shown" — five labels leaves three unshown, so the text is `and 3 more`, and
`and 2 more` is the four-label case.

Following the acceptance criterion, since it is the rule and the prompt line
is an example of it. The prompt is left as written rather than edited to
match; the discrepancy is carried into `50-result.md` for the reviewer.

## 2026-08-15 — agent — the red run, and what it reported

`test/notes/note_card_test.dart` written first and run against the unchanged
card. All four cases failed, and the two that matter failed for the right
reason: `A RenderFlex overflowed by 180 pixels on the bottom` for the
five-label card and `by 36 pixels` for the three-label one, both inside a
162×220 tile. The measurement case returned 600 — the height of the test
surface — because today's `Column` takes whatever it is given.

So the test does arrange what it claims to. Kept the observed number in a
comment on the test, since `takeException` cannot tell a card that fits from
one the test never made wrap.

## 2026-08-15 — agent — the worst case is taller than 220, not shorter

With the buttons gone and the strip capped at three entries, the card was
measured at the narrowest column the list produces (162 pixels: two columns
on a small phone, where labels wrap hardest):

| card | height |
| --- | --- |
| title and one line of preview, no labels | 80 |
| one label | 118 |
| three long labels, three-line preview, marker | **256** |

256, not "smaller than 220" — because the old card never *fit* the worst
case, it overflowed it, so there was no worst case to subtract from. The
task's premise that everything here subtracts holds for every ordinary card
and fails for the tallest one.

Three ways out were on the table: raise the extent to 256 (every tile grows,
which is the opposite of the complaint), cap chip widths so three chips
always fit two rows (truncates a single label that had room to spare), or
make the chip itself smaller. Took the third: a chip on a card is not a
control — nothing taps it — so its 48-pixel tap target and `labelLarge` text
are spent on an affordance it does not have. `shrinkWrap` and `labelMedium`
put a chip at 30 pixels instead of 40, and the worst case at **218**.

`noteCardTileExtent = 218`, from the rows: margin 8, padding 24, title 24,
gap 4, preview 60, gap 8, strip 90. `F054` gets both the number and the
breakdown.

## 2026-08-15 — agent — a long label name does not overflow either

Checked the one combination the acceptance criteria do not name: a label
whose name is wider than the card. It does not overflow — `RawChip` lays its
label out at `maxLines: 1` and fades it, so the chip caps at the strip's
width and stays one row tall. A 69-character label at 162 pixels renders the
same 30-pixel chip as a 4-character one. Nothing to fix, and the strip's
three-row ceiling holds at any width.

## 2026-08-15 — agent — `dart format` run from the wrong directory

Ran `fvm dart format .` from the repository root instead of `frontend/`. With
no package config above it the formatter falls back to an older language
version, so it rewrote 135 files in the pre-3.7 style — every one of them
outside this task. No warning; it reads as a successful format.

Reverted with `git checkout -- frontend/lib frontend/test`, restored the five
files this task owns from copies, and re-formatted them from inside
`frontend/`. `git status` is back to this task's files alone. `frontend/CLAUDE.md`
already says to `cd frontend` first; this is what it costs not to.

## 2026-08-15 — agent — validated

`fvm dart format --output=none --set-exit-if-changed lib test` (clean),
`fvm flutter analyze` (no issues), `fvm flutter test` (907 passing).
`frontend/doc/architecture/labels.md` gained the display budget, since it is
the file that says what a card does with the label list. Status to `review`.

## 2026-08-15 — user at review — the strip, twice over

Accepted, with two changes to the label strip:

1. **`and N more` renders as a chip**, not as plain text. This reverses the
   rule settled in `10-description.md`, and the settled section now says so
   and why: the argument for text was that a chip offers an affordance the
   count does not have, but nothing on this strip is a control, so the chips
   beside it do not have one either.
2. **The chips need the same gap vertically as horizontally.** `Wrap`
   defaults `runSpacing` to zero, so a wrapped second row sat flush against
   the first. One `_gap = 4` now feeds `spacing` and `runSpacing`.

The chip config moved into a private `_LabelChip`, since two callers now
build the same chip.

**The worst case grew to 226**, from 218: the count entry was a 16-pixel
line of text and is now a 30-pixel chip — which changes nothing, since the
tallest arrangement is three chips either way — and the two run gaps add 8.
`noteCardTileExtent = 226`, so the tile is now 6 pixels above the 220 it
replaced rather than 2 below. `10-description.md` asked for a number below
220; that acceptance criterion rested on the worst case shrinking, which it
never did (see the entry above), and this is the reviewer's own trade.

Tests updated: the count is asserted as a chip, and the strip is three chips
for five labels. Whole suite green.
