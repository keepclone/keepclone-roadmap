# Show the checkboxes of a note whose last line lost its newline

# Abstract

Show checkboxes failed on a note whose last line had lost its newline,
such as a one-line note whose newline another device deleted, and left
the change half-made, so the note became a checklist later, on an
unrelated edit, with that line not set up as an item. Since T072 the
failure no longer happens, but only by accident: nothing claims or tests
it. Outdent and indent still fail the same way on such a line: the
person taps and nothing happens.

# Context

Found in `T072`'s preparation, 2026-09-27; re-read at `488d77c4`, in
`core/crates/keepclone-document/src/`.

**How such a note arises.** A person cannot delete a body's final `\n`
(`the_final_newline_is_out_of_reach_and_a_range_past_it_writes_nothing`).
Only a merge leaves it: one device deletes the last line with its `\n`
(the X on an item, a selection) while the other types into that line.

```text
phone:  X on "milk" (the only line)   laptop: types "y" -> "milky"
after both sync:                      "y", no \n
```

Every device then holds that body until its next body write, which
writes the `\n` first (`LoroDocument::writable_body`). Nothing has
shipped, so no stored note needs a repair.

**What failed, at `5bd312a6`.** The show set the register, then per
line minted the key from the line's `\n` (`newline_key`) before any
write had appended the missing one: `NoSuchLine`, returned by `?` with
the register written and uncommitted, so the next command's commit
carried it. It needed the last line to be the first line the show
writes, so: a one-line note, or ranked lines above a last line with
none.

**What T072 changed.** The show now hands every write to one
`Document::write_line_attributes`, and `LoroDocument` writes the
missing `\n` before the first mark (`loro/document.rs`,
`write_line_attributes`). The trait's default, which makes the calls
one by one, still fails, and the trait says so ("One case differs").

**The same failure outside the show.** `editor.rs` `mint_key` still
reads the key before any write: `key_of` in `indent` (the item above,
when that is such a line) and in `outdent_line` (the row itself) is
the operation's first write, so both refuse with `NoSuchLine`. The
show's case and these have one cause.

Google Keep: "Show checkboxes" turns every line into an item, the last
one included.

Decided (open to veto in `30-plan.md`):

- A failed show is not made to leave the register unset. After T072
  no failure of the show is reachable: every rank the body reads is
  insertable and the runs are strictly ascending, so `spread` cannot
  refuse, and after the `\n` is written every line has one. Leaving
  writes pending after an error is how every editor operation behaves
  (`Session::run`), not a show matter; and writing the register last
  would change the order of the show's operations in every delta.
- The outdent and indent failure is fixed here, at `mint_key`, since
  it is this task's cause.

# Goal

Showing checkboxes, outdenting and indenting on a note whose last line
lost its `\n` give that line its `\n` and a key, like any other line,
and every operation that succeeded before writes what it wrote.

# Acceptance Criteria

- Showing checkboxes on a one-line note whose `\n` a second device's
  delta deleted succeeds; the line holds a key and a placement, and the
  body ends in `\n`. The same claim fails on `5bd312a6`.
- The same on a body whose other lines hold keys and ranks and whose
  last line has no `\n`.
- Outdenting a nested row whose line has no `\n`, and indenting a row
  under such a line, succeed, as each does on a line that has its `\n`.
  Each claim fails on `488d77c4`.
- Every operation that mints a key writes the same operations as
  before wherever the line has its `\n`: the existing checklist,
  convergence, undo and one-pass tests pass unchanged.
- `core/doc/architecture/document.md` says a last line with no `\n` is
  given one by the show, and by any operation that mints its key.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` pass from `core/`.

# Evidence

- `T072`'s `30-plan.md`, "Open to veto" 7, 2026-09-27; its `50-result.md`
  Findings, second item
- At `488d77c4`: `editor/checklist.rs` `show_checkboxes`, `indent`,
  `outdent_line`; `editor.rs` `mint_key`, `key_of`;
  `loro/document.rs` `writable_body`, `write_line_attributes`,
  `newline_key`; `document.rs` `write_line_attributes`'s contract
- Depends on `T072` (done): the batch that writes the `\n` before the
  mint
