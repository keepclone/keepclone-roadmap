# Mint newline keys in one pass when checkboxes are shown

# Abstract

`show_checkboxes` writes each line that needs one a key and a
placement one line at a time, and every one of those writes reads the
whole body to find that line's `\n`: a long note costs lines ×
characters, five times over. The keys and placements it writes, and
the delta it produces, are right; only the cost is wrong.

# Context

```yaml
core/crates/keepclone-document/src/ (at 5bd312a6):
  editor/checklist.rs:23-50  show_checkboxes: per unranked line key_of,
                             then place_line; per nested run place_line
  editor.rs:350-383          mint_key (newline_key, set_line_attribute),
                             key_of, place_line (set_line_attribute)
  loro/document.rs:316-324   newline_position: body.to_string(), a count
                             of every \n, a scan to the line's \n
  loro/document.rs:264-273   writable_body: body.to_string() again
  loro/document.rs:517-534   set_line_attribute: writable_body +
                             newline_position; newline_key:
                             newline_position
per keyless, unranked line:  newline_key 1 read, key write 2 reads,
                             placement write 2 reads = 5 whole-body
                             materialisations and 3 scans
```

`T068` (done) added `Document::newline_keys()`, one pass for every
`\n`'s minted key. Taking the keys from it alone removes one read of
five and leaves the writes quadratic, so the writes are batched too:
one `Document` call carries every key and placement the show writes,
in the order it writes them today, and the body is read a constant
number of times for the whole call.

The Loro operations must come out in the same sequence, because the
delta a second device receives is that sequence (ADR-0039, ADR-0040):
same keys, same placements, same bytes on the wire, one commit and one
undo step. No message, binding or shell changes.

# Goal

Showing checkboxes on a long note costs one read of the body, not one
per line, and writes exactly what it writes today.

# Acceptance Criteria

- `show_checkboxes` makes one batched `Document` write for all its keys
  and placements; it calls neither `newline_key`, `key_of`,
  `place_line` nor `set_line_attribute` itself.
- On every document the per-line path shows successfully, the one-pass
  show exports the same delta, byte for byte, as the per-line writes
  (keyless lines, keyed but unranked lines, tied ranks, unranked nested
  runs, a last line whose `\n` is missing).
- A show that writes no line attribute writes the register alone: no
  `\n` and no mark.
- The existing checklist, convergence and undo tests pass unchanged;
  showing checkboxes stays one undo step.
- An ignored measurement prints the show's cost at 250, 1,000 and
  2,000 lines × 80 characters, before and after: the 1,000-line figure
  falls at least fivefold, and the 2,000-line figure is at most three
  times the 1,000-line one. `doc/toolbox.md` has its row, and
  `core/doc/architecture/document.md` its numbers and a trap.
- `cargo fmt --check`, `cargo clippy --all-targets -D warnings`,
  `cargo test` pass from `core/`.

# Evidence

The lines above at `5bd312a6`; T068's `30-plan.md` and its measurement
(`newline_keys` at 1,000 lines: 0.88 ms on the host); Loro 1.16.0's
`TextHandler::mark_with_txn`, which skips a mark whose value the range
already holds, so an identical call sequence is an identical op
sequence.
