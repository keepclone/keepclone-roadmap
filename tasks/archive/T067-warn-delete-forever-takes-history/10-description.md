# Warn before Delete forever that a note's history goes with it

# Abstract

`mobile/`'s *Delete forever* and *Empty trash* dialogs say nothing about
the copies that forked off a note, because the core counts no fork
descendants. The old client warned (`F061`); once a copy can outlive its
trashed original (`F127`) the silence is the common case.

# Context

```yaml
mobile/lib/notes/list/widgets/confirm_delete_forever.dart:
  :7-9    "the core counts no fork descendants, and no count of them
          may be worked out here"
  :10-17  confirmDeleteForever    :25-33  confirmEmptyTrash
frontend/lib/notes/ (F061, the reference):
  domain/note_service.dart:1250                    countHistoryDependentsOf
  presentation/notes_list/notes_list_screen.dart:229  the dialog's count
  presentation/trash/widgets/trashed_note_card.dart:102  the card's line
F120's plan, V4: neither ported, for want of a core answer
```

**How this relates to `T056`.** `T056` is the core half: what a copy
loses when its ancestor is purged under `ADR-0040`, and the count for a
note and a set. Its criteria stop at the core and no task draws the
answer, so this is the shell half and depends on `T056`. If `T056`
finds a copy loses nothing a person would miss, this is cancelled.

Open: which of `F061`'s surfaces port (trash one, trash a selection,
delete forever, empty trash, the trashed card), given that under the
CRDT the loss happens at the purge, not the trash.

# Goal

Before a note is deleted for good, the person reads what that takes
from the copies forked off it.

# Acceptance Criteria

- Where `T056`'s count is non-zero, both dialogs name how many notes
  share the history going; at zero they read as today.
- The trashed card says so while the window runs, as `F061`'s did.
- No Dart computes the count; widget tests drive `FakeCoreClient`.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green.

# Evidence

- the lines above, at `72033c8`; `F061` (done); `T056`; `F120` V4

## Cancelled 2026-09-23

The maintainer chose with T056 that a copy is an independent note: deleting the note it came from takes nothing from it, so there is no history to warn about.
