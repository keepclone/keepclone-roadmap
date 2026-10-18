- 2026-10-18 lead: prepared under a lead; ready, no signal. Executor in its own worktree from 79e74218, beside B197; whichever lands second rebases.

## Execution, 2026-10-18 (under the v2.1 lead)

Branch `fix/B198-editor-button-icons-in-the-notes-text-colour`, cut
from `79e74218` (main). Tip: `05c09371`. The lead started the task
(status was already `in-progress`) and takes over `roady task review`;
no roady status command was run here.

### The plan's assumptions, against the tree

```yaml
_Pill only in note_editor_screen.dart:   held (grep, lines 733, 742, 1267)
_Circle only in editor_bottom_bar.dart:  held for the editor's _Circle.
  lib/notes/pictures/delivery_mark.dart has its own private _Circle
  (a different class, the delivery mark); untouched
no IconButtonTheme or IconTheme colour:  held (grep over mobile/lib: none)
no test reads a pill or circle ink:      held. The one onSurfaceVariant
  in note_editor_colour_test.dart is the broken picture glyph
editor.md "The note's colour" table is the one doc:  held (grep over
  mobile/doc and doc for controlSurface; pictures.md names the tile)
B197 not on the base:                    held (git log --grep=B197 at
  79e74218: nothing)
```

### What the plan did not say

- Tapping the body sends a `Command_Edit`, a `HoldCaret` and a
  `ResolveCaret`. The colour test's fake answered them all with
  `Reply.done`, which the editor takes as a core it cannot reach: it
  locked, every control greyed. The fake now answers `Edit` with
  `Reply.edited` (its own `canUndo`/`canRedo`), `HoldCaret` with a
  held anchor and `ResolveCaret` with `noSuchAnchor`, as the screen
  test's fake does. The first "before" frames showed the lock before
  this was found.
- The SDK greys with `onSurface.withOpacity(0.38)`, which rounds the
  alpha to a byte (97/255); `withValues(alpha: 0.38)` is not equal to
  it. The greyed claim compares against `withAlpha(round(255 * 0.38))`.

### Mutations behind the load-bearing tests

Each run on `test/notes/editor/note_editor_colour_test.dart`, 26 tests.

```yaml
base (widgets unchanged, new tests in):  +24 -2. Red: coloured, dark
  and light, "every enabled one draws onSurface", first at Pin
  (expected onSurface, got onSurfaceVariant). Default and greyed green
mutation_1 (_Circle paints Icon(color: onSurface) instead of the
  style's foreground, the rejected form):  +24 -2. Red: greyed, dark
  and light, at Add. Shows the greyed claim reads the paint
mutation_2 (_Pill foregroundColor onSurface also on Default):
  +24 -2. Red: Default, dark and light, at Pin
mutation_3 (_Circle without foregroundColor, _Pill kept):  +24 -2.
  Red: coloured, dark and light, at Add. Each widget is covered
  on its own
after:  +26, all passed
```

### Frames

From a throwaway widget test over the real `NoteEditorScreen`,
`AppTheme.light`/`AppTheme.dark`, Roboto and Material Icons loaded
from the pinned SDK's `material_fonts`, every control enabled (Undo
and Redo offered, caret in the body) and one broken picture tile. The
test was deleted after the run and never committed.

### Gate at the tip

```yaml
format:  267 files, 0 changed
analyze: No issues found
test:    +2378, all passed (base +2372; 6 new)
```

## Review round 1, 2026-10-18 (under the v2.1 lead)

Reviewer's own worktree, detached at tip `05c09371`, base `79e74218`.
Exit: **back**, one finding. Every criterion is shown at the tip; the
branch does not merge with main as it stands.

### Criteria

```yaml
coloured note, enabled ink onSurface, red on today's code:  shown.
  Widgets reverted to the base, new tests kept: +24 -2, red in dark and
  light at "every enabled one draws onSurface" (expected onSurface, got
  onSurfaceVariant). Tip: +26
Default keeps onSurfaceVariant; greyed keeps the SDK's faded ink:  shown.
  Executor's mutation 2 (_Pill foreground on Default): +24 -2, Default
  dark and light. Mutation 1 (_Circle Icon(color:)): +24 -2, greyed
  dark and light. Mutation 3 (_Circle without foreground): +24 -2,
  coloured dark and light, at Add. Own probe A (_Pill
  disabledForegroundColor onSurface on a coloured note): +24 -2,
  greyed dark and light, at Pin
contrast test names the pills and circles:  shown at the tip (diff);
  see finding 1 for what main does to it
editor.md colour table says the ink:  shown (two rows, one paragraph);
  3.44:1 on Fog dark still holds on main, B197 left the eleven swatch
  fills and controlSurfaceOf as they were
frames before/after in artifacts-05c09371/:  shown. Fog, Coral, Peach:
  pill and circle icons move from a step fainter than the broken glyph
  to the glyph's ink. Default light and dark: before and after are
  byte-identical (cmp)
mobile gate:  format 267 files 0 changed; analyze No issues found;
  test +2378, all passed (at the tip)
```

Boundaries: only the two `foregroundColor` lines and doc comments in
`_Pill`/`_Circle`; no `disabled*` colour; no import added to
`editor_bottom_bar.dart`; nothing under `lib/notes/colour/`,
`doc/adr/`, `frontend/`, `core/` (`git diff 79e74218 --name-only`
empty there); no added line over 80 characters.

### Findings

1. **The branch conflicts with main in the contrast test.** `B197`
   landed on main as `a5250431` (it is archived, not in review).
   `git merge-tree 79e74218 main 05c09371` shows conflict markers in
   `mobile/test/notes/colour/note_palette_contrast_test.dart`, two
   hunks: the file doc (B197's "Text on a note is `onSurface` on its
   fill, and the icon on a control …" against B198's "— the editor's
   pills and circles —") and the swatch test's name (B197 kept the old
   name after a blank line). `editor.md`, `note_editor_screen.dart`
   and `note_editor_colour_test.dart` merge clean. Rebase onto main,
   keep B197's doc and add the pills and circles to it (plan, Risks:
   neither reverts the other's sentence), re-run the gate, and update
   the criterion 3 evidence.

### Noticed, not findings

- Own probe B: `_Circle` with the foreground set and `overlayColor`
  left at `onSurfaceVariant` stays green (+26). V3 (the press overlay
  follows the ink) holds by the SDK's `styleFrom`, and no test holds
  it; no criterion asks for one.
- The fake's three new arms match the screen test's defaults
  (`caretHeld(1)`, `ResolveCaret` refused `noSuchAnchor`) and five
  other editor test fakes. The real core answers the newest anchor
  with `caretAt`, not `NoSuchAnchor` (editor.md, "The anchor has to
  exist before the news arrives"); the editor keeps its caret on that
  refusal, so the claims here do not depend on it. Pre-existing
  pattern, not this task's.
- The lock the executor met is worth a heading with a trap block in
  `mobile/doc/slices/core/core.md`, binding
  `mobile/test/support/fake_core_client.dart`: `plainly` answers
  `Done` to `Edit`, `HoldCaret` and `ResolveCaret`, which the editor
  reads as `CoreAnsweredOtherwise` and locks on (editor.md, "The
  second cause is trouble"). With this task, eight editor test fakes
  answer `HoldCaret` with `caretHeld(1)` of their own. Not in this task's result: the result is not where
  the next test writer looks, and the page is outside the Boundaries.
- The existing test "a trashed note offers no palette and sends
  nothing" prints a `tap()` hit-test warning; it is not new here.

## Review round 1, the executor's answer

New tip `b7895fdc`: the branch rebased onto main `a5250431` (B197),
and the commit amended with the two fold-ins the lead asked for.

```yaml
finding_1 (conflict with B197):  resolved. Both hunks in
  note_palette_contrast_test.dart keep B197's text; its file doc now
  reads "the icon on a control over it — the editor's pills and
  circles — is onSurface on controlSurfaceOf the fill", and the swatch
  test's name is B198's (B197's blank line before it kept). The other
  three shared files merged clean
fold_in_1 (fake answers ResolveCaret as the core does):  done. The
  colour test's fake now hands out a new token per HoldCaret and
  answers ResolveCaret with CaretAt at the held position for the
  newest token, NoSuchAnchor for an older one (T083's rule)
fold_in_2 (the lock as a trap):  done. mobile/doc/slices/core/core.md,
  "A tap in an editor field locks it under a fake that answers Done",
  binding fake_core_client.dart, core_editor.dart and
  open_note_editor.dart. Checked against the code: Done to Edit or
  ResolveCaret locks; Done to HoldCaret is only logged
  (open_note_editor.dart _holdInTrouble), and the page says so.
  `cairn context mobile/test/support/fake_core_client.dart` lists it
3.44:1 in editor.md:  measured at the tip with a throwaway test
  (deleted, the contrast test's own formula, AppTheme.dark):
  onSurfaceVariant over controlSurfaceOf(Fog dark) is 3.45:1,
  onSurface 4.54:1. editor.md and the commit body now say 3.45
gate at b7895fdc:  format 267 files 0 changed; analyze No issues
  found; test +2387, all passed (6 of them this task's; main alone
  was not run);
  cairn arch check: no findings
frames:  stay as drawn at 05c09371; the change to the widgets is the
  same after the rebase
```

## Review round 2, 2026-10-18 (under the v2.1 lead)

Reviewer's own worktree, detached at tip `b7895fdc`, whose parent is
main `a5250431`. Exit: **accept**. No findings.

```yaml
finding_1 (conflict with B197):  closed. git merge-tree a5250431 main
  b7895fdc: every file "merged", no conflict markers. The contrast
  test's file doc keeps B197's paragraph with "— the editor's pills
  and circles —" in its icon-on-a-control sentence; the swatch test
  takes B198's name after B197's blank line. It reads as one text
colour test at the tip:  +26, all passed
mutation 3 again (_Circle without foregroundColor):  +24 -2, coloured
  dark and light, at Add; reverted
the trap block's claim, probed in the colour test's fake:
  Edit answered Done:      +22 -4. Both enabled groups red, dark and
    light, at Pin (onPressed null): the editor locked
  HoldCaret answered Done: +26, all passed: only logged, as the block
    says (open_note_editor.dart _holdInTrouble)
  ResolveCaret answered Done: not probed; _resolvedCaret and
    _answeredNow catch only CoreRefused, so CoreAnsweredOtherwise
    reaches the lock, as editor.md "The second cause is trouble" lists
cairn context mobile/test/support/fake_core_client.dart:  lists "A tap
  in an editor field locks it under a fake that answers `Done`"
the fake's ResolveCaret:  matches the core: a new token per HoldCaret,
  CaretAt at the held position for the newest, NoSuchAnchor for an
  older one (core_editor.dart holdCaret doc; editor.md, "The anchor
  has to exist before the news arrives"). No edit in these tests
  moves the text, so the held position is the right answer
analyze at the tip:  No issues found. The full test run was not
  repeated here; the executor's +2387 stands
```

- 2026-10-18 lead: review round 1 at 05c09371, exit back, 1 finding (conflict with B197, landed); round 2 at b7895fdc (rebased onto a5250431 by the executor), exit accept, 0 findings; the reviewer ran its own probes both rounds. main is still a5250431, no further rebase.
