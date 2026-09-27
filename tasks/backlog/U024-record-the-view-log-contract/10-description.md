# Decide whether the view a keystroke names deserves a decision of its own

**Held for the maintainer:** whether the contract between the core and
every shell about which view an edit names is a decision on record. The
options are below; this task does not answer it.

# Abstract

Every edit a shell sends names the view it was computed against; the
core rebases it through what landed since, or refuses it
`ViewOutOfDate` with nothing written, and never issues a view number
twice for a note in a process (the floor). A second shell — the browser
client `F099` — has to honour exactly this, or typing lands in the
wrong place or is lost. Today no ADR records it: it lives on the core's
API page and in the tasks that shaped it (`B041`, `B151`, `B155`), and
`B152` built the shell's side on it. Whether that is enough, or the
contract deserves a record that binds every shell, is the question.

# Context

Found in `B152`'s preparation, 2026-09-27; read at b79caf1f.

```yaml
where the contract is written:
  core/doc/architecture/application-api.md:
    "An offset is counted in the view the operation names" (~876-900):
      an Edit and a HoldCaret name a view; a view the core no longer
      holds, or a line-indexed operation against a moved one, is
      ViewOutOfDate with nothing written; no retry, the shell reads
    ~905-910: at most 64 unseen changes kept per open note
    ~928-945: a view number is never issued twice for a note in a
      process; the floor; every view drawn before a close, a Start or
      a fork reset is ViewOutOfDate, 0 included
  core/crates/keepclone-core/src/application/view_log.rs: the code
  mobile/doc/architecture/editor.md: the Flutter shell's side (B152's
    resend where the note did not move, and the sentence where it did)
the tasks that shaped it:
  B041 (done): land an edit where it was typed when the field is older
    than the core - the view log and the rebase
  B151 (done), B155 (done): a view drawn before a fork reset or a
    close-and-reopen is refused whatever its number - the floor
  B152 (done): the shell keeps typing refused for a retired view
the decisions near it:
  ADR-0038: one Rust core, a shell per platform - says the core owns
    the rules, not this one
  ADR-0039: a note is a CRDT document of our own - the document, not
    the editing session's offsets
  doc/adr/: no record names a view, ViewOutOfDate or the floor
    (grep at b79caf1f)
```

Why it might matter: a shell author reads `doc/adr/` for what binds
them (`cairn adr for <path>`), and `cairn context` on the view log or
the editor hands out no decision for this contract. The rule that an
edit's offsets are in the shell's view and not the document's, and
that a refusal writes nothing, is the kind of cross-shell promise a
record would carry with its reason and its rejected alternatives (the
core holding a copy of what the shell drew; line numbers rebased).

## The options

**A. Record it: an ADR for the edit-names-its-view contract.**

- For: the browser shell (`F099`) and any later one find it where
  binding rules are looked for; its alternatives (why the core does
  not keep a copy of the drawn text, why a line index is not rebased)
  are argued once; `cairn adr for` binds it to `view_log.rs` and both
  shells' editors.
- Against: one more record to keep true while `T044` may still narrow
  the line-indexed refusal; the API page already says it in full.

**B. Leave it on the API page, with a trap binding the shells.**

- For: nothing new to keep; the page is where the core's commands are
  already specified; a `trap:` block can bind the shell paths.
- Against: an API page is description, not decision: a later change to
  it is not held to "talk it through before writing it down", and the
  reasons live in done tasks nobody reads.

**C. Fold it into an existing record** (ADR-0038's revision, as what
the core owns of editing).

- For: no new record; ADR-0038 already says the rules are the core's.
- Against: ADR-0038 is about the split, not about one command's
  contract; the revision would carry detail its other readers do not
  need.

## Open questions

- Which of A, B, C.
- If A: whether the floor (never a view number twice) belongs in the
  same record or stays API detail.

# Goal

The maintainer has said whether the view contract is a decision on
record, and where it lives; if it is, the record (or revision) is a
follow-up task, not this one.

# Acceptance Criteria

- The choice is written in this task, with the reason.
- If A or C: a task for the record exists and this one names it; if
  B: the trap exists or a task for it does.

# Evidence

- `core/doc/architecture/application-api.md` (the sections above) and
  `core/crates/keepclone-core/src/application/view_log.rs` at b79caf1f
- `doc/adr/` at b79caf1f: no record names the view, `ViewOutOfDate` or
  the floor
- `B041`, `B151`, `B155`, `B152` (done)
- `B152`'s preparation, 2026-09-27
