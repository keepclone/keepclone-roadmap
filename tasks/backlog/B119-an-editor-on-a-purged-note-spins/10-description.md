# Stop an editor open on a note purged elsewhere asking for it forever, and point it at the copy

# Abstract

An editor left open on a note that another device deleted for good
never lets go of it. The pass that pulls the tombstone drops the
note's session and raises `NoteChanged`; the editor reads the note,
the core answers `NoSuchNote`, and the refusal path queues the same
read again, without end. The person sees a screen that refuses every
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
from the stored document. A keystroke typed after that point is
dispatched after the refresh has dropped the session and is answered
`NoteNotOpen`; the editor's `notOpen` reconcile sends `OpenNote`,
which answers `NoSuchNote`, and the loop above takes over. What was
typed in that window is in neither note.

## What the other references do

```yaml
frontend (the old client):
  lib/notes/domain/editor_session.dart _showNote (322-332): a null
    note is "purged under the open editor"; the last state is left on
    screen and nothing else happens - no loop, but no word either, and
    its comment's "the screen is about to close" is not backed by any
    code that closes it
  the copy was announced by the list's banner
    (NoteCopyNotice.restoredAfterDeletion), never from the editor
google_keep: per the review, Keep closes the editor and shows the
  list when the open note is deleted for good elsewhere (not checked
  on a device for this task; F140's step 9 found Keep locking in place
  and saying nothing for a note trashed elsewhere)
this_shell: F140 locks the editor with one sentence for a note trashed
  elsewhere, which the maintainer preferred to Keep's silence
```

## Open questions

- **What the screen does on `NoSuchNote`.** (a) lock in place with one
  sentence and a way to the copy, as `F140` does for a trashed note;
  (b) close to the list, as Keep does, and let the banner carry the
  copy; (c) lock and offer to open the copy in place of the note.
  The review's target is (a) or (c); Keep's is (b).
- **How the editor learns the copy's id.** The pass raises the
  `Notice` with `note_id` and `copy_id` beside the `NoteChanged`; the
  editor can match it, or the shell can ask the notices after the
  refusal. A first read refused for good (no pass involved) has no
  copy to offer.
- **Whether the queued keystrokes must reach the copy.** Options:
  the core applies an edit for a note dropped this pass to its copy;
  the pass's refresh keeps the session until the shell is told; or
  the loss is accepted and the sentence says what was kept. `B116`
  covers the other side of the same window (a push after the
  tombstone) and should be read before this is prepared.

# Goal

An editor whose note is no longer in the account stops asking for it,
says so in one sentence, and leads to the copy the core kept, when
there is one. Nothing typed into it is lost without a word.

# Acceptance Criteria

- A `NoSuchNote` from any read or open of the editor's note ends the
  reconcile: no further `note` or `openNote` call for that note, in a
  widget test whose fake refuses forever (the call count is asserted,
  and the test finishes).
- The editor then shows one sentence saying the note was deleted on
  another device, and refuses typing as it does now; its wording lives
  with the other copy sentences, by cause.
- Where the pass kept a copy, the screen offers the way to it that the
  preparation settles (open the copy, or back to the list whose banner
  names it), tested with the `Notice` the fake raises.
- A first read that answers `NoSuchNote` (no copy) shows the same
  sentence without the offer, and does not spin.
- What happens to keystrokes queued behind the pass that dropped the
  session is decided and tested: either they reach the copy, or the
  sentence says the last moments were not kept. A core test covers the
  window in `application_rows.rs`'s pattern.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean;
  where the core changes, `cargo clippy` and `cargo test` too.

# Evidence

- `B088`'s review, 2026-09-24: the loop reproduced with a fake (500
  refusals, 501 reads; refusing forever, 100% CPU)
- `F140`'s `50-result.md`, Follow-up: the first-read variant, unfiled
- `core/crates/keepclone-core/src/account/notes.rs:464-503`
- `core/crates/keepclone-core/src/application.rs:146-152, 276-301`
- `mobile/lib/notes/editor/open_note_editor.dart:212-230, 530-590,
  782-816`
- `frontend/lib/notes/domain/editor_session.dart:322-332`
- `ADR-0013` r4: an edit owed for a purged note comes back as a note of
  its own and the person is told
