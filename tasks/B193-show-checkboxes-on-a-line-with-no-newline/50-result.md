# Result: B193

Branch `fix/B193-checkboxes-when-the-last-newline-is-lost`, tip
`22171f94`, cut from `08e5928e`. Under a lead: the lead took over the
status steps (no `roady task start`, no `roady task review`) and gave
permission to commit; the code is committed on the branch, never
pushed.

## Commit

```text
fix(editor): give a last line that lost its newline a key and an item

A merge can leave a body whose last line has no \n: one device
deletes the line, \n included, while another types into it. Outdent
and indent then refused with NoSuchLine on that line, since minting
its key read the \n before anything wrote it. The show only worked
because its batch happens to write the \n first, and nothing said so.

mint_key now writes through a batch of one, which writes the missing
\n before it mints, as the show does. Where the line has its \n, the
operations are the ones the two calls made; a test pins that.

Closes B193
```

## Summary

`editor.rs` `mint_key` writes the key through
`write_line_attributes(&[LineWrite::MintKey(line)])` and reads it back
with `newline_key`. `LoroDocument`'s batch writes a missing final `\n`
before it mints, so outdent and indent on such a line now succeed, and
the show's success is claimed by tests. `show_checkboxes`,
`loro/document.rs`, the trait, `tests/support` and `Session::run` are
untouched. The trait's default still fails on such a line, as its
"One case differs" paragraph says.

## Acceptance Criteria

Every test below is in
`core/crates/keepclone-document/tests/checklist.rs`.

| Criterion | Evidence | Can it fail |
| --- | --- | --- |
| Show on a one-line note whose `\n` a second device deleted succeeds; key, placement, body ends in `\n` | `showing_checkboxes_on_a_line_whose_newline_another_device_deleted_makes_it_an_item`: phone X on "milk", laptop types "y", sync; precondition "y" with no `\n`; after the show and a second sync both devices hold "y" with the key its `\n` mints, no parent, a rank, every line with its `\n` | Mutation A: `NoSuchLine { line: 0, lines: 0 }` |
| The same with ranked, keyed lines above a last line with no `\n` | `showing_checkboxes_makes_a_last_line_with_no_newline_an_item_below_ranked_ones`: the first two lines' key, parent and rank unchanged, "jam" keyed with a rank above "n", view still milk, eggs, jam | Mutation A: `NoSuchLine { line: 2, lines: 2 }` |
| Outdent of a nested row with no `\n`, indent under such a line, succeed | `outdenting_a_nested_row_whose_line_has_no_newline_makes_it_flat_with_a_key` (salt flat after food's family, keyed); `indenting_a_row_under_a_line_with_no_newline_places_it_under_that_lines_key` (tent nested under milk's new key) | Base tree (`src` identical to `488d77c4`): both `NoSuchLine { line: 2, lines: 2 }` |
| Where the line has its `\n`, every mint writes the same operations; existing tests unchanged | `minting_a_key_on_a_line_with_its_newline_writes_what_the_calls_one_by_one_write`: indent, outdent, add item, return, first character on an empty checklist, each through `LoroDocument`'s batch and through `Recording` (the trait's default, the two calls `mint_key` made before), operations compared, and each case shown to write a key. No existing test file changed except the additions; full suite passes | Mutation B fails it on "indent", the key value differing |
| `core/doc/architecture/document.md` says it | "The checklist's order" yaml, `a key:`; "Checkboxes" yaml, `show_checkboxes()` | — |
| `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test` pass | All three exit 0 from `core/` at the tip | Base run below |

Mutations, each run with `cargo test -p keepclone-document --test
checklist` and then reverted with `git restore` (diff checked):

- **Base tree, tests only** (no fix): 99 passed, 2 failed, the outdent
  and indent tests, both `NoSuchLine { line: 2, lines: 2 }`. The show
  tests and the pin pass there: the show was fixed by T072, and the pin
  holds where nothing changed.
- **Mutation A**, the show's writes made one by one in
  `show_checkboxes` (newline_key then set_line_attribute per write, as
  at `5bd312a6`; veto 6's mutation): 97 passed, 4 failed, both show
  tests and the outdent and indent tests.
- **Mutation B**, with the fix: `LoroDocument`'s batch writes the key
  `minted ^ 2`: 96 passed, 5 failed, the pin among them (`indent`:
  `value: I64(-7745485323434301099)` against `...097`).
- A batch of one that writes its mark twice did not fail the pin: the
  operations stayed equal, so Loro makes no second operation for a mark
  with the value already held. Not a mutation the pin could see.

## Changes

```yaml
core/crates/keepclone-document/src/editor.rs:
  mint_key writes through a batch of one MintKey, then reads the key
  back; its doc comment says why
core/crates/keepclone-document/tests/checklist.rs:
  five tests and helpers (with_own_keys, without_final_newline,
  every_line_has_its_newline, written_both_ways)
core/doc/architecture/document.md:
  a key minted on a last line with no \n is given its \n first; the
  show makes such a line an item
```

## Tests

```yaml
cargo fmt --check:                          exit 0
cargo clippy --all-targets -- -D warnings:  exit 0
cargo test --no-fail-fast:
  base 08e5928e:  2020 passed, 0 failed, 63 ignored
  tip 22171f94:   2025 passed, 0 failed, 63 ignored
cairn arch check:                           exit 0
```

No by-hand or device check: a core-only change, and the plan names
none.

## Documentation

`core/doc/architecture/document.md`, two yaml entries. Left alone:
`document.rs`'s "One case differs" (veto 7, still true); the trap
"Showing checkboxes writes in one batch" (still true: the show's
writes and their order are unchanged).

## Follow-up

- B238 (filed by the lead): two devices each writing to such a note
  at once each add a final `\n`. Not touched here (veto 8).

Noticed: the editor's module doc says "the body is empty or ends in
`\n`"; a merge can leave a body that does not, until its next body
write.
