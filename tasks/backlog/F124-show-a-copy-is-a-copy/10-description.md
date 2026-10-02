# Show on a copy's card and in the editor that it is a copy

# Abstract

When a sync conflict makes the app keep a copy of a note, the person is
told once; after they dismiss that notice, nothing on screen says the
note is a copy or of what, and the two look the same in the list. The
note's data records where it came from, but the card and the editor do
not show it. A copy made because the note was deleted elsewhere points
at a note that no longer exists, so what is shown differs by reason.

# Context

```yaml
core/crates/keepclone-sync/src/fork.rs:31,79,91-92
  keep_as_copy writes MetaKey::ForkedFrom and MetaKey::CopyCause
core/crates/keepclone-core/src/application/messages.rs:844-861
  Card - no fork field
core/crates/keepclone-core/src/application/messages.rs:1196-1219
  Note - no fork field
core/crates/keepclone-core/src/application/messages.rs:1140-1157
  Notice { note_id, copy_id, cause } and NoticeCause::Horizon
```

A device behind the horizon forks rather than merges (`ADR-0040`), and
`ADR-0027`'s keep-both is what catches it: the edit becomes a copy and
the person is told once. After that the account holds two notes that
look identical in the list, and the second's provenance is only in the
document's metadata.

`F115` carries the notice's screen. This is the other half: the copy
explaining itself wherever it is met, rather than only in the moment it
was made.

Added 2026-09-24, from `B088`'s result: a copy now has a second cause.

```yaml
core: NoticeCause::DeletedElsewhere beside Horizon
  (application/messages.rs, mapped from copy_cause: deleted_elsewhere
  in application/rows.rs); keepclone-sync fork.rs deleted_elsewhere
  writes the same ForkedFrom / CopyCause marks, but ForkedFrom names a
  note that is no longer in the account
mobile/lib/sync/copy_words.dart: copyNoticeSentence, copyReviewLead
  and copySubheading already say each cause in its own words
```

What a card and the editor show is said per cause as well: a horizon
copy points at a note that is still there, a deleted-elsewhere copy at
none, so "what it was a copy of" cannot be a link to the other note in
that case.

# Goal

A note that is a copy says so where it is seen, and says what it was a
copy of.

# Acceptance Criteria

- `Card` and `Note` carry the fork's origin and its cause, read from
  the document's metadata rather than recomputed.
- A note that is not a copy carries nothing, and no shell has to ask a
  second question to find out.
- What a card shows is decided with the maintainer before it is built,
  measured against what Keep does with a conflicting copy.
- Core tests cover a forked note and an ordinary one through both
  messages.
- `cd core && cargo test` is clean.

# Evidence

- `F115`'s preparation — a copy can only be explained by a banner
- `core/crates/keepclone-sync/src/fork.rs:79-92` — where the marks are
  written
- `core/crates/keepclone-core/src/application/messages.rs:844-861`,
  `:1140-1157`, `:1196-1219`
- `ADR-0027`, `ADR-0040` — why a copy exists at all
- `F013`, `F061` — the copies the Dart client reviewed and what it said
  about them
