# Keep hiding, unticking and pasting from slowing down on long checklists

# Abstract

Hiding checkboxes, Untick all and pasting several lines (into a
checklist or a plain note) re-read the whole note once or more for
every line they change, so their cost grows with the number of lines
times the note's length; hiding a 1,000-line list reads the note
thousands of times. T072 removed the same cost from Show checkboxes
and left these three on purpose. Nothing has been timed yet; the task
adds the measurement and is judged by it.

# Context

Found in `T072`'s preparation, 2026-09-27. Re-read at `488d77c4`, in
`core/crates/keepclone-document/src/`:

```yaml
editor/checklist.rs:
  114-131  hide_checkboxes: delete_where (delete_checked), then
           move_into_order, then per line give_attributes(text_mode)
  147-175  move_into_order: per moved line document.lines() for its
           content, delete_lines, insert_lines (Body::read twice more,
           give_attributes once more), each text write materialising
           the body in writable_body
  274-286  uncheck_all: one lines() read, then per ticked line
           set_line_attribute(Checked(false))
editor.rs:
  390-405  give_attributes: Body::read, then a set_line_attribute per
           attribute that differs
  442-481  insert_lines, delete_lines: a Body::read per line
editor/text.rs:
  111-156  split_attributes (a paste, or a return): hidden, a
           give_attributes per line; shown, per new line mint_key and
           tick_like (above the item) or newline_key and start_fresh,
           then place_before / place_after, one placement per line
editor/ranks.rs:
  50-60    Placement::write_placed: one set_line_attribute per line
loro/document.rs:
  283-291  writable_body: body.to_string() on every text and attribute
           write
  334-342  newline_position: body.to_string() and a scan per write
```

`T072` added `Document::write_line_attributes(&[LineWrite])`: a
per-line default, and a `LoroDocument` override that makes the batch
after one read. The attribute writes of all three operations are that
shape. `move_into_order` also cuts and reinserts text, which no
attribute batch carries.

**Equal operations, not equal bytes.** Two exports of the same writes
are not the same bytes (`document.md`, "Two exports of the same writes
need not be the same bytes"); `T072` compares deltas with
`LoroDocument::operations_since`.

**A write can hand a line's old value to another line** (probed on
`488d77c4`, a scratch test, not committed). When one device ticks a
line while another types a return next to its `\n`, the tick's mark
spans both `\n`s and reads only for its own (`document.md`, "A mark's
range takes in text typed concurrently at its edge"). Rewriting that
line's tick later leaves the other `\n` alone in the old range, and
the read rule ("a run holding one `\n`: that `\n` takes the value")
gives it the old tick:

```yaml
phone ticks milk, laptop types "new" + return at the start of eggs:
  peer order 2, then Untick all or untick milk:  "new" reads ticked
  hide (today):                                  every line clean
laptop types return + "new" at the end of milk:
  peer order 1, then Untick all:                 "milk" reads ticked
  hide (today):                                  "milk" reads ticked
```

Today's hide re-reads before each line, so it cleans the line a write
revealed only when that line comes later in the text. A batch decided
from one read cannot see a reveal at all. This is a bug of its own in
Untick all and the single untick, outside this task; what the batch
does with it is the open question below.

Decided (preparation, defaults open to veto in `30-plan.md`):

- One task: the paste is the same mechanism and goes with the rest.
- `move_into_order` keeps its moved lines' content and positions from
  its one read; `writable_body` reads the last character, not the
  whole body. No batched text move, no new trait method.
- The measurement is one ignored test file with one arm per
  operation, a `doc/toolbox.md` row and numbers on `document.md`.

# Open questions

- **Hide on a document a race left with a mark over several `\n`s**
  (signal, for the lead). Recommended: hide ends with one more read
  and a second batch for any line still holding a tick, key or
  placement, so nothing of the mode survives hiding on any document;
  Untick all and the paste decide from one read, as Untick all does
  today. Alternatives: fix the read rule first, as a task this one
  depends on; or no closing pass, so hide leaves the revealed tick as
  Untick all does. `30-plan.md` has the options.

# Goal

Hiding checkboxes, unticking every item and pasting several lines
each read the body a number of times that does not grow with the
lines they change, and on every document no race disturbed each makes
exactly the operations it makes today, in the same order.

# Acceptance Criteria

- `uncheck_all`, the attribute writes of `hide_checkboxes` and the
  attribute and placement writes of `split_attributes` each go through
  one `write_line_attributes` call.
- On every document where no line attribute's mark spans several
  `\n`s, each of the three operations, a return, and every other
  caller of the helpers changed, makes the operations the starting
  commit makes, operation for operation, and leaves the same lines.
- `move_into_order` reads the body a bounded number of times, plus
  one per moved line that carries a heading, with the same operation
  sequence.
- After a hide, no line reads a tick, a key or a placement, on the
  probed race layouts in both peer orders too (pending the open
  question).
- Each operation stays one undo step; the existing checklist,
  convergence and undo tests pass unchanged.
- An ignored measurement prints each operation's cost at 250, 1,000
  and 2,000 lines of 80 characters, before and after: at 1,000 lines
  each operation at least 5 times cheaper than before, and after the
  change each 2,000-line figure at most 3 times its 1,000-line one.
  `doc/toolbox.md` has its row and `core/doc/architecture/document.md`
  the numbers.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `T072`'s `30-plan.md`, "Open to veto" 4 and Boundaries ("the
  quadratic ones are findings, filed apart"), 2026-09-27; its
  `50-result.md` ("operation for operation, not byte for byte")
- The code at `488d77c4`, lines above
- The race probe, 2026-10-18: a scratch test over `pair` and
  `exchange` as in `tests/document.rs`, run and deleted
- Depends on `T072` (done): the batch method this reuses
