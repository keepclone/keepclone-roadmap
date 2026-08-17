# Result — B017

# Commit

```
fix(editor): let the title wrap, and send its key on to the body

A long title used to scroll sideways on one line with its beginning off
the left edge, and the keyboard offered a checkmark that ended the edit
and left the caret where it was.

The title now wraps over as many lines as it needs -- uncapped, because
it scrolls with the body rather than competing with it for a box -- and
the keyboard offers a next arrow that puts the caret after whatever the
body already holds, keyboard still up. Then the note scrolls to the
bottom of its column, because nothing here reveals a caret it placed by
hand and a long note would otherwise be typed into below the fold.

Wrapping and the key are one change, not two: a field's keyboard type
follows its maxLines and its action follows the keyboard type, so the
wrap alone would have traded the checkmark for an Enter key.

Closes B017
```

# Summary

The editor's title is a wrapping field whose action key hands off to the
body. Both halves of `B017`'s defect are gone, and the properties `F006`
rests on are intact: the handoff places a selection and applies no
transaction, so an untouched new note is still empty and still discarded.

Nothing about what the title *stores* changed. The same string reaches
`updateTitle`, the record, the card and the title sort, and a line break
already in a title still renders, persists and syncs untouched — it simply
cannot be typed into the field, because the action key moves on instead.

# Changes

**`frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`**

- `_Header`'s `TextField` states four properties instead of taking the
  defaults: `maxLines: null`, `keyboardType: TextInputType.text`,
  `textInputAction: TextInputAction.next` and an `onEditingComplete`. They
  are one decision — `TextField` derives the keyboard type from `maxLines`
  and `EditableText` derives the action from the keyboard type, so the wrap
  alone would have swapped the checkmark for an Enter key. `text` rather
  than `multiline` is what keeps Android's multi-line input flag off the
  field, on which its IME draws its own return key whatever action is asked
  for.
- `_Header` gains `onMoveToBody`, null exactly when the note refuses edits.
  The field is given an `onEditingComplete` either way: supplying it is what
  *replaces* Flutter's default for `next`, which is `nextFocus()` — a walk of
  the focus tree — and a read-only field still holds an input connection on
  web and on macOS. It clears the composing region itself, because supplying
  the callback also replaces the default's `clearComposing` and losing focus
  does not clear one.
- `_handOffToTheBody` is new: `getLastSelectable()` → that block's `end`
  position → `updateSelectionWithReason(..., SelectionUpdateReason.uiEvent)`,
  awaited, then a jump to the scroll view's maximum extent. The `uiEvent`
  reason is the same call `autoFocus` makes, which is what carries focus and
  the keyboard and keeps the move out of the document's transactions.

**`frontend/tool/golden_path_check.py`** — `step_edit` now reads the body's
tap point from a tree dumped *after* the title is typed. That point is half
the title field's own height below it, and the field's height is no longer
fixed. `TITLE_TEXT` is `GpTitle` so nothing was broken, but the assumption
had gone from structural to conditional.

# Tests

`fvm flutter analyze` clean, `fvm dart format .` clean, **930 tests pass**
(`fvm flutter test`). The 13 `debug builds` warnings in the run are
pre-existing: the same count with this change stashed.

Nine new widget tests in `note_editor_screen_test.dart`, in one group:

| Test | What it holds |
| --- | --- |
| a long title wraps rather than scrolling sideways | the field grows taller as the title grows |
| the field offers a next key, not a done key | `maxLines`, `keyboardType`, `textInputAction` |
| pressing it lands the caret after the body's text | `[1], 6` on a two-line body, not `[0], 0` |
| and on an empty body, at its only position | the one case where start and end agree |
| and the note is scrolled to its bottom | 60 lines, ends at `maxScrollExtent` |
| while a note that fits does not move at all | the maximum extent is zero, so is the jump |
| the handoff places a selection and writes nothing | no stored document, no undo history — `F006` |
| a note that refuses edits stays where it is | the callback is supplied and returns early |
| a line break already in the title survives untouched | not rewritten to a space, not stripped |

# Device check

On `emulator-5554` (Android 16, API 36) against the running backend, from
screenshots at each step:

- the IME draws **`→|`**, not a checkmark and not a return key;
- pressing it moves the caret into the body with the keyboard still up, and
  the keyboard's action key becomes the body's own return arrow; the next
  character typed lands *after* the body's text;
- a **hardware Enter** does the same — no line break in the title, the caret
  at the end of the body;
- a long title wraps over three lines and pushes the body down;
- on a 30-line note the handoff scrolls to the bottom and the caret is on
  screen. The plan's estimated-extent risk did not bite: one jump reached the
  true bottom.

The emulator was left as it was found.

# Documentation

- **`frontend/doc/architecture/editor-screen.md`** — a new section on the
  title: why it wraps without a cap, why all four properties are stated, what
  the action key does and where it leaves the caret, and why the note scrolls
  to its maximum extent rather than to the caret. The **"Nothing here
  requests focus by hand"** paragraph gains its one exception, named as such,
  with the argument for why it costs none of the three properties that
  paragraph protects.
- **`frontend/doc/architecture/things-that-bit-us.md`** — two entries: the
  `maxLines` → `keyboardType` → `textInputAction` chain, and the fact that a
  programmatically placed caret is scrolled into view by nothing, with both
  of AppFlowy's scroll levers failing differently per platform.

# Follow-up

**One check is open: Linux desktop and web.** Whether the GTK and browser
text input plugins turn a hardware Enter into `performAction` the way
Android's does is unverified — this machine has no input-injection tool, so
the desktop app could be built but not driven. The soft-key path does not
depend on it, and the widget tests cover what the field advertises; what
would settle it is one run on a desktop build, pressing Enter in a title.

Nothing else is outstanding. The golden path check was updated but **not
run**: its first step clears the app's data, and the emulator holds notes
that are not this task's to delete.
