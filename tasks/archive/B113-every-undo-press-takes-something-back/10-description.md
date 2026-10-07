# Make every Undo press take something back

# Abstract

When the last undo step only put back a label that has since been
deleted, pressing Undo restores the label and removes it again at once,
so nothing visible happens. The person has to press Undo a second time
to take back their edit. An enabled Undo that does nothing reads as
broken.

# Context

```yaml
loro (loro-internal 1.16):
  undo.rs:1119,1132  fn undo step 3 transforms with left_prior = true,
    and MapDelta::transform drops a key only when !left_prior: the
    step's undo keeps its delete of an already deleted key
  undo.rs perform (781-948): a step counts as executed when the
    peer's counter moved; a delete of a missing key moves it, so the
    press answers true and pushes a redo item. Loro's own "no-op undo"
    loop only skips a step that writes no op at all
core, at 6107205a:
  keepclone-document/src/session.rs:556-568  Session::undo / redo:
    caret_moved, document.undo(), keep_ticked_items_whole, Ok(undone)
  keepclone-core/src/account/notes.rs:380-415  Account::edit_note:
    labels read first, undo/redo, then strip_purged_labels when
    edit.changed; the doc comment says "A step holding nothing else is
    spent and still answers changed" - the accepted B080 behaviour this
    task retires
  keepclone-core/tests/application.rs:3131-3224  three tests pin it
    today: a spent undo and a spent redo answer changed: true, and the
    title edit below a spent step needs a second Undo
```

The label path, today: the person types a title, takes label L off the
note, and purges L from the labels screen. The purge takes L's ids off
the open note outside undo (`Session::strip_labels`). Undo then puts
L's ids back (Loro restores the step as it was), and `edit_note` strips
them again in the same write. The reply is `Edited { changed: true }`,
the note looks the same, Undo stays lit, and the second press takes
the title back. The spent step's write (ids put back and taken off)
goes into the document and is sealed to the server with the next
delta, as ciphertext like any change.

`B112` and `B101` (both done) took a picture's attach and removal out
of undo, so the picture path no longer reaches a spent step;
`the_first_undo_after_a_picture_delete_takes_the_typing`
(`tests/application_editor.rs`) pins it. Other spent steps remain
possible wherever a write outside undo or another device's write lands
on what a step wrote (`document.md`, "A write the session makes on its
own has to be kept out of undo": "its undo writes the value again,
answers changed and shows nothing").

B101 accepted the dead press as its plan's first Risk and left it to
the maintainer (its `50-result.md`, "one deviation from the plan's
analysis"). That Keep never shows such a press is not recorded in this
repository and was not checked on Keep; the task rests on the press
itself: a lit Undo that changes nothing.

Decided in preparation (defaults open to veto, `30-plan.md`):

- "The note is unchanged" compares the note as `Session::note()` reads
  it, with its edited time (`updated_at`) left out: every spent step
  stamps a change, so the time always moves.
- The loop skips the press, not the write: a skipped step's change
  still goes into the document and syncs, inside the same write as the
  step below. Loro has no way to drop a committed change.
- A spent step at the bottom of a stack still costs one press, which
  answers unchanged and greys the button. Knowing a step is spent
  needs running it.

# Goal

Every Undo or Redo press that answers changed changes what the person
sees, and the step below a spent step is taken by the same press.

# Acceptance Criteria

- Type, attach, delete the picture, Undo once: the typing is taken
  back (a core test through the application API). Met by `B112`'s
  test, which still passes.
- A step that only restored a since-purged label is skipped, and the
  step below it is taken by the same press, which answers changed.
- A step spent by a write that is not a label strip (another device's
  write, or the session's own write outside undo) is skipped the same
  way.
- A spent step with nothing below answers unchanged, and `can_undo`
  then reads false. The same holds for Redo and `can_redo`.
- No Redo press answers changed without changing the note, and a
  purged label never comes back through Redo.
- The doc comment on `Account::edit_note`, `document.md` and
  `application-api.md` say what is true after the change.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` clean.

# Evidence

- B101's `40-log.md` ("the first undo after the delete is a dead
  press", the measured undo/redo sequence) and `50-result.md`
- `core/crates/keepclone-document/src/session.rs:556-568`
- `core/crates/keepclone-core/src/account/notes.rs:380-415, 1248-1255`
- `core/crates/keepclone-core/tests/application.rs:3131-3224`
- loro-internal 1.16 `undo.rs:1119,1132` and `perform`
