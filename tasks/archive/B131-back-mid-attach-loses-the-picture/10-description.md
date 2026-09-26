# Say an attach refused after back left the note over the screen underneath

# Abstract

A person picks a picture and presses back before the picture is on the
note. The `AttachPicture` was sent, but the editor's screen is gone by
the time its answer arrives. If the core refuses it, the sentence that
would say so is dropped, because it is said only while the screen is
mounted. The picture is not on the note and nothing says so.

When this task was filed it was mostly about a race: `CloseNote`
overtaking the attach. `B130` closed that race (see "After B130"). What
remains is the refusal that nobody hears.

# Context

Found during `B120`'s preparation and execution, 2026-09-25. `B120`
(landed at f39b230) closed the same race for a new note with no words,
where losing the picture also discarded the note; it did so by waiting
for picture operations before reading the note. Every other note still
closes without waiting.

## After B130 (2026-09-25, landed before 26eabe0)

`B130`'s queue in `BridgeCoreClient` hands the core one command at a
time. The next command goes only once the previous one has answered
(`mobile/lib/core/bridge_core_client.dart:88-99`). The attach is an
`Edit` sent by `_picture` (`open_note_editor.dart:1489-1520` at
26eabe0) before back sends `CloseNote` (`leave`, `:284-301`;
`_closeSession`, `:348-355`). So `CloseNote` reaches the core only
after the attach has been answered, and the attach can no longer be
refused `NoteNotOpen` because the close overtook it. `B130`'s result
says so under Findings ("B131's race half (CloseNote overtaking
AttachPicture) is now closed by the client's order").

What `B130` does not change is the refusal half. The attach can still
be refused for its own reasons after the screen has gone: the note was
trashed or purged by a pass while the pick was out, or the picture is
refused by its size or the account's room. That refusal is still
returned to `addPictures`, and `note_pictures.dart:165` still drops
the sentence when `context.mounted` is false.

## The path, at f39b230 (as filed)

```yaml
mobile/lib/notes/editor/note_pictures.dart:
  125-166 addPictures: awaits attachPictures(...), which awaits each
    editor.attachPicture in turn
  165 if (refusal != null && context.mounted) _say(context, refusal);
    — unmounted after back, so nothing is said
mobile/lib/notes/editor/open_note_editor.dart:
  259-275 leave(): `if (!justCreated || !_holdsNoWords)` closes the
    session at once, without awaiting _picturesInFlight
  321-328 _closeSession sends CloseNote
  1418-1449 _picture: sends the Edit; a NoteNotOpen refusal is not
    _wroteNothing (1451-1456), so it falls to _afterRefusal and the
    Failure is returned to attachPictures
mobile/lib/notes/pictures/attach_pictures.dart:
  60-65 refusalFor: NoteNotOpen -> couldNotAttach, a sentence that is
    then dropped by the unmounted check above
```

The race half rested on two dispatches not being ordered
(`F149`'s trap, `mobile/doc/architecture/notes-list.md:685-709`, and
`B120`'s section, `mobile/doc/architecture/editor.md:400-405`). `B130`
made them ordered in the shell.

## What is lost

The picture's bytes live only in the pick's memory. A gallery pick is
still in the gallery; a photo taken from the camera is not saved
anywhere else, so it is gone. `ADR-0034` treats a picture as content,
and a note losing content without a word is what `B120` was about.

## Open questions

- **Fold into `B132`?** `B132` is the same moment for the pictures of
  a pick that were not yet sent, and it already asks what the screen
  underneath should say. With the race gone, the two differ only in
  whether the attach was sent. One sentence over the screen
  underneath, counting both, may be the whole answer. The lead
  decides whether this task stays or folds into `B132`.
- Where is it said: over the screen underneath, as `B119` says a
  purged note?
- What Google Keep does on back mid-upload is not verified.

# Goal

An attach that was sent before the person left the note, and that the
core then refuses, is said over the screen underneath. It is not
dropped.

# Acceptance Criteria

- Back pressed while an attach is out, on a note with words, and the
  attach then refused (a trashed note, a picture over the limit): the
  refusal is said over the screen the person is on. A widget test over
  a fake that answers in send order, as the real client does, proves
  it and fails at 26eabe0.
- An attach that is answered after the leave, and not refused, is on
  the note, and nothing is said. A test pins that `B130`'s order is
  what keeps it.
- The mobile gate is clean.

# Evidence

- Source: `B120`'s preparation and execution, 2026-09-25.
- Re-scoped from `B130`'s execution and review, 2026-09-25
  (`50-result.md`, Findings): the race half is closed by the client's
  order.
- `mobile/lib/core/bridge_core_client.dart:88-99` (at 26eabe0)
- `mobile/lib/notes/editor/open_note_editor.dart:284-301, 348-355,
  1489-1520` (at 26eabe0)
- `mobile/lib/notes/editor/note_pictures.dart:125-166`
- `mobile/lib/notes/pictures/attach_pictures.dart:34-65`
- `mobile/lib/notes/editor/note_editor_screen.dart:142, 193`
- `mobile/doc/architecture/editor.md:400-405`,
  `mobile/doc/architecture/notes-list.md:685-709`
- `ADR-0034`: a picture is content

## Folded into B132 (2026-09-26)

B132 holds the way out until a pick has answered and says every refusal
through a messenger taken before the pick, so an attach sent before back
and refused afterwards is always said. Both acceptance criteria here
became B132 tests; nothing remains for this task.
