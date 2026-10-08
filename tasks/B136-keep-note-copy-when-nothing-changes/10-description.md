# Keep the open note's in-memory copy when a change changes nothing

# Abstract

While a note is open, the app keeps a ready-to-edit copy of it in memory
so that each keystroke does not rebuild it from storage. A change to the
open note that changes nothing, such as picking the colour it already
has, throws that copy away, so the next keystroke rebuilds it; and a
note opened only to be read never gets a copy, so every five-second
sync tick rebuilds it several times. Each rebuild costs more the longer
the note has been edited: about 3 ms after 1,600 keystrokes on a
computer.

# Context

## The path, at 4c3c7f6b

```yaml
core/crates/keepclone-sync/src/engine.rs:
  221-230  KeptDocuments::take: the slot is emptied whatever follows
  334-348  Kept::held_as: "asked only of a merge that applied something"
  1220-1228 merge_edit: the copy is taken, or the row decoded
  1231-1236 a pending import is refused (B050)
  1237-1241 if !imported.applied { return Ok(false) }: the copy it took,
            or the document it decoded, is dropped
  1242-1249 otherwise the row is written and the copy kept
  1477     a_write_that_applies_nothing_builds_no_editing_form pins the
           drop for a document the merge decoded itself
core/crates/keepclone-core/src/account/notes.rs:
  383-405  edit_note: writes the session whatever the operation did
  532-556  refresh_open_note: writes the session back whether or not
           the import applied anything
  558-578  nothing_reached: skips the refresh only while a copy
           describes the row
  1236-1253 apply_to_note: an open note's write goes to write_note
           whatever the write did (T031 lists "apply_to_note's
           open-session branch writes unconditionally")
```

## What reaches it

`B117` made the refresh skip an open note the kept copy still describes
(`nothing_reached`), so a tick that moves nothing no longer writes a
note that is being typed in. `B117` did not change `merge_edit`. Two
kinds of write still reach its early return:

- **A write that changes nothing while a copy is in the slot.** Picking
  the colour the note already has from the editor's palette sends
  `SetColour` with that colour (`note_editor_screen.dart`,
  `_openColours`), as Keep's palette lets a person tap the ticked
  colour. A meta write that sets the value already there, taking off a
  label the note does not carry, an operation that changes nothing:
  each drops the copy, and the next keystroke decodes the row.
- **A write that changes nothing while no copy is in the slot.** A note
  opened and not typed into has none: opening fills the session, not
  the engine's slot. A pull that wrote the open note's row leaves the
  copy describing old bytes. In both, `nothing_reached` answers no, the
  refresh decodes the row, imports nothing, writes, and `merge_edit`
  decodes the row again and keeps nothing. So every tick after it does
  the same, and the count of pictures and the transfer's walk each
  decode the open row too, until a keystroke fills the slot. Read from
  the code, not counted; the tests the plan names count it.

Each decode costs, at B109's figures, 0.24 ms at the start of a session
and about 3 ms after 1,600 keystrokes, on the host.

## Relation to B050

`B050` (done) makes `merge_edit` refuse a pending local import, so
`!applied` there now means "nothing applied, nothing waits": the
document the merge holds is still exactly the row's decode. That is the
fact keeping it rests on.

## Decided

Under a lead, without the maintainer; each is open to veto in
`30-plan.md`.

- Decided: the fix is at `merge_edit`, one site for every caller,
  rather than stopping each caller writing a document that changed
  nothing (V1).
- Decided: a merge that applied nothing to an open record keeps the
  document it holds, whether it took it from the slot or decoded it
  (V2). The second half covers the note opened only to read.
- Decided: it is a bug worth its change. It is one line of behaviour at
  one site, and the read-only case costs on every tick.

# Goal

A write into an open note that changes nothing leaves a copy of the
note in the slot: the one that was there, or the one the write decoded.
The next keystroke, and a tick that moves nothing, do not decode the
row.

# Acceptance Criteria

- A command that changes nothing on an open note whose copy is in the
  slot (the colour it already has) leaves the keystroke after it
  decoding no note row.
- A note held open and not typed into is decoded by at most the first
  tick after it opens; a tick after that, which moves nothing, decodes
  it not at all. The same holds after a pull reached the open note and
  the refresh brought it in.
- A local edit refused as pending leaves no copy that a later write or
  tick reads.
- A write that changes nothing, made from the session into a row a pull
  wrote before the refresh ran, does not keep what the pull brought
  from reaching the session.
- `B117`'s tick tests and `B050`'s refusal tests keep their counts and
  answers.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- Found in `B117`'s preparation (2026-09-25; `30-plan.md`, Analysis
  and "Rejected on the way") and its execution (`50-result.md`,
  Findings).
- `B050`'s result: "B136 can now rely on `!applied` meaning nothing
  waits".
- `core/crates/keepclone-sync/src/engine.rs:1197-1249`, `:334-348`,
  `:1477`
- `core/crates/keepclone-core/src/account/notes.rs:532-578, 1236-1253`
- `mobile/lib/notes/editor/note_editor_screen.dart`, `_openColours`
- `B109`'s `40-log.md`: the row decode grows with the keystrokes held
