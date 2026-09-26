# Keep a paste or a replaced word whole at a remote insert, where its own line break makes the line start

# Abstract

`B115` makes an insertion typed against an older view take `B094`'s
caret rule at a remote insert's offset: it stays before the remote
text, except where its point is a line's start, where it goes after.
The exception reads the line start from the document - and a second
operation in the same one-keystroke window can create that line start
itself: a word replaced from its first letter at a line's start lands
after the remote text. A paste holding a line break splits around the
remote text too, for another reason: its text takes the typed tie and
its return keeps `Forward` (B115's V1), so the remote text ends up
between them.

# Context

Found in `B115`'s preparation, 2026-09-25, and filed there as the
named cost of its V2 default rather than pinned.

```yaml
the cases, from B115's 30-plan.md case table (against d04fe2b):
  paste a\nb at Wond| with a remote REMOTE at 4:
    d04fe2b  WondREMOTEa\nb
    B115     WondaREMOTE\nb     # a goes before REMOTE (the typed tie),
                                # the return after it (SplitLine keeps
                                # Forward, V1); b meets no remote insert
                                # at its offset, so D1 plays no part
                                # (probe at B115's review, 8959c20)
  word replaced from its first letter, at a line start:
    wond| + REMOTE, delete 0..4 + Wonder at 0 -> REMOTEWonder (D1)
    (mid-line it is right: milk WonderREMOTE)
the refinement B115 rejected (30-plan.md, "Rejected on the way"):
  after only where the remote text also ends a line - removes both
  costs, but turns the automatic list marker case red: the marker is
  an unseen change at a line start that does not end in a \n, and
  "oats" typed after a return would land before "2. "
  (1. milk\noats2. ); it also parts the keystroke's rule from the
  caret's, which the anchor cannot follow
B115's V2 (30-plan.md): "a paste with a line break at the tie reads
  Wonda\nREMOTEb, and a word replaced from its first letter at a
  line's start still lands after the remote text - both need a second
  operation in the one-keystroke window; filed as a finding, not
  pinned" - written before V1 kept the return Forward; with it the
  paste reads WondaREMOTE\nb, as above
core, at 0cddf6b:
  core/crates/keepclone-core/src/application/editor.rs:254-275
    held_offset: Backward, unless Backward != Forward and `before` is
    a line's start in the document (note_starts_a_line)
  core/crates/keepclone-core/src/application/view_log.rs:218-284
    rebase_operation: every insertion Forward today; B115 carries
    held_offset's tie into it
```

What a fix needs, as far as the preparation got: the line-start test
must tell a line start the document had before this device's pending
operations from one those operations made. The log holds deltas with
lengths, not text, and `B115` rejected a per-entry tie as a third
rule. No candidate exists yet.

## Placement

v2, after `F117`. The defect is in the note model v2 finishes, and it
is `B115`'s own code, best worked while that is fresh - but it needs
two operations inside one keystroke's window at a tie with another
device's insert, it loses no text (only the order around the remote
insert), and nothing in the shell transition waits on it. v3 is the
Keep import and does not fit; if v2 closes without it, v5 is where it
would go.

## Open questions

- How the tie learns which line starts are this device's own and
  unsent: a mark on the view log's entries, a second read of the
  document before the pending operations, or something else.
- Whether a paste should be one operation at the wire (one tie for the
  whole of it) rather than a run of InsertText and SplitLine.
- Whether the automatic list marker's case can be told apart the same
  way, which would let the refined rule stand.

# Goal

A paste with a line break, and a word replaced from its first letter
at a line's start, sent against a view older than a remote insert at
the same offset, land whole on one side of the remote text, without
moving the automatic list marker case `B115` keeps green.

# Acceptance Criteria

- The paste lands whole on one side of the remote text
  (`WondREMOTEa\nb` or `Wonda\nbREMOTE`, the side decided in
  preparation), and the line-start replacement likewise; tests in the
  core pin both.
- `B115`'s table stays green, the automatic list marker case included.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- Source: `B115`'s preparation, 2026-09-25 (its `30-plan.md`: the case
  table rows "paste a\nb" and "word replaced from its first letter",
  "Rejected on the way", and V2's cost).
- `core/crates/keepclone-core/src/application/editor.rs:254-275`
  (at 0cddf6b)
- `core/crates/keepclone-core/src/application/view_log.rs:218-284`
