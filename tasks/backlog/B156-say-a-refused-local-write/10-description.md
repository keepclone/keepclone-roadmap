# Say it when the core refuses to store what was typed, instead of showing text the note does not hold

# Abstract

`B050` made the core refuse a local edit whose import would wait on
history the stored row lacks, rather than store the row without it. The
refusal reaches the editor as `Failure::Internal`. The editor treats it
as any refused act: it reads the note again and goes on taking
keystrokes. The open session still holds what was typed, so the read
shows it and the field keeps it, but the row does not; closing the note
drops the session and the text with it. Nothing in the editor says so.
The only loud signal is elsewhere: every pass after it ends `Refused`.

# Context

## The path, at ebeff18

```yaml
core/crates/keepclone-sync/src/engine.rs:
  1160-1205  merge_edit: `imported.pending` -> DocumentError::Refused
             ("the edit waits on history the stored row lacks"); the
             caller's transaction rolls back
mobile/lib/notes/editor/open_note_editor.dart:
  1028-1035  _afterFailure: a CoreRefused goes to _afterRefusal
  1042-1057  _afterRefusal: any failure but NoSuchNote -> one read
             (ReconcileReason.refused); no lock
  B133's lock: a refusal no READ cures locks the editor in place
  B142 (ready, executing now): a failure that is not a refusal
             (CoreUnavailable, CoreAnsweredOtherwise) locks it too
```

So after `B142` the editor locks on a core that does not answer and on
a read no retry cures, and not on a write the core will never take.
A refused write re-read into a field that shows it is the worst of the
three: it looks kept.

## When it is reached

`B050`'s argument is that a local edit's import cannot wait, because
every edited document descends from the row it is merged into; the one
known breach is a session still holding pre-reset history after a fork
reset, which `B157` names (a failed refresh leaves the old session open
until one succeeds). Anything else that reaches it is a defect the
refusal makes loud. Rare, but when it happens every keystroke of the
session is lost at close.

Keep has no counterpart: its local write does not fail. The old client
logged a failed local write at severe and said nothing
(`B142`'s context, `frontend/lib/notes/domain/editor_session.dart`).

## Placement: v2.1

Reached through a failure the core is built to exclude, with `B157`
(v2.1) the one known path; the loss is real but bounded to one session
at a rare fork.

## Open questions

- Should an uncurable write refusal lock the editor like `B133`'s
  uncurable read and `B142`'s non-refusal failures (one mechanism, a
  sentence, back is the way out), or is a sentence without the lock
  enough?
- Should the core name this refusal (a failure of its own rather than
  `Internal`), so the shell can tell "the core would not store this"
  from a read that failed? That would add a core half.
- What happens to the session's unstored text: kept as a copy, or said
  to be lost?

# Goal

When the core will not store what the person typed, the editor stops
showing it as kept and says so, and does not take further keystrokes
the core will refuse the same way.

# Acceptance Criteria

- A widget test with the fake core refusing an `Edit` the way a refused
  local import does: after it the editor is locked (or says it, per the
  answer above), no further edit is sent, and the sentence is on
  screen. Red at ebeff18.
- An ordinary refusal a read cures (a `ViewOutOfDate`) still reads and
  goes on, unlocked.
- `mobile/doc/architecture/editor.md`'s lock section names this cause
  beside `B133`'s and `B142`'s.
- The mobile gate in `mobile/CLAUDE.md` is clean (and the core's, if
  the refusal gets a name of its own).

# Evidence

- `core/crates/keepclone-sync/src/engine.rs:1160-1205` (at ebeff18)
- `mobile/lib/notes/editor/open_note_editor.dart:1028-1057`
- `B050`'s result and review; `B133`'s lock; `B142`'s description
- Found in `B050`'s review, 2026-09-26
