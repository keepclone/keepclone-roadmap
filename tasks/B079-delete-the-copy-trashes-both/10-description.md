# Delete the copy can put both notes in the trash

# Abstract

The copy review treats the original as gone only on `NoSuchNote`, but a
note trashed on another device reads as live, so the review still offers
*Delete the copy* and choosing it leaves both notes in the trash.

# Context

```yaml
the person: >-
  phone A, behind the horizon, kept a copy (ADR-0027). Phone B trashes
  the original. A reviews, picks Delete the copy meaning "keep the
  original" - and both are in the trash, the original to expire first.
mobile/lib/sync/copy_review_screen.dart:
  :73-76    both notes read once, in initState; nothing listens after
  :127-136  _readNote: null only on Failure_NoSuchNote
  :168      the copy-alone sentence only where the note read null
  :185-193  Delete the copy offered whenever the note read at all
  :207-210  _deleteTheCopy: Trash(copy_id), then AcknowledgeNotice
mobile/lib/sync/copy_words.dart:40-46:
  copyAloneExplanation, "said only where the core answered NoSuchNote"
why: a trashed note opens (account/notes.rs:283); Note has no flag
```

`F013`'s review read the local table, and a trashed original made the
copy *dangling* (`frontend/lib/notes/data/note_repository.dart:488`):
the copy alone, one card, "no longer in your notes", and *Got it* only.
A trashed copy dropped the mark, and the open screen left. `ADR-0027`'s
2026-08-21 revision says the same: the original counts while it is
"live and out of the trash". `F139` adds `Note.trashed_at`; this reads
it. `F127` (the third outcome) builds on the guard this adds.

Settled as defaults (`30-plan.md`, *Open to veto*): a trashed original
gets its own sentence, since "no longer in your notes" is untrue of a
note one tap away in the trash; a trashed copy takes the notice-alone
path, as `copyIsGoneExplanation` already claims; the open review
re-reads when another device changes either note.

# Goal

The review never trashes the copy while the original is in the trash,
and it says why it offers less.

# Acceptance Criteria

- An original read with `trashedAt` set gets the copy alone and *Keep
  both* only, beside a sentence saying the note is in the trash, worded
  in `copy_words.dart`. *Delete the copy* is not drawn.
- A copy read with `trashedAt` set gets the notice alone and *Dismiss
  this notice*, as a copy answering `NoSuchNote` does.
- A live original and a live copy get the comparison and both outcomes,
  as today.
- A `NoteChanged` from another device for either note, while the review
  is open, re-reads both and redraws the choices.
- Widget tests on `FakeCoreClient`, each seen red first, cover the four
  above.
- `mobile/doc/architecture/sync.md` ("The copy a horizon kept") says
  when *Delete the copy* is offered, the two trashed rows, and the
  re-read.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green.

# Evidence

- the lines above, at `e9f2ba1`; `F127`, "What the core does not answer"
- `frontend/lib/notes/presentation/conflict_review/` (`_Dangling`,
  `danglingExplanationFor`), read-only
- `ADR-0027` §5 and its 2026-08-21 revision; `ADR-0013` (the trash
  window that makes *Delete the copy* undoable)
