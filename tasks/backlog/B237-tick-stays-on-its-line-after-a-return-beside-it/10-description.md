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
two documents from one checkpoint (`pair`), concurrent writes, then
`exchange`, in both peer orders.

```yaml
A ticks milk; B types "new" + return at the start of eggs:
  after sync:                  milk ticked, new and eggs not
  peer order 2, Untick all:    new reads ticked
  peer order 2, untick milk:   new reads ticked
  peer order 1:                correct
A ticks milk; B types return + "new" at the end of milk:
  peer order 1, Untick all:    milk reads ticked
  peer order 2:                correct
headings, the same shape:      rewriting the heading of "ab" gives the
                               new line the old heading (peer order 2)
```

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
`\n`". That section says the one case it misreads is "two anomalies at
once"; this case needs one race and a later local write.

It shows today in Untick all (`editor/checklist.rs` `uncheck_all`) and
the single untick (`set_checked`), and for a heading (probed); by the
same rule, not probed, in a key or placement rewrite too. Hide happens to clean it in
one order. `T107` does not fix it: its hide ends with a re-read that
cleans what a write revealed, and its Untick all and paste decide from
one read, as Untick all does today.

Keep, the reference: a tick stays on the item ticked.

Open questions:

- Where the fix sits: the read rule (a lone `\n` whose value names
  another `\n` still in the body reads the default), or the write (a
  rewrite also covering what is left of its old range). The read rule
  writes nothing and changes no stored bytes; it costs a character id
  per lone `\n` on every read, which a long note's every keystroke
  pays.
- How it meets the undo case: a `\n` restored by an undo has a new id
  and must keep reading its old value.

# Goal

A line attribute written on one line never changes what another line
reads, after any concurrent return or text beside its `\n`, in either
peer order.

# Acceptance Criteria

- After the two layouts above, in both peer orders, unticking the
  ticked item leaves every other line's tick as it was, and the same
  holds for a heading, a key and a placement.
- The undone-join, undone-deletion and undone-hide tests of
  `tests/undo.rs` and the F097 tests of `tests/document.rs` pass
  unchanged.
- `document.md`'s carrier section says which cases the read rule
  misreads, and they are true.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- The probe above, on `488d77c4`, 2026-10-18 (`T107`'s
  `10-description.md`, Context)
- `core/crates/keepclone-document/src/loro/body.rs` `Reader::close`
- `core/doc/architecture/document.md`, "A line attribute is a mark on
  its `\n` that names that `\n`" and "A mark's range takes in text
  typed concurrently at its edge"
