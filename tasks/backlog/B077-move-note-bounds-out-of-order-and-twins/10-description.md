# Refuse a drop whose neighbours are out of order, and mint distinct ranks between equal twins

# Abstract

`rank_between` never compares its bounds, so `MoveNote` between
neighbours whose ranks are out of order writes a rank that is not
between them. A drop between two notes that carry the same rank lands
after both. Neither case is refused.

# Context

```yaml
keepclone-document/src/rank.rs:59-106: checks alphabet and last letter
  only. ("u","g") -> "n"; ("n","n") -> "nn", after both. :42-43 says
  "the caller breaks the tie"; no caller does.
keepclone-core/src/account/notes.rs:513-524 move_note: no comparison
keepclone-core/src/application/views.rs:196-214: Manual = rank, then id
keepclone-document/src/editor/ranks.rs:1-10: the checklist re-ranks
  tied lines between the ranks around the tie (D16); notes do not
```

Twins arise when two devices drop notes between the same pair: each
device mints the same rank, and a later drop between those twins lands
after both. An out-of-order pair comes from a view drawn before a pass
reordered it. F119 cannot rule either out in Dart, because the shell
holds no ranks.

**A `Failure` variant is needed** for the out-of-order refusal. Through
`application.rs:685` it would arrive as `Internal`, a defect, when it
is really a stale view the shell recovers from by reading again, as it
does for `ViewOutOfDate`. That is a message change, so this task runs
alone, after F131. Twins need no variant if they are re-ranked.

# Goal

A `MoveNote` lands the note strictly between the two notes it names,
or it is refused with a failure that says the view is out of date.

# Acceptance Criteria

- Bounds out of order: nothing is written, and the answer is a new
  `Failure` that the API page documents together with its recovery.
- Equal bounds: the note lands between the twins, whether the twins are
  re-ranked the checklist's way or the move is refused (settled at
  preparation).
- `rank_between`'s doc and `tests/rank.rs` cover both cases. A
  two-device test sits next to `application.rs:903`.
- The bindings are regenerated. The core gate (fmt, clippy -D warnings,
  test) and the mobile analyze and test are clean.

# Evidence

- `rank.rs:39-106`, `account/notes.rs:506-540`, `editor/ranks.rs:1-10`
- F119's `10-description.md`: "The rank is not checked against its
  bounds"
- F060's open question "Do the ties survive?" (v5, after the twins)
