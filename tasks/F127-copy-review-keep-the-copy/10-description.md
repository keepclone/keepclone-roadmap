# Offer the third outcome in the copy review: keep the copy

# Abstract

The copy review in `mobile/` offers *Keep both* and *Delete the copy*;
the Dart client offered three, and the one missing is the outcome where
the copy wins — so a person who came back after the horizon can keep
both notes or throw their own edit away, and nothing else.

# Context

`F013` built the review in the Dart client and it is still readable:

```yaml
frontend/lib/notes/presentation/conflict_review/note_copy_text.dart:80-101
  Keep both / Keep mine / Keep theirs, each with the sentence saying
  what it does; "Copy moved to trash" and an Undo after a keep-one,
  "Both notes kept" after keep-both
frontend/lib/notes/presentation/conflict_review/conflict_review_screen.dart
  :293-330  the three as one stretched column, Keep both filled
  :332-370  the screen pops; the snackbar's Undo restores the copy
frontend/lib/notes/domain/note_service.dart:1339  keepMineOf - writes the
  copy's content onto the original, then trashes the copy
mobile/lib/sync/copy_words.dart:120-121  keepBothLabel, deleteTheCopyLabel
mobile/lib/sync/copy_review_screen.dart  the two outcomes it draws
```

`F115` shipped two of the three because no core command wrote one
note's content onto another. **`F147` added it**:
`Command::KeepCopyContent { copy_id }` writes the note the notice names
until it reads as the copy, moves the copy's pictures onto it, trashes
the copy and ends the notice, in one transaction — the old client's
*Keep mine*. It is in the generated bindings
(`Command.keepCopyContent(copyId:)`); `mobile/lib/core/` does not yet
expose it as a typed extension. No message change is needed.

The maintainer ruled on 2026-09-22 that the third outcome comes back
(`F100`'s map, unit 9b), and that what the old client offered ships.

**`ADR-0027`'s keep-one already covers the outcome.** Its 2026-08-21
revision says keep-one resolves onto the original record — "keep mine"
writes the chosen content onto the original and trashes the copy, so the
copy is always what goes — which is what the command does. What that
revision also says, and the core no longer does, is that the marking is
derived from the two notes, so a keep-one's undo brings it back: the
marking is a device-local notice every outcome ends, and the undo
restores the copy as a note of its own. The plan carries a dated
revision recording that, shown to the maintainer before it lands (r5 is
user-owned).

`NoticeCause.deletedElsewhere` (`B088`): the note is gone, the command
answers `NoSuchNote` for it, and the review already draws the copy
alone there (`B079`); the third outcome is not offered.

# Goal

A person reviewing a kept copy can keep their own version on the note,
not only *keep both* or *throw mine away*, in the shape the Dart client
offered.

# Acceptance Criteria

- Where both notes read and neither is in the trash, the review offers
  three outcomes in the old client's order — *Keep both*, *Keep the
  copy*, *Keep the note* — each with the sentence saying what it does,
  all worded in `mobile/lib/sync/copy_words.dart`.
- *Keep the copy* sends `KeepCopyContent { copy_id }` while the review
  still holds both notes open, and nothing else that writes; both notes
  are closed afterwards. No Dart code writes one note's content onto
  another.
- After either keep-one the screen closes and a snackbar says "Copy
  moved to trash" with an *Undo* that sends `Restore { copy_id }`; after
  *Keep both* it says "Both notes kept" and offers no Undo.
- A refusal of *Keep the copy* naming either note (`NoSuchNote`,
  `NoteInTrash`) re-reads both notes and draws the copy-alone or
  notice-alone case; any other refusal is said and the screen stays.
- Where the note is gone or in the trash — a `DeletedElsewhere` notice
  always is the first — *Keep the copy* is not offered.
- The banner stops showing the notice after *Keep the copy*.
- `ADR-0027` carries the dated revision above, and
  `mobile/doc/architecture/sync.md` describes three outcomes.
- Widget tests against `FakeCoreClient` cover each of the above, with no
  core library present; `cd mobile && fvm flutter analyze` is clean and
  `fvm flutter test` green.

# Evidence

- `F013` — the review this is measured against, and its three outcomes
- `F147`'s `50-result.md`, section "What F127 needs"
- `core/doc/architecture/application-api.md`, "Keeping a copy's content
  is one command, and moves the pictures" — the SD and the refusals
- `F100`'s map, unit 9b, and the maintainer's ruling of 2026-09-22
- `ADR-0027` §5 and its 2026-08-21 revision; `ADR-0013`'s trash window
