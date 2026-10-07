# Log: B139

## Execution, 2026-10-07 (under the v2.1 lead)

Branch `fix/B139-stop-sheets-acting-on-locked-note`, cut from d33105ec.
The plan's three "Open to veto" rows were read by the lead on
2026-10-07 and taken as the lead's decision.

### The plan's assumptions, against d33105ec

```yaml
_followTheLock is the only place the lock is first said:
  held. _sayItCannotBeRead is also called by _openLabels, _sayWhyLocked
  and the more sheet's Delete, all after the lock was said once.
every sheet and dialog the editor opens is a PopupRoute:
  held. showModalBottomSheet (colour, label, more and add sheets),
  showDialog (confirm_trash, delete_checked_items_dialog,
  _confirmDeleteForever, sayItIsNotBuiltYet, the viewer's
  "Delete this image?"), PopupMenuButton (checklist_menu).
  openPictureViewer pushes a MaterialPageRoute.
no test other than :296 pins a sheet staying up over the lock:
  held. The whole suite is green with the change; only :296 was
  rewritten.
```

### What the plan did not name

- The viewer's own "Delete this image?" is a popup over the viewer
  page. The strategy's loop pops it and stops at the viewer. This
  follows from the strategy as written. A test now pins it, and
  editor.md says it.
- The viewer test lives in `note_pictures_test.dart`, not in
  `note_editor_screen_test.dart`. That file's `_Note` already answers
  pictures and their bytes. It gained a `refusesReads` field.
- The post-lock tap first used `tap(warnIfMissed: false)`. That throws
  on a finder that finds nothing, so a sheet that closed failed the
  test. `_tapIfStillUp` taps only where the control is still there.
- The NoAccount test closes the account in the fake (`closeTheAccount`):
  every command but a read and `CloseNote` is refused `NoAccount`, as
  the core refuses it. Reads keep the existing bounded refusal.
- editor.md: the "Before the first draw" lines that follow the
  rewritten paragraph are kept word for word and unwrapped, so B153's
  rebase on that paragraph stays textual.

### Can each claim fail

- At d33105ec's screen code, the colour, label and NoAccount tests are
  red on "the sheet is gone". With the assertions reordered, the
  colour test is also red on the sentence being hit-testable, and the
  label test on `[Command.addLabel(noteId: note-1, labelId: l-home)]`.
- Mutant `popUntil((top) => top == route)` (close everything): both
  viewer tests red, "Found 0 widgets with type AttachmentViewer".
- Mutant `popUntil((top) => true)` (close nothing): the viewer's
  question test is red, "Delete this image?" still found.

Lead, review round 1: exit accept with one signal, 0 findings; the reviewer ran its own mutations. Signal (the reviewer): "the plan's Risk is real: a label sheet whose read is held while the lock lands opens over the lock and a tap writes addLabel; the window is one round trip". Not an RFC: a narrow bug with no decision in it; the lead files it as a task after this accept. Noticed: the NoAccount fake answers CloseNote normally where the real core refuses it while signed out. B159 lands after this one and adjusts its two sheet tests and its editor.md sentence.
Lead: rebased onto main b8f1968a (clean; main since d33105ec touched core, backend, docs and the copy review): tip 327f6ab2; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1799 passed.
