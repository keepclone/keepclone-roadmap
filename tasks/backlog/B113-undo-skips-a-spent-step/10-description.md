# Skip a spent undo step, so one Undo press always takes something back

# Abstract

An undo step can be *spent*: what it would take back is already gone
by another route. Undo still answers `changed: true` for it, draws
nothing new, and the step the person meant is one press further down.
Two paths reach it today:

```yaml
picture (after B101):
  type, attach a picture, delete it from the viewer (outside undo,
  B101), press Undo: nothing visible; press again: the typing goes
label (B080):
  a step that put back a label purged since: the undo restores the id,
  strip_purged_labels takes it off again in the same write
```

The dead press also writes a Loro change, so it seals and syncs a
no-op delta.

# Context

```yaml
loro (loro-internal 1.16):
  undo.rs:1119,1132  fn undo step 3 transforms with left_prior = true,
    and MapDelta::transform drops a key only when !left_prior: the
    attach's undo keeps its delete of the already deleted key
  MapHandler::delete_with_txn emits a delete op for a missing key, so
    the peer's counter moves, perform counts the press as executed and
    pushes a redo item; it never reaches Loro's "no-op undo" loop
  redo: the spent step's redo recomputes to an empty diff and Loro
    skips it (B101 40-log.md) - checked there for the picture only
core, at f14ed83:
  keepclone-document/src/session.rs:495-500  Session::undo:
    caret_moved, document.undo(), keep_ticked_items_whole, Ok(undone)
  keepclone-core/src/account/notes.rs:351-376  Account::edit_note:
    undo/redo, then strip_purged_labels when edit.changed; the doc
    comment says "A step holding nothing else is spent and still
    answers changed" - the accepted B080 behaviour this task retires
```

`B112` (placed before this task) takes the attach out of undo, by
the maintainer's decision of 2026-09-24. After it there is no attach
step to be spent, so the picture path no longer reaches a dead press
and `B112` pins that; the label path is what this task alone covers,
and the loop still guards any spent step a later write outside undo
leaves behind.

B101 accepted the dead press as its plan's first Risk and left it to
the maintainer (its `50-result.md`, "one deviation from the plan's
analysis"). Keep's Undo never costs a press that shows nothing.

The B101 reviewer prototyped the fix: `Session::undo` loops while
`document.undo()` answers true, the note is unchanged and `can_undo()`;
the same loop wraps undo-plus-strip in `Account::edit_note`, because
the label step only turns out spent after the strip. Redo is checked
for symmetry.

## Open question

What "the note is unchanged" compares. The note's visible state (the
value the shell draws) before and after is the honest test, and costs
a read per press; Loro's frontiers move on the dead press, so they
cannot answer it. Whether a pressed-through spent step still leaves
its no-op change in the document to be synced (the loop skips the
press, not the write) is to be measured, not assumed.

# Goal

Every Undo press that answers changed changes what the person sees,
and the edit below a spent step is taken back by the first press.

# Acceptance Criteria

- Type, attach, delete the picture, Undo once: the typing is taken
  back (a core test through the application API). `B112` lands this
  one; if it has, the test stands and this criterion is met by it.
- A step that only restored a since-purged label is skipped the same
  way, and the step below it is taken by the same press.
- A spent step with nothing below answers unchanged, and `can_undo`
  then reads false.
- Redo after such a press is symmetric: no dead Redo press, and the
  deleted picture or the purged label never comes back.
- The doc comment on `Account::edit_note` and `document.md` say what
  is true after the change.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` clean.

# Evidence

- B101's `40-log.md` ("the first undo after the delete is a dead
  press", the measured undo/redo sequence) and `50-result.md`
- `core/crates/keepclone-document/src/session.rs:495-507`
- `core/crates/keepclone-core/src/account/notes.rs:340-376, 838-845`
- loro-internal 1.16 `undo.rs:1119,1132`
