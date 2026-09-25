# Read the trash stamp before a keystroke without building the open note's whole Note

# Abstract

A note in the trash takes no edits, so the application checks for the
trash before every write into a note, each keystroke included. The
check needs one register: the trash stamp. To get it, the check builds
the whole `Note`: the title, every line, the labels, the pictures and
every meta key. On an open note that costs what B109 measured as a
Note read: about 200 µs on a 200-line note, run on every keystroke.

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
1.2-1.6 ms (B117). The check is therefore roughly a seventh of every
keystroke. It is paid once per keystroke and does not grow with N.

## Why before F117

It runs on every keystroke that goes through the phone shell, and the
fix is small: the document already answers one meta key on its own.
`T027` does not cover it. Its plan keeps single-note reads, "the trash
check" among them, and files this as a finding. It is independent of
`T027` and of `B118`, and can go before either.

## Open question

What should answer the question: an `Account` read of one meta key
(`trashed_at(note_id)`), which takes the session's document for an
open note and the stored row for a closed one? Or `Standing` read from
the document's registers instead of from a `Note`? A closed note is
decoded either way, and a meta write into it decodes it again. Only
the open note is on the keystroke path.

# Goal

The trash check before a write reads the trash stamp alone, and
answers exactly what it answers now.

# Acceptance Criteria

- An Edit into an open note does not build a `Note` for the trash
  check. A test or a counter shows it.
- Every command in `writes_into_the_note` is still refused
  `NoteInTrash` on a trashed note, open or closed. The existing
  application tests pass unchanged, and a missing case is added.
- The Edit is measured on the host before and after on a 200-line note
  (`keystroke_over_a_session`), and the figures are in the log.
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
