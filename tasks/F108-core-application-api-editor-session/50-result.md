# Result

The editor half of the application API exists as messages, and the note
a person is writing now reaches their other devices without being
closed.

## What changed

```yaml
the seal (keepclone-sync):
  engine.rs   close()'s due-date half becomes bring_due_forward();
              seal_open_records() walks open_records and calls it
  pass.rs     sync_pass brings every open record due before it seals.
              The step list is twelve steps now, and says why step 7
              exists
the picture without a port (keepclone-core):
  image.rs             trait Image and PictureSize deleted; the module
                       says the shell measures
  account/attachments  attach_picture(note_id, bytes, width, height,
                       mime), synchronous. The declared mime decides
                       nothing and appears only in a refusal's reason
  lib.rs               Image and PictureSize out of the re-export
the vocabulary (application/messages.rs, additive):
  Command  +9   OpenNote CloseNote Note Edit Undo Redo HoldCaret
                ResolveCaret AttachmentBytes
  Reply    +5   NoteRead Edited CaretHeld CaretAt Bytes
  Failure  +11  NoteNotOpen NoSuchAnchor OffsetOutOfRange NoSuchLine
                NoSuchGap PictureTooLarge PictureTooManyPixels
                PictureUnreadable BlobNotYetStored BlobDeleted
                BlobAddressMismatch
  new types     Operation (24 variants), Mark, Note, Line, Span
the session (application/editor.rs, new):
  the commands, both conversions, the anchor table, the note a screen
  draws, and the AccountError -> Failure mapping
the events:
  refresh_open_notes records what it moved; Account::
  take_changed_open_notes drains it; Application::pass raises one
  NoteChanged { Remote } per id after the ViewChanged events, and
  write_and_follow raises NoteChanged { Local } for a command naming an
  open note
```

`F107`'s variants were not renamed, reshaped or reordered, and every
hunk in `messages.rs` and in `dispatch` is additive.

## The claims, and what pins each

```yaml
a second device sees an edit made with the note still open:
  a_second_device_sees_an_edit_the_first_made_with_the_note_still_open
  an_edit_after_a_pass_reaches_the_other_device_on_the_next_pass
a pass over an open note leaves the session whole (R1):
  a_pass_over_an_open_note_leaves_the_session_whole
  an_edit_pulled_into_an_open_note_does_not_cost_it_its_undo
a pass over an open note owing nothing queues nothing:
  a_pass_over_an_open_note_owing_nothing_queues_nothing
every operation reaches the session:
  every_operation_an_editor_needs_reaches_the_session
the refusals:
  an_edit_of_a_note_no_session_holds_is_refused
  an_offset_past_the_body_is_refused_and_nothing_is_written
  a_line_the_note_has_not_got_names_how_many_it_has
the note a screen draws:
  the_note_answers_a_screen_everything_it_draws
caret_moved ends the typing undo step:
  the_caret_moving_ends_the_typing_undo_step
undo/redo and the two registers:
  undo_and_redo_answer_what_the_next_one_will_do
the carets:
  a_caret_held_across_a_remote_insertion_lands_where_it_should
  a_caret_resolved_twice_is_no_such_anchor
  closing_the_note_drops_the_carets_it_held
  a_caret_of_another_note_is_no_such_anchor
the pictures:
  a_picture_attached_through_the_vocabulary_reaches_the_other_device
  the_bytes_of_an_attached_picture_come_back
  a_hash_the_account_does_not_hold_is_its_own_refusal
  a_picture_the_caps_refuse_is_refused_through_the_vocabulary
  and tests/attachments.rs, whose own claims stayed green
the events:
  an_edit_merged_into_an_open_note_says_it_came_from_elsewhere
  a_local_edit_says_which_command_of_this_shell_made_it
  a_pass_that_changes_no_open_note_raises_no_note_event
  a_list_command_on_an_open_note_tells_its_editor_too
  a_list_command_on_a_closed_note_tells_no_editor
the lead's amendment:
  a_second_start_leaves_no_session_open
  opening_a_note_that_is_already_open_keeps_the_session_it_has
```

## R1

The claim held, and was measured rather than assumed. No test binary
exited without a failure report at any point — the one failure this task
saw was an ordinary assertion (a checklist operation on a note that had
no second line), reported and fixed. A seal reads `record.document` into
a document of its own and never opens the shell's `Session`, so undo,
the anchors and the pending/armed state are structurally out of its way;
`a_pass_over_an_open_note_leaves_the_session_whole` resolves an anchor
and takes back a step across a pass, and the live pair does the same
over the wire.

## The gate

Run from the worktree root on the final tree; every line clean.

```text
cd core && cargo fmt --check                                  clean
cd core && cargo clippy --all-targets -- -D warnings          clean
cd core && cargo test                                         all green
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                          clean
cd core && cargo test -p keepclone-core --test application_editor
                                                              27 passed
cd core && cargo test -p keepclone-core --test application    38 passed
cd core && cargo test -p keepclone-core --test attachments    15 passed
cairn arch check                                              exit 0
```

Mechanical lines, each printing what it is specified to print: the four
greps print nothing, the ADR line prints `0`, the slice registry line
prints two, and both `git diff --name-only main...` lines print nothing.

## Written and compiled, not run

The live tests are `#[ignore]`d and were compiled but never run: this
worktree has no stack, and `doc/toolbox.md` treats a live run as a
by-hand check belonging to no test task. Two are new in
`tests/live_convergence.rs` —
`an_edit_made_with_the_note_still_open_reaches_the_other_device` and
`an_edit_from_elsewhere_lands_in_a_note_this_device_still_holds` — and
`tests/live_attachments.rs` now hands its numbers in. What runs them:

```sh
cd core && KEEPCLONE_SERVER_URL=<url> \
    cargo test -p keepclone-core --test live_convergence \
    --test live_attachments -- --ignored
```

## The pages made true in the same commit

`core/doc/architecture/application-api.md` (the editor session, the
sealing section and its trap block, `CreateNote`'s reason, the offsets
contract, the events, the "what is built" note),
`core/doc/architecture/document.md` (a seal is not a compaction, beside
the undo-stack trap), `core/doc/architecture/attachments.md` (the shell
measures; no port; the order of the checks),
`core/doc/architecture.md`, `core/doc/slices/application/application.md`
and `doc/adr/0038` — four ports, not five, with a dated revision.

## Proposed commit message

```text
feat(core): let a shell edit an open note, and push what it is writing

A note an editor held open was pushed by no pass: the cadence is
"sealed once this long has passed without another edit", so every
keystroke moved the due date past the next pass and only closing the
note brought it back. Two spikes hit it independently, and it blocked
the promise the product is measured against. Every pass now brings
the records a shell holds open due before it seals, and a seal reads
the stored record rather than the live session, so the undo stack and
the carets survive it.

On top of that the editor half of the application API: open and close
a session, the note a screen draws, one Operation variant per editor
operation, undo and redo with the two registers on every reply, the
carets the core holds across somebody else's edit, the pictures, and
NoteChanged for both origins.

The Image port goes with it. The shell measures a picked picture with
its platform's decoder and hands the numbers in, so the core calls
back into no shell and an attachment is an ordinary edit.

Closes F108
```
