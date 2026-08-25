# Plan

## Analysis

### Why the tooltip does not reach the tree

`IconButton.build` (Flutter 3.32.0,
`packages/flutter/lib/src/material/icon_button.dart:822,825`) wraps its
result in `Tooltip` and then in `Semantics(button: true, enabled: ...)`.
Neither carries a name. `Tooltip` writes `SemanticsProperties.tooltip`,
a field Android's engine hands to `setTooltipText()` and never to the
node's content description — which is what `D007`'s dump saw.

The fix that already works here is a *second annotation in the same
merged node*. `Semantics` widgets that are not semantics boundaries have
their configurations merged when they are compatible, and a label and
`isButton` are compatible — so `Icon(semanticLabel: …)` inside an
`IconButton` lands on the button's own node rather than on a child of it.
`SyncStatusIcon` proves it: `D007` found it published while every bare
button beside it did not.

**Two labels in one merged node are *not* compatible**, and that is the
trap this change can fall into: a `Semantics(label: …)` wrapped around a
button whose `Icon` already carries a `semanticLabel` splits into two
nodes, and the button keeps only one of them. Where a control needs a
wrapping `Semantics`, the inner `semanticLabel` moves out rather than
staying put.

### What is unlabelled

`grep -rn "tooltip:" lib/ --include="*.dart"` — 37 hits in 14 files;
`grep -rn "semanticLabel"` — 3 hits in 2 files. The description's
inventory is from 2026-08-14 and has drifted: `NoteCard` no longer
carries pin and archive at all (they moved to `selection_app_bar.dart`
with `F023`), and `checklist_menu.dart` and `selection_app_bar.dart` are
new since.

| File | Controls | Label |
| --- | --- | --- |
| `sync/presentation/sync_status_icon.dart:41` | sync status | keeps its sentence, gains `Sync status` |
| `notes/presentation/notes_list/notes_list_screen.dart:338` | FAB | `New note` — new tooltip too |
| `…/notes_list_screen.dart:410` | account | tooltip |
| `…/notes_list/widgets/notes_search_bar.dart:51,56` | columns, sort order | tooltip |
| `…/notes_list/widgets/selection_app_bar.dart:60,69,74,79,87` | cancel, pin, colour, label, more | tooltip |
| `…/notes_list/widgets/sort_order_sheet.dart:88` | direction | tooltip |
| `…/note_editor/note_editor_screen.dart:763,773` | pin, archive | tooltip |
| `…/note_editor/widgets/editor_bottom_bar.dart:240,266,293,309,325,398` | add, colour, formatting, undo, redo, more | tooltip |
| `…/note_editor/widgets/checklist_menu.dart:62` | checkbox options | tooltip |
| `…/note_editor/widgets/markup_toolbar.dart:131,175` | close/clear formatting | tooltip |
| `…/note_editor/widgets/markup_toolbar.dart:249` | H1, H2, Aa | tooltip (`Heading 1`, not `H1`) |
| `…/note_editor/widgets/markup_toolbar.dart:278` | bold, italic, underline | tooltip |
| `…/trash/trash_screen.dart:101` | more | tooltip |
| `…/trash/widgets/trashed_note_card.dart:89,94` | restore, delete forever | **per row** |
| `…/labels/labels_screen.dart:395` | rename | **per row** |
| `…/labels/labels_screen.dart:478,496,600,611` | cancel, create, delete, done | tooltip |
| `…/labels/labels_screen.dart:658,663` | restore, delete forever | **per row** |
| `auth/presentation/devices_screen.dart:288,312` | sign out/remove, revoke | **per row** |
| `auth/presentation/passphrase_screen.dart:390` | show/hide | tooltip |

**Per row** means the control appears once per list row, so its label
names the row's subject — the label's name, the note's title, the device
or the key — instead of repeating a bare verb. Every other control
appears once on its screen and takes its tooltip verbatim.

Two shapes need more than `semanticLabel` on an `Icon`:

- `PopupMenuButton` at `selection_app_bar.dart:87` and
  `trash_screen.dart:101` builds its own default icon. Passing
  `icon: Icon(Icons.adaptive.more_vert, semanticLabel: …)` is exactly
  what `PopupMenuButton.build` would have built, plus the name.
- `_BlockStyleButton` at `markup_toolbar.dart:249` has `icon: Text('H1')`,
  which already publishes `H1`. `Text(…, semanticsLabel: …)` replaces it
  with `Heading 1`, the same way `selection_app_bar.dart:67` already does
  for its count.

### Controls that are already right, and stay as they are

`note_checkbox.dart:55`, `note_drag_handle.dart:72`, `drawn_rows.dart:64,
129`, `note_colour_sheet.dart:140` and `note_card.dart:231,466,490` all
carry `Semantics` or `semanticLabel` already. They are the pattern, not
the work.

### What the on-device check does today

`tool/golden_path_check.py:104-122` holds five index constants —
`PIN_ACTION`, `SYNC_ACTION`, `MARKUP_BUTTON`, `MORE_BUTTON`,
`CLOSE_FORMATTING_BUTTON` — and `find_fab` at `:440` finds the FAB by
being the bottom-most clickable node. They are reached through
`app_bar_actions`, `bottom_bar_buttons`, `buttons_beside`, `tap_in_bar`,
`button_at` and `tap_bar_until`. Every one of those exists only because
these six controls had no name.

`find_labelled` (`:326`) and `find_containing` (`:340`) are the
name-based lookups already in the file, and `tap_until` (`:529`) takes
any `locate` callable — so the replacement is a lambda over
`find_labelled`, not new machinery.

## Implementation Strategy

Four passes, in this order, because each one makes the next verifiable:

1. **Label the controls.** `semanticLabel` on the `Icon` (or
   `semanticsLabel` on the `Text`) of each `IconButton`, the string taken
   from the tooltip beside it, or built from the row's subject for the
   per-row controls. The tooltips stay: the widget tests find controls
   with `find.byTooltip` and hover on desktop and web is the tooltip's own
   job.
2. **Name the sync icon.** Its sentence and the stable name have to live
   in *one* configuration or they split into two nodes, so the label and
   the sentence move onto one `Semantics` over the button and the
   `Icon`'s own `semanticLabel` comes off. Then `ADR-0032:256` and
   `frontend/doc/architecture/sync-status.md:228` are corrected to say
   the sentence rides on the semantics *value* beside a stable name.
3. **Write the guard.** One test that pumps the screens holding icon-only
   controls, walks the semantics tree, and fails on any node flagged
   `isButton` whose name is empty.
4. **Delete the workaround.** Replace the six index lookups in
   `golden_path_check.py` with name lookups, remove whatever that leaves
   unreachable, and correct both docstrings that explain the workaround.

### Shapes rejected

- **A shared `LabelledIconButton` widget** that takes one string and
  applies it as both tooltip and label. It reads well and it would be
  the shortest diff, but it holds nothing: a raw `IconButton` still
  compiles. The guard test in pass 3 is what actually fails, and once it
  exists the wrapper buys only brevity — at the cost of a new indirection
  over 30 call sites that are each two lines today.
- **Wrapping every button in `Semantics(label: …)`** rather than
  annotating its `Icon`. It is the shape used elsewhere in the tree
  (`note_colour_sheet.dart:140`), but on an `IconButton` it is the shape
  that can split the node in two, and it does not match the one place
  that already labels a button.
- **A source-scanning test** over `lib/**/presentation/**.dart`. It
  catches a whole new screen, which the guard does not, but it does so
  with a regex over source that has to be fed every time a new button
  shape appears. Offered and not taken.
- **Leaving the sync icon alone** and keeping one index constant for it.
  It would touch no ADR, but it leaves the on-device check with the exact
  machinery this task exists to delete, for one control.

## Files to Modify

| File | Why |
| --- | --- |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | FAB gains a tooltip and a label; account button gains a label |
| `frontend/lib/notes/presentation/notes_list/widgets/notes_search_bar.dart` | two labels |
| `frontend/lib/notes/presentation/notes_list/widgets/selection_app_bar.dart` | four labels, and an explicit icon for the overflow |
| `frontend/lib/notes/presentation/notes_list/widgets/sort_order_sheet.dart` | one label |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | pin and archive |
| `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart` | six labels |
| `frontend/lib/notes/presentation/note_editor/widgets/checklist_menu.dart` | one label |
| `frontend/lib/notes/presentation/note_editor/widgets/markup_toolbar.dart` | eight labels; the two `_FlashOnPress` callers pass a named icon |
| `frontend/lib/notes/presentation/trash/trash_screen.dart` | one label, and an explicit icon for the overflow |
| `frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart` | two per-row labels naming the note |
| `frontend/lib/notes/presentation/labels/labels_screen.dart` | seven labels, three of them per-row |
| `frontend/lib/auth/presentation/devices_screen.dart` | two per-row labels naming the device and the key |
| `frontend/lib/auth/presentation/passphrase_screen.dart` | one label |
| `frontend/lib/sync/presentation/sync_status_icon.dart` | stable name beside the sentence |
| `frontend/test/…` (new) | the guard |
| `frontend/tool/golden_path_check.py` | six name lookups replace six index lookups; the dead helpers go; the docstring loses the workaround paragraph |
| `frontend/doc/architecture/testing.md` | the same paragraph, one layer up |
| `frontend/doc/architecture/sync-status.md` | what the sync icon publishes |
| `doc/adr/0032-what-the-app-says-about-sync.md` | §"Colour is never the only carrier", one sentence |
| `frontend/CLAUDE.md` | the accessibility rule names the trap and the guard |

## Task Checklist

1. Establish the baseline: `fvm flutter analyze` and `fvm flutter test`
   green before the first edit, and the current `grep -rc "semanticLabel"`
   recorded.
2. Label every control in the Analysis table that takes its tooltip
   verbatim.
3. Label the per-row controls with the row's subject. A note with no
   title uses the same `Untitled note` fallback its card already draws
   (`trashed_note_card.dart:71`); a device with no name uses the same
   fallback its tile already draws (`devices_screen.dart:281`).
4. Give the FAB `New note` as tooltip and as label.
5. Prove the claim for the block-style buttons: the markup strip's three
   paragraph controls announce `Heading 1`, `Heading 2` and `Body text`,
   not `H1`, `H2` and `Aa`.
6. Give the sync icon a stable name. Prove the claim in a widget test:
   **the notes list's sync icon reaches the semantics tree as one node
   carrying both `Sync status` and the sentence for the current status** —
   one node, not two, and the pending-changes badge does not take either
   of them off it.
7. Correct `ADR-0032` §"Colour is never the only carrier" and
   `sync-status.md` to match. This is a wording refinement to an
   `accepted` record and not a new decision: the sentence is still
   announced and colour is still not the only carrier.
8. Write the guard. It pumps `NoteEditorScreen`, `EditorBottomBar`,
   `MarkupToolbar`, `NotesListScreen` — once at rest and once after a
   long press, which is what puts `SelectionAppBar` on screen —
   `LabelsScreen` and `TrashScreen` with a note in it, and proves: **no
   node flagged `SemanticsFlag.isButton` on any of those screens has an
   empty name.** `trash_screen_test.dart:95` and
   `notes_list_screen_test.dart:853` are how each is already pumped.
   `auth/presentation`'s three controls are labelled but not guarded:
   reaching `DevicesScreen` needs a `MockClient` account server, and the
   guard is not worth that. Say so in the test's own comment.
   Demonstrate once that removing a single label fails it, and say so in
   the log.
9. Replace the six index lookups in `golden_path_check.py`: the FAB, pin,
   formatting, close-formatting and more by `find_labelled`, the sync
   icon by `find_containing` on `Sync status`. That leaves `find_fab`,
   `tap_in_bar`, `button_at`, `tap_bar_until`, `app_bar_actions`,
   `bottom_bar_buttons`, `buttons_beside`, `all_buttons` and `_centre_y`
   with no caller — each is used only by this chain — and all of them go
   with it. `find_labelled`, `find_containing`, `tap_until`,
   `tap_labelled` and `find_text_fields` stay.
10. Remove the workaround paragraph from the `golden_path_check.py`
    module docstring and from `frontend/doc/architecture/testing.md`. The
    keyboard paragraph beside it is a different workaround and stays.
11. Sharpen the accessibility rule in `frontend/CLAUDE.md`: a tooltip is
    not a name, the label goes on the `Icon`, and the guard is what fails.
12. Run the done gate.

## Boundaries

- **Do not remove or reword any `tooltip:`.** The widget tests make 123
  `find.byTooltip` lookups, 47 of them in `markup_toolbar_test.dart` and
  `editor_bottom_bar_test.dart`, and the tooltip is what hover shows
  on web and Linux desktop. The label is added beside it, never instead
  of it.
- **Do not touch `NoteCard`'s `_CopyMarker` or `_AttentionMarker`**
  (`note_card.dart:466,490`). They are the pattern this task follows.
  Neither is a button — they are icons with a tap — and rewriting them
  into whatever shape this task settles on is the thing the acceptance
  criteria rule out.
- **Do not touch the already-labelled controls**: `note_checkbox.dart:55`,
  `note_drag_handle.dart:72`, `drawn_rows.dart:64,129`,
  `note_colour_sheet.dart:140`, `note_card.dart:231`. Their
  `customSemanticsActions`, `expanded`, `selected` and `isChecked` flags
  are asserted by `note_checkbox_test.dart:346`, `note_card_test.dart:271`
  and `note_line_reorder_test.dart:555`.
- **Do not change `SyncStatusIcon`'s sentences, glyphs, colours or badge.**
  Only what carries the sentence into the semantics tree changes.
  `sentenceFor`, `_glyphFor`, `_colourFor` and the pulse are `ADR-0032`'s
  and are not this task's.
- **Do not introduce a shared button widget** or otherwise restructure the
  call sites. This task adds a string to each control and nothing else;
  a control's chrome, its `IconButtonTheme`, its `style:` and its
  enabled/disabled logic stay exactly as they are.
- **Do not change what any control does.** No `onPressed` moves, no order
  in a bar changes, no control appears or disappears. The layout tests in
  `markup_toolbar_test.dart:384,426` read positions in that row, and the
  editor bottom bar's undo and redo still come and go with the history.
- **Do not extend the golden path check's coverage.** It loses a
  workaround; it does not gain a step.
- **Do not add an `area` value or a new ADR.** `ADR-0032` gains one
  corrected sentence in its consequences prose; its `rationale` block is
  not edited.

## Definition of done

```sh
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze                 # no issues
cd frontend && fvm flutter test                    # all green

# a backstop, not the coverage check: every file that names a control
# with a tooltip also names one to a screen reader. The guard test in
# `fvm flutter test` is what actually proves no button is anonymous.
cd frontend && grep -rL "semanticLabel\|semanticsLabel\|Semantics(" \
  $(grep -rl "tooltip:" lib --include="*.dart")    # prints nothing

# the one control that had no tooltip to promote
cd frontend && grep -c "New note" \
  lib/notes/presentation/notes_list/notes_list_screen.dart   # 2

# the counted-along-a-bar machinery is gone
cd frontend && grep -n "PIN_ACTION\|SYNC_ACTION\|MARKUP_BUTTON\|\
MORE_BUTTON\|CLOSE_FORMATTING_BUTTON\|find_fab\|tap_in_bar\|\
tap_bar_until\|button_at" tool/golden_path_check.py   # prints nothing

# on a booted emulator, with the stack up
cd backend && docker compose up --build -d
cd frontend && python3 tool/golden_path_check.py   # passes
```

The on-device run is the only check that can see a `content-desc`, so it
is not optional here — it is what the fourth acceptance criterion asks
for. If no device can be attached, the task is blocked at step 12 and
says so in `40-log.md` rather than being finished without it.

## Risks

- **Two labels in one subtree split the node.** The most likely way this
  ships broken is a control that reads correctly in a widget test — where
  the label is *somewhere* in the tree — but whose button node is still
  anonymous to `uiautomator`. The sync icon is where this is most likely,
  because it is the one control carrying two strings and a badge. Step 6's
  claim is what catches it; the on-device run is what confirms it.
- **`Icons.adaptive.more_vert` is not `Icons.more_vert`.** Passing the
  wrong one to the two `PopupMenuButton`s changes the glyph on macOS and
  iOS. Nothing in this repository's tests would show it.
- **The guard can pass while saying nothing.** A test that pumps a screen
  whose buttons never reach the semantics tree — because
  `SemanticsBinding` was not enabled, or the widget rendered empty —
  asserts over an empty list and goes green. Demonstrating a failure once
  (step 8) is what rules that out.
- **The golden path check cannot run without an emulator.** `adb devices`
  currently lists none on this machine, and the stack answers on `:8080`.
  Starting one is the executor's first blocker, not its last.
- **A per-row label built from user text can be empty.** An untitled note
  and an unnamed device are both real states and both already have a
  fallback the screen draws; using a different one would make the
  on-device check's lookup disagree with what the screen says.
