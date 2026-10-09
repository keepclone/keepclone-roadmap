# Keep a tick, a drag or a row-start backspace when another device typed elsewhere in the note

# Abstract

When another device changes the text of a checklist, a tick, a drag or a
backspace at the start of a row made on this phone in the same moment is
thrown away without a word. The core refuses it as out of date, and the
app only reads the note again and redraws it. Google Keep never loses a
tick or a drag because someone typed somewhere else in the note.

Example: Anna ticks "milk" on her phone while Ben, on his laptop, types
"2x" in front of "eggs" in the same list. Ben's edit reaches Anna's phone
just before her tick does. The tick is refused, and "milk" is drawn
unticked again.

Placement: proposed for v2.1 only if the maintainer judges a lost tick
to be lost data (v2.1 takes a new task only if it loses data or blocks a
task there); otherwise for the milestone that owns the editor's
hardening after v2.1. The lead could not decide this.

# Context

Found while preparing `T044`, 2026-10-09 (its plan, "Signal"). Read at
464892b1.

```yaml
the refusal:
  core/crates/keepclone-core/src/application/view_log.rs:313-319
    rebase_operation: JoinWithPrevious, SetHeading, SetChecked, Indent,
    Outdent, Drag and DeleteLine return ViewIsStale whenever the view
    they name is not current
  why: an operation names a line by its number in the text the shell
    drew; the core keeps lengths, not text, so it cannot tell where that
    line went after an unseen change (ADR-0043 r3, "Why a refusal and
    not a guess")
what T044 changes:
  a change to the title alone no longer refuses these seven; any change
  to the body still does (T044 plan, V3). This task is the body case
the shell, on the refusal:
  mobile/lib/notes/editor/open_note_editor.dart
    _checklist (:1717-1725) and _joinRow (:1900-1906): ViewOutOfDate
    leads to a read and a redraw; the tap is not sent again and nothing
    is said. B152 keeps typed text only; a row-start backspace is not
    typed text
what already exists:
  every row carries a stable id on the wire
  (core/doc/architecture/application-api.md:1020, "A row is drawn by
  its id"): the line's key, which survives an edit above, a return
  inside the row, a join onto it, a tick, a drag and an undone deletion,
  and is the same on every device (T068). Today it is only something to
  draw by: "no command takes an id"
```

The direction the preparer named: a line operation names the row by its
id instead of its line number. An id cannot go stale when text moves, so
the operation can be applied after any unseen change to the body. That
changes the core's messages (`messages.rs`), regenerates the bindings,
and changes the shell's calls. A drop's gap is a separate question; see
`B223`.

Open questions:

- A line can have no id: in a plain note no line has one, and a line
  another device typed while the boxes were hidden has none until it is
  minted (`core/doc/architecture/document.md`, "A checklist row is named
  by its line's key"). `SetHeading` and `DeleteLine` also act on plain
  notes. Does such an operation keep the line number and the refusal,
  or does the core mint an id first?
- A row deleted on the other device: the id names nothing. Refuse, or
  answer that nothing was written?
- Does the shell say anything when a tap is still refused, or is the
  silent redraw kept for the cases that remain?
- Rebase onto `B043` and `T043` if they change the messages first.

# Goal

A tick, a heading, an indent, an outdent, a drag, a row delete and a
row-start backspace made on this device are applied to the row the
person touched, whatever another device did to the body's text in the
meantime, as long as that row still exists.

# Acceptance Criteria

- A tick sent against a view older than an unseen body change (text
  typed into another row) ticks the row the person tapped.
- A row-start backspace sent against such a view joins the row the
  person was in onto the row above it as it stands now.
- A drag sent against such a view moves the row that was lifted.
- An operation naming a row that no longer exists writes nothing and
  says so; it never acts on another row.
- `ADR-0043`, `application-api.md` and `mobile/doc/architecture/editor.md`
  say what is refused after the change, and nothing more.

# Evidence

```yaml
code: view_log.rs:313-319 at 464892b1, read, not run
reference: Google Keep applies a tick or a drag made on one device
  while another device edits the same list; neither is lost
reported_by: T044 preparation (plan, "Signal"), 2026-10-09

- Noted by the lead on 2026-10-09 from T044's review: `messages.rs:845-847` (`Failure::ViewOutOfDate`, also in the generated `messages.dart`) still lists "a line or gap index" among the refusals with no body condition; since T044 a title-only change no longer refuses one. Fix the doc comment here, where the messages change anyway.
