# Log

## Baseline (P1.0), before the first edit

Worktree: `{keepclone}/keepclone/.claude/worktrees/agent-adaa707ae3c575a2f`,
branch `feat/F108-editor-session` cut from `main` at `64e6030`.

```text
cd core && cargo fmt --check                            clean (no output)
cd core && cargo clippy --all-targets -- -D warnings    clean
cd core && cargo test                                   exit 0, all green
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                    clean
```

The defect, as the baseline shows it: `grep -rn "open is pushed by no
pass" crates doc` finds four places (two_devices.rs:262,
application.rs:742, application.rs:1070, application/notes.rs:29) — the
rule three files were written around.

## The inverse, measured rather than assumed (P1.3)

Before writing the fix down as done, the one line that is the fix —
`self.seal_open_records()?;` in `sync_pass` — was commented out and the
new test binary re-run. Four of its five seal tests fail without it, and
the shapes are exactly the two spikes reported:

```text
a_second_device_sees_an_edit_the_first_made_with_the_note_still_open
  Err(NoSuchNote) on the second device
an_edit_after_a_pass_reaches_the_other_device_on_the_next_pass
  Err(NoSuchNote)
an_edit_pulled_into_an_open_note_does_not_cost_it_its_undo
  Err(NoSuchNote)
a_pass_over_an_open_note_owing_nothing_queues_nothing
  0 rows after the first pass, 1 after the second — the note goes out
  only once the clock has run past the cadence with nobody typing
```

The line was put back and the binary is green again.

## Decisions beyond the plan

- **`AccountError::OutOfBounds(DocumentError)`.** The plan has
  `editor.rs` map a bounds failure to `OffsetOutOfRange`, `NoSuchLine`
  or `NoSuchGap`, but there was nothing left to map: `From<DocumentError>
  for AccountError` flattened every document error into
  `Record(String)`, so the numbers were gone before the application
  layer saw them. One variant was added that keeps the three bounds
  errors whole, and the `From` impl routes exactly those three into it;
  everything else still becomes `Record`. Nothing asserted on `Record`
  for a bounds error, so no existing test moved. `keepclone-document` is
  untouched.
- **`Command::Note` needs the note open.** The plan does not say, and
  `Account::note` reads a closed note happily. It refuses with
  `NoteNotOpen`, because `can_undo`/`can_redo` are a session's and there
  is no honest answer for a note no session holds — and because it makes
  the amendment's "a command naming a note closed this way answers
  `NoteNotOpen`" true of every editor command without an exception.
- **`Start` may refuse.** Closing a session writes (it brings the
  record's due date forward), so `close_open_notes` can fail on storage.
  `Start` answers `Refused` rather than `Started` in that case; the
  views are cleared first either way. The page's old "`Start` refuses
  nothing" sentence is corrected.
- **Three new readers on `Account`**, none of them in the plan's list
  and each one line: `note_history` (the two registers a reply carries),
  `close_open_notes` / `open_note_ids` (what `Start` needs),
  `holds_note_open` (what the local `NoteChanged` needs).
- **`Line.indented` is read off `Order`, not `Line::is_nested()`.**
  `Order::of` applies the unreadable-placement rules, so two devices
  agree about which line is nested; the raw attribute does not. With
  checkboxes hidden the document holds no placement at all, so both
  answer the same there.
- **`attach_picture` keeps `ImageUnreadable` exported** as the plan
  says, but with the trait gone nothing in the crate constructs it any
  more. Left as the plan directs; see follow-ups.

## What the plan got wrong

- **`tests/attachments.rs` loses two claims, not none.** P1.7 lists four
  refusals to keep; the file also had
  `a_picture_no_shell_can_measure_is_refused_and_nothing_is_sealed` and
  two `image.measured()` assertions, and all three were claims about the
  port rather than about a rule. They are gone, and the file gained
  `the_entry_carries_the_sniffed_type_and_not_the_declared_one` — veto
  #10's claim, which nothing pinned before.
- **The pass's step list is twelve steps, not eleven.** The plan says
  "nothing else in the order of the eleven steps moves"; inserting the
  seal makes it a twelfth and renumbers steps 7 to 11.

## Follow-ups

- `is_image` (`mime.starts_with("image/")`) and the `LineHeading ->
  Heading` conversion are each written twice now, in `cards.rs`/
  `preview.rs` and again in `editor.rs`. The boundary said not to touch
  the list's files this week; a later pass should make one of them
  `pub(super)` and delete the copy.
- `ImageUnreadable` is exported from `keepclone-core` and nothing in the
  workspace constructs it any more. Either the browser shell's measure
  wrapper will, or it should go.
