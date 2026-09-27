# Keep what was typed when a keystroke is refused for an out-of-date view

# Abstract

When the core refuses a keystroke with `Failure::ViewOutOfDate` (or,
a moment earlier, `NoteNotOpen`), the editor asks for one read and
repaints the field from it. Every keystroke sent after the refused one
names the same stale view and is refused too, and the repaint draws the
note without any of them: everything typed between the first refusal
and the completed read disappears from the field. The shell holds no
record of which text was refused, so nothing can bring it back.

The core's refusal is right; the shell's repaint is what loses the text.
Where nothing moved the note under the burst, the shell can send it
again against the view the read handed over. Where something did (a fork
reset, or a pass while the note was closed), where the text goes is a
product question held for the maintainer (`30-plan.md`, "Held for the
maintainer").

# Context

## Which refusal, and when the core answers it (at b10bbe62)

```yaml
the refusal: Failure::ViewOutOfDate { note_id, view, held }
  core/crates/keepclone-core/src/application/editor.rs:
    215      Application::edit: `!log.holds(view)` -> view_out_of_date
    225      the same answer when rebase_operation refuses a line- or
             gap-indexed operation against a view that is not current
             (view_log.rs:319) - JoinWithPrevious, SetChecked, Drag...;
             no text is drawn ahead of those, so nothing typed is lost
    528-537  view_out_of_date
  holds(view) is false for a text operation only when the view is
    retired or pruned:
    retired: below Editors.floor (editor.rs:60-82, B155) - the note's
      log was dropped by
        a close and a reopen   close_note / open_note (the copy review's
                               late CloseNote, B155; B160 is its root)
        a Start                close_every_editor (a hot restart)
        a fork reset           forget_reset_views -> renew (B151)
    pruned: older than KEPT = 64 unseen changes (view_log.rs:41, T045:
      22+ passes with no read between them - unreachable in practice)
  NoteNotOpen: a keystroke sent while the session is closed (before the
    reconcile's OpenNote) is refused that way; the ones sent after the
    reopen name the old view and meet ViewOutOfDate. One burst.
```

**Why the core refuses rather than rebases.** The view log rebases an
offset through every change it recorded after the named view. A retired
or pruned view has no such record: a reset replaced the document (the
text the view counted is now the copy's), a pass that moved a closed
note wrote into no session and no log, and a pruned entry is gone. A
rebase across them would need the version each view was counted in,
which the log does not keep, and across a reset it would write the
keystroke into text the person never saw - `B151`'s anomaly.

## What the shell does with the typed text today

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  504-546   _bodyReported / 548-579 _titleReported / 1420-1446
            _acceptRow: `_shown` takes the field's text, the operations
            are sent against `_view`, nothing awaits
  650-665   _sendEdit: a refusal -> _actRefused, _afterFailure
  1083-1098 _afterRefusal: ViewOutOfDate and NoteNotOpen want one read
  810-857   _reconcileNow: runs with nothing in flight, discards a read
            the typing overtook (the generation), so it lands in the
            first gap between keystrokes
  882-947   _show / _showBody / _showRows: `_shown`, `_view` and the
            field take the note's text - the refused burst is gone
mobile/test/notes/editor/open_note_editor_test.dart:
  739-761   "a refused view is reconciled, and does not loop" pins the
            loss: "Oat milk!" typed, refused, the field reads "Oat milk"
```

The old client never took text from under typing: a version arriving
mid-edit was held (ADR-0030), and a failed write was logged at severe
and said nothing. Keep never takes back a character a person typed.

## Placement

v2.1, as filed. After `B151` and `B155` every retirement with typing in
flight reaches this loss instead of misplacing the keystrokes, which is
the lesser harm; it stays rare (a fork under a live editor, or the copy
review's late close) and bounded to one burst.

## Neighbours

- `B156`: an `Internal` refusal of a write (the core would not store
  it). Not this task's refusal; its path stays as it is here.
- `B160`: keeps the editor's session through the review's late close,
  which removes the most reachable unmoved case at its root. This task
  still covers a `Start`, a close by any future path (`B157`) and the
  reset.
- `T044`: line-indexed operations refused on any unseen change.
- `B084` (in progress) holds the message slot; this task needs none.

# Goal

A keystroke refused for an out-of-date view does not take what the
person typed out of the note: where the note did not move under the
burst, it is in the note and the field after the read; where it moved,
it ends up where the maintainer's answer to the held question says, and
the person is not left without it silently.

# Acceptance Criteria

- An editor test with the fake core refusing a burst of keystrokes with
  `ViewOutOfDate` until a read that answers the same text at a new view:
  after the read the burst's characters are in the note and in the
  field, and no frame drew the field without them. Red at b10bbe62.
- The same for a burst that begins with `NoteNotOpen` (the session
  closed under the editor, reopened with the note unmoved), for the
  title, and for a checklist row.
- A burst refused part-way: nothing the core took is sent a second
  time.
- A refusal of any other kind (`Internal`, `OffsetOutOfRange`, a
  button's line-indexed `ViewOutOfDate`) is read and repainted as
  today; no refusal makes the editor send without end.
- A burst whose note moved under it (a fork reset; a pass while it was
  closed) follows the maintainer's answer in `30-plan.md`, and a test
  pins it.
- `mobile/doc/architecture/editor.md` says what a refused keystroke
  leads to, and no sentence on it says a view refusal is never followed
  by a send.
- The mobile gate in `mobile/CLAUDE.md` is clean; nothing under
  `core/`, `mobile/packages/` or `mobile/lib/core/` changes.

# Evidence

- `core/crates/keepclone-core/src/application/editor.rs:60-82, 206-232,
  425-442, 528-537` (at b10bbe62)
- `core/crates/keepclone-core/src/application/view_log.rs:22-41,
  104-111, 268-320`
- `mobile/lib/notes/editor/open_note_editor.dart:504-579, 650-665,
  810-947, 1083-1098, 1420-1446`
- `mobile/test/notes/editor/open_note_editor_test.dart:739-761`
- `B151`'s and `B155`'s results (the loss named as what remains);
  `T045`'s description ("the repaint drops all of them")
- `core/doc/architecture/application-api.md`, "An offset is counted in
  the view the operation names"; `mobile/doc/architecture/editor.md`,
  "An operation names the view it was computed against"
- Found in `T045`'s and `B050`'s preparation, 2026-09-26; prepared
  2026-09-27
