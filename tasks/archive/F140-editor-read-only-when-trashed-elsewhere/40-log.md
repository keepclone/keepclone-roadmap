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

## Review (fresh reviewer, on cfd1ad4)

### The B070 seam

Rebased d022e9d onto cfd1ad4 (B070). One conflict, in the screen test's
helpers and `_Note` fixture: both sides kept (B070's `_composes`,
`_written`, `_restartsInput`, `_raiseRemote`, a mutable `body`,
`resolvesTo`; F140's `_trashElsewhere`, `_messenger`, `trashedAt`).

With B070 the reconcile no longer waits for a composition, so the lock
lands mid-word. As rebased, the lock left the word's region open on
the locked field: `_show` writes nothing when the text is unchanged,
and B070's `writeValue` carries a region through every write. The
screen hid it (the framework clears a region when its field loses the
focus, `editable_text.dart` `_openOrCloseInputConnectionIfNeeded`, and
the flip unfocuses), but the editor did not drop it, and a value
reported after the lock was put back with its region carried.

```yaml
resolved:
  _show: on a trashed read every field is put back (`_putBack`): the
    note's text, the region cleared — body or rows, and the title
  put-backs: write `composing: TextRange.empty`, and fire when only a
    region is open; the title has its own `_putBackTitle`
  typed meanwhile: F140's rule unchanged — letters the core took stay in
    the trashed note; a refused one is dropped by the refusal's reconcile
  docs: editor.md's trap section loses "no region is composing" and "the
    lock waits for it to close"; states the put-back and the refusal
```

### Gate

```text
after rebase, before changes: format 0 changed; analyze clean; +1184 passed
final (39d2695):              format 0 changed; analyze clean; +1196 passed
done-gate greps: list readOnly: none; the screen's and the editor's
  readOnly parameters: none (repaired line); trashedAt: the one reading;
  the parameter wording: none; `.text = ` in lib/notes: 0
```

### Mutations (applied to production code, tests run, restored)

```yaml
M01 trashed taken only at open():       red (18 tests)
M02 sentence on every trashed read:      red (said once; opened in trash says nothing)
M03 latch the lock:                      red (5: remote and local restore unlock)
M04 acceptsEdits while unread:           red (first frame locked; keystroke before read)
M05 remote reconcile skips _inFlight:    red (the lock waits for keystrokes in flight)
M06 drop the body write-back:            red (4)
M07 send a value after the lock:         red (4)
M08 the stamp never read (list):         red (trash tap opens locked; trashed checklist)
M09 restore() asks no reconcile:         red (3: both snackbars' Restore, restoring here)
M10 refresh takes the stamp:             SURVIVED; red after the new test "a repaint that
                                         reads the trash does not lock ahead of the
                                         keystrokes in flight"
M11 the flip keeps the focus:            red (2)
M12 the flip keeps the strip open:       SURVIVED (the strip also reads acceptsEdits);
                                         red after the new test "the formatting strip
                                         stays closed once the note is back"
M13 the flip snackbar's Restore leaves:  red
M14 "cannot be edited" Restore leaves:   red (new test; nothing pinned it before)
M15 the more sheet's Restore stays:      red (new test; nothing pinned it before)
S1 a composition holds the lock back:    red (the 4 seam tests and B070's own)
S2 no put-back at the lock:              red (body, title, row)
S3 the put-back ignores the region:      red (4)
S4 a failed first read never drawn:      red (2)
S5 open() clears the old trouble:        survived: not load-bearing (the trouble view reads
                                         !isOpen), so the clear was removed
```

### Changes

```yaml
lib/notes/editor/open_note_editor.dart: _putBack at the lock; put-backs
  clear the region; _putBackTitle; the `trouble` doc made true
lib/notes/editor/note_editor_screen.dart: a failed first read shows
  "This note could not be opened." with Try again in place of the note
  (the regression from editable-but-failing to locked-and-silent)
tests: 4 unit seam tests (body, title, refused letter, value after the
  lock), a row seam test, a screen seam test, refresh against keystrokes
  in flight, the strip closed after a restore, both snackbars' and the
  sheet's Restore, 2 failed-first-read tests
doc/architecture/editor.md: the trap section, as above
30-plan.md: the mis-scoped `this.readOnly` gate line now greps the
  screen and OpenNoteEditor only
```

### Findings, not fixed

- A first read refused for good (`NoSuchNote`) loops `_afterRefusal` ->
  reconcile -> read -> refusal with no yield: a probe test hung. The
  paths are untouched by F140.
- Trouble after the note is drawn is still drawn nowhere.
- Before the first read the More sheet is the live one (Delete,
  Labels) for a note that may be in the trash; a sub-second window.
