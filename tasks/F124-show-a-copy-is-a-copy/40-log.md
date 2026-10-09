# Log

## Preparation

- The filed criteria had `Card` and `Note` read `forked_from` and
  `copy_cause` from the copy's document. Dropped. ADR-0027's 2026-09-24
  revision, written two days after this task was filed, makes the
  notice the marking and has every review outcome end it. The document
  marks are permanent and synced, so a mark built on them would stay
  after *Keep both*.
- The old client (`frontend/`) marked both notes' cards and the copy's
  editor while the copy waited for review (`_CopyMarker`, `_CopyStrip`).
  That is what makes the editor's way to the original the missing half
  of the review, not a new ability.
- A notice ending writes no note, so an open view would not re-answer
  the copy's card on its own (`Reading::serves`). Named in the plan as a
  claim, since it is the one way the mark goes stale.

- 2026-10-09 lead: readied. V1 to V10 are the lead's decisions, open to veto, with one override: V3 now marks both cards (the preparer proposed the copy's only), because the old client marked both and an old client feature is never dropped; the look is negotiable and the frames show it for the maintainer's veto. V8's card field widens from a bool to a two-variant value to carry that. Messages change, so it runs in a core slot after T043 lands and regenerates the binding.
