# Prove one text field over the core's body on an Android keyboard

# Abstract

ADR-0039 r12 on a real device: one `TextField` over the core's session
under composition and autocorrect, a remote edit landing mid-composition,
and a field per line with checkboxes shown; out comes a go or a revision
of r12.

# Context

The last spike ahead of F100's gate; F100 carries the map. ADR-0039 r7
leaves the input layer to each shell and r12 says what it is on Flutter:
one text field over the note's body while checkboxes are hidden, so
selection, composition and spellcheck are the platform's own, and one
field per line while they are shown, as Keep's selection stops at a
checklist line. The playground proved the core's half in a browser, one
step per keystroke. Nobody has put a soft keyboard in front of it.

What makes it a question: a Flutter text field reports a new
`TextEditingValue`, not an operation, so the shell has to diff it into
`insert_text` and `delete_text`; an input method holds a composing
region and rewrites it, and autocorrect replaces a word that is already
in the document; the core counts Unicode scalar values where Dart counts
UTF-16 units; marks and headings come back as spans the controller has
to paint through `buildTextSpan`; and a second device's edit can land
while a composition is open, which moves the offsets the keyboard thinks
it holds. F100's headline criterion — a second device's edit lands in
the open editor — stands or falls here.

It needs U007 for a build that runs on Android and U008 for the bridge
the edits cross. A physical device with Gboard is the instrument; an
emulator's keyboard does not compose the way a phone's does.

## Open questions

- What counts as a pass under composition: no lost or doubled
  character across a scripted run of typing, autocorrect, swipe input
  and a CJK or dictation composition — the list is fixed in preparation.
- Whether a remote edit is applied during a composition or held until
  it commits, and what the user sees either way; Keep on Android is the
  reference.
- Whether the per-line fields share one undo and one selection model
  with the single field, or are a second input layer.

# Goal

The editor tasks of F100 start from a known-good input layer, or
ADR-0039 r12 is revised before they are written.

# Acceptance Criteria

- On a physical Android device with Gboard, a single text field over a
  core session survives the scripted run with the document equal to what
  was typed, including astral-plane characters.
- Bold, italic, underline and the two headings render from the core's
  spans, and toggling a mark over a selection round-trips.
- A remote edit landing during an open composition loses nothing on
  either side; what the user sees is recorded, beside what Keep shows.
- Checkboxes shown: one field per line, return and backspace at a line's
  edge map to the core's split and join, and focus follows.
- The result is a go, or a proposed revision of ADR-0039 r12 with what
  was seen; the mapping code is named as ready to keep or as thrown away.

# Evidence

- ADR-0039 r7, r12; `core/doc/architecture/document.md`
- `core/playground/www/app.js`, the code point to UTF-16 mapping done by
  hand
- Keep on Android, checked on the same device for the remote-edit case
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
