# Keep a tick on its own line when the other phone pressed return beside it

# Abstract

When one phone ticks an item while another phone presses return right
beside it, unticking that item later can tick the line the other phone
made, or the item itself, depending on which phone is which. Example:
phone A ticks "milk" while phone B presses return at the end of "milk"
and types "new"; after both sync, Untick all on A leaves "milk"
ticked. A person sharing a list sees a tick they removed come back, or
land on an item nobody ticked.

# Context

Found in `T107`'s preparation, 2026-10-18, by a scratch test on
`488d77c4` (run and deleted), built like `tests/document.rs`'s
`text_typed_beside_a_newline_while_it_is_marked_elsewhere_stays_plain`:
two documents from one checkpoint (`pair`), concurrent writes through
the document API, then `exchange`, in both peer orders.

```yaml
A ticks milk; B inserts "new\n" at the start of eggs:
  after sync:                  milk ticked, new and eggs not
  peer order 2, Untick all:    new reads ticked
  peer order 2, untick milk:   new reads ticked
  peer order 1:                correct
A ticks milk; B inserts "\nnew" at the end of milk:
  peer order 1, Untick all:    milk reads ticked
  peer order 2:                correct
headings, the same shape:      rewriting the heading of "ab" gives the
                               new line the old heading (peer order 2)
```

The editor makes the first shape too: a return at the end of a ticked
item while checkboxes show puts the new `\n` right after the item's
`\n` (`document.md`, "Return: `split_line(at)`").

Why. A line attribute is a mark over its line's `\n`, whose value
names that `\n`. A return typed concurrently next to the `\n` can
land inside the mark's range (`core/doc/architecture/document.md`, "A
mark's range takes in text typed concurrently at its edge"); the read
rule then gives the value only to the `\n` it names. Rewriting the
attribute later marks only the line's own `\n`, which leaves the other
`\n` alone in what is left of the old range. The read rule gives a
lone `\n` the value "whatever its id" (the case an undo-restored `\n`
needs), so it takes the old tick.

The read rule lives in
`core/crates/keepclone-document/src/loro/body.rs`, `Reader::close`
(`[(index, _)] => vec![*index]`, the one-`\n` case), described in
`document.md`, "A line attribute is a mark on its `\n` that names that
`\n`". It shows in Untick all and the single untick, for a heading
(probed), and by the same rule in a key or placement rewrite. `T107`
(review) names this case in that section and ends its hide with a
re-read until no tick, key or placement is left, because of it; its
Untick all and paste decide from one read.

Keep, the reference: on two phones a tick stays on the item ticked,
and a line another phone adds or splits off beside it comes in
unticked.

Decided (preparation under the v2.1 lead, 2026-10-18; each is open to
veto in `30-plan.md`):

- The fix is in the read rule, not in the write. A run holding one
  `\n` gives it the value when the value names that `\n`, or names a
  `\n` no longer in the body; when the value names another `\n` still
  in the body, the lone `\n` reads the default. A write-side fix
  cannot cover a tick and an untick both made before the other
  phone's return arrives, and it would write marks on lines nobody
  touched.
- The undo case keeps working by the same rule: an undo re-inserts a
  `\n` under a new id, and the id its value names is gone from the
  body.
- Nothing stored changes: no new mark, no new value, no wire change;
  ADR-0039's "a run covering several newlines applies only to the one
  it names" still holds as written.
- The read pays for it: one character id per `\n` in a lone run with
  a value, which a note already pays per read in `newline_keys`. It
  is measured, and held to that.

# Goal

A line attribute written on one line never changes what another line
reads, after any concurrent return or text beside its `\n`, in either
peer order.

# Acceptance Criteria

- After either layout above, in both peer orders, writing any line
  attribute (heading, tick, key, placement) on one line leaves every
  other line reading what it read before that write. Untick all, and
  the single untick of the line that reads ticked, leave no line
  ticked.
- A tick and an untick of one item on one phone, both made before the
  other phone's return beside it arrives, leave no line ticked after
  sync, in both peer orders.
- A `\n` brought back by an undo still reads the attributes it had:
  the undone-join, undone-deletion and undone-hide tests of
  `tests/undo.rs` and the F097 tests of `tests/document.rs` pass
  unchanged.
- One read of a 1,000- and a 2,000-line checklist costs at most one
  `newline_keys` pass more than before, and grows with the lines; the
  figures are on `document.md`.
- `document.md`'s carrier section, `T107`'s batch section and
  `body.rs`'s module doc say the read rule as built and which cases it
  still misreads, and they are true.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- The probe above, on `488d77c4`, 2026-10-18 (`T107`'s
  `10-description.md`, Context)
- `core/crates/keepclone-document/src/loro/body.rs` `Reader::close`
- `core/doc/architecture/document.md`, "A line attribute is a mark on
  its `\n` that names that `\n`", "A mark's range takes in text typed
  concurrently at its edge" and "Loro's undo re-inserts deleted text
  under new ids, marks included"
- Depends on `T107` (review): it rewrites the carrier section, adds
  the race test for hide and the long-checklist measurement this task
  extends
