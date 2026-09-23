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
  what it does; "Copy moved to trash" and an Undo after a keep-one
frontend/lib/notes/presentation/conflict_review/conflict_review_screen.dart
  :293-330  the three as one stretched column under the two versions,
            Keep both filled, the other two outlined
  :340-370  the screen pops and the snackbar carries the Undo
frontend/lib/notes/domain/note_service.dart:1339  keepMineOf - writes the
  copy's content onto the original, then trashes the copy
mobile/lib/sync/copy_words.dart:86-87    keepBothLabel, deleteTheCopyLabel
mobile/lib/sync/copy_review_screen.dart  the two outcomes it draws
```

`F115` shipped two of the three (its plan's row D2): the old client's
*Keep mine* writes the copy's content onto the original, and **no core
command does that** — every write is an `Operation` on an open note
(`core/crates/keepclone-core/src/application/messages.rs:26-310`). That
still holds.

The maintainer ruled on 2026-09-22 that the third outcome comes back
(`F100`'s map, unit 9b: *keep the copy, trash the note*). It is built
from commands the core has — `Trash` on the note, then
`AcknowledgeNotice` — mirroring *Delete the copy*: ordinary trash,
undoable for `ADR-0013`'s window, converging by ordinary sync.

**This revises `ADR-0027`, intentionally.** Its 2026-08-21 revision says
keep-one resolves onto the original record — "the copy is always the
thing that goes, and no `forked_from` is left dangling by a user's
choice" — and its 2026-08-23 revision exempts keep-one from `F061`'s
warning on that ground. Keeping the copy leaves its `forked_from`
pointing into a trashed note; the pointer dangles only if that note is
later deleted forever, whose confirmation already says the history goes
with it. §4's r4 (history referenced, never copied) and §5 (keep one,
trash the other, undoable) stand.

## What the core does not answer

A trashed note still opens and reads (`account/notes.rs:283`), and
`Note` carries no trashed flag (`messages.rs:1205`), so the review cannot
tell a trashed original from a live one. Two states reach that today:
the note trashed on another device, and this outcome's own half — the
note trashed, the acknowledgement refused or the app killed before it
ran. In both the review would compare against a note in the trash, and
*Delete the copy* there puts both notes in the trash. The core task that
closes it — `Note.trashed` — is named in the plan; this task depends on
it.

# Goal

A person reviewing a kept copy can keep their own version, not only
*keep both* or *throw mine away*, in the shape the Dart client offered.

# Acceptance Criteria

- Where both notes read and the note is not in the trash, the review
  offers three outcomes in the old client's order — *Keep both*, *Keep
  the copy*, *Keep the note* — each with the sentence saying what it
  does, all worded in `mobile/lib/sync/copy_words.dart`.
- *Keep the copy* sends `Trash(note_id)` and then
  `AcknowledgeNotice(copy_id)`, in that order, and nothing else; no Dart
  code writes one note's content onto another.
- After either keep-one the screen closes and a snackbar says which note
  went to the trash, with an *Undo* that sends `Restore` for that note.
- A note that answers `NoSuchNote` or reads as trashed is the copy-alone
  case: the copy, its explanation and *Keep both* only.
- A refused `Trash` sends no acknowledgement and leaves the screen open.
- `ADR-0027` carries a dated revision recording keep-one in both
  directions, and `mobile/doc/architecture/sync.md` describes three
  outcomes.
- Widget tests against `FakeCoreClient` cover each of the above, with no
  core library present; `cd mobile && fvm flutter analyze` is clean and
  `fvm flutter test` green.

# Evidence

- `F013` — the review this is measured against, and its three outcomes
- `F115`'s `30-plan.md` row D2 and its `50-result.md` — why two shipped
- `F100`'s map, unit 9b, and the maintainer's ruling of 2026-09-22
- `ADR-0027` §4, §5 and its 2026-08-21 and 2026-08-23 revisions
- `ADR-0013` — the trash window that makes it undoable
- `core/crates/keepclone-core/src/application/notes.rs:51` — `Trash`
  re-stamps `TrashedAt` and answers `Done` on a note already trashed
- `core/crates/keepclone-sync/src/engine.rs:702` — acknowledging removes
  a device-local row and writes nothing that syncs
