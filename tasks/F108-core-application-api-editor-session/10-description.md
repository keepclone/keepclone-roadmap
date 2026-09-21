# Give the core an application API: the editor session, and seal an open note

# Abstract

The editor half of the core's application API does not exist as messages,
and the facade has a defect underneath it: a note that is open is pushed
by no pass, so nothing a person is currently writing reaches their other
devices.

# Context

Unit 2b of `F100`. **Rust only**, judged by `cargo test` and the live
tests, and shared with `F099` in full. It follows `F107`, whose `Command`
vocabulary, `CoreEvent` enum and `origin` it extends; the two meet in the
facade's surface and nowhere else.

What is there now: `core/crates/keepclone-core/src/account/notes.rs` has
`open_note`, `close_note`, `edit_note`, `note_anchor` and `note_resolve`,
and `NoteOperation` has twenty-seven variants carrying
`std::ops::Range<usize>` on six of them. Nothing raises an event when a
pull merges into an open note, `Note` is not shaped for a screen, and
attachments (`F104`) have no operation at all — `attach_picture`,
`remove_attachment` and `attachment_bytes` sit beside the document rather
than in its vocabulary.

## The defect this unit has to fix

**A note that is open on a device is pushed by no pass.** `close_note` is
what seals the session, so while an editor holds a note open every
keystroke stays local, however often a pass runs:

```text
create a note, edit it, leave it open
  pass on here   -> Completed        here: 1 note
  pass on there  -> Completed        there: 0 notes
close the note
  pass on here, pass on there        there: 1 note
```

Two spikes hit it independently. `U010` reproduced it natively in
`slice.rs::a_note_left_open_is_pushed_by_no_pass` (on branch
`doc/U010-worker-twin-of-the-bridge-proof`); `U009` hit the same wall on
a device and had to close and reopen the note around every push. Every
shell keeps the editor open while a person types, and Keep syncs an open
note live, so as it stands the product's central promise does not hold.

**It blocks `F100`'s headline acceptance criterion** — "a note edited on
a second device appears in the phone's open editor without closing it" —
in both directions: the other device cannot see this one's edit either.

**Decided: every sync pass seals the open note and pushes it.** No
second timer, and no idle flush. Sealing on close comes from snapshots,
where two edits of one note could not merge; with a CRDT document a pass
may send a half-written sentence harmlessly, and one mechanism deciding
when to send is less machinery to carry through the migration. An idle
flush stays possible later if the uploads prove too chatty. The seal has
to leave undo, the anchors and the fork detection intact.

## What this unit builds

```yaml
the session:
  open_note(note_id) / close_note(note_id)
  note(note_id) -> Note            title, lines[], shows_checkboxes,
                                   updated_at, labels[]
  Line:  spans[], heading, checked, indent    (line attributes, typed)
  Span:  text, marks       Marks: bold, italic, underline
  edit(note_id, Operation) -> Edit            changed, automatic, caret
  Operation: a sum type, one variant per editor operation, as
             NoteOperation already is — never a struct with a `kind` and
             six nullable fields (U008 priced that: thirty lines of
             ok_or_else(missing("at")) on the way in, and U010 found the
             guard unreachable once it is an enum)
  attachments as operations: attach, remove, and what a picture's entry
             is inside the note (F104 built the storage; this gives it a
             place in the editor's vocabulary). The attach command
             carries the bytes with width, height and mime as plain
             fields — see below
  undo/redo as commands of their own, and can_undo / can_redo answered
             with every edit, because that is when the two buttons change
anchors:
  the shell holds a caret across a remote edit by asking the core to hold
  a position and handing the token back. U009 measured this working:
  hold(8) -> 1, four scalars land before the caret, resolve_held(1) -> 12
  and the caret is still after "milk". The anchor itself never crosses
  the boundary; a number does, and the shell can only hand it back
  caret_moved: the shell says the caret moved, which ends the typing undo
               step. Without it a checklist undoes two items at once
               (U009)
events:
  NoteChanged { note_id, origin } on an open note, so a pull that merges
  into the open editor redraws it without a reopen. Origin::Remote is
  what tells the editor it was not its own echo
offsets:
  the core counts Unicode scalar values, as NoteOperation does. U009
  built the UTF-16 mapping in the shell's input layer with fifteen unit
  tests, so the conversion stays on the shell's side and F113 owns it
```

## Decided: the shell measures a picture, and the `Image` port goes

The shell measures a picked picture with the platform's decoder before
it calls, and the attach command carries the bytes together with
`width`, `height` and `mime` as plain data; the core never calls back
into a shell. The core still enforces the byte cap and the pixel cap
from those numbers and sniffs the type from the leading bytes itself,
and a picture arriving from another device already carries its
dimensions in the note, so a picture is measured only when it is
attached.

Why: the platform's decoder knows every format the device produces —
HEIC above all — and applies the camera's orientation tag; no callback
means no failing-callback-becomes-a-panic path (`U007`), and the command
stays message-shaped. Flutter's decoder is one implementation for
Android and iOS and the browser's is about twenty lines, so it is
written twice in total. Cost accepted: the core trusts its own shell's
numbers, and a wrong one distorts the layout of the person's own note
and nothing else.

`F104` built `Image` as a port passed per call —
`attach_picture(note_id, bytes, &impl Image)` over
`measure(bytes) -> PictureSize`. That parameter becomes fields on the
attach command here; `F116` is the shell that fills them.

## What preparation closed

- **Ranges.** `F107` settled it by building it: nothing on the wire
  carries `std::ops::Range`, and every count and offset is `u32`. The
  six variants become half-open `at`/`end` pairs, which `U010` already
  crossed through a Web Worker unchanged. The facade's own
  `NoteOperation` keeps its `Range<usize>`; it is not on the wire.
- **The error type.** `F107`'s `Failure` is an internally tagged enum
  and takes further variants additively. This unit adds its own; no
  refusal is a string a shell reads.
- **`edit` stays one command per operation.** The cost of the write
  under it is `T024`, which is the same write path and is sequenced
  after this unit. Nothing here changes what a keystroke costs.
- **Offsets.** The boundary counts Unicode scalar values, as the
  document and `NoteOperation` already do; the UTF-16 mapping stays in
  the shell, where `U009` wrote and unit-tested it and where the web
  playground has the same pair. `F113` carries it on a device.

`30-plan.md` opens with the choices the plan made that are still open to
the maintainer's veto.

# Goal

A shell opens a note, sends every operation an editor needs as typed
data, undoes and redoes, keeps its caret across somebody else's edit, and
sees a remote change land in the note it still has open — while the note
it has open reaches the other devices too.

# Acceptance Criteria

- `open_note` / `close_note` / `note` / `edit` / undo / redo /
  `can_undo` / `can_redo` / anchors / `caret_moved` exist as plain-data
  messages, and `Operation` is a sum type with one variant per editor
  operation.
- **A second device sees an edit made on the first while the first keeps
  the note open**, proved by a test with two devices over one server.
  What the arrangement does today — the second device answering "no note
  with this id" however many passes run — is recorded from the baseline
  run before the fix.
- A pass over an open note leaves its undo stack, its anchors and its
  fork detection intact, and a pass over an open note owing nothing
  queues nothing.
- The same claim exists as an `#[ignore]`d live test against a running
  stack. Writing and compiling it is this task's; running it is a
  by-hand check, as `doc/toolbox.md` has it.
- A remote edit merged into an open note raises `NoteChanged` with
  `origin: Remote`, and a local edit raises it with `origin: Local`.
- An anchor held before a remote insertion resolves to the position the
  caret should now be at; the anchor never leaves the core.
- `caret_moved` ends the typing undo step: a test pins that two lines
  edited in turn undo one at a time.
- Attachments have operations in the editor's vocabulary, and a note's
  pictures survive an open/edit/close round trip (`F104`'s tests stay
  green, with the numbers handed in).
- The attach command carries `width`, `height` and `mime` as plain
  fields, no `Image` trait is passed or called, and the byte cap, the
  pixel cap and the type sniffing still refuse what they refused.
- `core/doc/architecture/attachments.md` and `ADR-0038` are made true in
  the same commit: the page describes a picture measured by the shell,
  and the record — which names `Image` among the five ports a shell
  fills — is revised to four.
- Line attributes (heading, checked, indent) and spans with marks cross
  as typed data; no shell has to parse a body.
- Offsets cross as Unicode scalar counts in `u32`, and an offset past
  the body is a typed refusal with nothing written — so a shell whose
  mapping is wrong meets an answer rather than a silent mis-edit.
- `messages.rs` still holds no `usize`, no `std::ops::Range`, no `cfg`
  and no document type, and nothing under `core/bindings/` moved.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
  `cargo test`, and `cargo clippy --target wasm32-unknown-unknown -p
  keepclone-wasm -- -D warnings` are clean.
- `core/doc/architecture/document.md` and the API's page say how an open
  session is sealed now, with a `trap:` block if the answer surprises —
  it surprised two spikes.

# Evidence

- `doc/design-notes/2026-09-20-the-same-slice-through-a-worker.md`, "The
  finding nobody went looking for"
- `U010`'s `50-result.md` (finding 1, and its follow-up: "it wants a task
  of its own and this is the first sighting")
- `U009`'s `50-result.md` — the two refusals, the anchor across a remote
  edit, `caret_moved` and the undo step, the UTF-16 mapping in the shell
- `doc/design-notes/2026-09-20-working-over-the-bridge.md` — the
  operation shape, and why a struct with a `kind` is the string-keyed map
  in typed clothing
- `ADR-0030` (versions arriving under a live editor), `ADR-0039` r7/r12,
  `ADR-0027`, `ADR-0016`
- `frontend/lib/notes/domain/` — `EditorSession`, the rule state this
  replaces
