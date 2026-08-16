# Analysis

Pure client UI over data B010 guarantees exists, plus one recovery path
reading retained history. v2, after the v1 mechanics have landed and
stabilised. The plan will want refreshing against B010's real shapes
before execution — the copy's title convention and the anomaly log's
form are B010 implementation details this plan anticipates.

# Implementation Strategy

Marker and index first (derivable state), then the review screen with
its three actions on top of existing note operations (trash, open
editor), then the inbound recovery path, which is the only new sync-layer
touch.

What each step owes:

1. **Recognise a copy.** `forkedFrom` in the payload is what marks one —
   `B010` materialises it. Surface it as a marker on the note card, and as
   an entry point into review.
2. **The review screen.** The copy and the note `forkedFrom` points at,
   side by side, labelled which is whose — the copy is "yours", it was this
   account's unpushed edit. Three actions: keep this one (trash the other
   through the ordinary trash path), keep both (clear the marker), edit
   (merge by hand with both visible).
3. **A dangling `forkedFrom`** — original missing or purged — shows the
   copy with "forked from a note that no longer exists". No action is lost.
4. **Inbound recovery.** Where `B010` logs a non-head-parent apply, offer
   "recover the overwritten version": fetch the superseded snapshot from
   history (`records:fetch` / pull page), decrypt, materialise it as a new
   note with `forkedFrom` set, then enter the same review.

# Files to Modify

- `notes/` presentation — card marker, review screen, actions.
- a small local index over payload `forkedFrom` (notes domain).
- `sync/` — recovery: fetch superseded snapshot, decrypt, materialise
  with `forkedFrom` (reuses B010's copy construction).
- tests: widget tests for review; engine test for recovery.

# Task Checklist

- [ ] Copies carry a visible marker; review reachable from card and
      notice.
- [ ] Side-by-side with keep-one (trash), keep-both, edit.
- [ ] Dangling `forkedFrom` degrades with an explanation.
- [ ] Inbound anomaly → recover-from-history → same review.
- [ ] `fvm flutter analyze` / `fvm flutter test` green.

# Boundaries

- **Read `doc/adr/0027-fork-detection-and-resolution.md` first.** This plan
  assumes it, and assumes `B010` is built.
- **The marker state is derivable** — a local index over `forkedFrom`. Not
  a new synced field: ADR-0027 allows no back-pointer and no bookkeeping
  pushes.
- **Do not copy Google Keep's trash dialog wording here.** Keep has no
  equivalent surface, so there is nothing to imitate; the wording is this
  app's own.
- **Refresh this plan against `B010`'s merged shapes before executing.**
  The copy's title convention and the anomaly log's form are anticipated
  here, not established.

# Definition of done

```bash
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze     # zero issues
cd frontend && fvm flutter test
```

Widget tests cover the review actions and the dangling case; an
engine-level test covers inbound recovery.

# Risks

- **B010 shape drift.** The copy title convention and anomaly log format
  are assumptions until B010 merges; refresh this plan then.
- **History fetch semantics**: recovering the superseded version needs
  the *predecessor* of the anomalous seq, which `records:fetch` (newest)
  does not serve directly — the recovery may need a paged pull from
  before that seq. Contained in the recovery function; decide there.
