# Decide whether dragging a note counts as editing it

**Held for the maintainer:** whether a placement is an edit. The
options are below; this task does not answer it.

# Abstract

Dragging a note in the manual order counts as editing it: with Notes
sorted by last edited, the dragged note and every note the drop
re-placed jump to the top and say they were edited just now, and a note
open in the editor during the drop gains an Undo that sends its card to
the front. In Google Keep a drag does not change a note's edited time.
The maintainer chooses: a drag leaves the edited time alone, as in Keep,
or stays an edit, as built.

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

## Open questions

- A or B (the maintainer's).
- Under A: which other registers are placements rather than edits:
  pinned, archived, colour, labels. How Keep treats each for the
  edited time was not checked.
- Under A: whether the rank write in an open session also leaves the
  undo history, as the trash stamp does.

# Goal

The maintainer has said whether a placement is an edit, and the core
and its docs follow the answer.

# Acceptance Criteria

- The maintainer's answer is recorded, with the reasoning, where it
  outlives this task (an ADR revision or a new record, as the answer
  needs).
- Under A: a drag, a twin re-rank and a ranked run leave every
  note's `updated_at` as it was; a core test sorts by last edited,
  drops, and sees the order unchanged; an undo in a note open during
  a drop does not move its card. The API page's "a placement counts
  as an edit" sentences say the new rule.
- Under B: the API page and the card's edited time say the cost as
  now; this task closes with the answer recorded and no code change.
- `cargo clippy --all-targets -- -D warnings` and `cargo test` in
  `core/` are clean.

# Evidence

- `B085`'s `40-log.md`, review round 1: Probes ("last edited sort",
  "open U in an editor"), Defect 1, Findings to file; round 2, the
  lead's option A
- `B085`'s `50-result.md`, "What no other note moves covers" and
  Follow-up
- `core/crates/keepclone-core/src/account/notes.rs:1107-1130`,
  `core/doc/architecture/application-api.md:176-187` and `:250-256`,
  at 5bd312a6
