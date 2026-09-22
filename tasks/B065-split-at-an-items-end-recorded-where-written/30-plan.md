# Plan: B065

## Open to veto

| # | Fork | Options | Recommendation |
|---|------|---------|----------------|
| 1 | Which side moves: the record or the write | **A** the document-side record accepts the `\n` one past `at`; **B** `split` writes the `\n` at `at` | **A** — below |
| 2 | Where A lives | **A1** `Written` for `SplitLine { at }` also accepts `[Retain(at + 1), Insert(1)]`, in `editor.rs`; **A2** the document's `Edit` reports where it wrote; **A3** the facade reads the body and re-derives the item-end case | **A1** — smallest, no API; A2 widens `keepclone-document`'s `Edit` for one caller, A3 copies `split`'s rule into the facade |
| 3 | The record in the view (`in_view`, what the kept entries are transformed against) | keep `steps(at, Insert(1))`; move it to `at + 1` too | **keep** — below |

**Why A, not B.** `SplitLine { at }` means to the shell "a return at
the caret `at`"; its field then holds `Milk\n` with the caret on the
new line (F114's `editor.md` trap). Both writes make the same string —
`at` is the item's own `\n`, so a `\n` before it or after it reads
alike — and differ only in *which* `\n` is new. That choice is the
document's, and deliberate (`document.md`, "Where the new line is
placed"): a line attribute is a mark on its `\n`, so writing at `at`
would make the new `\n` the item's terminator and move the item's key,
tick and placement onto it — writing the item on every return, and a
concurrent tick from another device landing on the old `\n`, now the
empty row. B trades a bookkeeping bug for a merge anomaly. A states
what the facade was missing: the two positions are one write.

**Why the view record stays at `at`.** It decides the tie against an
unseen insertion at `at + 1`. The document puts the new `\n` between
the item's `\n` and text the other device put at the start of the next
item, so that text stays on the next item; `steps(at, ...)` says the
same, `steps(at + 1, ...)` loses the tie (the entry goes first) and
reads it onto the new row. Reproduced below as
`a_return_at_an_items_end_leaves_the_next_items_new_text_on_it`; a
throwaway prototype of A1 with the view record unchanged turned all
four tests green with the rest of `keepclone-core` (reverted).

## Analysis

- `keepclone-document/src/editor/lines.rs` `split()`: with checkboxes
  shown and the caret at an item's end, inserts at `body.end(line) + 1`,
  so the document reports `[Retain(at + 1), Insert(1)]`.
- `keepclone-core/src/application/view_log.rs` `written_by()`:
  `SplitLine { at }` → `steps(at, Insert(1))`, used twice by
  `editor.rs::edit`: `in_view` (the transform) and `in_document` (the
  judge).
- `editor.rs` `Written::matches` / `account_for`: no match, so the
  split is absorbed as unseen, the view moves, and every later
  operation named against the old view at or past `at + 1` is mapped
  forward through it — one position into the next item.
- The only way a `SplitLine` writes a single `\n` at `at + 1` is this
  case (item's end, checkboxes shown, an empty item included); a list
  continuation is a second commit, already skipped as `changes[1..]`,
  and markers are not read with checkboxes shown.

Reproduced (`core/crates/keepclone-core/tests/application_view.rs`,
new section "a return at an item's end", on the task branch):

```yaml
a_return_at_an_items_end_is_the_shells_own_change:             view 1, expected 0
text_typed_on_the_row_a_return_at_an_items_end_opened_lands_on_it:             "Milk\n\nyNext"
a_paste_with_a_line_break_at_an_items_end_makes_three_items:   "Milkx\n\nyNext"
a_return_at_an_items_end_leaves_the_next_items_new_text_on_it: "Milk\n\nZyNext"
```

## Implementation Strategy

A1: the document-side record of a return accepts either spelling of
the one write. `written_by` stays a pure function of the operation and
`in_view` is unchanged; `Written` (or what builds it for
`Editing::Document(SplitLine { at })`) also accepts the insert one
past `at` in `matches`. A comment at that spot says why: the document
writes the new `\n` after the item's own, which is the same text.

Rejected: B (above); A2/A3 (fork 2); a text-aware normaliser sliding
any `\n` insert across an adjacent `\n` for every operation — general
machinery for one operation's one case, and it needs the text.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  Written and its construction: the return's second spelling
core/crates/keepclone-core/tests/application_view.rs:
  the four tests above (written in preparation, red)
core/doc/architecture/application-api.md:
  "An offset is counted in the view the operation names", paragraph
  "The document is held to what the operation said": a return at an
  item's end is held to either position, and why
```

## Task Checklist

1. Baseline: the four tests red, everything else green.
2. A1 in `editor.rs`; the four tests green.
3. The paragraph in `application-api.md`.
4. The full gate, the live editor tests included.

## Claims the tests carry

- A return at an item's end, checkboxes shown, does not move the view.
- Text typed, under the same view, on the row a return at an item's
  end opened lands on that row.
- `x`, return, `y` at the end of `Milk` over `Next`, under one view,
  reads back `Milkx` / `y` / `Next`.
- Text the other device put, unseen, at the start of the next item
  stays on it; only the person's text is on the new row.
- Unchanged: a return inside an item, and a list continuation (its
  automatic commit still unseen) — the existing view tests hold.

## Boundaries

- **`keepclone-core`'s facade only.** `lines.rs` and the rest of
  `keepclone-document` are not touched: where the `\n` goes is the
  document's settled placement (fork 1).
- **No `messages.rs` change**, so no bindings regeneration; no
  `Operation`, `Reply` or `Note` field moves.
- **`in_view` stays `steps(at, Insert(1))`**, and `written_by` stays a
  function of the operation alone (fork 3); `view_log.rs` is untouched.
- **`transform`, `map_offset`, `normalised` untouched**: the fix is in
  what a return is held to, not in how deltas compose.
- **No shell edit.** The trap "A return at an item's end is not counted
  as the shell's own" in `mobile/doc/architecture/editor.md` exists on
  F114's branch only; its removal is F114's rebase step (the lead's
  call). If F114 is on `main` when this is executed, say so in the log
  and ask rather than removing it here.

## Definition of done

```sh
cd core && cargo fmt --check                               # clean
cd core && cargo clippy --all-targets -- -D warnings        # clean
cd core && cargo test                                       # all green
cd core && cargo test -p keepclone-core --test application_view \
  items_end                                                 # 4 passed
# the live editor tests against the running stack, as doc/toolbox.md's
# row spells them (live_session and its siblings, -- --ignored): green
git diff main --stat -- core/crates/keepclone-document \
  core/crates/keepclone-core/src/application/messages.rs \
  core/crates/keepclone-core/src/application/view_log.rs     # empty
```

Every cargo line runs with `CARGO_TARGET_DIR` pointing at a warm
shared target; no fresh `core/target`.

## Risks

- **A1 accepts a write it should not.** A future `split` path writing a
  single `\n` at `at + 1` for another reason would be taken as the
  shell's own. Today only the item's-end case does (Analysis); the
  comment at the rule names it, so a change to `split`'s placement
  meets it.
- **The tie.** Moving `in_view` along with the judge reads the other
  device's text onto the new row; the fourth test is what shows it.
