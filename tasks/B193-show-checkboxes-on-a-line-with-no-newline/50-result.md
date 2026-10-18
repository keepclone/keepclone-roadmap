# Result: B193

The branch is `fix/B193-checkboxes-when-the-last-newline-is-lost`, tip
`d11d6ae6`. It is rebased onto main `7d7281fb` and was cut from
`08e5928e`. The lead runs this task: the lead took over the status
steps (no `roady task start`, no `roady task review`) and gave
permission to commit. The code is committed on the branch, never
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
"One case differs" paragraph says. The body rule in `document.md` and
in `editor.rs`'s module doc names the merge that leaves a last line
with no `\n`.

## Acceptance Criteria

Every test below is in
`core/crates/keepclone-document/tests/checklist.rs`.

| Criterion | Evidence | Can it fail |
| --- | --- | --- |
| Show on a one-line note whose `\n` a second device deleted succeeds; key, placement, body ends in `\n` | `showing_checkboxes_on_a_line_whose_newline_another_device_deleted_makes_it_an_item`: phone X on "milk", laptop types "y", sync; precondition "y" with no `\n`; after the show and a second sync both devices hold "y" with the key its `\n` mints, no parent, a rank, every line with its `\n` | Mutation A: `NoSuchLine { line: 0, lines: 0 }` |
| The same with ranked, keyed lines above a last line with no `\n` | `showing_checkboxes_makes_a_last_line_with_no_newline_an_item_below_ranked_ones`: the first two lines' key, parent and rank unchanged, "jam" keyed with a rank above "n", view still milk, eggs, jam | Mutation A: `NoSuchLine { line: 2, lines: 2 }` |
| Outdent of a nested row with no `\n`, indent under such a line, succeed | `outdenting_a_nested_row_whose_line_has_no_newline_makes_it_flat_with_a_key` (salt flat after food's family, keyed); `indenting_a_row_under_a_line_with_no_newline_places_it_under_that_lines_key` (tent nested under milk's new key) | Base tree (`src` identical to `488d77c4`): both `NoSuchLine { line: 2, lines: 2 }` |
| Where the line has its `\n`, every mint writes the same operations; existing tests unchanged | `minting_a_key_on_a_line_with_its_newline_writes_what_the_calls_one_by_one_write`: indent, outdent, add item, return, first character on an empty checklist. Each runs through `LoroDocument`'s batch and through `Recording` (the trait's default, the two calls `mint_key` made before); the test compares the operations and shows that each case writes a key. No existing test changed; only additions. The full suite passes | Mutation B fails it on "indent": the key value differs |
| `core/doc/architecture/document.md` says it | "The checklist's order" yaml, `a key:`; "Checkboxes" yaml, `show_checkboxes()`; the opening rule "Every line ends in its own `\n`" names the merge exception and that the next body write gives the `\n`. `editor.rs`'s module doc ("Positions") says the same | Read at the tip |
| `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test` pass | All three exit 0 from `core/` at the tip | Base run below |

Each mutation ran with `cargo test -p keepclone-document --test
checklist` and was then reverted with `git restore`; the diff was
checked before and after each run.

- **Base tree, tests only** (no fix): 99 passed, 2 failed. The two
  failures are the outdent and indent tests, both
  `NoSuchLine { line: 2, lines: 2 }`. The show tests and the pin pass
  there: T072 already made the show work, and nothing changed for the
  pin to catch.
- **Mutation A**, at the tip `d11d6ae6`: `show_checkboxes` makes its
  writes one at a time (`newline_key`, then `set_line_attribute`, per
  write), as at `5bd312a6`. This is the mutation veto 6 allows.
  Result: 99 passed, 2 failed, the two show tests, with
  `NoSuchLine { line: 0, lines: 0 }` and `{ line: 2, lines: 2 }`.
- **Mutation B**, with the fix: `LoroDocument`'s batch writes the key
  `minted ^ 2`. Result: 96 passed, 5 failed, the pin among them. On
  "indent" the pin shows `value: I64(-7745485323434301099)` against
  `...097`.
- A batch of one that writes its mark twice did not fail the pin: the
  operations stayed equal. Loro makes no second operation for a mark
  whose value the character already holds, so the pin cannot see this
  mutation.

## Changes

```yaml
core/crates/keepclone-document/src/editor.rs:
  mint_key writes through a batch of one MintKey, then reads the key
  back; its doc comment says why. The module doc's body rule names
  the merge case
core/crates/keepclone-document/tests/checklist.rs:
  five tests and helpers (with_own_keys, without_final_newline,
  every_line_has_its_newline, written_both_ways)
core/doc/architecture/document.md:
  a key minted on a last line with no \n is given its \n first; the
  show makes such a line an item; the body rule names the merge that
  leaves a last line with no \n
```

## Tests

```yaml
cargo fmt --check:                          exit 0
cargo clippy --all-targets -- -D warnings:  exit 0
cargo test --no-fail-fast:
  base 08e5928e:                     2020 passed, 0 failed, 63 ignored
  first tip 22171f94 (on 08e5928e):  2025 passed, 0 failed, 63 ignored
  tip d11d6ae6 (on 7d7281fb):        2039 passed, 0 failed, 63 ignored
                                     (main 7d7281fb alone not run)
cairn arch check:                           exit 0
```

No by-hand or device check: a core-only change, and the plan names
none.

## Documentation

Updated: `core/doc/architecture/document.md` (two yaml entries and the
body rule) and `editor.rs`'s module doc. Left alone:
`document.rs`'s "One case differs" (veto 7, still true); the trap
"Showing checkboxes writes in one batch" (still true: the show's
writes and their order are unchanged).

## Follow-up

- B238 (filed by the lead): when two devices write to such a note at
  the same time, each adds a final `\n`. Not touched here (veto 8).

Tip after the rebase onto cd8aa6e1: f40e0adc (the same change; core suites and cairn arch check rerun green by the lead).
