# Result: B065

## Commit

Committed on `fix/B065-split-at-an-items-end` as 1bd19f8, on `main`
aee658b (fast-forwardable):

```text
fix(editor): keep text typed after a return at an item's end on its row

With checkboxes shown, the document writes a return's new \n after
the item's own, one past the SplitLine's offset. The facade held the
document to the offset alone, took the shell's own return for an
unseen change, and rebased everything typed after it one position
into the next item: "x\ny" pasted at the end of Milk gave Milkx, an
empty item and yNext. The return is now held to either position; the
record the kept entries are rebased against stays at the offset.

Closes B065
```

## Summary

The facade judges whether the document wrote what an operation said.
A return at an item's end, checkboxes shown, is written one past its
offset — the same text, since the character at the offset is the
item's own `\n` — and was judged a mismatch, so it was counted as
unseen and the shell's later offsets were pushed into the next item.
The judge now accepts that second spelling for `SplitLine` only, and
for every `SplitLine` unconditionally — safe, because only the
item's-end write lands a lone `\n` at `at + 1`. The
record the kept entries are transformed against stays at the offset,
which is what keeps another device's text at the start of the next
item on that item. Where the document writes the `\n` is unchanged.

## Changes

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  Written carries `also`, a second spelling of the same write;
  Editing::return_past_the_item builds it for SplitLine { at } as
  [Retain(at + 1), Insert(1)]; Written::matches accepts either
core/crates/keepclone-core/tests/application_view.rs:
  section "a return at an item's end": five tests
core/doc/architecture/application-api.md:
  "An offset is counted in the view the operation names" — a
  paragraph: a return at an item's end is held to two positions, and
  why the view's record stays at the offset
```

## Tests

```yaml
new, red on the baseline, green after:
  - a_return_at_an_items_end_is_the_shells_own_change
  - text_typed_on_the_row_a_return_at_an_items_end_opened_lands_on_it
  - a_paste_with_a_line_break_at_an_items_end_makes_three_items
  - a_return_at_an_items_end_leaves_the_next_items_new_text_on_it
green, pinning the other tie (text the other device put at the item's end):
  - a_return_at_an_items_end_leaves_the_items_new_text_on_it
the one that goes red if the view record moves to `at + 1`:
  a_return_at_an_items_end_leaves_the_next_items_new_text_on_it
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test --no-fail-fast:                  all green (application_view 42)
live (live_sync, live_convergence, live_account, live_session,
  live_attachments, -- --ignored, :8080):   5 + 17 + 6 + 2 + 3 passed
boundary diff (keepclone-document, messages.rs, view_log.rs vs main): empty
```

## Documentation

`application-api.md` as above. `document.md` is unchanged: where the
`\n` goes is not. The mobile trap on F114's branch is F114's to remove
on its rebase.

## Follow-up

None.
