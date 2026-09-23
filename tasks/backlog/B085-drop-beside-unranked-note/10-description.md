# A drop beside an unranked note lands at the far end

# Abstract

`rank_of` answers `None` for a neighbour carrying no rank, and
`rank_between` reads `None` as no bound; the manual view sorts unranked
notes first. A drop beside one lands in the middle or at the far end.

# Context

```yaml
core/crates/keepclone-core/src/account/notes.rs:523-550
  move_note -> rank_of: no rank -> None, same as no neighbour
core/crates/keepclone-document/src/rank.rs:40-43
  None is no bound; (None, None) -> "n", the middle of the alphabet
core/crates/keepclone-core/src/application/views.rs:177-179
  Axis::Rank(None) stands before every ranked note
core/crates/keepclone-core/src/account/notes.rs:583-596
  rank_above_every_note: .ok() leaves a new note unranked on failure
```

Cases: between two unranked notes, or before the first one, is
`(None, None)` = "n", somewhere among the ranked notes. `B077` keeps
"an unranked neighbour keeps today's reading (no bound)" out of its
scope; this is that reading. Found preparing `B077`.

Open: how an unranked note arises in practice (another client, an
import, a failed `rank_above_every_note`); and the answer — rank the
unranked run on the move, or read an unranked neighbour as below every
rank.

# Goal

A drop next to an unranked note lands where it was dropped.

# Acceptance Criteria

- Between two unranked notes, the moved note sorts between them.
- Before the first unranked note, it sorts first.
- Twins and out-of-order pairs keep `B077`'s answers; its tests hold.
- `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `notes.rs:545-548`; `rank.rs:42`; `views.rs:177-179`
- `B077`'s `30-plan.md`, boundaries (line 87)
