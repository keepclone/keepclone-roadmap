# Offer no Keep both on a copy whose note was deleted elsewhere

# Abstract

After the editor closed on a note deleted for good on another device,
and the banner's *Review* was tapped, "The kept copy" shows the copy
alone, since the note is gone, and offers one button: *Keep both*. Only
the copy exists, so there is nothing for "both" to name.

# Context

Seen in the maintainer's phone round of 2026-09-25 on main 26eabe0
(`B119` step 1).

```yaml
the screen: mobile/lib/sync/copy_review_screen.dart (at 22b9660)
  _aloneBecause (~381):   copyAloneExplanation where the note read
                          answered NoSuchNote; copyOfTrashedNoteExplanation
                          where it is in the trash
  _Outcome (~412):        label keepBothLabel, ALWAYS; only the
                          explanation switches to keepBothAloneExplanation
                          ("The copy stays as a note of its own, and the
                          banner stops coming back.")
  compared != null:       Keep the copy / Keep the note, drawn only with
                          two notes on screen
words: mobile/lib/sync/copy_words.dart
  keepBothLabel = 'Keep both'; keepBothAloneExplanation
cause: a DeletedElsewhere notice always answers NoSuchNote for its note
  (F147's log: "B088's review asked that a DeletedElsewhere notice be
  refused ... answers NoSuchNote { note }"), so this case is ALWAYS the
  copy-alone drawing
```

How it came to be. `B079` drew the copy alone (the notice-alone and
copy-alone cases) and changed the explanation there to a true sentence,
but kept the label (its V5): "The label stays *Keep both*". `F127`
added the third outcome and made the snackbar honest where the copy
stands alone ("pops and says nothing: 'both notes' would name a note
the reader cannot see"), and said the third outcome is not offered
there. The button's label was the one piece left.

The old client's words for the same case,
`frontend/lib/notes/presentation/conflict_review/note_copy_text.dart`:

```yaml
copyReviewTitleFor:        'About this note' when the copy is dangling
danglingExplanationFor(deletedElsewhere): >-
  This note was deleted on another device while this one was signed
  out, and you had an edit for it that had never been sent. The edit
  was kept as this note rather than thrown away. Nothing else is left
  of the original.
acknowledgeDanglingLabel:  'Got it'   # "The one action the degraded case
                                      # offers, which only stops the app
                                      # saying it again."
```

Keep has no such surface (it resolves concurrent edits silently), so
the wording is this app's own either way.

## Open (for the maintainer)

- The label: the old client's *Got it*, or a label in this shell's
  vocabulary (*Keep the copy* already names another outcome here, so
  not that).
- The trashed-original case is copy-alone too and shows *Keep both*
  today (`B079`'s V5), but there the note does exist, one tap away in
  the trash. Whether it changes with this, or keeps *Keep both*.

# Goal

Where the copy stands alone because its note is gone, the review's one
button says what pressing it does to the one note on screen.

# Acceptance Criteria

- A `DeletedElsewhere` review, and a horizon review whose note answers
  `NoSuchNote`, show no *Keep both*; the button carries the label the
  maintainer picks, and pressing it acknowledges the notice as today.
- The two-note review still shows *Keep both*, *Keep the copy*, *Keep
  the note* in that order, unchanged.
- The trashed-original case follows the maintainer's answer, and a test
  pins it.
- The words live in `copy_words.dart`, with a comment saying why the
  label differs where the copy is alone; `mobile/doc/architecture/sync.md`
  says it.
- A widget test per case in `mobile/test/sync/copy_notice_test.dart`,
  red at the base for the copy-alone one. `mobile/CLAUDE.md`'s gate is
  clean.

# Evidence

- The maintainer's phone round of 2026-09-25 on main 26eabe0 (`B119`
  step 1), filed under the maintainer's decisions of 2026-09-26 (the
  "Keep both" wording among the shell items before F117); the design
  note `doc/design-notes/2026-09-26-sync-off-the-command-path.md` sets
  that order
- `mobile/lib/sync/copy_review_screen.dart` (`_aloneBecause`, the
  `_Outcome` for *Keep both*); `mobile/lib/sync/copy_words.dart`
- `frontend/lib/notes/presentation/conflict_review/note_copy_text.dart`
  (`danglingExplanationFor`, `acknowledgeDanglingLabel`)
- `B079`'s `40-log.md` ("Folded in by the lead", V5); `F127`'s
  `50-result.md` (Deviations: Keep both says nothing where the copy is
  alone); `F147`'s `40-log.md` (a `DeletedElsewhere` notice answers
  `NoSuchNote`)
