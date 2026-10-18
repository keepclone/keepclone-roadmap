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
