# Result

## Commit

Committed on `fix/B125-copy-review-says-the-choice` with the
maintainer's permission, passed on by the v2.1 lead, as 4a43b150; one word in a doc comment fixed by the lead and rebased onto main 9b6f86b7 as b8eebf11:

```text
fix(sync): say under the copy review's lead what the person chooses

The lead said only why the copy exists. Beside two notes it is now
followed by the old client's ending, "Keep the one you want, or keep
both as separate notes.", one sentence for both causes. The copy
alone keeps its own sentence in that slot and names no keep-one.

Closes B125
```

## Summary

`copyReviewChoice` in `copy_words.dart` holds the sentence. `_Review`
draws, in the line under the lead, `aloneBecause ?? copyReviewChoice`:
the choice beside two notes, the alone sentence where the copy stands
alone. The two never show together. Veto rows V1-V4 were taken as the
lead's decision.

Steps the lead's brief took over: the status changes (no `roady task
start` or `roady task review` run here), the commit, and the files
read.

## Acceptance Criteria

- **With both versions drawn, each cause's lead is followed directly by
  the choice.** Two widget tests, one per `NoticeCause`, list every
  `Text` in tree order and check the choice sits at the lead's index
  plus one. With the screen line put back to the base's, both fail
  (see Tests).
- **With the copy alone, the lead names no keep-one.** Two widget
  tests: note gone (`NoSuchNote`) and note in the trash; each finds
  its alone sentence and no `copyReviewChoice`.
- **A widget test pins both, by the words in `copy_words.dart`.** The
  four tests above use `copyReviewLead`, `copyReviewChoice`,
  `copyAloneExplanation` and `copyOfTrashedNoteExplanation`.
- **`fvm flutter analyze` and `fvm flutter test` are clean.** See
  Tests.

## Changes

- `mobile/lib/sync/copy_words.dart` — `copyReviewChoice`, with why it
  is drawn only beside two notes and is one sentence for both causes.
- `mobile/lib/sync/copy_review_screen.dart` — `_Review.build`'s second
  line is the alone sentence or the choice.
- `mobile/test/sync/copy_notice_test.dart` — four tests in "what
  happened, said by cause", and `_textsInOrder`.
- `mobile/doc/architecture/sync.md` — the "both read, neither in the
  trash" row names the line.

## Tests

From `mobile/`:

- `fvm dart format .` — 221 files, 0 changed.
- `fvm flutter analyze` — "No issues found!"
- `fvm flutter test` — "+1764: All tests passed!" (four of them new).
- `cairn arch check` — "no findings".

Can it fail: with `_Review.build`'s line put back to the base's (the
alone sentence only, under `if`), `copy_notice_test.dart` gave
"+48 -2: Some tests failed." — the two "beside two notes, the
<cause> lead is followed by the choice" tests, `Expected: <1>`,
`Actual: <-1>`. Restored, the file passes, "+50". The two copy-alone
tests pass on the base too, since the base never draws the sentence;
they fail on a change that draws it unconditionally or appends it to
the lead.

No device step; B181 owns this screen's large-font layout.

## Documentation

`mobile/doc/architecture/sync.md`'s row updated. Nothing else describes
the lead's lines.

## Follow-up

None.
