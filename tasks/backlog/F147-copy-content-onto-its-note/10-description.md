# Let the core write a copy's content onto the note it was copied from

# Abstract

The copy review's third outcome, the old client's *Keep mine*, writes
the copy's content onto the note it was copied from and puts the copy in
the trash. No core command writes one note's content onto another: every
write is an `Operation` on one note. `F127` cannot be built from the
commands the core has, so the core gets one.

# Context

The maintainer decided on 2026-09-23 that `F127` is option A: the old
Dart client's *Keep mine*, as it shipped. That replaces the outcome
`F127`'s plan drew (keep the copy, trash the note), so `F127` waits for
this task. `frontend/` is the reference and stays read-only.

## What the old client did

```yaml
frontend/lib/notes/domain/note_service.dart:
  keepMineOf :1339  one transaction: the original is written from the
                    copy, then every picture is taken off the copy and
                    the copy is trashed (not deleted forever), then the
                    pictures only the original had are deleted
  _chosen    :1375  what moves: title, document, colour, pinned,
                    archived, labels, attachments. What stays the
                    original's: created, rank, forked_from, copy_cause;
                    trashed_at is cleared. "The copy's rank was minted
                    at the top by this device rather than chosen"
  the doc    :1317  a copy never opened carries no document, and the
                    original's body is kept rather than emptied. Not a
                    case here: a core copy always holds a document
frontend/lib/notes/presentation/conflict_review/:
  conflict_review_screen.dart:340  after either keep-one, "Copy moved
                    to trash" with Undo = restore the copy. The original
                    keeps the content it was given; a restored copy
                    comes back without pictures
  note_copy_text.dart:92  "Your edit becomes the note, and this copy
                    goes to the trash."
```

`ADR-0027`'s 2026-08-21 revision records exactly this: keep-one
resolves onto the original record, the new version is "an ordinary edit
and is honest", and the copy is what goes. `ADR-0014` §4 decides the
pictures for it ("a version kept from conflict review": every picture
moves to the kept note, the trashed copy names none, nothing is sealed)
and §5 names *Keep mine* as one of the two acts that delete a blob. So
this task follows both ADRs rather than revising them. `F127`'s "this
revises `ADR-0027`" was about the outcome it no longer builds.

## The seam, at 6a34cb1 (re-read at 5a3a02b)

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  Command :26  one note per writing command; no command names two
  Failure :605 NoSuchNote, NoteInTrash (B087), NoSuchNotice, Internal
core/crates/keepclone-core/src/application.rs:
  write(), writes_into_the_note: B087's trash check reads one note_id
  (note_id_of); a command naming two notes needs its own check
core/crates/keepclone-core/src/application/notes.rs:
  trash :58  already a no-op on a trashed note (B087)
core/crates/keepclone-core/src/account/notes.rs:
  apply_to_note :781  a write goes through the open session when an
                      editor holds the note, else onto the stored note;
                      NoteWrite :196 holds a register or a label, not
                      content
  edit_note     :344  the session path an Edit takes
keepclone-document/src/document.rs:
  Document has insert/delete text, set_mark, set_line_attribute,
  insert/delete_title, set_meta, labels, attachments. No write makes
  one document take on another's content: that is new here
keepclone-sync/src/fork.rs:
  keep_as_copy :79  the copy is LoroDocument::from_local(peer, the
                    device's own document of the note): a separate
                    history under a new id, first pushed as a
                    checkpoint of its own
  reseal_shared_pictures :144  every picture both notes show is sealed
                    again, so the copy names its own addresses; one
                    this device cannot read is left off the copy (D020)
mobile/lib/sync/copy_review_screen.dart:
  the review opens both notes while it reads them, and closes both on
  the way out
```

**The copy's changes cannot be imported onto the note.** The copy
exists because this device's history of the note ends before the
account's checkpoint of it (`fork.rs`'s module doc). The note, reset to
that checkpoint, lacks the history the copy's changes build on. Even if
they did import, an import merges both sides and does not replace one
with the other. So "write A's content onto B" can only mean this: this
device writes B until B reads as A, as new changes of B's own. Changes
already made to A on other devices and pulled here are part of what A
reads, so they come across.

## What the write means for B

```yaml
B's document:  new changes by this device's peer, stamped now, stored
               in one storage transaction with the copy's trash, the
               pictures and the notice (decision 2). No new record, no
               checkpoint, no re-seal
B's history:   all of B's own history stays, and the write is its
               newest change. The person's steps on the copy (the edit
               made while this device was behind) stay in A's history.
               They go with A when A is deleted for good; B keeps the
               result, not those steps
concurrent:    an edit to B on another device that has not been pulled
               merges with the write at the next pass, like any two
               edits (ADR-0040). What survives depends on how the body
               is written (decision 1). An edit to A on another device
               after the command lands on A in the trash and does not
               reach B, as in the old client (ADR-0013: a remote edit
               merges under a trash)
open editor:   on B, the write goes through the session, in commits
               outside undo (decision 4). The view log counts it as a
               change the shell did not make, so a keystroke computed
               against the older view rebases or answers ViewOutOfDate.
               On A, the copy is in the trash afterwards and any edit
               to it answers NoteInTrash. The review holds both notes
               open while it reads them, so this is the ordinary path
pictures:      they follow the content (ADR-0014 §4). The copy's
               pictures move to B and come off A in the same write, so
               no address is ever named by two notes and no delete is
               queued for a picture that moved. Every picture only B
               had drops off B and its delete is queued (§5; decision
               3). Nothing is sealed
passes:        commands run one at a time and a pull happens only
               inside a pass, so nothing lands between reading A and
               writing B
```

## What the command answers, and what it raises

```yaml
Done:        B reads as A, A is in the trash with no pictures, and the
             notice is gone
Refused, nothing written, nothing raised, checked in this order:
  NoSuchNotice { copy_id }: no notice names the copy (acknowledged, or
                            a second press)
  NoSuchNote { note_id }:   the notice's note, then the copy, is not on
                            this device or was deleted for good; the id
                            names which one
  NoteInTrash { note_id }:  the note, then the copy, is in the trash
                            (B087). B trashed is the review's copy-alone
                            case (B079); A trashed is its notice-alone
                            case
  Internal:                 a record that would not read or write
events:
  ViewChanged: for each open view whose cards moved (B's card redrawn,
               A's card gone from the list and in the trash's view)
  NoteChanged { Local }: for B and for A, each where an editor holds it
                         open (application-api.md, "The events")
  StatusChanged: as for any write
  no LabelsChanged, no NoticeRaised
```

## Decisions (preparation, 2026-09-24)

Each is a default open to the maintainer's veto, except decision 1,
which needs the maintainer's word before execution.

**1. How B's body and title are written: the maintainer's word is
needed.**

| | Option | For | Against |
|---|---|---|---|
| a | Character diff over the whole model: the smallest edits from B's lines, marks, attributes and title to A's | Everything both versions share keeps its identity | The most work and test surface; its gain over (c) is only inside lines that differ |
| b | Clear and rewrite: delete B's title and body, insert A's | The fewest lines of code | A concurrent insert on another device survives as stray text beside all-new text; every line's `\n` is new, so another device's editor loses its carets and rows; B's history shows the whole note replaced |
| c | Line diff: B's lines whose text matches A's, in order, stay (their `\n`, carets, and a concurrent edit inside them survive) and take A's marks and line attributes; the lines between are deleted and A's inserted; the title is rewritten only if it differs | A line is the unit a person edits and a checklist row is a line, so most of (a)'s benefit; composed of the Document primitives, no trait or Loro change | A diff over the document structure, which ADR-0027's 2026-08-21 revision declined for the review's display (this one is not shown and is not a merge: B ends exactly as A) |

Recommended: (c). Under every option B reads exactly as A afterwards
on this device; they differ in what another device's concurrent edit
and caret do, and in how B's history reads. Importing A's changes or a
snapshot of A into B is rejected: the changes do not import (see
above), and a snapshot would merge, not replace.

**2. The command's shape: one resolution command.** Default, open to
veto.

`KeepCopyContent { copy_id }` reads the notice, writes B, moves the
pictures, trashes A and removes the notice, in one storage transaction.
Rejected: a general `WriteContentOnto { from, onto }` followed by
`Trash` and `AcknowledgeNotice` from the shell, because

- ADR-0014 §4 decides "a version kept from conflict review" as one
  write. Split, either the pictures are named by two notes until the
  trash arrives (§4's one wrong answer: removing one deletes both) or
  they come off the source, which makes it a move and not a copy.
- ADR-0038 puts "the review of a copy, and the commands each accepts"
  in the core, and its message shape is one command, one reply. A
  sequence is written once per shell; the web shell (`F099`) has a tab
  that closes between two messages, and a killed app or a refused
  second step leaves a live copy beside a rewritten note.
- The old client's `keepMineOf` was one transaction.

The cost is that a note write removes the notice. The notice is a
device-local row in the same store as the records, so one transaction
reaches both.

**3. Pictures only B had are deleted, as the old client did.**
Default, open to veto. ADR-0014 §5: "a picture only the original had
drops off it and goes nowhere". The picture `D020` describes, left off
the copy because this device could not read it, is among them. `D020`
accepted (maintainer, 2026-09-23) that "whatever takes it off that
note" deletes it, and this write is one such. Rejected: keeping on B
the pictures this device cannot open, which revises §5 and leaves B
reading as neither version.

**4. The write is no undo step in an editor open on B.** Default,
open to veto. This reverses the draft's default, for three reasons.

- The pictures cannot be in undo (`B101`): the removals queue deletes,
  so an undo putting an entry back names a deleted blob, and undoing
  the adds leaves the copy's pictures on no note. A step that undoes
  the text and not the pictures leaves B reading as neither version.
- The write is made on the review screen, not in B's editor: the purge
  strip's argument (`core/doc/architecture/document.md`, "A write the
  session makes on its own has to be kept out of undo") and `B105`'s
  for the trash stamp. Undo stays about the person's edits there.
- The review holds B open itself and closes it after, so its undo stack
  goes with it. Only a second screen open on B could reach such a step,
  and there it would bring back B's text with the copy already in the
  trash.

The steps already on B's stacks stay, as for every write outside undo.

## Affected tasks

- `F127` depends on this task and re-prepares on it (the plan's "What
  F127 needs").
- `D020`: its unreadable picture is decision 3's case.
- **A message change: bindings regenerate, so it runs alone**, in the
  runs-alone core slot.

# Goal

A shell can send one command that makes a note read as its copy, puts
the copy in the trash and ends the notice, as the old client's *Keep
mine* did, with no half state left behind. What it does to the note's
CRDT document, its history, its pictures and an open editor is
documented, and so is every answer.

# Acceptance Criteria

- `Command` gains `KeepCopyContent { copy_id }`, documented on the
  variant: what moves (title, body, colour, pinned, archived, whether
  checkboxes show, labels, pictures), what stays the note's own (rank,
  creation, `forked_from`, `copy_cause`), that the copy ends in the
  trash without pictures and is not deleted for good, that the notice
  goes, and every refusal in its order.
- Tests through `dispatch`, each seen red first:
  - a note and its copy from a real horizon fork, given different
    titles, bodies, a checklist, marks, colour, labels and a picture
    each: after the command the note reads as the copy did, except
    rank, creation and the fork marks, and the copy reads as trashed
    with no pictures
  - the copy's pictures open on the note and no delete is queued for
    them; a picture only the note had is off it and its delete is
    queued
  - the notice is gone from `Notices`, and a second command is
    `NoSuchNotice`
  - a missing note or copy is `NoSuchNote` naming it; a trashed note or
    copy is `NoteInTrash` naming it. In each case nothing is written
    and nothing is raised
  - with editors open on both, as the review holds them: `NoteChanged
    { Local }` for each, `Note` reads the copy's content on the note,
    an `Edit` naming the view from before the write is rebased or
    answered `ViewOutOfDate` and never applied at stale offsets, and
    `Undo` on the note does not take the write back
  - the note's own history is kept: what it held before the write is
    still in its document
  - after a pass, another device reads the note as the copy was, and
    an edit made on that device before the pass merges as decision 1
    decides
  - `Restore` of the copy brings it back without pictures, and the
    note keeps the content it was given
- `core/doc/architecture/application-api.md` names the command, its
  answers and events, what it does to the note's document and history,
  and where the pictures go; `core/doc/architecture/document.md`'s trap
  on writes kept out of undo names this one; `core/doc/architecture/sync.md`'s
  fork section says how a copy is resolved onto its note.
- The Flutter bindings are regenerated, a second regeneration changes
  nothing, and the collision check prints nothing.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean in `core/`, and the mobile gate is clean over
  the regenerated package.

# Evidence

- The maintainer's decision of 2026-09-23: `F127` is option A, the old
  client's *Keep mine*
- `frontend/lib/notes/domain/note_service.dart:1294-1400` (`keepTheirsOf`,
  `keepMineOf`, `_chosen`); `conflict_review_screen.dart:335-370`
- `ADR-0027`, the 2026-08-21 revision (keep-one onto the original) and
  the 2026-09-23 one (a copy holds its own history, `T056`)
- `ADR-0014` §4 (one note per address; a version kept from conflict
  review) and §5 (Keep mine deletes what only the original had),
  `ADR-0013` (the trash that makes it undoable), `ADR-0040` (deltas
  merge), `ADR-0038` (the review of a copy is the core's)
- `F115`'s plan, row D2, and `F127`'s description: no core command
  writes one note's content onto another
- `B079`, `F139` (`Note.trashed_at`), `B087` (`NoteInTrash`), `B101`
  and `B105` (writes outside undo), `D020` (the unreadable picture)
- The lines under "The seam", at `6a34cb1`, re-read at `5a3a02b`
