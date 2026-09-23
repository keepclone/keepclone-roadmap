# Plan — F140: the editor locks when its note is trashed elsewhere

## Analysis

- `OpenNoteEditor.readOnly` (`open_note_editor.dart:77`) is final and
  gates every send (`_bodyReported` :278, `_titleReported` :318,
  `_holdCaret` :409, the row paths, `_operation`, `_rewind`). The screen
  hands `widget.readOnly` to pills, fields, chips, checklist menu,
  strip, `#` picker and tap `Listener` (`note_editor_screen.dart:165-390`).
- `_raised` (:677) asks a reconcile, which runs once nothing is in
  flight and no keystroke moved the generation during the read; `_show`
  stores `_note`. A read carrying `trashedAt` is newer than every
  keystroke sent. Pre-`B070` it also waits for a composition to close.
- Restore (sheet, snackbar) is `_leave(restoring: true)`: restore, pop.
- The one opener passing `readOnly` is `notes_list_screen.dart:247`
  (`trash_view_test.dart:868`); editor tests pass `readOnly: true`.

## Implementation strategy

The editor owns the lock. `OpenNoteEditor` drops the parameter and
exposes two readings of the last `Note` it drew: *trashed*
(`trashedAt != null`) and *accepts edits* (read, and not trashed).
Every send gate reads *accepts edits*; the screen gives the fields
`readOnly: !acceptsEdits` and the trash's bar, pills' say-why, the tap
`Listener` and the more sheet *trashed*. Before the first read the
fields refuse input silently (no snackbar, the live bar greyed): a
trashed note must not take a keystroke in the frames before the read
says so, since the core would accept it.

The lock lands only through `_show`, so it follows the last answered
edit (the reconcile's in-flight and generation rules); nothing new
orders it. At the lock the fields lose focus (keyboard down), the
formatting strip and `#` picker close, and a field's composing region
is dropped. A value the platform reports after the lock is not sent,
and the field is written back to what the note holds.

On a live-to-trashed flip (never on first read) the screen says once:
"This note was moved to Trash." with Restore. A remote restore unlocks
silently; the keyboard stays down until a tap. Rejected: the parameter as an initial hint (two sources of one fact,
for the trash's bar one frame sooner); popping on a remote trash
(loses the person's place); a persistent banner (a new widget for a
transient fact; the snackbar is the existing idiom).

## Files to modify

```yaml
lib/notes/editor/open_note_editor.dart: the readings, gates, write-back
lib/notes/editor/note_editor_screen.dart: reads them; unfocus; sentence
lib/notes/editor/widgets/say_why_disabled.dart: the sentence
lib/notes/list/notes_list_screen.dart:247: the argument and comment go
test/notes/editor/*, test/notes/list/trash_view_test.dart:868:
  readOnly: true becomes a fixture note with trashedAt set
doc/architecture/editor.md:545 ("not derived"); a section and trap:
  the lock lands through the read. doc/slices/editor/editor.md:38,
  doc/architecture/notes-list.md:574
```

## Task checklist

- [ ] Phase 0: rebase (below); the gate once for a baseline. Phase 1:
      the load-bearing tests, each seen red.
- [ ] Phase 2: `OpenNoteEditor`: the readings, the gates, the write-back.
- [ ] Phase 3: the screen (fields, bar, sheet, pills, `Listener`,
      unfocus, sentence); the list call site; old tests moved; docs,
      trap; the gate.

## Load-bearing tests (widget tests over the fake core; each red first)

| claim | mutation a reviewer repeats |
| --- | --- |
| a `NoteChanged{Remote}` whose re-read carries `trashedAt` makes the fields read-only, drops the focus and puts Restore / Delete forever in the more sheet | derive *trashed* only at `open()` |
| that flip says "This note was moved to Trash." once; an editor opened on a trashed note says nothing | show it on every read that is trashed |
| a re-read clearing `trashedAt` makes the fields editable and the live sheet return | latch the lock once set |
| opened on a trashed note with no parameter: fields read-only on the first frame, before the read answers; the trash's sheet after it | make *accepts edits* true while `_note` is null |
| a keystroke in flight when the trash lands is answered and stays; the lock follows it | let `_raised` lock without waiting for `_inFlight` |
| a value reported after the lock sends nothing and the field shows the note's text | drop the write-back (the text stays); separately, send it |
| (list) a trash card's tap opens the editor locked | make *trashed* always false |

## Boundaries

- `mobile/lib/notes/editor/` and its tests; `notes_list_screen.dart`
  only to drop the argument. No core change, no regeneration.
- The reconcile's order (`_reconcileWhenReady`, the generation check,
  B070's region carry) is not changed; the lock rides it.
- Restore and Delete forever keep today's action: restore or delete,
  close, pop. No "Deleted X ago" (`F141`), no colour (`F143`); `frontend/`
  read-only.

## Rebase

- Onto `F139`: `Note.trashedAt` (generated, nullable), the `Note(`
  fixtures taking it, its reworded "opener's parameter" lines, which
  this replaces. Generated files are never merged by hand.
- `B070` merged: the lock lands mid-composition and drops the carried
  region. Not merged: the lock waits for the composition to close; say
  so in the result, do not remove the wait here.
- `F136`, `F116` edit the same screen and bar: take both sides.

## Definition of done

```sh
cd mobile && fvm dart format .        # nothing changed
cd mobile && fvm flutter analyze      # no issues
cd mobile && fvm flutter test         # all green
grep -rn "readOnly:" mobile/lib/notes/list                      # nothing
grep -nE "this\.readOnly|final bool readOnly" \
  mobile/lib/notes/editor/note_editor_screen.dart \
  mobile/lib/notes/editor/open_note_editor.dart  # nothing: neither takes one
grep -n "trashedAt" mobile/lib/notes/editor/open_note_editor.dart  # the readings
grep -rn "readOnly is a parameter\|opener's parameter" mobile/doc mobile/lib  # nothing
```

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | lock in place (old client did; Keep keeps a trashed note open read-only, unverified from memory) | pop to the list with "Moved to Trash on another device" |
| V2 | the parameter goes; locked silently until the first read | stays as the first-frame hint |
| V3 | one snackbar at the flip, "This note was moved to Trash." + Restore | silent, as the old client; or a persistent banner |
| V4 | a remote restore unlocks silently, keyboard down | a "Restored" sentence; raise the keyboard |
| V5 | Restore (sheet, snackbars) still restores and leaves | restore in place and keep editing |
| V6 | "Deleted X ago" left to `F141` | fold it in here |
| V7 | a keystroke sent before the lock stays in the trashed note | undo it at the lock |

## Risks

- A just-created note focuses the body after `open()` while the field is
  still read-only in the tree: the keyboard may not rise. Pin that it
  does (a test, if none does); fix it here, it is this task's regression.
- A sheet or dialog open at the flip keeps its entries; its actions go
  through the gates (Delete on a trashed note pops, harmless).
