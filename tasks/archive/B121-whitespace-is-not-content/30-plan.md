# Plan — B121 Discard a new note holding only spaces or newlines

Prepared at `63f37ef`. Line numbers are at that commit.

## Analysis

```yaml
1 the rule (the defect):
  mobile/lib/notes/editor/open_note_editor.dart:
    77-80   justCreated: "a note made here and left holding nothing is
            discarded ...; a note that already existed and was emptied
            is an edit and is kept"
    100-101 _shown, _shownTitle: the fields' text as last accepted;
            _shown is the whole body, rows included (_showBody 796,
            _showRows 836, _rowReported ~1298: replaceRange on _shown)
    291-303 leave()'s doc comment: "no title, no body and no picture"
    304-321 leave(): `_gone || !justCreated || !_holdsNoWords` ->
            _closeSession(), false; else _closed, _holdsNoPicture(),
            _closeSession(), trash when no picture
    323-324 _holdsNoWords => _shown.isEmpty && _shownTitle.isEmpty
  mobile/lib/notes/editor/note_editor_screen.dart:199-212 _leave():
    `Empty note discarded` follows leave()'s true; nothing to change

2 what the body text is in checklist mode (the open question, closed):
  mobile/lib/notes/editor/input/note_text.dart:17
    bodyTextOf(note) = note.lines.map(textOfLine).join('\n'); a line's
    box, tick and indent are Line attributes, never characters
  -> rows '', ' ', '' show as "\n \n"; a trim sees through them
  a marker ("• ", "- ", "1. ") is text on the line (ADR-0039 "Markers
  are text"; core document.md D4), and checkboxes shown read no marker

3 the old client's rule (frontend/lib/notes/domain/note_content.dart):
  31 title.trim(); 32 an attachment; 44 each node's plain text trimmed,
  whole tree (todo items included, tick ignored). String.trim() is
  Unicode White_Space plus U+FEFF (not U+200B)

4 not bearing on it:
  B141: the fields are empty, the read is refused -> kept; that branch
    is _holdsNoPicture's `on CoreRefused`, not the text half
  B119 (_gone first), B133 (a locked note is judged as any other)
  labels, colour, pin, archive, showsCheckboxes: not content, as today
```

## Implementation Strategy

One predicate changes: `_holdsNoWords` answers true when the title and
the body **trimmed** are empty. Everything after it is `B120`'s path
unchanged: a wordless new note waits for the picture in flight, is read
with its session open, closed, and trashed only when the read holds no
picture. A new note with a visible character, and any note this screen
did not make, keep today's path command for command (`CloseNote`, no
read). The stored text is never trimmed: the rule judges, it does not
edit.

Defaults, **open to veto**:

| Default | Alternative, in one line |
|---|---|
| The text half is judged off the fields (`_shown`, `_shownTitle`), as B120 left it | Judge both halves on the note read in `leave()`: a read on every new note's leave, and B120's "only `CloseNote`" path for a note with words goes |
| Dart's `trim()` (Unicode White_Space + BOM), as the old client | A narrower set (ASCII space, `\t`, `\n`): a note of no-break spaces would be kept |
| The title is trimmed too, as the old client and Keep | Trim the body only: a title of spaces keeps the note |
| A list marker is a character, so a note of `• ` alone is kept (ADR-0039: markers are text) | Treat a line of only spaces and a marker as empty, as AppFlowy's bullet node was in the old client; a second rule the core already states the other way |
| The checklist case is tested in `checklist_editor_test.dart`, whose `_Core` gains B120's refusal of a `Note` read once `CloseNote` was sent (one of `T083`'s rows, done here) | Teach `open_note_editor_test.dart`'s `_Core` to show checkboxes, leaving `checklist_editor_test.dart` to `T083` |
| The screen's tests go in `note_pictures_test.dart`'s "backing out of a note this screen made" group, whose `_Note` already refuses a closed read | Add them beside `note_editor_screen_test.dart:534`'s discard tests, over a `_Note` that answers any read (`T083` fixes it later) |

**Rejected on the way:**

| Shape | Why not |
|---|---|
| A core predicate (`Note.isBlank`, or the core answering "empty") | The core would need a new wire field for a rule the shell can read off text it already holds; ADR-0034's "empty" is asked by the shell here, and no other shell asks it yet |
| Trimming the text as it is stored | Changes the note the user wrote; Keep keeps trailing spaces in a kept note |
| Folding B141 in | B141's note is empty already; its question is whether a refused read may trash, a different branch with its own default |

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _holdsNoWords: trimmed; its comment says whitespace is no word, and why
    (a note of spaces is one the user would say they never wrote)
  leave()'s doc comment and justCreated's: "holding nothing" includes
    whitespace
mobile/test/notes/editor/open_note_editor_test.dart:
  the rule's cases over _Core (refuses a closed read)
mobile/test/notes/editor/checklist_editor_test.dart:
  _Core refuses Command_Note while no session holds the note (as B120's
  two fakes); the checklist case
mobile/test/notes/editor/note_pictures_test.dart:
  the screen's cases in "backing out of a note this screen made"
mobile/doc/architecture/editor.md:389-391:
  the rule's sentence: whitespace, in the title or the body, rows
  included, is not a word
```

## Task Checklist

1. Baseline: the done gate at the branch's base, output kept.
2. Tests first; each red at `63f37ef` or under the named mutation:

   | Claim | Where | Red at 63f37ef / mutation |
   |---|---|---|
   | A new note whose body is spaces, newlines, a tab and a no-break space, title empty, is trashed; `leave()` answers true | `open_note_editor_test.dart` | red today |
   | A new note whose title is spaces and body empty is trashed | `open_note_editor_test.dart` | red today; mutation: trim the body only |
   | A new note with one visible character among whitespace, in the title or the body, is kept with only `CloseNote` sent | `open_note_editor_test.dart` | green (guard); mutation: `trim()` replaced by stripping every character |
   | A new note whose body is a marker alone (`• `) is kept | `open_note_editor_test.dart` | green (guard); records the marker default |
   | A note not made here, holding only whitespace, is closed and kept; no read, no `Trash` | `open_note_editor_test.dart` | green (guard); mutation: drop `!justCreated` |
   | A new note of whitespace holding a picture is kept (B120's own follow-up) | `open_note_editor_test.dart` | green (guard); mutation: trash on the trimmed words without the picture read |
   | A new note shown as checklist rows, each empty or spaces, one ticked, is trashed | `checklist_editor_test.dart` | red today |
   | Pushed new note, whitespace typed in the body, back: trashed, `Empty note discarded` shown, route popped | `note_pictures_test.dart` | red today |
   | Pushed new note, whitespace and a picture, back: kept, nothing said | `note_pictures_test.dart` | green (guard) |

3. The change in `open_note_editor.dart` (strategy above).
4. The existing discard tests (`open_note_editor_test.dart:1012-1036`,
   `:436` "leaving twice closes it once and discards once",
   `note_editor_screen_test.dart:534-557`, `note_pictures_test.dart:440ff`)
   stay green unedited; `checklist_editor_test.dart`'s stay green under
   the refusing `_Core` - a red one is a finding filed, not a test bent.
5. `mobile/doc/architecture/editor.md`: the rule's sentence (389-391).
6. Done gate; `50-result.md` with the emulator step below.

## Boundaries

```yaml
core/, mobile/packages/:        untouched; no wire change, no core rule
frontend/:                      read-only reference
leave()'s order:                B120's, command for command: the wait,
                                the read before CloseNote, CloseNote once
                                (_sessionClosed); only the predicate moves
_holdsNoPicture():              untouched, its refusal branch included
                                (B141's)
justCreated:                    the only gate for trashing; a note not
                                made here is never judged
the stored text:                never trimmed or edited by leave()
note_editor_screen.dart:        untouched; the snackbar follows leave()
fakes beyond the three named:   note_editor_screen_test's _Note,
                                FakeCoreClient and the list screens'
                                fakes are T083's
notes list / new-note path:     untouched (B122's)
```

## Definition of done

```sh
cd mobile && fvm dart format .          # 0 changed
cd mobile && fvm flutter analyze        # No issues found!
cd mobile && fvm flutter test           # All tests passed!
grep -n "_shown.isEmpty && _shownTitle.isEmpty" \
  mobile/lib/notes/editor/open_note_editor.dart          # nothing
git diff --stat 63f37ef -- core/ mobile/packages/ frontend/ \
  mobile/lib/notes/editor/note_editor_screen.dart       # empty
```

**Result step, the emulator** (next APK batch; nothing Rust changes):
new note from `+`, type spaces and a newline, back: `Empty note
discarded`, no card. Guard: a new note with `a` among spaces, back: a
card, nothing said.

## Risks

- `checklist_editor_test.dart`'s tests read after `CloseNote`: shows as
  red under the refusing `_Core`; filed as a finding, the refusal kept.
- A whitespace-only new note now takes B120's read path where it took
  the fast close before: a refused or failed read keeps it (B141's
  branch), so on a device where reads fail the note is still kept -
  shows in the log line `could not read a new note on the way out`.
