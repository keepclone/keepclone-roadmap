# Result

## Commit

```
feat(editor): cut a note's markup back to Keep's, with markers as text

A note could hold far more than this app ever offered, because nobody
chose what it holds: the block map spread AppFlowy's own whole and the
editor was handed no command shortcuts at all, so `> `, `---`, `# `,
`` `code` ``, `**bold**`, `*italic*`, `~~strike~~`, the slash menu, a
todo_list, tables, indent and outdent all reached a note. Keep has none
of it. Two were actively wrong: code produced markup no button could
remove, and a struck line was indistinguishable from a ticked one.

What a note may carry is now decided. The block map names four builders
and gains an error builder, so a node from a rich paste still shows its
text instead of a blank 30px box. The character list becomes an
allow-list, because a deny-list regains whatever the next upgrade adds.
The command list stays a deny-list and what it removes is named.

The bullet had to be replaced rather than removed. Keep's marker is a
character in the line's own text, so `* ` transforms into `• `, `- ` and
`1. ` stay as typed, return continues one and the backspace immediately
after undoes what return wrote — renumbering included, in one
transaction. It closes the ~7dp break F008 measured in a ticked item's
stroke, and it answers the backspace on both routes into the editor: a
soft keyboard's delete never reaches the app's shortcut list.

Closes F062
```

## Summary

`F062` turns what a note may carry from an inheritance into a decision, and
replaces AppFlowy's list *blocks* with Keep's list *markers* — characters in
the line's own delta.

Three lists, each narrow in its own way, and the reasons differ:

| List | Shape | Why |
|---|---|---|
| `noteBlockComponentBuilders` | named: page, paragraph, heading, error builder | nothing arrives by inheritance |
| `noteCharacterShortcutEvents` | an **allow**-list | a deny-list regains whatever the package adds next |
| `noteCommandShortcutEvents` | a **deny**-list over the package's | forty navigation and clipboard commands named one by one would drift the other way |

The marker is one idea — **an automatic edit, atomic and undoable by the
backspace that immediately follows it** — split across two new files: string
arithmetic in `notes/domain/list_marker.dart` with no `EditorState` beneath
it, and the three edits on a document in
`note_editor/marker_typing.dart`. The pending edit lives in the editor and
never in the document; nothing new crosses the wire.

**Where a reviewer should look first:** `marker_typing.dart`'s `_arm`, which
registers the IME interceptor at the moment an automatic edit arms a pending
edit rather than when the screen opens. That is a departure from the plan and
the reasoning is in `40-log.md` — the keyboard service's `GlobalKey` belongs
to the `EditorState` and resolves to nothing before layout, so there is no
earlier moment that works.

## Changes

| File | What it now does |
|---|---|
| `frontend/lib/notes/domain/list_marker.dart` | **new.** What a marker is, what follows one, the one transform there is, and the run a renumber walks — over strings, with no editor under it |
| `frontend/lib/notes/presentation/note_editor/marker_typing.dart` | **new.** The three automatic edits, each one transaction; the pending edit they arm and the next foreign transaction disarms; the backspace on both routes; the whole thing held while the checkboxes show |
| `.../note_editor/note_editor_style.dart` | the block map names four builders and registers the error builder; the quote and two list `_Reorderable` subclasses are gone; `noteCharacterShortcutEvents` is an allow-list built from a `MarkerTyping`; `noteCommandShortcutEvents` is new; the stroke and slash-command comments are corrected |
| `.../note_editor/note_editor_screen.dart` | owns a `MarkerTyping` beside `_reorder` and `_checkedSection`, points it at the session's state and again across a swap, and hands the editor an explicit `commandShortcutEvents` |
| `frontend/test/notes/list_marker_test.dart` | **new.** 15 tests over the arithmetic |
| `frontend/test/notes/marker_typing_test.dart` | **new.** 28 tests: the three edits, the three backspace cases on both routes, the checkbox hold, and the interceptor's registration across a state swap |
| `frontend/test/notes/note_typing_test.dart` | rewritten: the conversion tests became their opposite, and the absences are now stated |
| `frontend/test/notes/note_editor_style_test.dart` | what the map holds and does not; the command list read as a difference against the package's; the error builder on screen |
| `frontend/test/notes/note_checkbox_test.dart` | the two-run bullet tests became one continuous-stroke test, read off the rendered runs |
| `checklist_view_test.dart`, `note_editor_screen_test.dart`, `note_line_reorder_test.dart`, `text_markup_test.dart` | fixtures off `bulletedListNode`; a stale comment |

## Tests

```
cd frontend && fvm dart format --set-exit-if-changed .   0 changed
cd frontend && fvm flutter analyze                       No issues found!
cd frontend && fvm flutter test                          1676 passed  (baseline 1625)
cairn arch check                                         no findings
cairn adr check                                          no findings
```

Every gate grep in `30-plan.md` passes.

**By hand, on the `S23_API_36` emulator** — the backspace rule is the half a
widget test cannot reach, because a soft keyboard is what makes the IME route
real. All five checks pass; the document was read out of the on-device
SQLite each time, not only off the screen:

| Check | Result |
|---|---|
| `* ` → `• `, backspace → `* `, again → `*` | pass |
| `- ` stays `- `; backspace is ordinary | pass |
| return on `• milk` writes `• `; one backspace empties the line without removing it — two paragraphs, the second with an empty delta | pass |
| the same on `- milk` | pass |
| `2. Two` + return: `3. ` written and `3. Four` becomes `4. Four`; the backspace after it takes both back | pass |
| a character typed in between: the backspace is ordinary deletion, and nothing renumbers | pass |

**One thing the device showed that no test could.** Pressing return while the
IME still has a composing region inserts a literal `\n` into the line's delta
instead of running any `'\n'` character shortcut at all: `onInsert` only
consults the shortcut list when `insertion.composing.isCollapsed`. It is
AppFlowy's own IME behaviour and predates this task — `insertNewLine` was
skipped the same way — but it means a marker is not continued if return is
pressed mid-word with a composing keyboard. See *Follow-up*.

Not run: `frontend/tool/golden_path_check.py` and `fvm flutter test
test_live/`. Neither is in this task's gate, and the golden path does not go
stale from this change — it types `GpTitle`, `GpBody` and `#gplabel`, none of
which contains a marker character, and it drives the markup strip, which is
untouched.

## Documentation

- `frontend/doc/architecture/editor.md` — a new section, *What a note may
  carry, and why it is narrower than AppFlowy's default*: the three lists and
  why each has the shape it has, the link exception, what a rich paste can
  still make, and the marker. The *Why AppFlowy* section now says the room to
  grow is spent deliberately.
- `frontend/doc/architecture/editor-screen.md` — a new section, *A list
  marker is text on the line*, with two new traps: **A backspace arrives by
  three routes, and only one reads the app's list**, and **The keyboard
  service's `GlobalKey` belongs to the `EditorState`**. The `[] `-to-checkbox
  trap widens into the whole sweep and names the silent
  `standardCommandShortcutEvents` fallback. *A heading and a quote do not
  render their children* becomes *A heading does not render its children*,
  and says the heading is the half still standing. The pitch section and the
  placeholder's slash-command claim are corrected.
- `frontend/doc/architecture.md` — both index rows re-worded.
- `doc/adr/0006-appflowy-editor-stays.md` — revised. `r1` becomes a decided
  range with `editor.md` as its evidence; `r4` records that the narrowing
  cost no fork and no replaced service; *Revisit when* is replaced, because
  the trigger it named has fired and been answered; `list_marker.dart` joins
  `binds`; a `## Revisions` entry says what changed.
- `doc/prototype.md` — the formatting line under *Feature checklist*.
- **Deliberately left alone:** `ADR-0007`. Its `r8` now holds on its heading
  half alone, and that is a remark in `ADR-0006`'s revision rather than an
  edit to a record `D008` wrote up four days ago. `doc/toolbox.md` gains no
  row — nothing shipped here is a new command.

## Follow-up

- **A rich paste still makes blocks nothing else can.** Weighed with the user
  on 2026-08-25 and deliberately left out; the error builder is what keeps
  such a paste readable in the meantime. The same task owns whether a *typed*
  URL should linkify the way a pasted one does. Needs a task.
- **Return mid-composition inserts a literal `\n`** rather than starting a
  line (see *Tests*). It is AppFlowy's, it predates this task, and it is
  visible to a user on a phone: a marker is not continued if return follows a
  word the keyboard is still composing. Worth a task of its own — the seam is
  `interceptInsert`, the same interceptor this task already registers.
- **Keep's link tap is still not built.** A pasted URL renders and this task
  guarantees it keeps rendering, but tapping one on a phone does nothing:
  `openInlineLinkCommand` is a keyboard command. Named in the task
  description as needing a task of its own; still does.
- **`F010` and `F017`** should record the nesting observations the description
  collected, through `task-update`. Not this task's.
