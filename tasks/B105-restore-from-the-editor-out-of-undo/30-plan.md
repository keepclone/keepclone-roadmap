# Plan — B105

Core only. **No message changes**: no `Command`, `Reply`, `Failure` or
`Note` field moves, so the bindings are not regenerated and the task
does not need the runs-alone slot. The shell reads `can_undo` from the
note it re-reads after Restore, and draws the new answer unchanged.

## Analysis

```yaml
the path a Restore takes today:
  application.rs (write, Command::Restore):
    write_meta(note_id, TrashedAt, None)          # not on writes_into_the_note
  application/notes.rs (write_meta):  Account::set_note_meta
  application/notes.rs (trash):       write_meta(TrashedAt, Some(now)),
                                      Done and no write when already trashed (B087)
  account/notes.rs (set_note_meta):   apply_to_note(NoteWrite::Meta { key, value })
  account/notes.rs (apply_to_note):   an open session -> NoteWrite::on_session
  account/notes.rs (on_session):      session.set_meta / session.clear_meta
  keepclone-document session.rs:      run(editor::set_meta | clear_meta)
  editor/text.rs (set_meta, clear_meta): finish(document, true) -> commit()
                                      -> one undo step
the outside-undo shape already there:
  session.rs strip_labels:  document.commit(); editor::strip_labels
                            (uncommitted); commit_outside_undo() when it wrote;
                            no caret_moved(): toggle, armed edit, typing stay
  loro/document.rs:         commit_outside_undo = origin OUTSIDE_UNDO, which
                            the one UndoManager excludes; both stacks kept
who reaches an open session with the stamp:
  Restore:  F140's snackbar Restore and the "cannot be edited" snackbar's
            Restore (open_note_editor.dart restore(), editor stays open)
  Trash:    mobile closes the session first (_leaving), so only another
            shell, or a test (a_trashed_note_with_milk), reaches it
  a pulled trash or restore: an import, already no undo step
```

`F141`'s finding (Trash re-stamps a trashed note) is out of scope: B087
(6a34cb1) made `Application::trash` answer `Done` and write nothing for
a note already in the trash, and its test
`a_second_trash_keeps_the_first_stamp_and_pushes_nothing`
(`tests/application.rs`) pins it. `F127`'s
Evidence still cites the old line; that is F127's to correct, not this
task's.

## Implementation Strategy

The trash stamp is written through an open session in one commit
outside undo, whichever way it moves. The rule is keyed on the register
(`MetaKey::TrashedAt`) where the account picks the session path, so no
command can write the stamp as an undo step.

```yaml
D1 keyed on the register, in NoteWrite::on_session (open to veto):
  Meta { key: TrashedAt, value } -> session.write_trash_stamp(value);
  every other key as today.
  rejected:
    a new Account method called by trash()/Restore: set_note_meta with
      TrashedAt would stay an undo path, one refactor from coming back
    routing inside Session::set_meta/clear_meta: puts a product rule in
      a generic register write, and the editor's own SetMeta operation
      would change with it
    every register outside undo: pinned, archived and colour stay steps
      (apply_to_note's doc comment; description Q2) — a separate decision
D2 the session method (open to veto on the name):
  Session::write_trash_stamp(stamp: Option<MetaValue>)
    -> Result<bool, DocumentError>
  strip_labels' shape: commit what is pending, write uncommitted, then
  commit_outside_undo() when it wrote; says whether it wrote. Some sets,
  None clears; the value it already holds writes nothing. No
  caret_moved(): the pending toggle, the armed edit and the typing step
  stay, as for the strip — a restore is no edit at the caret.
  The uncommitted write sits in editor/ beside strip_labels
  (editor::write_trash_stamp), so the session method reads like the
  strip's.
D3 Trash as well as Restore: see the description, Q1. A Trash recorded
  as a step is unreachable while trashed (B087) and the first step
  reached after a Restore.
D4 the stored path (no session) is unchanged: on_stored keeps
  editor::set_meta / clear_meta; a stored note has no undo stack.
```

## Files to Modify

```yaml
core/crates/keepclone-document/src/session.rs:
  write_trash_stamp, documented as strip_labels is (why no undo step,
  what stays, the Loro split of an open typing group)
core/crates/keepclone-document/src/editor/text.rs (+ editor.rs re-export):
  write_trash_stamp, uncommitted, like strip_labels
core/crates/keepclone-core/src/account/notes.rs:
  NoteWrite::on_session routes TrashedAt; the doc comments on
  set_note_meta and apply_to_note say the trash stamp is the exception
  and why
core/crates/keepclone-document/tests/session.rs:
  the session method's own tests
core/crates/keepclone-core/tests/application_editor.rs:
  the behaviour tests below, beside B087's trash tests
core/doc/architecture/application-api.md:
  the undo sentence under "A note in the trash takes no write but its
  two ways out" (today: "A Restore sent here ... is an undo step of its
  own"); "A list command on an open note is an undo step" names the
  trash stamp as the exception
core/doc/architecture/document.md:
  the rule list ("Two writes of the session are no operation" -> three),
  the operation table row beside strip_labels, and a paragraph in the
  trap "A write the session makes on its own has to be kept out of
  undo" (its binds already cover account/notes.rs and session.rs; add
  none unless the executor finds a path it names that is not bound)
```

## Task Checklist

1. Baseline: `cargo fmt --check`, `clippy`, `test` counts, before any
   edit (once the lead frees a target directory).
2. Write the behaviour tests and see each red on today's code:
   - a note opened from the trash and restored with no edit made reads
     `can_undo` false; Undo and Redo leave it live
   - "milk" typed, Trash sent with the note open, Restore: the next Undo
     answers `Edited` and the note reads "" and live; Redo reads "milk"
     and live; `can_redo` false after it
   - the same with the trash pulled from another device
     (`milk_trashed_there`) and the Restore sent here
   - a Trash sent with the note open, with nothing typed before it,
     leaves `can_undo` false once the note is restored
3. Tests that must stay green, red-checked by mutation where cheap:
   - Trash and Restore on a closed note write and stamp as before
   - pinning an open note is still an undo step (add a test if
     none pins it)
   - `write_trash_stamp` writing the value already held commits nothing
4. `Session::write_trash_stamp` and `editor::write_trash_stamp`.
5. Route `TrashedAt` in `NoteWrite::on_session`; update the two doc
   comments.
6. The three doc places; grep the docs for any other sentence calling a
   Restore or a Trash an undo step.
7. The gate.

## Boundaries

```yaml
- no Command, Reply, Failure or Note field changes; bindings/ and
  mobile/ untouched (no regeneration: this task has no runs-alone slot)
- pinned, archived, colour and rank written through a session stay undo
  steps; set_note_meta's signature does not change
- Application::trash and its already-trashed no-op (B087) stay as they
  are; writes_into_the_note does not gain or lose a command
- Session::set_meta / clear_meta and editor::set_meta / clear_meta keep
  their undo behaviour; the account's NoteOperation::SetMeta is not
  touched
- Loro's UndoManager setup in loro/document.rs is not touched:
  commit_outside_undo is the mechanism, not a new origin
- the stored-note path in apply_to_note is unchanged
- no ADR edit: ADR-0013 (the stamp) and ADR-0039 r9 (undo is the
  person's edits) already say what this makes true
```

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # green; count
                                                          # = baseline + new
grep -n "write_trash_stamp" core/crates/keepclone-core/src/account/notes.rs
                                   # the TrashedAt arm of on_session
grep -n "takes that one and trashes" \
  core/doc/architecture/application-api.md   # returns nothing
git diff --stat -- core/bindings mobile       # empty
```

Every new behaviour test was seen red before the fix (40-log.md names
each), and the acceptance criteria in 10-description.md hold.

## Risks

- **Loro's transform of an older step over an outside-undo change to
  the same map.** A step made before the trash that wrote another
  register (a pin) is undone after a Restore without touching the
  stamp. What shows it: an undo after Restore that reads `trashed_at`
  set. The pinned-then-trashed case is worth one test if the executor
  doubts it.
- **An open typing group across a pulled trash and a Restore** splits
  into two steps (B080's measurement): typing before and after the
  Restore undo separately. Accepted, as for the strip.
- **A shell that relied on Undo after Restore** — none does; mobile has
  no such path.
