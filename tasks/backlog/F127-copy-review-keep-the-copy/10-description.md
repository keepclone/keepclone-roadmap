# Offer the third outcome in the copy review: keep the copy

# Abstract

The copy review in `mobile/` offers *Keep both* and *Delete the copy*;
the Dart client offered three, and the one missing is the outcome where
the copy's text wins — so a person who came back after the horizon can
keep both notes or throw their own edit away, and nothing else.

# Context

`F013` built the review in the Dart client and it is still readable:

```yaml
frontend/lib/notes/presentation/conflict_review/note_copy_text.dart:80-82
  keepBothLabel, keepMineLabel, keepTheirsLabel
frontend/lib/notes/domain/note_service.dart:1284  keepBothOf  - clears the mark
frontend/lib/notes/domain/note_service.dart:1294  keepTheirsOf - trashes the copy
frontend/lib/notes/domain/note_service.dart:1339  keepMineOf  - writes the
  copy's content onto the original, then trashes the copy
mobile/lib/sync/copy_words.dart:86-87    keepBothLabel, deleteTheCopyLabel
mobile/lib/sync/copy_review_screen.dart  the two buttons it draws
```

`F115` shipped two of the three and said why in its plan's row D2: the
third writes the copy's content onto the original and **no core command
does that**, and trashing the original instead was read as discarding
the shared history and every other device's edits.

## What the core says now

Checked at the line rather than assumed:

```yaml
core/crates/keepclone-sync/src/fork.rs:79  keep_as_copy
  the copy is a new record with a fresh id, marked ForkedFrom and
  CopyCause, ranked above every note and queued - the original is
  untouched
core/crates/keepclone-core/src/application/messages.rs:26-310  Command
  no message writes one note's content onto another; every write is an
  Operation on an open note
```

So the reference's own mechanics are still unavailable, and that half of
D2 holds.

The other half is what this task reopens. `ADR-0027` §4 says history is
**referenced, never copied**: pre-fork versions live once under the
original's id and the copy walks `forkedFrom` into them. Trashing the
original does not delete them — `ADR-0013`'s window keeps the record,
and the pointer only dangles once it is purged, which §4 already accepts
as a stated cost and `F061` already warns about before a delete forever.
And §5 names the cleanup in both directions: *"keep one (trash the
other, undoable for the trash window)"*. The outcome the review is
missing is therefore inside the decision, not against it.

## What the third outcome most likely is

*Delete the note* — `Trash` on the original, then `AcknowledgeNotice` —
mirroring *Delete the copy* exactly: both are ordinary trash, both
undoable for the retention window, both converge by ordinary sync, and
neither needs a message the core does not have. The copy then stays as
the account's note, carrying its `ForkedFrom` into a trashed original.

## Open questions

- Is the mirror the shape the maintainer wants, or should the third
  outcome stay dropped until a core merge command exists? This is a
  product fork and is not settled here.
- What the screen says before it trashes the note: the copy's history
  reaches through `forkedFrom`, so a later *Delete forever* on the
  original is what actually costs it. `F061` is the warning and `T056`
  is the count behind it, and whether this screen mentions it at all is
  open.
- The degraded case is unchanged: when the original is already gone the
  screen shows the copy alone, and a third outcome has nothing to act
  on.

# Goal

A person reviewing a kept copy can choose their own version, not only
*keep both* or *throw mine away*, in the shape the Dart client offered.

# Acceptance Criteria

- The copy review offers a third outcome that keeps the copy and takes
  the note it forked off out of the notes list, built from core commands
  alone — no Dart code writes one note's content onto another.
- Its wording says what it will do before it is pressed, in one place
  with the other two (`mobile/lib/sync/copy_words.dart`), and the notice
  is acknowledged so the banner and the review both go.
- It is undoable for as long as the trash keeps the note, and the copy
  keeps its `forkedFrom`.
- It is not offered where there is nothing to act on — the dangling case
  keeps exactly what it has now.
- Widget tests cover the third outcome's commands and their order
  against `FakeCoreClient`, with no core library present.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` adds no finding.

# Evidence

- `F013` — the review this is measured against, and its three outcomes
- `F115`'s `30-plan.md` row D2 and its `50-result.md` — why two shipped
- `ADR-0027` §4 (keep-both mechanics, history referenced) and §5 (keep
  one, trash the other, undoable for the trash window)
- `ADR-0013` — the trash window that makes it undoable
- `core/crates/keepclone-sync/src/fork.rs:79` — `keep_as_copy`
- `frontend/lib/notes/domain/note_service.dart:1284-1355`
- `mobile/lib/sync/copy_words.dart`, `mobile/lib/sync/copy_review_screen.dart`
