# Result

## Commit

```text
feat(notes): let a copy be compared with the note it came from, and settled

A copy the client kept without asking existed, was synced and was
announced -- and there was nothing to do about it. Now both sides can
be put side by side and collapsed back to one: keep both, keep mine,
keep theirs.

What a copy is stops being a rewritten title. The prefix edited words
the user typed and never asked to have edited, and it called two
different things by one name: an edit that raced another device, and an
edit for a note the account had already deleted, which conflicts with
nothing because there is nothing left of what it came from. A nullable
cause on the record carries both, travels in the payload, and lets the
review say which it is.

The marking is derived from the two notes rather than stored beside
them, so keeping one clears it by trashing the copy and the trash's
undo brings it back -- the undo undoes the decision, not only the
trashing. Keeping one resolves onto the note that owns the shared
history, so the survivor keeps its whole past and nothing is left
pointing at a note that went away.

Closes F013
```

## Summary

`B010` and `F012` made copies; nothing could review one. This adds the
surface, and along the way replaces the only marking there was — the
`Conflicted copy: ` title prefix — with a field on the record.

Three things worth a reviewer's attention, in the order they matter:

1. **`copy_cause` is an additive payload field** (`edited_in_two_places` |
   `deleted_elsewhere`), declared in `NoteRecordHandler.payloadFields` so the
   round-trip rule does not carry a stale copy of it. `schemaVersion` stays 1
   and no format generation was bumped.
2. **The marking is derived, in one query.**
   `NoteRepository.watchCopyMarks` is a left self-join over `notes` keyed by
   *each note the mark is on*, so the copy and the note it forked off get the
   same `NoteCopyMark`. Nothing stores a second flag, and nothing has to
   clear one.
3. **Keep-one resolves onto the original record** — both outcomes — which is
   what keeps the survivor's history and stops a user's choice from leaving
   `forkedFrom` dangling.

The plan's open question (its last risk) is answered in `40-log.md`: the
existing `NoteCopyCause` **moved** out of `note_copy_notice.dart` into its own
file and is now the one vocabulary for the notice and the record both, with a
`wireName` per value so the payload's spelling is stated once.

The plan's marker rule needed one correction, also in `40-log.md`: as written
it left a conflict copy whose counterpart had gone both unmarked and
unclearable, which contradicted the plan's own degraded case.

## Changes

```yaml
frontend/lib/notes/domain/:
  note_copy_cause.dart:    new. The two causes and their wire names, moved
                           out of the notice so one enum serves the record
                           and the SnackBar. An unknown value reads as
                           absent, and says on the enum why.
  note_copy_mark.dart:     new. One unreviewed copy as the two notes wearing
                           it need it: the copy, its counterpart while there
                           is one, and the cause.
  note_copy_notice.dart:   imports the enum instead of declaring it.
  note_snapshot.dart:      `copyCause`, to and from json.
  note.dart:               carries `copyCause` and `forkedFrom`; its unused
                           `fromJson` and generated part are gone (log).
  fork_origin.dart:        value equality, now that it rides on `Note`.
  note_service.dart:       `_writeConflictCopy` takes a cause and no longer
                           rewrites the title; `_conflictedTitle` retired;
                           `watchCopyMarks`, `listItem`, and the three
                           resolutions -- `keepBothOf`, `keepMineOf`,
                           `keepTheirsOf`.
  note_record_handler.dart: `copy_cause` declared as a payload field.
  editor_session.dart:     watches the marks, publishes `copyMark`.

frontend/lib/notes/data/:
  notes_table.dart:        `copy_cause`, the wire's own spelling.
  note_repository.dart:    maps it both ways; `watchCopyMarks` and its
                           dedupe; `clearCopyCause`; `listItem`.

frontend/lib/notes/presentation/conflict_review/:  new
  note_copy_text.dart:     every sentence this feature says, once.
  conflict_review_state.dart:  loading | comparing | dangling | gone.
  conflict_review_cubit.dart:  the marks stream drives it; when the mark
                           stops arriving the screen is done, wherever the
                           resolution was made.
  conflict_review_screen.dart: two versions side by side past 600 logical
                           pixels and stacked below it, three outcomes, the
                           degraded case, and `openConflictReview`.

frontend/lib/notes/presentation/:
  notes_list/widgets/note_card.dart:  a second marker in the one existing
                           slot, at the same size and gap. Sync's wins where
                           a note has both; the copy's is a tap target and
                           the card still opens the note.
  notes_list/notes_list_{cubit,state,screen}.dart: the marks in state, down
                           to the masonry, into the height prediction and
                           the cards; the notice's action becomes "Review".
  note_editor/note_editor_screen.dart: `_CopyStrip` under sync's strip, with
                           the way through to the review.
```

## Tests

```text
fvm dart run build_runner build     regenerated; schemaVersion untouched
fvm dart format .                   clean
fvm flutter analyze                 No issues found
fvm flutter test                    1379 passed, 11 skipped, 0 failed
grep -rn "_conflictedTitle\|Conflicted copy" frontend/lib/    nothing
git diff HEAD -- frontend/lib/sync/                           empty
```

The 11 skipped are `live_backend_sync_test.dart`, which skips itself with no
backend at `localhost:8080`. Its rejoin case was updated to identify the
restored note by its cause rather than by the retired title; it has **not**
been run against a live stack in this pass, and that is the one gap in the
evidence here.

What is new:

- **the cause at each of the three callers** — the outbox gate
  (`note_service_test`, `sync_engine_test`), a version released under a
  closing editor (`editor_session_test`), and a rejoining device
  (`note_service_test`, `rejoin_reconciliation_test`) — and its survival
  through the payload, asserted on the queued row and on the pushed one.
- **the three resolutions**, including that keep-mine leaves the original
  standing with the copy's content, its own rank and its own creation time,
  and queues exactly one version of each note.
- **the undo**, at both levels: the service (restore brings both marks back)
  and the screen (Undo beside "Copy moved to trash").
- **the degraded case**, for a purged original and for a trashed one.
- **widget tests for the marker**: on both notes, on neither after a
  resolution, on the copy alone where there is no counterpart, gone and back
  with the trash, opening the review, and leaving the rest of the card
  opening the note.
- **the editor strip**: on both sides of a conflict, leading to the review,
  gone once settled, absent on an ordinary note.

Three test files identified a copy by its old title; their shared helper
became `copiesTitled`, which selects on the cause as well, so those tests now
also assert the title is the user's own.

Nothing was run by hand: `backend/tool/smoke_test.py` turns out not to
mention conflict copies, and `frontend/tool/golden_path_check.py` names the
note columns it reads and reads none of the new one.

## Documentation

```yaml
doc/adr/0027-fork-detection-and-resolution.md:
  a 2026-08-21 revision covering §4 and §5 -- the cause on the record, the
  derived marking, keep-one onto the original, and no merge affordance --
  and three new `binds` paths. §2's own revision is left to `B022`, which
  owns it; the new revision says so rather than pre-empting it.

frontend/doc/architecture/conflict-review.md:  new, and indexed in
  frontend/doc/architecture.md. What says a note is a copy, why the marking
  is derived from two notes, the three outcomes, the case with nothing to
  compare, and the three ways in.

frontend/doc/architecture/notes-list.md:  a section on the one marker slot
  and the two things that want it, and the height prediction reads
  "whether", not "which".
frontend/doc/architecture/outbox-gate.md:  the title it described is retired.
frontend/doc/architecture/editor.md, doc/slices/notes/notes.md:  pointers.
frontend/doc/architecture/scope-and-limits.md,
doc/architecture/scope-and-limits.md:  reviewing a copy is built; merging by
  hand is declined rather than missing; the inbound case is `B022`'s.
doc/architecture/records.md, doc/architecture/sync-loop.md:  the payload
  carries `copy_cause`, and the copy's title is the user's own.
```

Deliberately left alone: `frontend/doc/architecture/persistence.md`, which
describes `notes` at table level and lists no columns, and
`frontend/tool/golden_path_check.py`, whose assertions name the columns it
reads and which reads none of the new one.

## Follow-up

- **An original with more than one copy against it** resolves them one at a
  time: its marker opens the lowest copy id first and stays until each is
  settled. Correct and deterministic, and it says nothing on screen about
  there being more than one. Worth a task if chained forks turn out to be
  more than theoretical.
- **Keep-mine cannot empty a body.** `_writeWholeNote` reads an absent
  document as "a note nobody has opened" rather than "a note whose content
  was cleared", so the rare copy that never had a body on this device leaves
  the original's standing. The conservative direction, and noted on
  `keepMineOf`; changing it means changing what an absent document means,
  which `applyRemote` also depends on.
- **`F061`** is what the dangling case now needs: this screen tells the user
  a copy's original is gone *after* the fact, and `F061` is the warning
  before it.
