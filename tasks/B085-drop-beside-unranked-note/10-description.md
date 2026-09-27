# A drop beside an unranked note lands at the far end

# Abstract

`rank_of` answers `None` both for "no neighbour" and for a neighbour
carrying no rank, and `rank_between` reads `None` as no bound; the
manual view sorts unranked notes first. A drop beside one lands in the
middle of the ranked notes or at the far end, not where it was aimed.

# Context

```yaml
core/crates/keepclone-core/src/account/notes.rs (at ff4cfbc8):
  Placing::rank_of (:966-980): no neighbour and no rank -> both None
  Placing::move_between (:812-830): hands both to rank_between
  Placing::move_after, manual_order (:835-875): B077's rule, over
    ranked notes only
core/crates/keepclone-document/src/rank.rs:44-50:
  None is no bound; (None, None) -> "n", the middle of the alphabet
core/crates/keepclone-core/src/application/views.rs:196-200:
  Axis::Rank(None) stands before every ranked note, then the id
core/crates/keepclone-document/src/editor/ranks.rs:1-10, 94-117:
  the checklist's rule (D16): a line with no rank next to the gap is
  re-ranked with the placed one, "since it has no rank to place
  against"
```

Cases today, `u` unranked, `r` ranked, in the manual order:

```yaml
previous u, next u:     (None, None) -> "n": among the ranked notes
previous None, next u:  (None, None) -> "n": the same
previous u, next None:  (None, None) -> "n": the same
previous u, next r:     (None, r) -> below r: after every unranked note
previous r, next u:     (r, None) -> above every rank: the far end (a
                        view a pass changed under the drag)
```

**How an unranked note arises.** Nothing this build writes leaves one,
and no command but `MoveNote` writes the rank register. It comes from a
record this build did not write: a pulled note whose rank register is
absent or not text, or `create_note` / a conflict copy when the
account's lowest rank is one `rank_between` refuses — itself a foreign
rank (`rank_above_every_note`'s `.ok()`). The old client never met the
case: a note without a rank was refused at the payload (F026, settled
2026-08-15, "every note carries a rank"). The core instead admits the
note and leads the manual order with it. B077 left this reading out of
its scope; found preparing B077.

**Answered by ranking the unranked notes on the move** (the default,
open to veto in `30-plan.md`): the checklist's rule, over notes. Every
note the account holds without a rank, in the order the views show them
(by id), is ranked together with the moved note placed among them,
below the lowest rank in the whole account. Reading an unranked note as
"below every rank" alone cannot put a note between two of them: they
have nothing to place against. The run is ranked for good, so the next
drop there is an ordinary one.

# Goal

A drop next to a note nobody has placed lands where it was dropped, and
no other note changes place against another in any view.

# Acceptance Criteria

- Between two unranked notes, the moved note stands between them.
- Before the first unranked note of a section (no `previous`), it
  stands first.
- After the last unranked note, with a ranked `next` or none, it stands
  between that note and `next`.
- `previous` ranked and `next` unranked: it stands directly after
  `previous`, as B077 lands any pair that does not ascend.
- Ranking the run moves no note against another in any view, a note the
  view hides (archived, trashed) included once it is back.
- The answer is `Done`; the reads and every row the move writes are one
  transaction (`SyncEngine::checked_write`, ADR-0038 r8).
- B077's and B078's MoveNote tests hold unedited; `rank.rs`,
  `messages.rs`, `core/bindings/` and `mobile/` do not change.
- `Placing::rank_of`'s and `Account::move_note`'s docs and the API
  page's MoveNote paragraph say what an unranked neighbour answers.
- The `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `notes.rs:818-829` (`move_between`), `:966-980` (`rank_of`)
- `rank.rs:44-50`; `views.rs:196-200`; `editor/ranks.rs:94-117`
- `tests/application.rs:955`, `a_note_nobody_placed_leads_the_manual_order`:
  how a test makes one (`set_note_meta(.., MetaKey::Rank, None)`)
- B077's `30-plan.md` Boundaries and `50-result.md` Follow-up
- F026's `10-description.md`, "Settled": every note carries a rank
