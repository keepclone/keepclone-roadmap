# Keep holding a note that already holds a version, so an older one never wins

# Abstract

A version arriving for a held note is applied, then reverted by the release

# Context

A held note version is one a device pulled while an editor was open with
an unassembled edit, and kept rather than applied
(ADR-0030). It is released when the session ends (`NoteService.endSession`)
or, for a hold a killed process left behind, at launch
(`releaseHeldVersions`).

**Today that loses the newest version and duplicates a copy.** Found while
preparing F083 and confirmed by the maintainer against the code:

```text
SD  launch, a held version V1 left by a killed process

app.dart first frame            SyncEngine flush              NoteService
  releaseHeldVersions (nothing
  waits for it, app.dart:192)
                                  pull V2 for the held note
                                  holdIfEditing: not open → false
                                  V2 applied over the local text
                                                                _release(V1, read before)
                                                                copy "local" text = V2
                                                                write V1 over V2  ✗ older wins
```

The result: the account's newest version is overwritten locally by an
older one, and the copy that should hold the user's text holds V2 instead,
so **the user's text is gone from the device**. Reproduced in a throwaway
test during preparation (held V1, relaunch, receive V2, release): the note
settled on V1 and the one copy held V2's document.
The same gap exists in `endSession`: `_openNotes.remove` runs first
(note_service.dart:492), and `holdIfEditing` answers false once the note is
not open (:553).

A second gap sits inside `_release` itself. The held version is read
outside the transaction and handed in. A version held in between replaces
the row (`HeldNoteVersionRepository.hold` upserts and keeps the first
`supersedes`), and `_held.release` then deletes it, so it is never applied.

F083 widens both windows, because a held release seals the copy's pictures
before its transaction. That is why this lands first.

Decided with the maintainer (2026-09-13):

- **A note already holding a version holds the next one too.**
  `holdIfEditing` holds when the note is open with an unassembled edit, as
  today, **or** when a version is already held for it. That is read from the
  durable held table, not from `_heldNotes`, which is empty after a restart.
  The upsert already gives the right shape: the newest payload, and the
  `supersedes` of the first.
- **`_release` reads the held version inside its own transaction**, so
  what it writes and what it deletes are the same row.
- **Deciding to hold and writing the hold commit together** (decided in
  preparation). Checked and written as two steps, a release committing
  between them leaves the new version held on a note with nothing left to
  release: stale and frozen until the next launch, which then makes a copy
  of the account's own version and tells the user it kept their text.
- **ADR-0030 §2 gains one sentence**: a note already holding a version
  holds the next one too. It follows from §3 ("one row per record,
  superseded by the next version of the same note"), so it is a logical
  consequence and needs no preference call. The sentence only: no
  `## Revisions` entry and no `revised` date (decided in preparation).
- **Rejected: making the first flush wait for the launch release.** It
  closes only the launch gap, and it ties sync's scheduler to a notes
  startup step.

A known consequence, not a defect: a note whose release failed keeps
holding every arriving version, and its outbox stays frozen (`isFrozen`
already reads the table), until the next launch releases the newest one —
or, sooner, an `endSession` on it in a process that has held a version for
it (`endSession` asks `_heldNotes`, which only a hold in this process
fills).

# Goal

Make a held note keep the newest version the account has, however a
release overlaps a flush, so no older version is written over a newer one
and no second copy is made.

# Acceptance Criteria

- At launch, a version arriving for a note that holds one and is not open
  is held, not applied. The release then writes that newest version, and
  makes exactly one copy, which holds the local text.
- A version held while a release is pending, between the moment it is
  decided and its transaction, is the version the release writes, and the
  held row is gone afterwards.
- After the replacement, the held row's `supersedes` is the first held
  version's.
- A version arriving while a release commits is either the version that
  release writes or applied after it; it is never left held on a note whose
  release has already committed.
- A note with no held version behaves exactly as today: applied when not
  open, held only while open with an unassembled edit.
- ADR-0030 §2 carries the sentence, and `frontend/doc/architecture/` and
  `doc/architecture/sync-loop.md` say the same wherever they describe when
  a version is held.
- `fvm flutter analyze` is clean and `fvm flutter test` passes.

# Evidence

- `frontend/lib/app.dart:192` - `releaseHeldVersions` after the first
  frame, not awaited by anything sync runs
- `frontend/lib/notes/domain/note_service.dart` - `endSession` (:491),
  `holdIfEditing` (:548), `releaseHeldVersions` (:605), `_release` (:625)
- `frontend/lib/notes/data/held_note_version_repository.dart` - `hold`, the
  upsert keeping the first `supersedes`
- `frontend/lib/notes/domain/note_record_handler.dart` - `heldInstead`,
  `isFrozen`
- `doc/adr/0030-versions-arriving-under-a-live-editor.md` §2, §3
