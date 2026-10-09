# Show no extra line after return on an empty list item

# Abstract

When a person presses return on a list item holding only its marker ("•
" and nothing else), the note removes the marker and adds no line, but
the screen has already drawn the new line the keyboard asked for. That
line stays until the editor re-reads the note and takes it away; how
visible this is on a phone has not been checked. Nothing tests this
repair, so a later change could break it unnoticed.

# Context

What the person sees today, in a text note (checkboxes hidden):

```text
before return     right after return      after the core's answer
• milk            • milk                  • milk
• |               •                       |
                  |
```

For a moment the empty bullet is still there and the caret sits on an
added line below it; then both go. Text below the list moves down one
line and back.

Google Keep: return on an empty bullet ends the list. The bullet goes,
the caret stays on that line, now a plain empty line, and no extra blank
line is drawn at any moment.

Still present on main (630c580d). F134 did not change it: F134 put the
label picker in checklist rows. A bulleted item in a text note is not a
checklist row. It is plain text in the one body field
(`mobile/lib/notes/editor/note_body_field.dart`, one `TextField`), and
the core does not read markers while a note shows checkboxes
(`lines.rs`, `split_line`).

```yaml
core/crates/keepclone-document/src/editor/lines.rs:50
  split_line - a line holding only its spaces and marker loses them;
  no line is inserted; the edit is marked automatic (core changed more
  than the operation said)
mobile/lib/notes/editor/open_note_editor.dart:641 _bodyReported
  the keyboard's "\n" is accepted into the field and drawn at once,
  then sent as SplitLine; nothing waits for the core
mobile/lib/notes/editor/open_note_editor.dart:867 _answered
  the automatic flag asks for a reconcile (a re-read of the note)
mobile/lib/notes/editor/open_note_editor.dart:984 _reconcileNow
  reads the note, the answered caret and the held caret, then redraws
mobile/doc/architecture/editor.md:46
  "An edit is a durable commit in the core, 11–17 ms of it"
mobile/doc/architecture/editor.md:285-290
  the divergence, and the reconcile as its repair
```

How long the extra line stays: the edit's commit alone (11–17 ms) is
about one frame at 60 Hz. Three reads follow it before the redraw. So
the extra line is drawn on at least one frame on nearly every such
return. A faster round trip shortens the flash but does not remove it:
the field draws the keyboard's line on the next frame, and an answer
would have to come back before that frame to beat it.

This is a content divergence rather than an offset one, so `B041`'s
transform cannot help. `B041` named it as veto row V11 and did not fix
it. Nothing pins the repair with a test.

Rules that bound any fix:

- No list-marker rule in Dart (`mobile/doc/architecture/editor.md`,
  "Where the rules are not"; principle P001, "only pixels and input
  are written twice").
- No keystroke waits for the core (`editor.md`, "No keystroke waits for
  the core").

# Open questions

- **How is the extra line kept off the screen?** The fork, the options
  and the recommendation are in `30-plan.md`, "Signal". Until it is
  answered only phase 1 (the test that pins today's repair) can run.

# Goal

Pressing return on a marker-only line leaves the field showing what the
note holds, and the behaviour is pinned.

# Acceptance Criteria

- The extra line is not shown: either the field is not allowed to keep
  the framework's insertion for a round trip, or the round trip is
  proved fast enough that it cannot be seen — measured, not asserted.
- A widget test drives a return on a marker-only line and asserts the
  field's text against the note's.
- The behaviour is checked by hand on a handset with a real keyboard,
  and the verdict recorded.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B041`'s `30-plan.md` veto row V11 and its `50-result.md` — named and
  not fixed
- `mobile/doc/architecture/editor.md:285-290` — the divergence and the
  repair
- `mobile/lib/notes/editor/open_note_editor.dart:641`, `:867`, `:984` —
  the accepted keystroke, the automatic flag and the reconcile
- `core/crates/keepclone-document/src/editor/lines.rs:50` — the marker
  removed and no line inserted
