# Read the trash stamp before a keystroke without building the open note's whole Note

# Abstract

A note in the trash takes no edits, so the application checks for the
trash before every write into a note, each keystroke included. The
check needs one register: the trash stamp. To get it, the check builds
the whole `Note`: the title, every line, the labels, the pictures and
every meta key. On an open note that costs what B109 measured as a
Note read: about 100 µs on a 200-line note (`Account::note`, measured
in `40-log.md`; B109's 200 µs is the facade's Note read), run on every
keystroke.

# Context

## The path, at 26eabe0

```yaml
core/crates/keepclone-core/src/application.rs:
  359-369 write(): writes_into_the_note(command) ->
          refused_in_the_trash(command), ahead of the command itself
  693-705 writes_into_the_note: Edit, Undo, Redo, SetPinned,
          SetArchived, SetColour, AddLabel, RemoveLabel
core/crates/keepclone-core/src/application/notes.rs:
  66-86   refused_in_the_trash
  88-92   stands_in_the_trash: account.note(id) then
          Standing::of(&note).trashed_at
core/crates/keepclone-core/src/account/notes.rs:282-287
  Account::note: an open note answers session.note()
core/crates/keepclone-document/src/document.rs:136-150
  Document::note assembles every read; meta(key) at :128 answers one
core/crates/keepclone-core/src/application/views.rs:118-127
  Standing::of reads TrashedAt as an integer
```

## What it costs

B109's `40-log.md` "Note read": 202-215 µs on its 200-line note, flat
over the session, on the host. A steady keystroke at N = 1 costs
1.2-1.6 ms (B117). The check is therefore roughly a tenth of A0's ~0.9-1.1 ms Edit, of every
keystroke. It is paid once per keystroke and does not grow with N.

## Why before F117

It runs on every keystroke that goes through the phone shell, and the
fix is small: the document already answers one meta key on its own.
`T027` does not cover it. Its plan keeps single-note reads, "the trash
check" among them, and files this as a finding. It is independent of
`T027` and of `B118`, and can go before either.

## What answers it (decided in preparation)

`Account::note_meta(note_id, key)`: one register, read the way
`Account::note` picks its source. For an open note it reads the
session's document (`Session::document`, then `Document::meta`,
`document.rs:128`, implemented at `loro/document.rs:292` as one map
lookup). For a closed note it reads the stored row. It is the read
beside `set_note_meta`, under the same name. The check then counts a
note as trashed when that register holds an integer. That is the same
rule `Standing::of` applies (`views.rs:281`, `integer`).

Rejected:

- `Account::trashed_at(note_id)`. It would put ADR-0013's reading of
  the register into the account. Today that reading lives in
  `Standing`, above the account.
- A `Standing` built from registers. It would change what
  `project`, `card_of` and `order_key` are handed, which T027 fences
  off, to save one register read.

A closed note is decoded either way, and a write into it decodes it
again. Only the open note is on the keystroke path.

No `Document` trait change, no `Session` method and no message
change: the read exists (`Document::meta`), and `labels.rs:243`
already reads an open note's register through `session.document()`.

# Goal

The trash check before a write reads the trash stamp alone, and
answers exactly what it answers now.

# Acceptance Criteria

- `stands_in_the_trash` builds no `Note`. It reads the one register
  through `Account::note_meta`. The plan's grep lines settle this; no
  production counter is added to prove it.
- The check refuses exactly when the note's `Note.trashed_at` is
  `Some`, in every state: never trashed, trashed here while open
  (B105's stamp outside undo), trashed while closed, restored, trashed
  again, and a trash or restore pulled into the open note. Every
  command in `writes_into_the_note` is still refused `NoteInTrash`.
  The existing application tests pass unchanged, and a new test
  asserts that the refusal and `trashed_at` agree across those states.
- The Edit is measured on the host before and after on a 200-line note
  (`keystroke_over_a_session`, release, arms A0 and A). The log has
  the figures, and the Edit drops by roughly the account's read (measured:
  ~100 µs, see `40-log.md`)
  or the log names what took it.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- Found in `T027`'s preparation (2026-09-25; `30-plan.md`, Boundaries
  and "Findings to file").
- `core/crates/keepclone-core/src/application.rs:359-369, 693-705`
- `core/crates/keepclone-core/src/application/notes.rs:66-92`
- `core/crates/keepclone-core/src/account/notes.rs:282-287`
- `core/crates/keepclone-document/src/document.rs:128, 136-150`
- `B109`'s `40-log.md`: the Note read, 202-215 µs
- ADR-0013: the trash stamp the check reads
