# Plan — F136

## Analysis (main 3879219; F128 in progress, F129 ready)

```yaml
note_editor_screen.dart:315-319  chips' onTap: sayItIsNotBuiltYet;
  note_label_chips.dart: onPressed null when readOnly
editor_bottom_bar.dart:147-185   more sheet: readOnly -> Restore, Delete
  forever; else Delete + four not-built rows, 'Labels' the last
open_note_editor.dart:677-687    NoteChanged for this note is skipped
  only when _MineToo sent it; else re-read (chips from Note.labels)
core application.rs:214-223      a write on a note an editor holds open
  raises NoteChanged { Local { command_id } } for that editor
note_editor_screen.dart:175-212  the # picker caches _labelsOnFile
slices: editor -> core; list -> editor, labels, sync, core; labels ->
  core. arch check reports undeclared imports, not cycles
```

**Rebase onto F129 before P1.** It adds `list/label_sheet_actions.dart`,
reshapes `list/widgets/label_sheet.dart`, the read-before-open in
`notes_list_screen.dart`, `labelsCarried` in `core_notes.dart`, tests
`label_sheet_test`, `notes_list_label_test`; `notes-list.md`'s section.

## Placement (veto here)

| option | cost | verdict |
| --- | --- | --- |
| A editor -> list edge | a list <-> editor cycle `arch check` cannot see; the editor reaches list internals | rejected |
| **B sheet + actions into `labels`** | move F129's files; list and editor both reach `labels` through them | **taken** |
| C the list hands the editor an `onOpenLabels` callback | every pusher of the editor must remember it; hides a real edge; F121's kit callback kept a secret in `auth`, not so here | rejected |

## Implementation Strategy

`labels` owns the account's labels and reaches only `core`; the old
client kept its selection screen there too.

Move F129's actions and sheet there, its read-before-open as one
function both callers call (the old client's `openLabelSelection`);
what they take from `list` is injected or moves with them.

The editor builds the actions over `[widget.noteId]` and a run that
sends each command once over `widget.core`, pausing nothing. Not over
`_editor`'s seam: `_MineToo` would mark the write as the editor's own
and the chips would not follow. They follow **live**: each write raises
`NoteChanged` with a command id the editor did not send, which re-reads
the note; `OpenNoteEditor` gains nothing. On the sheet's close the
screen drops `_labelsOnFile`, so the `#` picker offers a label made there.

One note gets only `All` or `None`; no one-note branch. Title: F129's
`Label note`. A failed read says so on the editor's own `Scaffold`.

## Files to Modify

```yaml
lib/notes/labels/:  the actions, widgets/label_sheet.dart, the open
lib/notes/list/notes_list_screen.dart:  the port; the shared open
lib/notes/editor/: note_editor_screen.dart, widgets/editor_bottom_bar
doc/slices/: editor meta a new edge -> labels; list's labels via gains
  the files; labels, list, editor pages (maps, edges, labels' title)
doc/architecture/: labels.md takes the sheet's section; editor.md's
  `remote:` counts another surface's write
tests: sheet and actions tests to test/notes/labels/; the editor's below
```

## Task Checklist

- [ ] P0 Rebase (above); baseline the gate and `cairn arch check`
- [ ] P1 Move into `labels`; registry and slice pages; list tests green
- [ ] P2 Editor: chips and menu row open it; `_labelsOnFile` dropped
- [ ] P3 Docs; the gate; every mutation below repeated, seen red

## Load-bearing tests (each seen red first; the mutation to repeat)

| claim | mutation |
| --- | --- |
| a chip tap reads `LabelsCarried` with exactly `[noteId]` and draws its rows under "Label note" | keep `sayItIsNotBuiltYet` |
| the more menu's Labels row does the same | leave it in the loop |
| a tap in the sheet sends one `AddLabel` / `RemoveLabel`, for this note only | send over two ids |
| the chips show the core's labels after a tap, the sheet still open | build over `_editor`'s seam; skip every `Local` `NoteChanged` |
| read-only (trashed): a chip tap sends no `LabelsCarried`; no Labels row | `readOnly: false` to the chips |
| a label made in the sheet is offered by the `#` picker after | keep `_labelsOnFile` |
| a failed read opens no sheet and says so on the editor | open on an empty reply |

## Boundaries

- `lib/notes/labels/**` imports nothing of `notes/list` or
  `notes/editor`; `labels`' meta keeps `core` as its one edge.
- The sheet is F129's: rows, create, filter, sentences, busy guard.
  Moved, not changed; its tests pass moved.
- `OpenNoteEditor`, the other not-built rows, the trashed menu (F141).
- No core change; `mobile/packages/**` and `frontend/` untouched.

## Definition of done

```sh
cd mobile && fvm dart format .      # no changes
cd mobile && fvm flutter analyze    # no issues
cd mobile && fvm flutter test       # all green, count > P0's
cairn arch check                    # as P0's; nothing in mobile/
grep -rn "label_sheet" mobile/lib/notes/list/widgets   # nothing
grep -rnE "import .*(list|editor)/" mobile/lib/notes/labels  # nothing
grep -n "'Labels'" mobile/lib/notes/editor/widgets/editor_bottom_bar.dart
```

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | B: sheet, actions and open into `labels` | C: a callback from the list; A: editor -> list |
| V2 | the move here, after F129 lands | F129 builds them in `labels` (cheaper if not begun) |
| V3 | chips follow each tap live, via the existing `NoteChanged` | catch up once, on close |
| V4 | F129's modal bottom sheet on both surfaces | a full screen, as Keep and the old client |
| V5 | the `#` cache dropped on the sheet's close | wait for `F142`'s labels event |

## Risks

- The re-read rewrites the field (waits under a composition); F129's
  run may carry list types, and the batch bar's tests stay green.
- Seams: `F116`, `F141` (editor screen, more sheet); `B071` (trash push).
