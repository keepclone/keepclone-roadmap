# Stop Restore on a trashed note doing nothing when the app's core has stopped

# Abstract

When a note from the Trash is open and the app's core (the part that
stores the notes) stops answering, a tap on the note says "Notes in
Trash cannot be edited." and offers Restore. Pressing Restore sends
nothing and shows nothing: the note stays in the Trash and the person
is not told. The message also hides the real reason the note cannot be
edited.

# Context

Found in `B153`'s execution (its `50-result.md`, Follow-up, first
item), outside its boundaries (button acts).

Terms: the editor *locks* when the core does not answer one of its
asks (B153 calls this "trouble"), or refuses a read or a write. A
locked editor keeps the fields on screen and takes no edit.

```yaml
at 99862a2d, mobile/lib/notes/editor/:
  note_editor_screen.dart:380-381 _sayWhyLocked:
    a tap on a locked note: trashed ? _sayItCannotBeEdited
                                    : _sayItCannotBeRead
  note_editor_screen.dart:250-255:
    _sayItCannotBeEdited -> sayItCannotBeEdited(restore: _restoreHere)
    _restoreHere() => unawaited(_editor.restore())   # answer ignored
  widgets/say_why_disabled.dart:47-60 sayItCannotBeEdited:
    SnackBar "Notes in Trash cannot be edited." + action "Restore"
  open_note_editor.dart:1887-1891 restore(): _changed(core.restore)
  open_note_editor.dart:2150 _changed: `if (unreadable) return
    _readRefusal;` — a locked note sends nothing; for a stopped core
    _readRefusal is null, so the caller hears nothing either
on B153's branch (8e9c0705, in review):
  restore() answers taken / refused / notAnswered (WayOutAnswer)
  the More sheet's Restore leaves and says "The app could not reach
    its own core, so the note was not restored." over the screen beneath
  _restoreHere (note_editor_screen.dart:250) still ignores the answer
```

So, for the person:

```text
1. open a note from the Trash         -> read-only, as designed
2. the core stops (rare; not on demand)
3. tap the note                       -> "Notes in Trash cannot be
                                          edited."  [Restore]
4. press Restore                      -> nothing; the note stays in
                                          the Trash, nothing is said
```

The same `_restoreHere` serves "This note was moved to Trash."
(`note_editor_screen.dart:272`, a trash made on another device): its
Restore, pressed after a lock lands, does the same.

Every lock cause stops the send (`unreadable` covers a read refusal, a
write refusal and trouble), so on any locked trashed note the offered
Restore can never be sent. And the tap's sentence is the Trash one
for every lock cause, so it never names the lock.

Nothing is deleted by this: the note stays in the Trash, where the
seven-day emptying (`B183`) applies as to any trashed note. Google
Keep's app has no separate core that can stop, so it has no matching
state; the rule here is the app's own, which `B153` applied to every
way out: an act not done says so.

Neighbour: `B153`'s plan, Risks, and its result, Follow-up, second
item: the More sheet's Restore on a trashed note locked by a refusal
(not trouble) is not sent and the editor leaves silently.

# Open questions

- Whether a locked trashed note offers Restore at all. Default: no —
  the tap says the lock's sentence (for a stopped core: "The app could
  not reach its own core, so this note cannot be edited."), since a
  Restore there can never be sent. Alternative: keep the offer, and a
  Restore not done says `B153`'s "... so the note was not restored."
- Whether the More sheet's Restore under a refusal lock (the neighbour
  above) is taken in here; it is the same send stopped by the same
  check.

# Goal

On a trashed note whose editor is locked, no Restore is offered that
cannot be sent, and any Restore pressed that was not done says so.

# Acceptance Criteria

- A tap on a trashed note locked because the core stopped says why the
  note cannot be edited, naming the core, not only the Trash.
- A snackbar Restore (from the tap, or from "This note was moved to
  Trash.") pressed on a locked note either is not offered or says the
  note was not restored; it never does nothing silently.
- Widget tests over a fake core that throws `CoreUnavailable(stopped)`
  drive both snackbars' Restore and fail at `99862a2d`.
- An unlocked trashed note keeps today's "Notes in Trash cannot be
  edited." with a Restore that restores and stays open.

# Evidence

- `B153`'s `50-result.md`, Follow-up (both items), and `30-plan.md`,
  Risks.
- `mobile/lib/notes/editor/note_editor_screen.dart:250-255, 272,
  380-381`, `widgets/say_why_disabled.dart:47-60`,
  `open_note_editor.dart:1887-1891, 2141-2160` at `99862a2d`.
- `restore()` and `_restoreHere` at `8e9c0705` (`B153`'s branch).

## Placement

None for now: after v2.1. It loses no data (the note stays in the
Trash) and needs a core that stopped while a trashed note is open.
It depends on `B153`, whose answer from `restore()` it reads.
