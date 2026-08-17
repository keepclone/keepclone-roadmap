# Split the notes list into a pinned section and the rest

# Abstract

Pinned notes sort first and nothing says why they are there

# Context

The notes query already orders pinned notes first
(`note_repository.dart:39-41`), so they sit at the top of the list — but the
list is one flat masonry (`notes_list_screen.dart`), so nothing marks where
the pinned notes end and the ordinary ones begin. A user who pins three notes
sees three notes that moved, with no explanation.

Keep answers this with two sections under headers — `Pinned` and `Others` —
and puts no pin control on a card at all. `F050` removed the card's pin
button on the same reasoning; this task supplies the half that makes pinning
legible without one.

This was the pinned-section half of `F023` (batch editing and a pinned
section, v4). It was split out and pulled into v1 because `F050` takes the
per-card pin button away, and a list that hides both the control and the
state is worse than the one we have. `F023` keeps multi-select and the
title-wrapping change, and no longer mentions sections.

**It follows `F054`, which is the point of the dependency.** `F054` replaced
the fixed-extent `GridView` with a masonry whose tiles vary in height; two
sections have to ride on whatever that turned out to be, and doing this first
would have meant building the sections twice.

# Goal

The notes list shows pinned notes under their own header, separated from the
rest, with no pin control on any card.

# Acceptance Criteria

- With at least one pinned note, the list renders two groups: the pinned
  notes under a header, then the remaining notes under a header of their own.
- With no pinned notes, no headers are shown at all — a single ungrouped
  list, as today.
- With every note pinned, the second header and its empty group are not
  rendered.
- Both groups use the same card and the same varying-height layout `F054`
  landed on; the headers scroll with the content rather than pinning to the
  top.
- No pin icon button and no pin marker on any card — the section is what says
  a note is pinned.
- The archive view and any label-filtered view get the same treatment, since
  a note keeps its pin in all of them.
- The ordering inside each group is unchanged: whatever
  `note_repository.dart` already returns.
- Covered by widget tests: sections shown, no sections when nothing is
  pinned, no empty trailing group when everything is.
- The assertion `F050` gave up — that pinning a note is *visible* in the
  list — is restored here in its new form: pinning a note puts it under the
  `Pinned` header. `F050` removed the icon that used to carry it and
  recorded that the coverage lands in this task.

# Evidence

- User instruction, 2026-08-15: the list "should have a SECTION for pinned,
  but it should not render the pin-icon per card"
- User confirmation, 2026-08-15: the headers read `Pinned` and `Others`,
  styled from the theme rather than as Keep's uppercase small caps
- User confirmation, 2026-08-15: the Archive showing a pinned section — a
  divergence from Keep — stays as it is, carried as a follow-up rather than
  fixed here
- `frontend/lib/notes/data/note_repository.dart:39-41` — pinned-first
  ordering that already exists
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` — the
  one flat masonry
- `F023` — where this requirement was recorded before it was split out
