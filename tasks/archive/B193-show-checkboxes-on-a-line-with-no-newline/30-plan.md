# Plan: B193

## Open to veto

| # | Default | Why | The other choice |
| --- | --- | --- | --- |
| 1 | A failed show is not made to leave the register unset; no test of it. | After T072 no failure of the show is reachable (Analysis). Leaving writes pending after an error is how every editor operation behaves (`Session::run`), so a show-only fix covers one of many. Writing the register last changes the order of operations in every show's delta. | Write the register after the batch, and test that a failed show leaves nothing: every show's delta changes order. |
| 2 | Outdent and indent, which fail the same way on such a line, are fixed in this task. | One cause (`mint_key` reads the key before anything writes the `\n`), one function, its own tests; same milestone rule: a fix, nothing new to do. | Keep B193 to the show and file outdent and indent apart in v2.1. |
| 3 | The fix is in `editor.rs` `mint_key`: it writes the key through `write_line_attributes(&[LineWrite::MintKey(line)])`, then reads the key back with `newline_key`. | `LoroDocument`'s batch already writes a missing `\n` before the mark, and T072 proved a batch writes the same operations as the calls one by one wherever those succeed. No trait change. | A new `Document` primitive that writes the final `\n`; or patch `indent` and `outdent_line` each. Both widen the change. |
| 4 | The one-line show test makes the body through two devices (`Devices`, an X against typing, then `sync`); the other tests may delete the final `\n` with the document primitive, as T072's `without_final_newline` does. | The merge is the only way a person gets this body; the primitive is shorter where the claim is about the operation, not the merge. | Every test through a merge. |
| 5 | The new tests go in `tests/checklist.rs`. | They are checklist behaviour. `tests/show_checkboxes_in_one_pass.rs` is about the batch matching the calls one by one. | `tests/show_checkboxes_in_one_pass.rs`. |
| 6 | "Red before": the show claims against `5bd312a6` (or a mutation that restores the per-line writes); the outdent and indent claims against `488d77c4`. | The show failure is already gone on `main`; only an older tree shows it red. | Only mutations in the current tree. |
| 7 | `document.rs`'s "One case differs" paragraph stays as it is. | It is about the trait's default, which still fails; that stays true. | Reword it to name `mint_key`: not needed, nothing in it is false. |
| 8 | Not in B193: when two devices each make a body write to such a note at once, each adds a final `\n` of its own, so an empty line appears after the sync. | It comes from `writable_body`, for every body write, not from this fix; reported to the lead to file. | Fold it in: needs a design for which `\n` survives. |

## Analysis

At `488d77c4`, `core/crates/keepclone-document/src/`:

```yaml
editor/checklist.rs:
  show_checkboxes:  set_meta(ShowCheckboxes), Body::read, builds the
                    writes (heads_to_place, children_to_place), one
                    write_line_attributes, finish
  indent:           key_of(above) is the first write
  outdent_line:     as_one_item (writes only for a row with lines under
                    it), then key_of(line)
editor.rs:
  mint_key:         newline_key(line) then set_line_attribute(Key)
  key_of:           the held key, else mint_key
loro/document.rs:
  writable_body:    appends the last line's \n when characters stand
                    after the final \n; every body write calls it
  write_line_attributes: writable_body once, then every mark
  newline_key:      reads body(), not writable_body(): NoSuchLine on a
                    line with no \n
loro/body.rs read_lines: the characters after the final \n are a line
model.rs Order::of: a line with no rank takes the placement of the
                    readable line above it in text; it has no key
```

How the body arises: the session refuses to delete the final `\n`
(`tests/operations.rs`,
`the_final_newline_is_out_of_reach_and_a_range_past_it_writes_nothing`).
A merge leaves it: one device deletes the last line with its `\n` (the
X, `delete_line`, or a selection), the other types into that line. The
typed characters stay (D7) and end the body with no `\n`, no key, no
placement. With checkboxes shown, that line reads with the placement
of the line above it.

Why the show no longer fails: the batch writes the `\n` before it
mints. Why it cannot fail otherwise: `spread` refuses only a bound that
is not insertable or bounds not strictly ascending; `Order::of` reads
only insertable ranks and `unranked_runs` only builds strictly
ascending bounds; after `writable_body` every read line has its `\n`.

Where the same failure stands: `indent` when the item above in the
order is such a line (a line ranked after it, for example after a
drag); `outdent_line` when the nested row is such a line (its line
above is nested). Both refuse with `NoSuchLine` and write nothing,
since the mint is the first write. `drag` and `as_one_item` mint only a
parent's key, and a parent holds one. `append_item`, `split_line`, the
paste and `adopt` write text first, so `writable_body` has run.

Nothing has shipped: no stored note needs a repair, and none is made.

## Implementation Strategy

Pin the show with tests, and fix the rest at its one cause.

`mint_key` makes its write as a batch of one `MintKey`, then returns
`newline_key(line)`, which the `\n` now answers. Where the line has its
`\n`, the batch makes the operations the two calls made (T072's
equivalence tests), so every operation that succeeded before writes
the same delta. Where it has none, `LoroDocument` writes the `\n` first
and mints from it, as the show does. The trait's default still fails
there, as its contract says.

Rejected on the way:

- Register written last in the show: changes the order of every show's
  operations, for a failure nobody can reach (veto 1).
- A check before the first write in the show: guards an unreachable
  failure, and leaves every other operation as it is.
- A new trait primitive for the final `\n`: a trait change for what the
  batch already does (veto 3).

## Files to Modify

```yaml
core/crates/keepclone-document/src/editor.rs:
  mint_key through the batch of one; its doc comment says why (the
  missing \n is written before the mint)
core/crates/keepclone-document/tests/checklist.rs:
  the tests below
core/doc/architecture/document.md:
  Checkboxes yaml, show_checkboxes: a last line with no \n is given
  one; "The checklist's order" yaml, a key: minting the key of a line
  with no \n writes that \n first. Keep the trap "Showing checkboxes
  writes in one batch" true
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the tests; see each red as the table says (veto 6):
   - a one-line note whose `\n` a second device's X deleted while the
     first typed: the show succeeds, the line holds a key and a
     placement, the body ends in `\n`
   - ranked, keyed lines and a last line with no `\n`: the show
     succeeds, the last line holds a key and a placement, the other
     lines' attributes are unchanged and no visible order changes
   - outdenting a nested row whose line has no `\n` succeeds: the row
     is flat, right after its family, with a key
   - indenting a row under a line that has no `\n` succeeds: the row
     is placed under that line's new key
3. Change `mint_key`.
4. Run the whole core gate; the existing tests must pass unchanged.
5. Update `core/doc/architecture/document.md`.

## Boundaries

- Do not change `show_checkboxes`'s writes or their order, nor
  `heads_to_place`, `children_to_place`, `unranked_runs`: their sequence
  is the delta another device receives (trap "Showing checkboxes writes
  in one batch").
- Do not touch `loro/document.rs` (`writable_body`,
  `write_line_attributes`, `newline_key`) or `document.rs`'s trait and
  its default: the trait's default is the reference T072's tests hold
  the batch to.
- Do not touch `tests/support` (`Recording` has no override of the
  batch; giving it one makes T072's tests compare the batch with
  itself) or any existing assertion.
- Do not touch `Session::run` or make failed operations roll back
  (veto 1).
- Do not fix the two-final-`\n` anomaly (veto 8), and do not add it to
  the accepted anomalies list.
- No change to the wire, the bindings, the shell, ADRs.

## Definition of done

Product checks, from `core/`:

```sh
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test
```

Assumptions about the tree, to check before the first edit:

- `mint_key` is called from `editor.rs` (the first line of an empty
  body), `editor/lines.rs`, `editor/text.rs`, `editor/checklist.rs`
  (`append_item`), and through `key_of` from `indent`, `outdent_line`,
  `as_one_item`, `drag` and `lines.rs` `adopt`.
- `LoroDocument` and `tests/support`'s `Recording` are the only
  `Document` implementors; `Recording` does not override
  `write_line_attributes`.
- `tests/support` has `Devices` (`devices_with`, `sync`) for a
  two-device body.
- `5bd312a6` is the last tree before T072's batch; T072's tip is
  `dd978bfe`.

## Risks

- A `mint_key` caller whose later writes read a line count taken
  before the `\n` was written: text indices do not move when a `\n` is
  appended at the end, so none should. A failing existing test shows
  it.
- Cost: a mint read the body three times before (`newline_key`, then
  `set_line_attribute`'s two) and three after (the batch's two, then
  `newline_key`), so no operation should slow down.
- The row's id changes once, when the line with no `\n` is given its
  key: before, it takes an id from its index (the id rule in
  "A checklist row is named by its line's key"); after, the key. The
  same happens today on any first write to such a line.
