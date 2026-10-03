# Moving a note leaves its edited time alone

**Decided by the maintainer on 2026-10-03** (below). This task builds
the answer.

# Abstract

Dragging a note counts as editing it: with Notes sorted by last edited,
the dragged note and every note the drop re-placed jump to the top and
say they were edited just now, and a note open in the editor during the
drop gains an Undo that sends its card to the front. In Google Keep a
drag does not change a note's edited time. After this task a move
changes neither the edited time nor the open note's undo.

## Scope, 2026-10-03

The maintainer answered the question below, and `U021` the same day
(every note has a rank, ADR-0015 r4). For a few hours this task also
carried `U021`'s implementation and `B188`; once the maintainer chose
one rule for every broken stored field (logged and held, never
repaired), the rank became `T112`'s, where the note's fields get their
types. What stays here is the edited time, and from `B188` the one
part that is not about a broken rank: a move naming neither neighbour.

**Builds on `T112`**: the rank is a required typed field there, and a
stored edited time, if preparation chooses one, is a typed field added
beside it.

# Context

Found in `B085`'s review, 2026-09-27 (its `40-log.md`, Defect 1 and
Findings to file). The lead took review option A there: the stamp
rule stays, `B085`'s claims are scoped to the manual order, and the
cost is named on the API page. Whether it should stay is this task.

```yaml
the person, as built (5bd312a6):
  sort Notes by last edited; drag a card between two others:
    the dragged card, and every note the drop ranked, come to the top
    and each card's "edited" time says now
  B077: a drop beside a twin re-ranks the twins; each reads as edited
  B085: a drop beside a note nobody placed ranks the whole account's
    unranked run, archived and trashed included; all read as edited
  a note open in the editor while a drop ranks it: its rank goes
    through the session, so its editor gains an undo step it never
    took; Undo there answers Edited { changed: true, can_undo: false,
    can_redo: true } and the card goes to the front of the manual
    order (unranked again, and an unranked note leads)
Google Keep (the finding; not re-checked here):
  a drag does not change the note's edited time
the code:
  core/crates/keepclone-core/src/account/notes.rs:1107 write_rank
    session.stamp_commits_at(self.now) or note.stamp_commits_at(...)
    before the rank register is written, open or stored
  updated_at is the stamp of a note's newest change (B085's D8)
  core/doc/architecture/application-api.md:185-187
    "A placement counts as an edit, for the run as for re-ranked
    twins: the Last edited sort moves every note ranked to its newest
    end, and each reads as edited at the drop."
  the same page, 250-256: a trash or restore stamp through an open
    session is written in a commit outside undo, "because Keep's undo
    takes back what was typed and never where the note stands"
```

## The options

**A. A placement is not an edit: a rank write keeps `updated_at`.**
The way Keep behaves. A drag moves one card in the manual order and
nothing in the Last edited sort; a note's edited time means its
content changed.

- For: matches Keep; `B085`'s "no other note moves" becomes true in
  every sort, not only the manual one; the edited time a person reads
  (`F141`'s more sheet) means what it says.
- For: the undo cost can go with it: a rank written outside undo, as
  the trash stamp already is, never lights Undo in an open note.
- Against: it needs a stamp rule per register (which writes advance
  `updated_at` and which do not), where today every write does. The
  rule has to hold on both paths (a stored note and an open session,
  which shares one stamp across the editor) and for a record merged
  from another device.
- Against: `updated_at` is derived from the document's newest change;
  a change that must not count needs either its own stamp or a
  different derivation, a core change with tests behind it.

**B. A placement is an edit, as built.**

- For: nothing to change; one rule (every write stamps) and the API
  page already says so.
- Against: the Last edited sort reshuffles on a drag, and a single
  drop beside an unranked note can bring a whole run of untouched
  notes to the top, archived and trashed included.
- Against: undoing in a note that was open during a drop sends its
  card to the front of the manual order.

## Answered by the maintainer on 2026-10-03

```yaml
a placement is an edit:  no (A). A rank write leaves updated_at alone
the other registers:     pin, archive, colour and labels move the
                         edited time, as every write but a rank does;
                         the maintainer's choice, not checked on Keep
undo:                    a rank written into an open note is no undo
                         step, as the trash stamp is not
```

Recorded in ADR-0039 (r22 and its 2026-10-03 revision). Trash and
restore were not asked about and keep what they do today.

**How the edited time is kept is this task's to settle in
preparation.** `updated_at` is today the newest change's timestamp
over the oplog frontier (`core/doc/architecture/document.md`, D8).
Stamping a rank change with the note's older time is not shown to be
enough: Loro merges one peer's changes inside the same second under the
first one's timestamp (the trap at `document.md:340-350`), and an edit
typed just after a drag has to keep its own time. A stored edited time
written by every write but a rank is the other way; it is a change to
the note's model (ADR-0039) and is weighed against the stamp before
either is built.

## Taken from B188: a move naming neither neighbour

`B188` (deprecated 2026-10-03) was about ranks this build never mints;
`T112` makes those a held record. One part of it is not about them: a
`MoveNote` naming neither neighbour reaches `rank_between(None, None)`
through `rank_of` (`account/notes.rs:1066-1078` at `4f4693cf`) and
mints `"n"`, so the note stands mid-account, not where it was dropped.
Whether a shell sends it is unchecked (`CardDrag.moveIn` and
`_inOrder`, `mobile/lib/notes/list/drag/card_drag.dart:178-213`). The
answer, with every note ranked: the move keeps the note's own rank.

# Goal

A change of a note's place never changes its edited time or its undo
history, and a move naming no neighbour leaves the note where it is.

# Acceptance Criteria

- A drag, a twin re-rank and a ranked run leave every note's
  `updated_at` as it was; a core test sorts by last edited, drops,
  and sees the order unchanged, and an edit typed in the same second
  after a drop still moves the note to the newest end.
- Pin, archive, colour and labels still move `updated_at` (one test
  each, or one table test).
- An undo in a note open during a drop does not move its card, and
  the drop lights no Undo there.
- A `MoveNote` naming neither neighbour keeps the note's rank (a core
  test over several ranked notes); whether a shell drop can send it
  is named in the result.
- The API page's "a placement counts as an edit" sentences and D8 in
  `document.md` say the new rule.
- The `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `B085`'s `40-log.md`, review round 1: Probes ("last edited sort",
  "open U in an editor"), Defect 1, Findings to file; round 2, the
  lead's option A
- `B085`'s `50-result.md`, "What no other note moves covers" and
  Follow-up
- `core/crates/keepclone-core/src/account/notes.rs:1107-1130`,
  `core/doc/architecture/application-api.md:176-187` and `:250-256`,
  at 5bd312a6
- `B188`'s `10-description.md` (the move naming neither neighbour),
  2026-09-27
- ADR-0039 r22 and its 2026-10-03 revision
