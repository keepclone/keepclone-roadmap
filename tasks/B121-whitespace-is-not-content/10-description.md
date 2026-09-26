# Discard a new note holding only spaces or newlines, as the old client did

# Abstract

A new note whose title or body holds only whitespace - a space, a few
newlines, a checklist of empty rows with a space in one - is kept when
its editor closes, and lands in the list as a blank card. The shell's
discard asks `isEmpty` of the shown title and body; the old client
trimmed both halves before judging a note empty, so a note of spaces
was discarded with `Empty note discarded`. Keep does the same.

# Context

Found during `F149`'s preparation on 2026-09-24, while reading the
discard that `F149`'s new note passes through.

```yaml
mobile, at 63f37ef (after B120, f39b230):
  lib/notes/editor/open_note_editor.dart:
    100-101 _shown / _shownTitle: the fields' text as last accepted
    304-321 leave(): `_gone || !justCreated || !_holdsNoWords` -> close
            and keep; otherwise read the pictures, close, trash if none
    324     _holdsNoWords => _shown.isEmpty && _shownTitle.isEmpty
    -> a body of '\n\n' or a title of ' ' counts as words, so the note
       is closed and kept without being read
frontend (the old client, shipped; frozen reference):
  lib/notes/domain/note_content.dart holdsContent:
    13-14 "Whitespace does not count, in either half. A note holding
          one space is one the user would say they never wrote."
    31    title.trim().isNotEmpty -> content
    32    an attachment -> content
    44    _holdsText: every node's delta?.toPlainText().trim(), over the
          whole document tree (checklist items included: an empty or
          spaces-only item holds no text, ticked or not)
    trim is Dart's String.trim(): Unicode White_Space and U+FEFF
```

**Keep**, the yardstick: backing out of a new note that holds nothing
but whitespace discards it and says `Empty note discarded` (the
maintainer's reading, 2026-09-26).

**What the shell sees in checklist mode.** A row's box, its tick and
its indent are attributes of the core's `Line`, not text:
`bodyTextOf(note)` (`lib/notes/editor/input/note_text.dart:17`) joins
the lines' spans with `\n`, and `_showRows` sets `_shown` to it. Three
empty rows show as `"\n\n"`. A list marker (`• `, `- `, `1. `) is text
on the line (ADR-0039 "Markers are text", `core/doc/architecture/
document.md` D4), so it is a character like any other. No core change
is needed to see whitespace-only rows.

**Neighbours.**

```yaml
B120 (landed):  the picture half; its test "a new note of spaces with a
                picture is kept" is this task's to write
B141 (backlog): a new note whose first read is refused is kept; its
                fields are empty, so its fork is in _holdsNoPicture's
                refusal branch, which this task does not touch
B122 (backlog): two notes from a double tap; each is judged on its own
B119, B133:     a gone note is closed and not judged; a locked one is
                judged as any other and meets B141's branch on a refusal
T083 (backlog): the fakes that still answer a read after CloseNote
```

# Goal

Closing a new note discards it when its title and body hold nothing
but whitespace, exactly as when they are empty, and keeps it
otherwise. A note this screen did not create is never trashed by the
rule, whatever it holds.

# Acceptance Criteria

- A note created by the editor whose body is only whitespace (spaces,
  newlines, a tab, a no-break space) and whose title is empty or only
  spaces is trashed on close, and the screen says
  `Empty note discarded`.
- A new note shown as checklist rows, every row empty or spaces only,
  ticked or not, is trashed on close the same way.
- A note with one visible character in the title or the body - a list
  marker included - among any amount of whitespace is kept.
- A new note of whitespace holding a picture is kept (`B120`'s rule).
- A note the editor did not create, left holding only whitespace, is
  closed and kept.
- Each of these is a test over a fake that refuses a `Note` read once
  `CloseNote` was sent, as the core does.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test`
  green.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:304-324` (at 63f37ef)
- `frontend/lib/notes/domain/note_content.dart:13-14,31,44`
- `mobile/lib/notes/editor/input/note_text.dart:17`; ADR-0039 "Markers
  are text"; ADR-0034 "What this changes about 'empty'"
- `F006` - the discard rule
- Source: `F149`'s preparation, 2026-09-24
