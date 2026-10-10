# Decide whether a new note holding only a bullet is kept

# Abstract

Typing "* " into a new note turns it into "• ", and backing out then
keeps the note as a card holding a bullet, where the old app discarded
it as empty. This app keeps it on purpose: the screen does not decide
which text is a list marker, the core does. The maintainer is to check
what Keep does and choose between keeping this rule and having the core
say when a note is blank.

# Context

Found in `B121`'s execution, 2026-09-26 (its Findings, "The marker
stays a word").

## What this app does today

```yaml
the conversion:
  side: the core (keepclone-document, marker.rs becomes_bullet;
    core/doc/architecture/document.md D4)
  rule: a "*" with only spaces before it, followed by a typed space,
    becomes "•" in a second, automatic commit. A pasted "* " is not
    converted. "- " and "1. " stay as typed. Nothing converts while
    checkboxes are shown.
  result: the line's text is "• ". A line has no marker attribute;
    a marker is ordinary characters on the line (ADR-0039).
the discard:
  side: the shell (mobile/lib/notes/editor/open_note_editor.dart,
    leave, _holdsNoWords, _readHoldsNothing)
  when: on the way out of a note this screen created and drew
  rule: the note is trashed with "Empty note discarded" when the
    title and the body are empty after a whitespace trim and it has
    no picture. The fields are judged first; if they hold anything
    but whitespace the note is kept without asking the core.
    Otherwise the core is read once, the same trim applied, then
    CloseNote is sent.
  so: "• " survives the trim, and the note is kept as a card showing
    "•". A hand-typed "- " or "1. " is kept the same way.
  checklist: a row's box is not text, so a new note with checkboxes
    shown and only empty or space rows is discarded today
    (checklist_editor_test.dart, "a new checklist whose rows are empty
    or spaces ... is discarded").
  pinned_by: open_note_editor_test.dart, "a list marker alone is a
    character, and keeps a new note" (B121)
the core's own emptiness:
  keepclone-document has Note::is_empty (no title, no characters, no
  picture; spaces count as characters). No message carries it to a
  shell, and the shell does not use it.
why the shell cannot judge markers: mobile/doc/architecture/editor.md,
  "Where the rules are not" - "not in Dart: what a list marker is".
```

## What the old client did

`frontend/lib/notes/domain/note_content.dart` `holdsContent`, called
from `note_service.dart` `_discardIfEmpty` when the editor closed a
note it had created. The body was an AppFlowy document: "* " made a
bulleted-list block whose text was empty, and the marker was drawn, not
stored as text. A tree of blocks whose text all trims to nothing was
discarded. So a new note holding only an empty bullet, or only an empty
checklist item, went to the trash with the discard notice.

## Keep

Not checked yet. One thing already recorded corrects this task's first
draft, which said Keep has no automatic markers: Keep continues a
numbered list on Enter (`core/doc/architecture/document.md`, "Markers";
`doc/differences-from-keep.md`, "Numbered lists"). Whether Keep turns
"* " into "•", and whether it keeps a note holding only a marker, is
not recorded anywhere in the repository.

## Options

- **(a) Keep the rule.** A marker is text, and text keeps a note.
  - What changes: `editor.md` says the divergence from the old client
    is intended, and why. Mobile docs only; no code, no core message.
  - Pro: nothing to build; the shell stays out of the marker grammar.
  - Con: an abandoned list start leaves a card showing "•".
- **(b) The core says whether a note is blank.** The read of a note
  carries a yes/no that treats a line of only spaces and one marker as
  empty. The shell's discard reads it instead of trimming.
  - What changes: core and mobile; the `Note` message gains a field,
    so the Flutter binding is regenerated.
  - Pro: matches the old client; the marker grammar stays in one place.
  - Con: a message change and a core rule for a rare case.
- **Not an option:** a copy of the marker grammar in Dart (`editor.md`,
  "not in Dart: what a list marker is").

# Open questions

- What does Keep do? The check is in `30-plan.md`, "The Keep check".
- (a) or (b)? The plan proposes the choice that follows from each Keep
  outcome.

# Goal

Keep's behaviour is recorded. The maintainer has chosen (a) or (b),
and the app and its docs follow that choice.

# Acceptance Criteria

- The result records what Keep did on a phone: a new plain note holding
  only "* " (and only "- "), backed out of, and a new list note with
  one empty item, backed out of.
- The maintainer's choice is recorded here, under Context.
- Under (a): `mobile/doc/architecture/editor.md` says the old client
  discarded an empty bullet, and why this app does not. B121's test
  stays.
- Under (b): a new note holding only a list marker, with or without
  spaces and empty lines around it, is discarded with "Empty note
  discarded". A note holding a marker and any other character is kept.
  The core has a test for its blank answer; the shell has a test for
  the discard; B121's test is inverted.
- Under either: a new list note whose rows are all empty is still
  discarded.
- The gates of each touched tree are clean.

# Evidence

- `B121`'s `50-result.md`, Findings
- `mobile/doc/architecture/editor.md` (the discard rule; "not in Dart")
- `core/doc/architecture/document.md` D4, "Markers are text on the
  line"; the `Note::is_empty` read
- `frontend/lib/notes/domain/note_content.dart` `holdsContent`
- ADR-0039 (a note is a CRDT document of our own; markers are text)
