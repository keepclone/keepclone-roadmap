# Stop an editor re-reading its note without end on any refusal a read cannot cure

# Abstract

When the editor's own read of its note is refused, it asks for the
note again, straight away, and keeps asking for as long as the answer
is a refusal. `B119` stops that for a note deleted for good. Every
other refusal that a second read cannot answer — the core failing
internally, the account closed under the open editor — still loops
without a bound, and so does a caret hold the core refuses while the
read answers: the core's thread and the Dart isolate at full CPU while
the screen is open, saying nothing.

# Context

Found during `B119`'s preparation and execution, 2026-09-25 (its
result's "unbounded_reread_on_other_refusals"; raised at preparation
and deliberately not folded in).

## The loops, at 26eabe0

```yaml
the read (open_note_editor.dart):
  252-269 open(), 641-689 _reconcileNow, 1394-1416 refresh(): a refused
    OpenNote or Note goes to _afterRefusal (909-931), whose `_ =>` arm
    (927) wants another read; the reconcile's finally (679-688) asks at
    once. Nothing changes between one ask and the next
the hold (open_note_editor.dart):
  594-607 _holdCaret: a refused HoldCaret goes the same way through
    _afterFailure (900-907). The read answers, _show (714-738) draws and
    holds the caret again (771, 799), the hold is refused again: a loop
    through a read that succeeds
```

`ViewOutOfDate`'s comment (922-925) says why it cannot loop — the read
hands over the view the next operation names. That holds for a refusal
of an *act*; for a refusal of the read itself, or of a hold the read's
own draw sends, nothing changes between one ask and the next.

## Probed, 2026-09-25

A fake refusing 500 times, one `NoteChanged`, 3000 microtask turns:

```yaml
Note refused Internal:          501 reads, acceptsEdits true
Note refused NoAccount:         501 reads
Note refused AccountNotOpen:    501 reads
Note refused SignedOut:         501 reads
first read (open) refused Internal: 501 reads, no "could not be opened"
HoldCaret refused Internal, Note answering:          501 reads
HoldCaret refused OffsetOutOfRange, Note answering:  501 reads
```

## Which refusals the core gives the editor

`SignedOut` is never answered to an editor command: the editor's
commands touch no server. After any sign-out — the person's own, or
the server's drop — the session's phase gate answers **`NoAccount`**
to every command (`core/.../application/session.rs:118-120, 153-186`),
and a session holding no database answers `Internal`. The full
classification is in `30-plan.md`.

## Why before F117

A limit the shipped app would have, which the project treats as a bug
in the transition rather than a follow-up.

## Decided (defaults; the plan's veto table)

- **Stop, lock, say — no bound, no backoff.** A refusal of the editor's
  own read that no read cures stops the asking, locks the editor in
  place (`acceptsEdits` false), and says why in one sentence; back is
  the way out. Before the first read it is the screen's existing "This
  note could not be opened." with Try again — the person's own retry.
  No timer (escalation is `U015`'s).
- **Classified by which ask was refused, not only by the failure.** A
  refused *act* still asks one read, whatever the failure: the field is
  showing something the note does not have, and the read decides. A
  refused *read* ends the asking for anything but `NoteNotOpen` (one
  reopen) and `NoSuchNote` (`B119`). A refused *hold* asks a read only
  for what a read cures. So a failure the core adds later is bounded by
  construction.
- **An account gone is locked, not closed.** In-app sign-out already
  pops every route (`F131`); a server's drop leaving the editor over
  the connect screen is `B069`'s option (c).

# Goal

No refusal makes the editor ask for its note without a bound; after a
refusal a read cannot cure, the editor stops asking, and the person
is told why rather than left at a screen that silently refuses typing.

# Acceptance Criteria

- Widget tests over the fake core, each failing on a count and not by
  hanging: a `Note` read refused `Internal`, and one refused
  `NoAccount`, forever, cost a bounded number of reads (at most one
  after the refusal that started it), from a remote change, a refused
  keystroke, a first read and a repaint; a reopen whose read answers
  `NoteNotOpen` again costs one reopen, not a loop; a `HoldCaret`
  refused `Internal` forever while the read answers costs one read.
- After such a refusal the editor takes no edit and the screen says
  the sentence — once when it locks, again on a tap on the locked
  note or a greyed control — with "What you typed last could not be
  kept." when an act was refused; before the first read it shows "This
  note could not be opened." with Try again.
- `ViewOutOfDate` and `NoteNotOpen` refusals of an edit still reconcile
  and the editor edits on; `NoSuchNote` still closes the screen
  (`B119`); `NoteInTrash` still locks with the trash's sentence
  (`F140`) — their existing tests pass unchanged.
- `mobile/doc/architecture/editor.md` says which refusals end the
  asking and why, and no longer says nothing else in the failure set
  is treated as a defect.
- The mobile gate is clean.

# Evidence

- Source: `B119`'s preparation and execution, 2026-09-25 (its
  `50-result.md`, Findings to file).
- `mobile/lib/notes/editor/open_note_editor.dart:252-269, 594-607,
  641-689, 900-931, 1394-1416` (at 26eabe0)
- The probe above, run 2026-09-25 at 26eabe0 (a scratch test, removed)
- `core/crates/keepclone-core/src/application/session.rs:118-120,
  153-186, 370-384, 504-508`; `application/editor.rs:798-853`;
  `application.rs:796-812`
