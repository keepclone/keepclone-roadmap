# Plan

## Open to veto (defaults taken)

| # | Default | Why | Alternative |
| --- | --- | --- | --- |
| V1 | The words are the old client's: "Keep the one you want, or keep both as separate notes." | Grounded in `frontend/.../note_copy_text.dart:63-66`; "the one you want" covers both keep-ones, so it still names all three outcomes | New words naming each button |
| V2 | One sentence for both causes, not one per cause | The ending is about the buttons, which do not change by cause; a `DeletedElsewhere` note always answers `NoSuchNote`, so in practice only `horizon` ever shows it | A per-cause switch |
| V3 | Drawn as its own line under the lead, in the slot the alone sentence uses; the two never show together | `_aloneBecause` is non-null exactly where `_compared` is null (`copy_review_screen.dart:357-395`), so the slot holds either the choice or why the copy stands alone | Appended into the lead's own `Text` |
| V4 | The copy alone gets no ending | Its alone sentence already says why, and *Got it*'s explanation says what it does; the trashed-note sentence already names its own way out | An ending naming *Got it* |

Keep has no copy review to compare against; that claim is not grounded
in the repository beyond `copy_words.dart`'s doc comment ("Keep has no
equivalent surface"), so the reference is the old client.

## Analysis

Read at `484bc7cb`; still real, and no other of B123, B124, B150 fixes
it.

```yaml
mobile/lib/sync/copy_words.dart:44-54  copyReviewLead(cause): neither
  cause names the choice
mobile/lib/sync/copy_review_screen.dart:
  389-395  _aloneBecause; 405-412 the lead, then the alone sentence
  421-449  Got it alone, or the three outcomes
```

## Implementation strategy

A `const String copyReviewChoice` in `copy_words.dart`, with a doc
comment saying why it is drawn only beside two notes. `_Review.build`
draws, under the lead, `aloneBecause ?? copyReviewChoice` (or the
equivalent), with the existing 8-pixel gap.

## Files to modify

- `mobile/lib/sync/copy_words.dart` — the new sentence.
- `mobile/lib/sync/copy_review_screen.dart` — `_Review.build`'s second
  line.
- `mobile/test/sync/copy_notice_test.dart` — the claims below.
- `mobile/doc/architecture/sync.md` — the "both read, neither in the
  trash" row (≈ 364) names the sentence.

## Tests (claims, by the words in `copy_words.dart`)

- Beside two notes, for each cause, the choice sentence is drawn.
- Beside the copy alone (note gone, note in the trash) it is not.

## Boundaries

- Do not change `copyReviewLead`'s words, the banner's sentence, the
  buttons, their labels or their explanations.
- Mobile-only; no core or message change.
- Shared files with B123, B124, B150: `copy_review_screen.dart`,
  `copy_words.dart` (B150), `copy_notice_test.dart`, `sync.md`.
  Landing order: B125 first (it touches only `_Review.build`'s lead
  lines), then B123, B124, B150.

## Definition of done

From `mobile/`: `fvm dart format .`, `fvm flutter analyze`,
`fvm flutter test`; `cairn arch check`. No device step; B181 owns the
large-font layout of this screen.

Assumption: no test finds the lead by a `textContaining` that the new
line would also match.
