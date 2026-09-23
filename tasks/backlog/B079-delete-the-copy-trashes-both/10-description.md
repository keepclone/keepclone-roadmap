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
  :127-136  _readNote: null only on Failure_NoSuchNote
  :168      the copy-alone sentence only where the note read null
  :185-193  Delete the copy offered whenever the note read at all
  :207-210  _deleteTheCopy: Trash(copy_id), then AcknowledgeNotice
mobile/lib/sync/copy_words.dart:40-46:
  copyAloneExplanation, "said only where the core answered NoSuchNote"
why: a trashed note opens (account/notes.rs:283); Note has no flag
```

`F013`'s review read the local table, which knew a trashed row. `F139`
adds `Note.trashed`; `F127` lists "reads as trashed" for its own
outcome, and this fixes the two outcomes that exist.

Open: the sentence beside a trashed original ("no longer in your notes"
is untrue of one in the trash), and whether a trashed *copy* takes the
notice-alone path (`:160`), as `copyIsGoneExplanation` already claims.

# Goal

The review never trashes the copy while the original is in the trash.

# Acceptance Criteria

- An original read with `trashed: true` gets the copy and *Keep both*
  only, with a sentence true of a trashed note, in `copy_words.dart`.
- Widget tests on `FakeCoreClient`, red first: a trashed original offers
  one outcome, a live one still two.
- `mobile/doc/architecture/sync.md:247-248` says when *Delete the copy*
  is offered.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green.

# Evidence

- the lines above, at `72033c8`; `F127`, "What the core does not answer"
- `ADR-0027` §5, `ADR-0013`
