# Analysis

Client-only, over data `B010` already writes. Refreshed 2026-08-20 against
the merged shapes; several things this plan used to call work already exist.

**What is there.** One function writes every copy —
`NoteService._writeConflictCopy` (`notes/domain/note_service.dart`) — and
three callers reach it: `keepBoth` (the outbox gate), `_release` (a version
held under an open editor, ADR-0030) and `resolveDeleted` (`F012`'s rejoin).
It sets the title through `_conflictedTitle`, mints a top rank, sets
`forkedFrom` when a base is known, and marks the record dirty.

**The link between the two notes is already stored and already synced.**
`ForkOrigin` (`notes/domain/fork_origin.dart`) travels in the payload as
`forked_from` and lands in two columns, `forkedFromRecordId` and
`forkedFromChangeId` (`notes/data/notes_table.dart`), mapped in
`note_repository.dart`. So "which note did this fork off" and "what forked
off this note" are both queries; the local index this plan used to call for
does not need building. The original carries no back-pointer, by decision.

**What is missing.** Three things. `Note` (`notes/domain/note.dart`) does not
carry the fork fields, so nothing a card renders can see them — only
`NoteSnapshot` does. The *cause* of a copy exists only as a transient
`NoteCopyNotice.cause` on a broadcast stream (`notes/domain/note_copy_notice.dart`),
consumed once by `notes_list_screen.dart` `_announceCopies`; nothing durable
records which kind of copy a note is. And there is no review surface at all.

**The card already has exactly one marker slot.** `_AttentionMarker` in
`notes_list/widgets/note_card.dart`, fed by an `attentionMessage` string that
`notes_list_screen.dart` builds from `attentionMessagesFor(status)` in
`sync/presentation/record_attention_text.dart`. Its geometry —
`NoteCardGeometry.markerSize` / `markerGap` — is mirrored in
`notes_list/layout/note_card_metrics.dart`, which predicts a card's height
before the card exists. The two descriptions disagreeing is how cards come to
overlap; reusing the same slot and the same constants keeps the prediction
correct for free.

The editor has the same idea as a strip: `_AttentionStrip` in
`note_editor/note_editor_screen.dart`, from the same `RecordAttention`.

**Trash and undo exist.** `NoteService.trash` / `restore`, and the list
cubit's `trashNotes` with the undo beside it.

**Schema.** `AppDatabase.schemaVersion` is deliberately 1 — no production
data, so a new column is added to the table and the version stays as it is.
That comment is load-bearing; read it before touching it.

# Implementation Strategy

The mark first, because everything else derives from it; then the surface;
then the actions, which are compositions of operations that already exist.

1. **A copy says what it is, on the record.** Add a nullable cause to
   `NoteSnapshot` and to the notes table — `copy_cause`, with values
   `edited_in_two_places` and `deleted_elsewhere`. `_writeConflictCopy` takes
   it from its caller: `keepBoth` and `_release` pass the first,
   `resolveDeleted` the second. Retire `_conflictedTitle`: the copy's title
   becomes the title the user wrote, unchanged.

   Additive and optional, so it reads as absent on a payload written before
   it and needs no format generation — the same shape `parent_change_id`
   took. Carry the field through `Note` so the list can see it.

2. **The marker, derived.** A note is marked while its cause is set *and*
   there is still something to review:

   ```text
   edited_in_two_places  → mark while the counterpart is live (not trashed)
   deleted_elsewhere     → mark while the cause is set; there is no
                           counterpart, and never was
   ```

   Both the copy and the note it forked off carry the mark, so the review is
   reachable from either side; the original's mark comes from the same query
   that answers "what forked off this note". Keep-one therefore clears the
   mark by itself — the counterpart is trashed — and the trash undo brings it
   back with the note, which is what makes the undo undo the *decision*.

3. **The review screen** (`notes/presentation/conflict_review/`). The two
   notes side by side past a width threshold and stacked below it, labelled
   "yours" (the copy — it was this account's undelivered edit) and "theirs".
   Three buttons and nothing else:

   ```text
   keep both    clear the cause. Two ordinary notes from here on.
   keep theirs  trash the copy.
   keep mine    write the copy's content as a new version of the ORIGINAL
                record, then trash the copy.
   ```

   Both keep-one outcomes leave the original standing. That is what keeps the
   survivor's history — pre-fork versions live once, under the original's id
   — and it is why no history warning belongs in this flow (`F061`).

4. **The degraded case.** A cause of `deleted_elsewhere`, or a `forkedFrom`
   naming a note that is not here, shows the copy alone and says what
   happened to it: the note it came from was deleted on another device, and
   this edit was kept. One action, "got it", which clears the cause.

5. **Entry points.** The card marker is the tap target (the rest of the card
   still opens the editor); the editor shows the same sentence where
   `_AttentionStrip` sits, with a way through to the review; and
   `NoteCopyNotice`'s SnackBar action becomes "Review" where it offers
   anything.

# Files to Modify

```yaml
notes/domain/note_snapshot.dart:     the cause field, to and from json
notes/domain/note.dart:              carry the cause and the fork origin so
                                     a card can see them
notes/domain/note_copy_cause.dart:   new — the enum, in the domain that owns
                                     it. Not NoteCopyCause, which is the
                                     notice's transient reason; decide
                                     whether the notice reuses this one.
notes/data/notes_table.dart:         the column
notes/data/note_repository.dart:     map it both ways; the query for "what
                                     forked off this note"; clearing a cause
notes/domain/note_service.dart:      _writeConflictCopy takes a cause;
                                     _conflictedTitle retired; the three
                                     resolutions (keep both / mine / theirs)
notes/presentation/conflict_review/: new — screen, cubit, state
notes_list/widgets/note_card.dart:   the marker in the existing slot
notes_list/notes_list_screen.dart:   pass the mark down; the notice's action
note_editor/note_editor_screen.dart: the strip's sentence and the way through
tests:                               note_service (cause written, the three
                                     resolutions, undo), repository (the
                                     fork query), widget tests (review
                                     actions, degraded case, marker), and
                                     the ~15 existing call sites that assert
                                     a 'Conflicted copy: ' title
docs:                                doc/adr/0027 §4 and §5 revision;
                                     frontend/doc/architecture/outbox-gate.md
                                     (it describes the title this retires);
                                     frontend/doc/architecture/notes-list.md
                                     for the marker
```

# Task Checklist

- [ ] `copy_cause` on the payload, the table and `Note`; the three callers
      pass their own; `_conflictedTitle` gone and its tests updated.
- [ ] `build_runner` regenerated; `schemaVersion` deliberately untouched.
- [ ] The marker derives from cause plus a live counterpart, on both notes,
      in the card's existing marker slot.
- [ ] The review screen: two sides, labelled, responsive, three buttons.
- [ ] Keep both clears the cause; keep theirs trashes the copy; keep mine
      writes onto the original and then trashes the copy.
- [ ] Undo restores the note and its marking.
- [ ] The degraded case explains itself and clears with one action.
- [ ] Entry from the card marker, the editor strip and the notice.
- [ ] ADR-0027 §4/§5 revised; the two architecture pages corrected.
- [ ] `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.

# Boundaries

- **Read `doc/adr/0027-fork-detection-and-resolution.md` and
  `doc/design-notes/2026-08-20-one-conflict-algorithm.md` first.** The
  second is where this task's scope comes from and it names what was
  rejected.
- **Nothing about the inbound anomaly.** `SyncEngine._reportInboundFork`
  stays exactly as it is. It is `B022`'s subject, and building a recovery
  path here is the thing this preparation removed.
- **No server change, no wire change beyond the additive payload field.**
  No new endpoint, no history read, no purge call.
- **Do not touch `forkedFrom`.** It is the copy's provenance and the link a
  history view will follow (`F028`). Resolving a conflict clears the *cause*
  and never the origin.
- **The original gets no back-pointer and no bookkeeping push.** "What forked
  off this note" is a local query over `forked_from_record_id`. Writing a
  field onto the original would inject an edit nobody made into its history
  (ADR-0027 §4).
- **At most one marker on a card, in the existing slot.** Where a note is
  both a copy and a record needing sync attention, the sync marker wins — a
  stuck record is the more urgent thing. Two markers would break
  `note_card_metrics.dart`'s height prediction, and cards would overlap.
- **Do not extend `RecordAttention` or `record_attention_text.dart` with the
  copy cause.** That vocabulary is sync's, it is documented as unable to name
  note content, and a copy's cause is the notes domain's own.
- **No merge affordance.** No diff, no three-way merge, no apply-this-change
  button, and no rich-text comparison. Three buttons.
- **Do not copy Google Keep's wording.** Keep has no equivalent surface;
  the wording here is this app's own.
- **`schemaVersion` stays 1.** Read the comment on it before deciding
  otherwise.

# Definition of done

```bash
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze          # zero issues
cd frontend && fvm flutter test             # all green
grep -rn "_conflictedTitle\|Conflicted copy" frontend/lib/   # returns nothing
grep -rn "_reportInboundFork" frontend/lib/sync/domain/sync_engine.dart
                                            # still exactly one, unchanged
```

Tests that must exist: the cause is written by each of the three callers and
survives a round trip through the payload; each of the three resolutions,
including that keep-mine leaves the original standing with the copy's
content; the undo restores the marking; the degraded case; and a widget test
for the marker appearing on both notes and on neither after a resolution.

# Risks

- **The title change reaches further than the code.** About fifteen test call
  sites assert `Conflicted copy: …`, across `note_service_test`,
  `editor_session_test`, `sync_engine_test`, `rejoin_reconciliation_test` and
  `live_backend_sync_test`. They are how those tests identify the copy; each
  needs a different handle — the cause, or the fork origin. Budget for it.
- **`live_backend_sync_test` and `smoke_test.py`** exercise the copy path
  end to end. The integration test is in the suite; the smoke test is run by
  hand and may need its assertion updated in the same pass.
- **Keep-mine writes a version of the original**, which the outbox gate sees
  like any other edit. Confirm it is linear — the device holds the original's
  head — and that a copy trashed in the same act does not push a competing
  version of itself.
- **`NoteCopyCause` already exists** on the notice with the two values this
  task wants to make durable. Reusing it couples a transient UI reason to a
  stored payload value; duplicating it invites the two to drift. Decide once,
  early, and say which in the result.
