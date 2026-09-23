# F140 — log

## Plan against 09c7c8f (F139 merged, B070 not)

The plan was prepared at 628429a. Checked every seam it names:

```yaml
holds:
  open_note_editor.dart: readOnly :77, _bodyReported :278, _titleReported
    :318, _holdCaret :409, _raised :677; the reconcile, _show, _operation,
    _rewind, _checklist and the row paths as described
  note_editor_screen.dart: readOnly consumers within 165-440, as described
  F139: Note.trashedAt is generated and nullable; noteOfLines takes it,
    noteSaying and checklistOf do not yet
moved:
  notes_list_screen.dart:247 -> :264 (F137/F130), comment above it at :255
  trash_view_test.dart:868 -> :873
  doc/architecture/editor.md:545 -> :569 ("not derived")
  doc/architecture/notes-list.md:574 -> :609 ("a tap:")
unchanged: doc/slices/editor/editor.md:38
B070: still in review, not on main — so the lock waits for a composition
  to close, as the plan's Rebase says; the wait stays
F136, F116: not on main; nothing to take
```

The plan holds; no step changed shape.

## Baseline (09c7c8f, before the first edit)

```text
fvm dart format .     Formatted 176 files (0 changed)
fvm flutter analyze   No issues found!
fvm flutter test      +1131: All tests passed!
```

## Changes from the lead, before the work

- V5 flipped: a snackbar's Restore restores in place and the editor stays
  open, as the old client's did (`frontend/.../note_editor_screen.dart`
  `_sayItCannotBeEdited`); the more sheet's Restore still restores and
  leaves. Taken for both snackbars — the flip's "moved to Trash" one and
  the "cannot be edited" one — since the old client's in-place restore
  was the latter's.
- The keystroke criterion is reworded: "a keystroke the core refuses
  because the note is already trashed is dropped and the field returns
  to the note's text". B087 makes the core refuse; not done here. The
  shell already reads every refusal alike (`_afterRefusal`, `_ =>
  refused`), so the test refuses with a failure the core has today.

## During the work

- **The lock is taken in `_show` only; `refresh` leaves the stamp.** The
  plan says the lock lands through `_show`, but `refresh` also sets
  `_note`. Deriving `trashed` from `_note` would let a mark's or a
  label's repaint lock outside the reconcile's ordering, so the stamp is
  a field `_show` sets. The one path that changes the stamp without a
  foreign `NoteChanged` is a restore made here, so `restore()` asks for
  a reconcile after its refresh.
- **"Red first" was run as the plan's mutations, after the change.** The
  new tests name getters that did not exist, so they could not compile
  red before it. Each row of the plan's table was applied to the
  finished code and its tests run: all twelve mutations went red,
  among them "derive trashed only at open()", "latch the lock", "accepts
  edits while unread", "lock without waiting for `_inFlight`", "drop
  the write-back", "send it", and for the list "the stamp never read".
  "`trashed` always false" alone reddens only the checklist trash test,
  because the fields read `acceptsEdits`; "the stamp never read" is the
  mutation that reddens the list's tap test.
- **The composing region is not dropped at the lock.** Pre-B070 the
  lock waits for the composition to close (the reconcile's rule), so
  there is no region left to drop when it lands.
- **Gate line defect:** `grep -n "this.readOnly"
  mobile/lib/notes/editor/*.dart  # nothing` answered five hits at the
  baseline, three of them the field widgets' own `required
  this.readOnly` (`note_body_field.dart`, `note_title_field.dart`,
  `note_checklist_body.dart`), which the Boundaries do not ask to
  change. After the change it answers exactly those three; the two
  parameters it was aimed at (`this.readOnly = false` on the screen and
  on `OpenNoteEditor`) are gone. Not repaired here; left to the lead.
- Pre-existing, not changed: a failed first read (`trouble`) now leaves
  the fields locked where they used to be editable-and-failing; the
  screen still draws no trouble at all.
