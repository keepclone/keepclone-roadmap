# D045 plan

Prepared 2026-10-18 at main `08e5928e`. Docs and code comments in the
core only: no behaviour, message or binding change. ADR-0043 r3 ("a
refusal writes nothing") is about `ViewOutOfDate`, which is refused
before the session moves, and stays true; no ADR changes.

One finding for the lead, outside this task: a picture whose attach the
store refused stays on the open session, and the next pass's refresh
stores the entry without its bytes (Analysis, "The picture case").

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| 1 | The trap is a new `###` heading in `core/doc/architecture/application-api.md`, under "The editor session", right after "What `Start` does to a session". | That section documents the session, its close and `Start`; the trap's subject is the session. `sync.md`'s B050 trap is about one refusal and already true. | A heading in `sync.md` beside the B050 trap: it would bind the account's write paths from a page about the engine. |
| 2 | The block binds `account/notes.rs`, `account/attachments.rs`, `account/labels.rs`, `application/editor.rs` and `mobile/lib/notes/editor/open_note_editor.dart`. | Each holds a write through an open session, or (the mobile file) the lock that rests on this fact. Core pages already bind mobile files (`bindings.md`, two traps in `application-api.md`). | Bind the core files only: `cairn context` on the mobile editor would not show it. |
| 3 | The five untrue sentences (two in the doc, three in code comments) are corrected in this task. | Same fact, same pass; each is a short clause. The goal says no sentence says a refused write moved nothing without saying of what. | Correct only the two doc sentences; the comments stay wrong. |
| 4 | No test is added. The executor confirms each claim against the code, with a throwaway probe where reading is not enough, and commits none. | A doc task; the behaviour is unchanged and a rollback task, if filed, will change it and test it. | Add a core test pinning that a refused write leaves the read ahead and the next refresh stores it. |
| 5 | The trap names the picture case as a defect in plain words, with the task id the lead files for it; it does not present it as intended. | Keep docs true: the behaviour exists today. Saying nothing would leave the trap's general rule silent on its worst consequence. | Leave the picture case out of the trap until it is fixed. |
| 6 | `mobile/doc/architecture/editor.md` is left alone. Its third-cause paragraph says the session's text "is lost at the close unless it was copied out"; a pass can store it first. | `B200` (in progress) edits that page; the sentence is the shell's, and the core trap bound to the mobile editor carries the fact. | Correct that sentence here, colliding with `B200`. |

## Analysis

### What the code does today (08e5928e)

Every write that changes an open note changes its session first and
then stores the session's whole document. When the store refuses the
write (a storage fault, `B050`'s refusal of an import that would wait),
the transaction rolls back and the session keeps the change.

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  462-484   edit_note: run_on_session (498-521) moves the session, then
            self.engine.write_note(note_id, session.document())?
            (Edit, Undo, Redo all come here)
  1402-1421 apply_to_note: write.on_session(session)? then write_note
            (pin, colour, archive, labels, the trash stamp)
  359-364   note: an open note is read from its session
  338-356   listed: an open note's card too
  623-647   refresh_open_note: nothing_reached (661-667) is false while
            the session is ahead of the kept copy, so it imports the
            row and writes session.document()
  406-409   close_note: the session is removed, then the seal
  612-621   reopen_reset_note: the session is removed
  414       close_open_notes' comment: "Nothing written is lost — every
            operation was stored as it was made"
core/crates/keepclone-core/src/account.rs:
  395-416, 442-448 record_stepped -> bring_open_notes_up ->
            refresh_open_notes, in every record step of a pass
  484       close's comment: "An open note's edits are already stored."
core/crates/keepclone-core/src/account/attachments.rs:
  177-208   attach_picture: session.add_attachment, then
            write_note_with_blob (entry and bytes in one transaction)
  216-234   remove_attachment: session.remove_attachment, then
            write_note_removing_blob (entry and the blob's delete)
core/crates/keepclone-core/src/account/labels.rs:
  141-144   purge_label's comment: "a rollback does not put them back,
            and the strip lands with the note's next write, as after
            any failed write to an open note"
core/crates/keepclone-core/src/application/editor.rs:
  314-344   edit: run, then account_for only when Ok; the reply is
            Refused (edited, 566-587)
  383-392   rewind: the same for undo and redo
  217-218   close_note's comment: "every operation was written as it
            was made"
  250       close_every_editor's comment: "Closing seals, so nothing
            written is lost"
core/doc/architecture/application-api.md:
  780-783   "A refused write command moved nothing, so it reprojects
            nothing and raises nothing"
  1211-1214 "Closing seals, so nothing a person wrote is lost — every
            operation was already stored"
```

What follows, the claims the trap makes:

- A read of the note and its card answer the session: text the row
  does not hold.
- The next write of that note the store takes stores the change with
  it: the next edit, or the refresh in the next record step of a pass.
  A fault that stays refuses those too.
- A close, a `Start`, a sign-out or a fork reset before that drops it.
- The session's undo stack holds a step for a change the row never
  got; a refused undo or redo has moved the stack.
- The refused command reprojects nothing and raises nothing; the change
  shows at the next read or reprojection.

### The picture case

`write_note_with_blob`'s own comment (`keepclone-sync/src/engine.rs`
970-972) says "an address never reaches a note without bytes behind it,
which is the one thing content addressing cannot recover from". A
refused attach breaks that: the blob rolls back, the session keeps the
entry, and the next write the store takes (an edit, or a pass's
refresh) stores the entry through `write_note`, without bytes. The shell has told the person the picture did not go on
(`B156`). A refused remove is the milder twin: the next write takes the
entry off without queuing the blob's delete. Neither is this task's to
fix; the trap names them (veto 5) and the lead files the task.

## Implementation Strategy

Write one trap, then make the five sentences true by naming the
exception in each, pointing at the trap. The trap states behaviour, not
a rule to keep: if the core later rolls the session back, the trap is
rewritten by that task.

Rejected: a trap in `sync.md` (veto 1); a separate trap per write path
(one fact, one heading); fixing the picture case here (behaviour
change, outside a doc task).

## Files to Modify

```yaml
core/doc/architecture/application-api.md:
  the new heading, trap block and prose under "The editor session";
  780-783 and 1211-1214 made true, each pointing at the new heading
core/crates/keepclone-core/src/account/notes.rs:
  414, close_open_notes' comment
core/crates/keepclone-core/src/application/editor.rs:
  217-218 close_note's and 250 close_every_editor's comments
core/crates/keepclone-core/src/account.rs:
  484, close's comment
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Confirm each claim in Analysis against the code; a claim that does
   not hold is left out of the trap and logged.
3. Write the heading (a claim, as `traps/schema.yml` asks), the block
   and the prose, including the picture case with the lead's task id
   (stated plainly, with no id, if none was filed).
4. Correct `application-api.md` 780-783 and 1211-1214.
5. Correct the three code comments.
6. Run the checks below.

## Boundaries

- No behaviour change anywhere: no `.rs` line outside a comment, no
  test, no message or binding change.
- Nothing under `mobile/` changes, `mobile/doc/architecture/editor.md`
  included: `B200` is editing it (veto 6).
- `core/doc/architecture/sync.md` is not edited: its B050 trap is true
  as written.
- `purge_label`'s comment in `account/labels.rs` stays: it is true.
- No ADR changes. If the trap's prose seems to need ADR-0043 changed,
  stop and log it.
- The trap claims nothing about the view log after a refused edit
  (`account_for` runs only on success); what a shell's next offset
  means then has not been read through.
- No history narration: the trap says what the code does, not that the
  docs used to say otherwise.

## Definition of done

Checks:

```bash
cairn arch check
cairn context core/crates/keepclone-core/src/account/notes.rs
cairn context mobile/lib/notes/editor/open_note_editor.dart
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
```

`cairn adr check` does not apply: no record changes.

Assumptions about the tree:

- I expect "A refused write command moved nothing" once in
  `core/doc/architecture/application-api.md`, and "every operation was"
  in that page, `account/notes.rs` and `application/editor.rs` only.
- I expect no trap in `core/doc` about a refused write leaving the
  session ahead.
- I expect `edit_note`, `apply_to_note`, `attach_picture` and
  `remove_attachment` to move the session before the store write, as
  quoted above.

## Risks

- The refresh may not store the change in some case (the kept copy's
  state after a rolled-back write). Shown by step 2's confirmation; the
  trap then says what does.
- The lead's picture task may change the picture case before this
  lands. Shown by the task's status at execution; the trap then
  describes the code as it is.
- `B200` lands a change to `editor.md` that rewords the third cause.
  No effect on this task's files.
- `B235` (in review) and other open tasks also edit
  `application-api.md`, in other sections. Shown as a conflict at
  rebase; the sections do not overlap.
