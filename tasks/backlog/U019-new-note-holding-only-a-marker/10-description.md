# Decide whether a new note holding only a list marker is kept

# Abstract

Type "* " into a new note, which becomes "• ", and back out: the note
is kept as a card holding a bullet. The old client discarded it,
because it judged an empty bullet node as empty. This shell keeps it on
purpose. A marker is text on the line (the core's D4 rule, ADR-0039),
and the shell does not decide which leading text is a marker. The
divergence is recorded here so it is chosen, not inherited. Low
priority.

# Context

Found in `B121`'s execution, 2026-09-26 (its Findings, "The marker
stays a word").

```yaml
new_shell:
  rule: mobile/doc/architecture/editor.md, the discard rule - "A list
    marker is text on the line and keeps the note; the text is judged,
    never trimmed"
  why: Line has no marker attribute; which leading text is a marker is
    the core's rule (core/doc/architecture/document.md, D4: markers
    are text after leading spaces); OpenNoteEditor never decides it
  pinned_by: open_note_editor_test.dart, "a list marker alone is a
    character, and keeps a new note" (B121)
old_client:
  frontend/lib/notes/domain/note_content.dart holdsContent: a bullet
    was an AppFlowy node, and an empty node trims to nothing, so a
    note holding only an empty bullet was discarded
keep (assumed, to confirm): no automatic markers; a "• " typed by hand
  is text, and a note holding only it is kept
```

The lead reads the current rule as consistent with Keep: Keep has no
automatic markers, so there is no Keep behaviour for a marker the app
made. That is an assumption to check, not a fact yet.

## Options

- **(a) Keep the rule.**
  - What changes: `editor.md` says the divergence from the old client
    is intended, and why.
  - Pro: no code change, and the shell stays out of the marker grammar.
  - Con: a stray bullet card is left in the list after a new note that
    started as a list and was abandoned.
- **(b) The core answers whether a note is blank.**
  - What changes: the core reports a marker span, or an "is blank"
    field on the read, that treats a line holding only a marker as
    empty. The shell's discard reads that.
  - Pro: matches the old client, and the marker grammar stays in one
    place.
  - Con: a message change and a core rule for a rare case.
- **Not an option:** a copy of the marker grammar in Dart. The editor
  doc forbids it (`editor.md`, "not in Dart: what a list marker is").

# Goal

Keep's behaviour is confirmed. The maintainer has chosen (a) or (b),
and the shell and its docs follow that choice.

# Acceptance Criteria

- The result records Keep's behaviour on a device: a new note holding
  only a hand-typed "• ", backed out of.
- The maintainer's choice is recorded here.
- Under (a): `mobile/doc/architecture/editor.md` says the old client
  discarded an empty bullet, and why this shell does not. B121's test
  stays.
- Under (b): the core has a test that a note holding only a marker
  answers blank, and the shell has a test that it is discarded with
  "Empty note discarded". B121's test is inverted, and the log says
  why.
- The gates of each touched tree are clean.

# Evidence

- `B121`'s `50-result.md`, Findings
- `mobile/doc/architecture/editor.md` (the discard rule; "not in Dart")
- `core/doc/architecture/document.md` D4, "Markers are text on the
  line"
- `frontend/lib/notes/domain/note_content.dart` `holdsContent`
- ADR-0039 (a note is a CRDT document of our own; markers are text)
