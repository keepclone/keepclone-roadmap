# Say a refused colour change where the person can see it

# Abstract

The colour sheet applies each tap at once and stays open. When a colour
change is refused, for example because the note was deleted or trashed
on another device meanwhile, the message saying so is drawn under the
open sheet, so the person does not see why the colour did not take.

# Context

Found in `F129`'s preparation ("probably hidden under the modal
sheet"); checked in the code on 2026-09-23 at `cfd1ad4`:

```yaml
mobile/lib/notes/list/widgets/note_colour_sheet.dart:19-27:
  showModalBottomSheet; the sheet stays open and reports every tap
mobile/lib/notes/list/notes_list_screen.dart:412-421:
  _colourSelection runs each tap through _run(..., done: 'coloured')
notes_list_screen.dart:360-378, :338-344:
  _run says a refusal with _say, a snackbar on the list's own Scaffold
notes_list_screen.dart:443-446:
  the label sheet's run says nothing for this reason: "a snackbar
  would be under it"
```

A refusal is rare: a selected note deleted or trashed on another device
between the selection and the tap. Not seen on a device yet.

Open: where the sentence goes. Either inside the sheet (as the label
sheet shows its own refusals) or once the sheet closes.

# Goal

A person who taps a colour that is refused is told so while they can
see it.

# Acceptance Criteria

- With the colour sheet open, a refused `SetColour` produces a sentence
  the person can see (inside the sheet, or right after it closes; the
  choice is made at preparation).
- A widget test drives a refusal with the sheet open and finds the
  sentence on screen, above the sheet; it is seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F129`'s preparation finding (the lead's note of 2026-09-23)
- `note_colour_sheet.dart:19-27`, `notes_list_screen.dart:338-344,
  :360-378, :412-421, :443-446`
