# B097 plan

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| What a long press does in the trash | Nothing | The trash has no selection; selecting there is `B083` (v4) and new to the product | Select as Keep does: that is `B083`, pulled into v2.1 |
| Where the long press is claimed | The trash hands the card's existing `onLongPressStart` a callback that does nothing | One recognizer per card stays true (the trap "A card's long press is one recognizer"); `NoteCard` does not change | A flag on `NoteCard`, or `InkWell.onLongPress` (a second recognizer, against the trap, and a haptic for nothing) |

## Analysis

`_TrashMasonryState.build` (`trash_view.dart:221-226`) builds
`NoteCard(onTap: ...)` and no long-press callback, so the card's
`GestureDetector` (`note_card.dart:306-310`) adds no
`LongPressGestureRecognizer`. The `InkWell`'s tap recognizer is alone in
the arena and accepts on release whatever the press's length:
`_tapped` opens the read-only editor. On the list the selection's
`onLongPressStart` wins the arena at `kLongPressTimeout` and the tap is
rejected.

The existing trash test "under the manual sort a card held and moved
lifts nothing, selects nothing and sends nothing" moves past the slop,
which cancels the tap; it does not cover a press that stays still.

## Implementation Strategy

Claim the long press in the trash's cell and do nothing with it, with a
comment saying why (no selection in the trash until `B083`). Correct
`notes-list.md:374-375`.

## Files to Modify

```yaml
mobile/lib/notes/list/trash_view.dart:        the claimed long press
mobile/test/notes/list/trash_view_test.dart:  the long-press test
mobile/doc/architecture/notes-list.md:        374-375, what a press does
```

## Task Checklist

1. Check the assumptions below.
2. Red test: a long press held still on a trashed card, released,
   leaves the trash on screen (its app bar), no `NoteEditorScreen` in
   the tree and no command sent after it. It must fail today.
3. The change; the existing "a tap opens the note locked" test passes
   unchanged.
4. The doc line, then the Definition of done.

## Boundaries

- `mobile/lib/notes/list/widgets/note_card.dart` does not change.
- The trash's Restore and Delete forever buttons, the tap and the drag
  test stay as they are.
- No selection, batch bar or haptic in the trash: that is `B083`.
- No core or message change.
- Shared files: `notes-list.md` with `B096` (different sections); no
  code file is shared with `B096` or `B173`.

## Definition of done

From `mobile/` (`doc/toolbox.md`):

```bash
fvm dart format .
fvm flutter analyze
fvm flutter test
cairn arch check      # from the repository root
```

No device step is required: the gesture arena is the same in a widget
test.

Assumptions about the tree at `eeff67e3`:

- `TrashView`'s only `NoteCard` is in `_TrashMasonryState.build`.
- `NoteCard` takes `onLongPressStart` and hangs it on its one
  `GestureDetector`.

## Risks

- The claimed long press gives the card a long-press action in the
  accessibility tree that does nothing. Acceptable until `B083`; say it
  in the comment if it shows in a semantics test.
