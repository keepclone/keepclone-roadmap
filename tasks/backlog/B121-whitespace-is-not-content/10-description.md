# Discard a new note holding only spaces or newlines, as the old client did

# Abstract

A new note whose title or body holds only whitespace - a space, a few
newlines - is kept when its editor closes, and lands in the list as a
blank card. The shell's discard asks `isEmpty` of the shown title and
body; the old client trimmed both halves before judging a note empty,
so a note of spaces was discarded with `Empty note discarded`.

# Context

Found during `F149`'s preparation on 2026-09-24, while reading the
discard that `F149`'s new note passes through.

```yaml
mobile, at 1e2fb38:
  lib/notes/editor/open_note_editor.dart:
    97-98:  _shown / _shownTitle, the field's text as last accepted
    244:    discarding = justCreated && _shown.isEmpty
                         && _shownTitle.isEmpty
    -> a body of '\n\n' or a title of ' ' is not empty, so the note
       is kept
frontend (the old client, shipped):
  lib/notes/domain/note_content.dart holdsContent:
    31: if (title.trim().isNotEmpty) return true;
    44: _holdsText: node.delta?.toPlainText().trim() over the whole
        document tree
    doc comment (13-14): "Whitespace does not count, in either half.
        A note holding one space is one the user would say they never
        wrote."
```

Google Keep is believed to discard a note left blank, whitespace
included; this is **unverified** on a device and rests on the old
client's rule, which was written against Keep.

`B120` is the same rule from the other side: what counts as content
(a picture does). Both change the one line at `open_note_editor.dart:244`
or whatever replaces it, so whichever lands second rebases onto the
first; neither needs the other to exist.

## Open questions

- Whether the trim uses Dart's `trim()` (Unicode whitespace, as the old
  client did) or something narrower. The old client's is the default.
- A new note switched to checkboxes and left with empty rows: does its
  shown body hold anything but newlines? If the list markers are text
  in `_shown` (`F062`), the rule has to see through them too.
  Preparation reads what `_shown` holds in checklist mode.

# Goal

Closing a new note discards it when its title and body hold nothing
but whitespace, exactly as when they are empty, and keeps it otherwise.

# Acceptance Criteria

- A note created by the editor whose body is only spaces and newlines,
  and whose title is empty or only spaces, is trashed on close with the
  `Empty note discarded` snackbar.
- A note with one visible character in the title or the body, among any
  amount of whitespace, is kept.
- `B120`'s rule, if it has landed, still holds: a picture keeps the note
  whatever the whitespace.
- Tests in `open_note_editor_test.dart` and `note_editor_screen_test.dart`
  drive a whitespace-only title and a whitespace-only body through the
  fake core.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:244` (at 1e2fb38)
- `frontend/lib/notes/domain/note_content.dart:13-14,31,44`
- `F006` - the discard rule
- Source: `F149`'s preparation, 2026-09-24
