# Stop an editor open on a note purged elsewhere asking for it forever, and point it at the copy

# Abstract

An editor left open on a note that another device deleted for good
never lets go of it. The pass that pulls the tombstone drops the
note's session and raises `NoteChanged`; the editor reads the note,
the core answers `NoteNotOpen`, the editor reopens it, `OpenNote`
answers `NoSuchNote`, and the refusal path queues the same read again,
without end. The person sees a screen that refuses every
keystroke, says nothing, and never points at the copy `B088` kept of
what they had written. Keystrokes queued behind that pass are refused
too, so the copy holds the text only up to the pull.

# Context

Found in `B088`'s review (2026-09-24, medium). It predates `B088`:
`F140`'s result already listed "a first read refused for good
(`NoSuchNote`) loops the reconcile with no yield (a probe hung)" as a
follow-up, and no task was filed for it. This is that task, widened to
the purge case `B088` made reachable in normal use.

## The loop, at 1e2fb38

```yaml
core:
  account/notes.rs refresh_open_note (464-491):
    engine.read_note(id) is None -> open_notes.remove(id),
    changed_open_notes.insert(id); take_changed_open_notes documents
    "A note the pass deleted is in here and then answers NoSuchNote
    to a read: one report that it moved, one refusal"
  application.rs pass (276-301): the NoteChanged goes out with the
    pass's events, and the Notice { note_id, copy_id, cause:
    DeletedElsewhere } with it (raise_notices)
mobile/lib/notes/editor/open_note_editor.dart:
  _raised (782-793): NoteChanged -> _wants(remote), _reconcileWhenReady
  _reconcileNow (536-590): _core.note(noteId) throws CoreRefused
    -> _afterRefusal; the finally calls _reconcileWhenReady again
  _afterRefusal (804-816): every failure but NoteNotOpen and
    ViewOutOfDate falls to ReconcileReason.refused, so NoSuchNote
    queues another read; nothing ever clears it
  open (212-230): the same path for a first read refused for good
```

A fake core refusing the read 500 times gave 501 reads in one
`pumpAndSettle`; refusing forever pinned `flutter_tester` at 100% CPU.
On a phone that is the core's actor thread and the Dart isolate
spinning, for as long as the screen is open.

## The keystrokes after the pull

`Application::dispatch` (`application.rs:146`) takes `&mut self` and
`pass` holds it across `sync_pass().await`: every command the shell
sends while a pass runs waits behind it. The tombstone's copy is taken
inside the pull (`keepclone-sync` `fork::deleted_elsewhere`, `B088`),
from the stored document, and every keystroke the core took before
the pass began is in it (`edit_note` writes the note each time,
`account/notes.rs:374`). A keystroke sent **after the pass was
dispatched** — not only after its pull — waits behind it, reaches the
core after the refresh has dropped the session, and is answered
`NoteNotOpen`; the editor's `notOpen` reconcile sends `OpenNote`,
which answers `NoSuchNote`, and the loop above takes over. What was
typed in that window, one pass long, is in neither note. A note this
device owed nothing on gets no copy and no notice at all
(`ADR-0013` r4 keeps an *owed* edit), so what was typed in that
window is the only text at stake there.

## What the other references do

```yaml
frontend (the old client):
  lib/notes/domain/editor_session.dart _showNote (322-332): a null
    note is "purged under the open editor"; the last state is left on
    screen and nothing else happens - no loop, but no word either, and
    its comment's "the screen is about to close" is not backed by any
    code that closes it
  the copy was announced by the list's banner
    (notes_list_screen.dart:144-152, "N notes you edited were deleted
    on another device. Restored as new notes."), never from the editor
  a sentence about the note outlived the editor's pop and landed over
    the list (note_editor_screen.dart:700-719, the trash's snackbar)
  keystrokes after the purge went to recordTransaction, which stores
    a document by id whatever the row (note_service.dart:1502-1517);
    what became of them is not established by reading, and nothing
    here relies on it
google_keep: unverified. The review says Keep closes the editor and
  shows the list when the open note is deleted for good elsewhere; not
  checked on a device (F140's step 9 found Keep locking in place and
  saying nothing for a note trashed elsewhere)
this_shell: F140 locks the editor with one sentence for a note trashed
  elsewhere, which the maintainer preferred to Keep's silence; a
  trashed note is still there to restore, a purged one is not
```

## Settled in preparation (defaults, confirmed at `ready`)

```yaml
the_screen: closes (option b, Keep's as reported). On NoSuchNote
  naming its note, from any read or open, the editor stops asking,
  closes its route and every route above it, and a snackbar over what
  is underneath says the note was deleted. Where the pass kept a copy
  the list's banner (B088's notice, raised by SyncRunning on
  NoticeRaised) already names it and leads to its review; the editor
  learns no copy id and reaches nothing of sync
the_copy_id: not needed by the editor; the banner holds it
the_keystrokes_in_the_window: not rescued. What the core took before
  the pass is in the copy; an edit the core refused since the note was
  last drawn is said in the snackbar's second clause, and only then
the_core: no source change and no message change. NoteChanged then
  NoSuchNote is the documented report (take_changed_open_notes, "one
  report that it moved, one refusal, and no second kind of event");
  one core test pins it
b116: changes nothing here. It adds a same-pass pull after a refused
  push, which reaches an open editor exactly as any tombstone-bearing
  pull does (B116 30-plan.md "The editor is B119's"; its gate diffs
  mobile/ empty)
```

# Goal

An editor whose note is no longer in the account stops asking for it,
closes, and says so in one sentence over the screen underneath; where
the core kept a copy, the list's banner leads to it. Nothing typed
into it is lost without a word.

# Acceptance Criteria

- A `NoSuchNote` naming the editor's note, from any read or open,
  ends the reconcile: after it, no further `Note`, `OpenNote` or
  `Edit` for that note is sent, only the one `CloseNote` every exit
  sends. Asserted as a bounded count in a widget test over the fake
  core, which fails on the count rather than hanging when the bound
  is broken.
- The editor's route closes, with any sheet or dialog open over it,
  and the screen underneath shows "This note was deleted forever."
  The words live beside the editor's other snackbar sentences
  (`widgets/say_why_disabled.dart`); the editor reaches nothing of
  `sync`.
- With the pass's `NoticeRaised` (`DeletedElsewhere`) on the fake, the
  list the editor closes onto shows the copy's banner, which leads to
  the review — tested over `SyncRunning` and `SyncBanners` with the
  editor pushed above them.
- A first read that answers `NoSuchNote` closes the editor with the
  same sentence and does not spin.
- An `Edit` other than `CaretMoved` that the core refused since the
  note was last drawn adds "What you typed last could not be kept." to
  the sentence, and only then: tested both ways.
- Closing a note that is gone reports no discard ("Empty note
  discarded" is not said, no `Trash` is sent), even for a note this
  screen made.
- A core test in `application_rows.rs`'s pattern pins what the shell
  reads: a pass that purges an open note raises `NoteChanged` for it,
  and afterwards `Note` and `Edit` answer `NoteNotOpen`, and `OpenNote`
  answers `NoSuchNote`.
- The mobile gate and the core gate in the plan are clean.

# Evidence

- `B088`'s review, 2026-09-24: the loop reproduced with a fake (500
  refusals, 501 reads; refusing forever, 100% CPU)
- `F140`'s `50-result.md`, Follow-up: the first-read variant, unfiled
- `core/crates/keepclone-core/src/account/notes.rs:464-503`
- `core/crates/keepclone-core/src/application.rs:146-152, 276-301`
- `mobile/lib/notes/editor/open_note_editor.dart:212-230, 530-590,
  782-816`
- `frontend/lib/notes/domain/editor_session.dart:322-331`,
  `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:700-719`
- `mobile/doc/slices/editor/editor.md:80-88`: the editor reaches
  nothing of `sync`
- `core/crates/keepclone-core/src/application/editor.rs:86-92`:
  `CloseNote` drops the note's view log and anchors, gone or not
- `ADR-0013` r4: an edit owed for a purged note comes back as a note of
  its own and the person is told
