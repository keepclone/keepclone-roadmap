# Keep hiding, unticking and pasting from slowing down on long checklists

# Abstract

Hiding checkboxes, Untick all and pasting several lines into a checklist
re-read the whole note once or more for every line they change, so their
cost grows with the number of lines times the note's length; hiding a
1,000-line list reads the note thousands of times. T072 removed the same
cost from Show checkboxes and left these three on purpose. Nothing has
been measured yet; the task adds the measurement.

# Context

Found in `T072`'s preparation, 2026-09-27. Read at `5bd312a6`, in
`core/crates/keepclone-document/src/`:

```yaml
editor/checklist.rs:
  84-101   hide_checkboxes: move_into_order, then per line
           give_attributes(text_mode(line))
  117-146  move_into_order: per line out of order, document.lines()
           (a whole-body read) to take its content, delete_lines,
           insert_lines
  244-256  uncheck_all: per ticked line,
           set_line_attribute(Checked(false))
editor.rs:
  389-404  give_attributes: Body::read (a whole-body read), then up to
           four set_line_attribute calls (checked, key, parent, rank
           cleared in hide), each writable_body + newline_position:
           two reads
editor/text.rs:
  111-157  split_attributes (a paste or a return that makes several
           lines): outside checklist mode give_attributes per line;
           in it, above the item mint_key + tick_like per new line,
           else per new line newline_key and start_fresh
  160-177  start_fresh: Body::read, then up to three
           set_line_attribute
loro/document.rs:
  264-273  writable_body: body.to_string()
  316-324  newline_position: body.to_string(), a count of every \n,
           a scan to the line's \n
```

Hiding is the worst of the three: per line one `Body::read` and up to
eight reads for its four writes, on top of `move_into_order`'s
`lines()` per moved line. A hide of a 1,000-line list reads the body
thousands of times.

`T072` adds `Document::write_line_attributes(&[LineWrite])` with a
per-line default and a one-pass `LoroDocument` override, held to the
per-line path by a byte-for-byte delta comparison. Unticking and the
attribute half of hiding and pasting are the same shape of write and
can be put on it, in today's op order (ADR-0039, ADR-0040: the delta a
second device receives is that order).

`move_into_order` is not only attribute writes: it cuts and reinserts
text, which moves every later `\n`, so the batch's "a mark moves no
character" does not hold across it.

## Open questions

- `move_into_order`: read the lines once and keep the moved lines'
  content from that read (the text-only part), or a batched move of
  its own. Its output order of delete and insert ops is the delta, and
  must stay as it is.
- Whether one task is right, or the paste (an editor keystroke path,
  latency the person feels) goes first on its own.
- The measurement: `T072`'s ignored cost test is the model; one
  measurement per operation, or one file.

**Not yet known (2026-10-03).** The cost above is counted from the
code: how many times each operation reads the whole note. It has not
been timed. So the title's "slowing down" is that count, not something
anyone has seen; the measurement this task adds says whether a person
would notice, and at what length.

# Goal

Hiding checkboxes, unticking every item and pasting several lines
into a checklist each cost a constant number of reads of the body, and
each writes exactly what it writes today.

# Acceptance Criteria

- `uncheck_all`, `hide_checkboxes`' attribute writes and
  `split_attributes`' per-line writes go through `T072`'s
  `write_line_attributes`, one call each.
- On every document the per-line path handles, each operation exports
  the same delta, byte for byte, as today's per-line writes (the
  `Recording` double stays the per-line reference, as in `T072`).
- `move_into_order` reads the body a bounded number of times, however
  many lines it moves, with the same op sequence.
- Each operation stays one undo step; the existing checklist,
  convergence and undo tests pass unchanged.
- An ignored measurement prints each operation's cost at 250, 1,000
  and 2,000 lines, before and after; the 2,000-line figure is at most
  three times the 1,000-line one. `doc/toolbox.md` has its row and
  `core/doc/architecture/document.md` the numbers.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `T072`'s `30-plan.md`, "Open to veto" 4 and Boundaries ("the
  quadratic ones are findings, filed apart"), 2026-09-27
- `core/crates/keepclone-document/src/editor/checklist.rs:84-146,
  244-256`, `editor.rs:389-404`, `editor/text.rs:111-177`,
  `loro/document.rs:264-273, 316-324` at `5bd312a6`
- Depends on `T072`: the batch method this reuses
