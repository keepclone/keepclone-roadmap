# Result

## Commit

```
feat(frontend): let every icon button say what it is

A tooltip is not a name. Flutter hands `tooltip:` to Android as
`setTooltipText`, a field beside the node's content description and
never it, so thirty-six icon-only controls reached a screen reader as
"button" and nothing else. Each now carries a `semanticLabel` beside its
tooltip; a control that repeats down a list names the row it acts on, and
the list's create button gains both, having had neither.

The sync icon keeps its sentence and gains a stable name to be looked up
by. Both are annotated inside the button's `icon` slot: a `Semantics`
wrapped around an `IconButton` becomes a node of its own and leaves the
button nameless, which is the way this ships broken.

`button_names_test.dart` is what fails when the next one ships bare. With
every control findable by name, the on-device check stops counting along
bars to reach six of them, and the machinery that did goes.

Closes B012
```

## Summary

Every icon-only control in `lib/**/presentation/` now publishes an
accessibility label. Three things carry the change beyond the labels
themselves:

- **Where the label goes.** On the `Icon` (or `semanticsLabel:` on a
  `Text` used as one), inside the button. Annotating *around* an
  `IconButton` splits the tree in two and leaves the button anonymous —
  the failure mode is invisible to a careless widget test and fatal to a
  screen reader.
- **A guard.** `test/notes/button_names_test.dart` walks what six screens
  publish and fails on any button whose name is empty. It reads merged
  semantics data, because a floating action button hides its name behind
  a `MergeSemantics` node.
- **The on-device check loses its workaround.** Six controls were reached
  by counting along a bar; all six are now found by name, and
  `find_fab`, `tap_in_bar`, `button_at`, `tap_bar_until`,
  `app_bar_actions`, `bottom_bar_buttons`, `buttons_beside`,
  `all_buttons` and `_centre_y` go with the constants that drove them.

## Changes

| File | What it now does |
| --- | --- |
| `notes_list_screen.dart` | the FAB has `New note` as tooltip and label; the account button is named |
| `notes_search_bar.dart` | columns and sort order name themselves, columns by the state it is in |
| `selection_app_bar.dart` | cancel, pin, colour and label are named; the overflow states the glyph `PopupMenuButton` would have built, so it can carry one |
| `sort_order_sheet.dart` | the direction button names the sort it would apply |
| `note_editor_screen.dart` | pin and archive say which state they are in |
| `editor_bottom_bar.dart` | add, colour, formatting, undo, redo and more are named |
| `checklist_menu.dart` | the checkbox menu is named |
| `markup_toolbar.dart` | the three paragraph controls announce `Heading 1`, `Heading 2` and `Body text` rather than `H1`, `H2` and `Aa`; bold, italic, underline, clear and close are named |
| `trash_screen.dart` | the overflow states its glyph and is named |
| `trashed_note_card.dart` | restore and delete-forever name the note, falling back to the `Untitled note` the card already draws |
| `labels_screen.dart` | rename, restore and delete-forever name their label; cancel, create, delete and done are named |
| `devices_screen.dart` | sign-out/remove names the device as the tile draws it; revoke names the key by when it was created |
| `passphrase_screen.dart` | show/hide names its field — three of them can be on screen at once |
| `sync_status_icon.dart` | the sentence rides as the semantics **value** beside the stable label `Sync status`, both inside the `icon` slot |
| `test/notes/button_names_test.dart` | **new** — no button on the notes list, its selection bar, the editor, the editor bottom bar, the markup strip, the labels screen or the trash reaches the semantics tree with an empty name |
| `test/sync/sync_status_icon_test.dart` | three tests assert on the tree rather than on `Icon.semanticLabel`; one new test proves the name, the sentence and the badge's count land on **one** node |
| `tool/golden_path_check.py` | the FAB, pin, formatting, close-formatting and more are found by `find_labelled`, the sync icon by `find_containing` on `Sync status`; `tap_control_until` replaces `tap_bar_until` without the geometry; the workaround paragraph is gone |
| `doc/adr/0032-…md`, `sync-status.md` | say the sentence is the semantics value beside a stable name, and which slot it is annotated in |
| `doc/architecture/testing.md` | loses the icon-only workaround paragraph, keeps the keyboard one, and names the new guard |
| `frontend/CLAUDE.md` | the accessibility rule gains one bullet and points at the trap |
| `frontend/doc/architecture/layers.md` | **new trap** — "A tooltip is not an accessible name", bound to the four `presentation/` roots |

## Tests

```
cd frontend && fvm dart format .      # 301 files, 0 changed
cd frontend && fvm flutter analyze    # No issues found!
cd frontend && fvm flutter test       # 1684 passed (baseline: 1676)
```

Gate greps, all as specified:

```
grep -rL "semanticLabel\|semanticsLabel\|Semantics(" \
  $(grep -rl "tooltip:" lib --include="*.dart")   # prints nothing
grep -c "New note" lib/notes/presentation/notes_list/notes_list_screen.dart
                                                  # 2
grep -n "PIN_ACTION\|SYNC_ACTION\|MARKUP_BUTTON\|MORE_BUTTON\|\
CLOSE_FORMATTING_BUTTON\|find_fab\|tap_in_bar\|tap_bar_until\|button_at" \
  tool/golden_path_check.py                       # prints nothing
```

The guard was shown to fail, twice, each time against one label removed —
the editor bottom bar's `Formatting` and the notes list's `New note`. Both
failures name the control by its tooltip. `40-log.md` has the output.

### On a device

An emulator was attached and the stack was up on `:8080`, so the run the
plan makes non-optional was made. `python3 tool/golden_path_check.py`:
**GOLDEN PATH: ALL CHECKS PASSED**, exit 0 — enrol, create, edit, format,
label, restart, sync, delete, trash, sync, both database reads. Every one of
the six controls it used to count for was reached by name.

The fourth acceptance criterion, read straight off the device with
`uiautomator dump` on four screens:

```
notes list    8 buttons  [Open navigation menu, Single column, Sort order,
                          "Everything is synced, Sync status", Account,
                          Not now, Show my kit, New note]
editor        7 buttons  [Back, Pin, Archive, Add, Colour, Formatting, More]
markup strip 10 buttons  [Back, Pin, Archive, Heading 1, Heading 2,
                          Body text, Bold, Italic, Underline,
                          Close formatting]
trash         7 buttons  [Back, More, Got it, Restore Untitled note,
                          Delete Untitled note forever, Restore GpTitle,
                          Delete GpTitle forever]

empty content-desc or NAF="true", on any of them: none
```

The sync icon's description is `Everything is synced, Sync status` — the
sentence and the stable name in one node, which is what `find_containing`
now asks for. `Clear formatting` is absent from the strip's dump because
that row scrolls and it was off-screen to the right, not because it is
unnamed; the widget test covers it.

## Documentation

- `frontend/doc/architecture/layers.md` — the trap "A tooltip is not an
  accessible name" carries the mechanism: which slot to annotate, why the
  shape above the button splits the node, `MergeSemantics` on the FAB, the
  per-row rule and the guard. Bound to the four `presentation/` roots, so
  `cairn context` prints it to whoever is about to write a control and to
  nobody else.
- `frontend/CLAUDE.md` — one bullet: a control's icon needs a name and not
  just a tooltip, and read the trap before writing one. The mechanism is
  deliberately not here; `CLAUDE.md` is loaded every session and a trap is
  retrieved by path.
- `doc/adr/0032-what-the-app-says-about-sync.md` — one sentence in
  §"Colour is never the only carrier". A wording refinement to an
  `accepted` record, not a new decision: the sentence is still announced
  and colour is still not the only carrier. The `rationale` block is
  untouched.
- `frontend/doc/architecture/sync-status.md` — what the icon publishes,
  and the slot it is annotated in.
- `frontend/doc/architecture/testing.md` — the icon-only workaround
  paragraph is gone; the keyboard paragraph beside it stays.
- Deliberately left alone: `NoteCard`'s two markers, the already-labelled
  controls the plan's Boundaries name, and `SyncStatusIcon`'s sentences,
  glyphs, colours and badge.

## Follow-up

- **`auth/presentation` is labelled but not guarded.** Reaching
  `DevicesScreen` needs a `MockClient` standing in for the account server,
  which the plan judged not worth a guard. Its three controls are named
  the same way and are covered by the gate's grep only.
- **`tap_card`'s comment is stale**, unrelatedly: it says a note's card
  carries its own pin and archive buttons, which moved to
  `SelectionAppBar` with `F023`. The tap-a-quarter-across behaviour it
  explains is unchanged, so it was left as found rather than widening this
  task.
