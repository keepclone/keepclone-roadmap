# Say at the top of the copy review what the person is choosing

# Abstract

The copy review's first sentence says only why the copy exists, not what
the screen asks the person to decide; the old client's went on "Keep the
one you want, or keep both as separate notes." The buttons below explain
each choice, so nothing is missing for a reader who gets that far. Where
the copy is shown alone and only Keep both is offered, the sentence must
not name choices that are not there.

# Context

Found in `F127`'s review, 2026-09-24. `F115` built the screen and is
done; this is a gap against the old client, so it is v2. `F127` (Keep
the copy, the third outcome) has landed, so the lead has three
outcomes to name.

```yaml
mobile, at 0cddf6b:
  lib/sync/copy_words.dart:44-54 copyReviewLead(cause):
    horizon: '... It was kept as a separate note rather than thrown
      away.'
    deletedElsewhere: '... They were kept as a new note rather than
      thrown away.'
    neither names the choice
  lib/sync/copy_review_screen.dart:396-399: the lead is drawn over
    every _Review, including the copy alone (account null or in the
    trash, 380-386), where only Keep both is offered (420-435)
  lib/sync/copy_words.dart:122-145: the three labels and their
    explanations, and keepBothAloneExplanation for the alone case
frontend (read-only reference):
  lib/notes/presentation/conflict_review/note_copy_text.dart:63-66
    comparisonLead: 'This note was edited in two places before the two
    devices saw each other's version, so both were kept. Keep the one
    you want, or keep both as separate notes.'
  lib/notes/presentation/conflict_review/conflict_review_screen.dart:
    141-148 drawn only where both versions are present
```

Google Keep has no copy review to compare against (unverified: Keep
is not known to surface a sync conflict as a screen at all), so the
reference is the old client.

## Decided (defaults under a lead, open to veto in `30-plan.md`)

- The words are the old client's ending, "Keep the one you want, or
  keep both as separate notes.", one sentence for both causes: "the one
  you want" covers both keep-ones, so it names all three outcomes.
- It is a line under the lead, drawn only beside two notes; the copy
  alone gets no ending, since its own sentence and *Got it*'s
  explanation already say what is left.

# Goal

The review's first sentence says what the person is being asked to
decide, where there is a decision; the copy alone is not told of
choices it is not offered.

# Acceptance Criteria

- With both versions drawn, the lead for each cause is followed directly
  by the choice among the outcomes the screen offers.
- With the copy alone, the lead names no keep-one.
- A widget test pins both, by the words in `copy_words.dart`.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- Source: `F127`'s review, 2026-09-24.
- `mobile/lib/sync/copy_words.dart:44-54` (at 0cddf6b)
- `mobile/lib/sync/copy_review_screen.dart:380-435`
- `frontend/lib/notes/presentation/conflict_review/note_copy_text.dart:63-66`
- `frontend/lib/notes/presentation/conflict_review/conflict_review_screen.dart:141-148`
