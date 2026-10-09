# Show no extra line after return on an empty list item

# Abstract

When a person presses return on a list item holding only its marker ("•
" and nothing else), the note removes the marker and adds no line, but
the screen has already drawn the new line the keyboard asked for.
Nothing redraws the field, so that line stays until the next keystroke.
That keystroke is then dropped with no message at the end of the note,
or lands at the start of the next line where lines follow.

# Context

What the person sees today, in a text note (checkboxes hidden):

```text
before return     after return, and       the note holds
                  after the core's answer
• milk            • milk                  • milk
• |               •                       |
                  |
```

The empty bullet stays on screen and the caret sits on an added line
below it, though the note holds neither. They stay until the person's
next keystroke. A widget test run on 2026-10-09 (at ae32cfc7, the fake
core answering as the real one does) showed the field unchanged after
the answer, after settling and 5 s later, with no read of the note.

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
  no line is inserted; the answer is changed, NOT automatic
  (finish(document, true) is Edit::changed()); pinned by
  tests/operations.rs:308, assert!(!edit.automatic)
mobile/lib/notes/editor/open_note_editor.dart:641 _bodyReported
  the keyboard's "\n" is accepted into the field and drawn at once,
  then sent as SplitLine; nothing waits for the core
mobile/lib/notes/editor/open_note_editor.dart:867 _answered
  asks a reconcile (a re-read of the note) only on automatic (:870),
  so none follows this return
mobile/lib/notes/editor/open_note_editor.dart:1357 _raised
  ignores the NoteChanged event its own command raised
core/crates/keepclone-core/src/application/editor.rs account_for
  writes the marker's removal into the view log as unseen, so the
  core's view moves on while the field keeps the old one
mobile/doc/architecture/editor.md:46
  "An edit is a durable commit in the core, 11–17 ms of it"
mobile/doc/architecture/editor.md:285-290
  says the edit answers automatic and the reconcile repairs it; both
  are wrong
```

How long the extra line stays: until the next keystroke, however long
that is. That keystroke is counted against the old view (the number
that says which text an offset is counted in). At the end of the note
the core maps it past the end of the body and refuses it (offset out
of range); the refusal asks a read; the read draws the note; the letter
is dropped with no message. It is not handed over as unplaced typing:
`_typedRefused` keeps a burst for that only on a refusal of the view
itself. Where lines follow the item, the core takes the letter at the
start of the next line, and the field keeps showing it on a line of its
own until some later read (read from `view_log.rs`, not run).

Even once a re-read is asked after this return, the line is drawn for
one round trip: the commit alone (11–17 ms) is about one frame at
60 Hz, and three reads follow it. The field draws the keyboard's line
on the next frame, and an answer would have to come back before that
frame to beat it.

This is a content divergence rather than an offset one, so `B041`'s
transform cannot help. `B041` named it as veto row V11 and did not fix
it. No test covers this return in the shell.

Rules that bound any fix:

- No list-marker rule in Dart (`mobile/doc/architecture/editor.md`,
  "Where the rules are not"; principle P001, "only pixels and input
  are written twice").
- No keystroke waits for the core (`editor.md`, "No keystroke waits for
  the core").

# Open questions

- **How is the extra line kept off the screen?** The fork, the options
  and the recommendation are in `30-plan.md`, "Signal". Until it is
  answered only phase 1 can run: the widget tests that the line goes
  with no further keystroke and that the next letter lands where it
  was typed. They fail on main today.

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
- `mobile/doc/architecture/editor.md:285-290` — the divergence, and a
  repair it says exists and does not
- `mobile/lib/notes/editor/open_note_editor.dart:641`, `:870`, `:1361` —
  the accepted keystroke, the reconcile asked only on automatic, and
  the editor's own change event ignored
- `core/crates/keepclone-document/src/editor/lines.rs:50` and
  `tests/operations.rs:308` — the marker removed, no line inserted, the
  answer not automatic
- RFC015's engineering review, and the widget probe of 2026-10-09
  (`40-log.md`)
