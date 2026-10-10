# Keep a paste or replaced word whole beside another device's typing

# Abstract

When this device pastes text holding a line break, or replaces a word at
the start of a line, at almost the same moment another device inserts
text at the same spot, the other device's text can end up inside the
paste or before the replaced word. For example, pasting "a\nb" after
"Wond" while the other device inserts "REMOTE" gives "WondaREMOTE\nb".
No text is lost, only its order; Google Keep keeps a pasted text and a
replaced word whole.

# Context

Found in `B115`'s preparation, 2026-09-25, and filed there as the
named cost of its V2 default rather than pinned.

The window: the other device's insert has reached the core, the shell
has not drawn it yet, and this device sends two or more operations
against the older view. B115 ties a typed insertion before the other
device's text (so `Wond|` + `e` reads `WondeREMOTE`), except on a line's
start in the document, and a return after it (B115's V1, the
maintainer's, 2026-09-26: `WondREMOTE\n|`).

Seen at 86f316a7 with a probe through `Session::dispatch` (written, run
and removed in preparation):

```yaml
paste a\nb at Wond| + REMOTE at 4:          WondaREMOTE\nb
word replaced at a line start:
  wond| + REMOTE at 4, delete 0..4, Wonder at 0:        REMOTEWonder
  milk\nwond| + REMOTE at 9, delete 5..9, Wonder at 5:  milk\nREMOTEWonder
the same mid-line:
  milk wond| + REMOTE at 9:                 milk WonderREMOTE   (right)
the other device typing before the word:
  |wond + REMOTE at 0, the same replacement: REMOTEWonder       (right)
  milk |wond + REMOTE at 5:                 milk WonderREMOTE   (wrong)
```

**The two cases have different causes.**

```yaml
paste:
  the mobile shell sends it as pieces, InsertText a, SplitLine, InsertText
  b, each against the older view (mobile body_operations.dart). The text
  takes the typed tie (before REMOTE) and the return B115's V1 (after
  it). No line start is involved: b meets no remote insert.
replaced word:
  a replacement is DeleteText then InsertText. Once the delete has run,
  the view log holds the other device's insertion at the deleted span's
  place, and no longer says whether it stood after the deleted word or
  before it. The line-start exception then reads the document, where
  this device's own delete has just put REMOTE on a line's start, and
  places Wonder after it.
```

The same lost side is behind the last probe row, `milk WonderREMOTE`
where the other device typed before the word, and it is pinned today:
`a_delete_beginning_where_the_other_device_inserted_keeps_that_text`
reads `aWXXc` (B115 moved it from `aXXWc`; the test's claim is about
the delete keeping `XX`, not where `W` goes).

**What Keep does** (not checked by hand: Keep shows no remote caret,
and a window of milliseconds cannot be produced on two phones). A paste
and an autocorrect replacement are each one edit of Keep's text field,
and whatever merge Keep runs on a note's text keeps one edit's inserted
run in one piece; that is a guess about Keep's mechanism, held with
fair confidence about the result. So, in a text note, the paste reads
`WondREMOTEa\nb` or `Wonda\nbREMOTE`, never split. In a Keep list each
item is a text of its own: pasted lines become new items, and the
first piece merges into the item the other device appended to, so
`WondaREMOTE` / `b` or `WondREMOTEa` / `b`; Keep's list never puts
`REMOTE` on the new item. A replaced word is merged like any edit: the
other device's text stays on the side of the word it was typed on
(`WonderREMOTE`, `milk REMOTEWonder`).

`B115`'s plan, "Rejected on the way", rejected a tie decided per unseen
change ("a third rule the caret does not follow") and the refinement
"after only where the remote text ends a line" (it moves the automatic
list marker case). ADR-0043 leaves the side a typed letter or a return
lands on to `application-api.md`, so no ADR changes here.

## Placement

v2.1, after `F117`. The defect is in the note model v2 finishes, and it
is `B115`'s own code, best worked while that is fresh - but it needs
two operations inside one keystroke's window at a tie with another
device's insert, it loses no text (only the order around the remote
insert), and nothing in the shell transition waits on it. v3 is the
Keep import and does not fit; if v2 closes without it, v5 is where it
would go.

## Open questions

Both go to a design-sparring round; `30-plan.md`, "The fork", carries
the options with their costs.

- **The replaced word**: what tells the core which side of this
  device's deleted text the other device's insertion stood on - a mark
  on the log's insertion saying whether it landed on a line's start
  (fixes the two line-start rows only), or one saying which side of
  this device's own deletion it stood (fixes every replacement row
  above, and
  moves `aWXXc` back to `aXXWc`, at the cost of a tie per unseen
  change).
- **The paste**: one operation from the shell, tied as a return
  (`WondREMOTEa\nb`), a run of operations keeping the first piece's
  tie (`Wonda\nbREMOTE`, which also moves a return typed right after a
  character in the window), or the paste left as it is (Keep's list
  answer, not its text note's).

# Goal

A paste with a line break, and a word replaced from its first letter
at a line's start, sent against a view older than a remote insert at
the same offset, land whole on one side of the remote text, as Keep
would show them, without moving the automatic list marker case `B115`
keeps green.

# Acceptance Criteria

- The paste lands whole on one side of the remote text
  (`WondREMOTEa\nb` or `Wonda\nbREMOTE`, the side decided at the
  design-sparring round), and tests in the core pin it in both peer
  orders.
- A word replaced from its first letter at a line's start stays before
  the remote text that was typed after it (`wond` + `REMOTE`, replaced
  by `Wonder`, reads `WonderREMOTE`), at the note's start and on a
  later line; tests in the core pin both.
- `B115`'s table stays green, the automatic list marker case included,
  except for rows the design-sparring round names as moving.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- Source: `B115`'s preparation, 2026-09-25 (its `30-plan.md`: the case
  table rows "paste a\nb" and "word replaced from its first letter",
  "Rejected on the way", and V2's cost).
- The probe at 86f316a7, its six rows above (B129's preparation,
  2026-10-10).
- `core/crates/keepclone-core/src/application/editor.rs:426-442`
  (`caret_tie`), `653-665` (`typed_tie`)
- `core/crates/keepclone-core/src/application/view_log.rs:276-350`
  (`rebase_operation`, `tie_of`)
- `mobile/lib/notes/editor/input/body_operations.dart:26-32, 71-80`
  (a replacement is a delete then an insert; a `\n` is a split)
