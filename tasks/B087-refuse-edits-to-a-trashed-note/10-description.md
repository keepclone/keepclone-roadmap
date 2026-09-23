# Refuse an edit to a note that is in the trash

# Abstract

The core runs any editor operation, and any list write, on a note
without reading its trash stamp, so a trashed note takes whatever edit
reaches it. Keep offers no editing in the trash: a note is restored
first. A second `Trash` of a trashed note also stamps it again, which
restarts its trash window, against ADR-0013.

# Context

```yaml
core/crates/keepclone-core/src/ (main at eeb7e5d):
  application/editor.rs:142-171  edit(): absorbs, checks the view, runs;
                                 nothing reads TrashedAt
  application/editor.rs:173-217  run() (text, attach, remove picture),
                                 rewind() (undo, redo)
  application/notes.rs:38-64     write_meta (SetPinned, SetArchived,
                                 SetColour, Restore), trash(), set_label
  application/notes.rs:51-54     trash(): writes TrashedAt = now, always
  application/notes.rs:121-132   delete_forever: NoteNotInTrash, the
                                 stamp-read precedent (B068)
  application.rs:344-411         write(): every writing command
```

`F140` (done, `19db648`) locks the editor from the note's stamp. This
task is the core's half, so no shell and no race writes into the
trash. The race is real: a pass imports the stamp before the shell
hears `NoteChanged`, so a keystroke sent in that gap reaches a trashed
note. `F140` settled what the editor does then: a keystroke the core
refuses because the note is trashed is dropped, and the field returns
to the note's text. Its tests use `Failure.internal` in place of the
variant this task adds.

`F141`'s review found the second hole: `Application::trash` stamps
without looking, so a `Trash` of a note already in the trash moves the
stamp and restarts the window. ADR-0013's revision of 2026-08-11 says
the stamp is written once, and a second trash leaves it alone and
pushes nothing. The old client did exactly that
(`frontend/lib/notes/data/note_repository.dart:766-781`). The old
client refused no edit in its repository; its editor was read-only
from `trashedAt`.

A remote edit merged under a trash stays ADR-0013's: the check is on
this device's commands, not on what a pass brings in.

**A message change: it runs alone**, after `T068`. `B081` follows it.
The defaults taken while the maintainer was away are in `30-plan.md`
under "Open to veto".

# Goal

A trashed note takes no write except its two ways out, `Restore` and
`DeleteForever`. A write to it is refused by name and writes nothing. A
second `Trash` writes nothing and keeps the first stamp.

# Acceptance Criteria

- `Failure::NoteInTrash { note_id }`, documented on `Failure`, answers
  these commands on a trashed note, and nothing is written: `Edit`
  (every `Operation`: text, title, marks, headings, checklist
  operations, `CaretMoved`, `AttachPicture`, `RemoveAttachment`),
  `Undo`, `Redo`, `SetPinned`, `SetArchived`, `SetColour`, `AddLabel`,
  `RemoveLabel`.
- On a trashed note these answer as they do today: `Restore`,
  `DeleteForever`, `OpenNote`, `CloseNote`, `Note`, `HoldCaret`,
  `ResolveCaret`, `MoveNote`, and every view command.
- `Trash` of a trashed note answers `Done`, writes nothing, and the
  stamp stays the first trash's.
- Through `dispatch`, each seen red first: an edit is refused for a
  note trashed here, and for one trashed on another device and pulled
  while open; restored, the same edit applies, and an undo step made
  before the trash still undoes. A second trash keeps the first stamp.
- `application-api.md` names the refusal, the commands it covers, the
  in-flight case and the second trash. The Flutter bindings are
  regenerated and the collision check prints nothing.
- The editor's tests name `Failure.noteInTrash` where `F140`'s use
  `Failure.internal`.
- The core gate and the mobile gate are clean.

# Evidence

- The lines above at `eeb7e5d`; `F140`'s result (its Follow-up names
  this task); `F141`'s review finding; ADR-0013, revision 2026-08-11
- `core/crates/keepclone-core/tests/application_editor.rs:1249`
  (`an_edit_after_the_trash_leaves_the_stamp_at_the_trash`) pins an
  edit to a trashed note as accepted today
