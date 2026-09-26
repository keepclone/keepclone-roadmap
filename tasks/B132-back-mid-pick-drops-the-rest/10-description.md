# Say what became of the pictures of a pick that back left unattached

# Abstract

A person picks five pictures from the gallery and presses back before
they are all on the note. The pictures of a pick are attached one after
another; the ones not yet sent reach an editor that has closed, which
throws. Each is logged as a severe fault and none of them is on the
note, and the person is told nothing, because the sentence is said on a
screen that has gone.

Decided (defaults, open to veto): **back waits for the pick.** The
pictures the person chose all go on the note, the route pops once the
last has answered, and a bar under the app bar shows while a pick is
being brought in. What a pick could not attach is said over whatever
screen the person is on by then.

# Context

Found during `B120`'s preparation and execution, 2026-09-25. Re-read at
e185e52 (2026-09-26); the lines below are at that commit.

## The path

```yaml
mobile/lib/notes/pictures/picking/device_picture_picker.dart:
  34-41 pickFromGallery: pickMultiImage (image_picker resizes every
    picture natively before it answers), then reads and measures each;
    the whole pick is one List, returned only once every picture is
    decoded
mobile/lib/notes/editor/note_pictures.dart:
  125-166 addPictures: awaits the picker, then
    attachPictures(pictures, editor.attachPicture)
  165 the sentence is said only if context.mounted
mobile/lib/notes/pictures/attach_pictures.dart:
  34-44 attachPictures: one picture after another, each awaited
  46-58 _attachOne: `on Object` -> _logger.severe('could not attach a
    picture', ...) and PictureRefusal.couldNotAttach
mobile/lib/notes/editor/open_note_editor.dart:
  305-322 leave(): a note with words, or one not made here, closes at
    once (_closeSession sets _closed, sends CloseNote); a new note with
    no words sets _closed and waits for _picturesInFlight (355-356),
    the one picture operation out, then reads and closes
  1586-1588 attachPicture's doc: throws StateError on a note left
    "while the picker was open"
  1614-1616 _picture: `if (!acceptsEdits || _closed) throw
    StateError('the note takes no edits')`
mobile/lib/notes/editor/note_editor_screen.dart:
  199-214 _leave awaits editor.leave(), then pops
  471-476 PopScope(canPop: false) -> _leave
```

Two windows reach the throw, not one:

- **Between the picker closing and `pickFromGallery` answering.** The
  system picker is gone, the editor is on screen and idle, and
  `image_picker` is still resizing and re-encoding each picture. Back
  here leaves with nothing registered anywhere; when the list arrives
  every picture is thrown at a closed editor.
- **Between two attaches.** `leave()` waits for at most the one picture
  in flight (and only for a wordless new note); the next `_picture`
  call finds `_closed` and throws.

Back while the system picker itself is up goes to the picker, which
cancels with nothing attached, as in Keep.

`B131` is the neighbouring case: a picture already *sent* when back is
pressed, whose refusal is dropped by the same `context.mounted` check.
`B130` closed its race half (CloseNote can no longer overtake the
attach); the unheard refusal is what is left of it.

## What the references do

```yaml
Keep: back during the system picker cancels the pick, nothing
  attached; a pick that returned is attached in full before the
  editor is left (as reported by the lead; not re-verified here)
old client (frontend/, frozen):
  note_editor_screen.dart _attachPictures: session.settleBehind(the
    whole pick); editor_session.dart _settle waits for every tracked
    write before endSession(discardIfEmpty); the screen pops at once
    and the pick finishes behind it, into the local database
  a refusal after the pop was dropped (`if (!mounted) return`)
```

## Decided (defaults, open to veto)

- **Back waits for the pick** and pops once its last picture has
  answered. *Alternative:* pop at once and let the pick finish behind
  the list, as the old client did.
- **A bar under the app bar shows while a pick is being brought in**,
  from the ask to the last answer, so neither the resize nor a held
  back reads as a frozen screen. *Alternative:* no hint; the route
  simply holds.
- **What a pick could not attach is said over the screen the person is
  on**, the editor or the one underneath, through the messenger taken
  before the pick. *Alternative:* say it only while the editor is
  mounted, as today.
- **Pictures the note stopped taking are not said and not logged
  severe**: the note was trashed, deleted or found gone while the pick
  was out, and that is said by its own sentence, which a picture
  sentence would replace. *Alternative:* count them as "could not be
  attached" and say it over the note's own sentence.
- **A new note with no words is read after the whole pick**, so
  `B120`/`B121`'s discard sees every picture of it: kept if any went
  on, discarded only if none did.
- **A pick is not started once the way out has begun**; nothing is
  said (the person has already left).
- **The severe log goes**: a picture the editor did not take is an
  expected outcome with its own type, not a thrown `StateError`.

# Goal

Leaving part-way through a pick puts every picture the person chose on
the note, or says which did not go on, and nothing expected is logged
as severe.

# Acceptance Criteria

- Three pictures picked, the first attach held, back: the route stays
  until all three have answered, then pops; the note holds three
  pictures, `CloseNote` follows the third attach, and nothing is said.
  The same with back pressed while the picker has not yet answered.
  Widget tests prove both and fail at e185e52.
- A picture of that pick refused (too large) after back is said over
  the screen underneath once the route has popped.
- A new note with no words, three picked, back mid-pick: kept with its
  three pictures and no "Empty note discarded"; with all three refused,
  discarded and said so.
- The bar shows while a pick is out and is gone once it has answered.
- No picture of a pick is refused because the editor was leaving, and
  a picture the note stopped taking (trashed while the pick was out) is
  neither said nor logged severe.
- `mobile/doc/architecture/editor.md` states the rule beside `B120`'s
  section on the way out, and `pictures.md` the loop's new outcome.
- The mobile gate is clean.

# Evidence

- Source: `B120`'s preparation and execution, 2026-09-25; re-read at
  e185e52 during preparation, 2026-09-26.
- The lines under "The path" above.
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`
  `_attachPictures`, `frontend/lib/notes/domain/editor_session.dart`
  `settleBehind`, `_settle`.
- `B131`: the same moment for a picture already sent.

## Folded from B131 (2026-09-26)

B131 ("say an attach refused after back left the note over the screen
underneath") is cancelled into this task: its two acceptance criteria are
this task's tests, since the held way out and the messenger taken before
the pick cover the picture already sent when back lands.
