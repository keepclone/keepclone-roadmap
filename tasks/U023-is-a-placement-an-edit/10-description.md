# Moving a note leaves its edited time and its Undo alone

**Decided by the maintainer on 2026-10-03** (below). This task builds
the answer. How the edited time is kept was settled in preparation on
2026-10-19 (below; open to veto in `30-plan.md`).

# Abstract

Dragging a note in the list counts as editing it: sorted by Last
edited, the dragged note and every twin the drop re-ranked jump to the
top and say "Edited just now", and a note open in the editor during the
drop gains an Undo step that moves its card back. In Google Keep a drag
leaves a note's edited time alone. After this task a move changes
neither a note's edited time nor its Undo, and a move that names no
neighbour leaves the note where it is.

# Context

Found in `B085`'s review, 2026-09-27 (its `40-log.md`, Defect 1 and
Findings to file).

```yaml
the person, as built (4574eefc), and after T112:
  sort Notes by Last edited; drag a card between two others:
    the dragged card, and every twin the drop re-ranked, come to the
    top, and each card's "Edited" time says now
  a note open in the editor while a drop ranks it: the rank is
    written through the editor's session as an undo step; Undo there
    takes the move back, so the card returns to where it was dropped
    from (before T112 it went to the front, unranked)
  B085's run (a drop beside unranked notes ranked them all): gone with
    T112, where every note has a rank
Google Keep (the finding; not re-checked here):
  a drag does not change the note's edited time
the old client (frontend/, frozen reference):
  a drag stamped updatedAt like any write
  (frontend/lib/notes/data/note_repository.dart:697-710): the same
  behaviour as the core today, not a feature to keep
who reads the edited time:
  the Last edited sort (application/views.rs:337-345), the editor's
  "Edited ..." line (Note.updated_at, mobile editor_bottom_bar.dart:
  217-225), and the order pictures download in (keepclone-sync
  blobs.rs:580-592)
the code:
  account/notes.rs:1313-1336 write_rank: the rank goes through the
    open session as an undo step, or onto the stored note; both
    stamped now
  updated_at is the newest change's timestamp over the oplog frontier
    (loro/document.rs:540-547; document.md D8)
```

## Answered by the maintainer on 2026-10-03

```yaml
a placement is an edit:  no. A rank write leaves the edited time alone
the other registers:     pin, archive, colour and labels move the
                         edited time, as every write but a rank does;
                         the maintainer's choice, not checked on Keep
undo:                    a rank written into an open note is no undo
                         step, as the trash stamp is not
```

Recorded in ADR-0039 (r22 and its 2026-10-03 revision). Trash and
restore were not asked about and keep what they do today: both move
the edited time.

## Decided in preparation, 2026-10-19 (open to veto, `30-plan.md`)

```yaml
the edited time:  still derived from the note's history, never stored:
                  the newest change that is not a change of place. A
                  move commits the rank alone, in a commit marked as a
                  placement; reading the edited time steps past those.
                  Every write keeps the time it was made at
why not a stamp:  stamping a move with the note's older time keeps the
                  edited time, but the change timestamps also decide
                  where a checkpoint is cut (ADR-0040's 90-day
                  horizon). A move stamped with a time older than the
                  horizon would fall behind it at once, and a device
                  that last synced before the drag would get its
                  offline edit back as a conflict copy
why not stored:   every write path would have to write it, undo would
                  take it back with the step, and a last-writer-wins
                  register keeps one side's time, not the newer one
a checkpoint cut: leaves out moves that no later edit builds on, so a
                  note cut at the horizon still knows its edited time
neither neighbour: a MoveNote naming none keeps the note's rank and
                  writes nothing (from B188)
```

# Goal

A change of a note's place never changes its edited time or its undo
history, on this device or on any device the move reaches, and a move
naming no neighbour leaves the note where it is.

# Acceptance Criteria

- A drag and a twin re-rank leave every moved note's edited time as it
  was, so the Last edited order does not change; this holds on the
  device that moved and on a device that pulls the move.
- An edit made in the same second as a move, before or after it, still
  moves the note's edited time to that second.
- Pin, archive, colour, labels, trash and restore still move the edited
  time.
- A move of a note open in the editor adds no undo step there: the
  Undo button reads as before the move, and an Undo after it takes the
  step before the move and leaves the card where it was dropped.
- A note whose history was cut at the horizon reads the same edited
  time as before the cut, moves after its last edit included.
- A `MoveNote` naming neither neighbour leaves the note's rank as it
  was and writes nothing; whether a shell can send one is named in the
  result.
- `document.md` (D8 and the cut), `application-api.md` and the doc of
  `Note.updated_at` say the new rule; ADR-0039's `built_note` no longer
  names this as unbuilt.
- The `cd core` gates in `CLAUDE.md` are clean, and regenerating the
  Flutter binding moves nothing after the change.

# Evidence

- `B085`'s `40-log.md`, review round 1: Probes ("last edited sort",
  "open U in an editor"), Defect 1, Findings to file; round 2, the
  lead's option A
- `B085`'s `50-result.md`, "What no other note moves covers" and
  Follow-up
- `core/crates/keepclone-core/src/account/notes.rs:1313-1336`,
  `core/crates/keepclone-document/src/loro/document.rs:540-547`,
  `core/crates/keepclone-document/src/loro/horizon.rs:10-46`,
  `core/doc/architecture/application-api.md:195-196` and `:224-226`,
  at 4574eefc
- loro 1.16.0 `Change::can_merge_right` (`change.rs:268-283`): one
  peer's changes merge only at an equal timestamp with the interval at
  0, and only with an equal commit message; a probe in preparation
  showed a commit message kept on a checkpoint's root change
- `B188`'s `10-description.md` (the move naming neither neighbour),
  2026-09-27
- ADR-0039 r22 and its 2026-10-03 revision
