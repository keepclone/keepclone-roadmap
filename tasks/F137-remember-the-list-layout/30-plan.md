# F137 — plan

## Open to veto

| # | default taken | the other way |
|---|---|---|
| 1 | **One layout for every destination**, the trash included, as the sort and as Keep | one per destination — `DeviceSettings` would need a map, a core change F130 does not carry |
| 2 | **Write first, change once stored** (`_chooseSort`'s shape): a refusal leaves the layout, says "The layout could not be changed. Try again." | flip at once, write after, flip back on refusal — the old client's shape (F055); instant, but a flip-back is a second visible change |
| 3 | A tap while a layout write is out is ignored — the write is one `meta` row, so the window is milliseconds | queue it — two taps two writes; nothing a person could tell apart |
| 4 | The screen holds a `core.NoteLayout`; the count is derived in one place (`List` → 1, `Grid` → 2), so F093's width-derived count replaces one switch | keep `int _columnCount` and convert at read and write |

## Analysis

```yaml
notes_list_screen.dart (e9f2ba1):
  :71-73    _columnCount = 2 and the stale "not persisted (F109)" comment
  :29-30    class doc: "It owns ... the column count"
  :126-137  _start: one settings() read -> _sort; no card drawn before
            it answers, so no frame shows the default layout
  :464-477  _chooseSort: await setNoteSort; `on Object` says; mounted
  :527      TrashScreen(columnCount:) - no toggle of its own
  :553-556  _listBar: onToggleColumns flips in setState only
  :623-661  _ListAppBar: tooltip/icon from columnCount
core_sync.dart:97-99  setNoteSort, an extension method on CoreClient
tests:
  notes_list_screen_test.dart:313 "the column toggle is the shell's and
    asks the core nothing" - inverted by this task
  notes_list_screen_test.dart:48 _Account fake answers Settings
  notes_list_selection_test.dart:723 group 'the sort'; _Withholding
  no_secret_is_rendered_test.dart:500-520 refusingWrites lists
    SetNoteSort; the bar walk ends on the sort's sentence
```

## Rebase onto

- **F130** (ready) lands first: generated `NoteLayout`,
  `DeviceSettings.noteLayout`, `Command.setNoteLayout`; every
  `DeviceSettings(...)` literal in `mobile/test` already gains the
  field there. Take F130's generated files as they are; never edit them.
- **B071** (review): `trash_screen.dart` becomes `trash_view.dart`,
  the trash a destination on this screen with no toggle in its bar.
  Whichever lands first, the trash draws from the one layout (#1).
- **F129** (ready) edits `_selectionBar` only: a textual merge.

## Files to Modify

```yaml
mobile/lib/core/core_sync.dart: setNoteLayout beside setNoteSort
mobile/lib/notes/list/notes_list_screen.dart: the layout field, read
  in _start, the toggle's write, the class doc, the comment gone
mobile/test/notes/list/notes_list_screen_test.dart: _Account carries a
  layout its Settings answers and SetNoteLayout stores; the tests below
mobile/test/auth/no_secret_is_rendered_test.dart: SetNoteLayout
  refused too; the walk taps the toggle and sees its sentence
mobile/doc/architecture/notes-list.md: under "One screen, several
  destinations", beside the sort's paragraph: the toggle's write
```

## Task Checklist

- [ ] Rebase onto F130; baseline the done gate
- [ ] Tests below, each red for the reason named
- [ ] `setNoteLayout`; the screen's field, read, toggle, comment
- [ ] No-secret walk; `notes-list.md`
- [ ] Each mutation applied, seen red, reverted; gate green

## Load-bearing tests

| claim | mutation a reviewer repeats |
|---|---|
| the list opens in the layout the settings answer (a stored `List` draws one column, the toggle offering `Grid view`) | `_start` ignores `noteLayout` |
| a toggle sends `SetNoteLayout` once, carrying the other layout | send the layout in force |
| a refused write leaves the layout as it was and says so | flip before awaiting the write |
| the layout survives a reopen through the fake's settings | flip in `setState` without writing (today's code) |
| a layout stored after the screen went touches nothing | drop the `mounted` check |

## Boundaries

- Code in `mobile/lib/notes/list` and `core_sync.dart` only; tests and
  the doc as listed above. Nothing in `core/`, nothing generated,
  `frontend/` read-only.
- `_chooseSort`, `_start`'s failure path and its `_Trouble` sentence
  do not change: a settings read that fails still opens no view.
- No new UI: the icon, tooltips and place of the toggle stay; the trash
  (either shape) gains no toggle.
- `TrashScreen`/`TrashView` keep an `int columnCount` parameter; the
  conversion stays in the list screen.
- `application-api.md` is F130's; not edited here. Never commit or push.

## Definition of done

```sh
cd mobile && fvm dart format .                        # diff unchanged
cd mobile && fvm flutter analyze                      # no issues
cd mobile && fvm flutter test                         # all green
grep -n "not persisted" mobile/lib/notes/list/notes_list_screen.dart
                                                      # nothing
grep -rn "setNoteLayout" mobile/lib | wc -l           # 3: the method,
                                   # the Command it sends, one caller
grep -rn "_columnCount = _columnCount" mobile/lib     # nothing
git diff --stat -- core frontend mobile/packages      # empty
```

## Risks

- F130's veto #2 or #3 moves the name or shape: re-read F130's result
  before starting; a count instead of `NoteLayout` re-opens #4 here.
- The walk in `no_secret_is_rendered_test` changes under B071 too; the
  second to land re-reads it rather than merging by hand.
