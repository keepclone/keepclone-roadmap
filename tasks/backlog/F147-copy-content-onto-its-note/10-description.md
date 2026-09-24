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
                    original's body is kept rather than emptied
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
and is honest", and the copy is what goes. So this task follows the
ADR rather than revising it. `F127`'s "this revises `ADR-0027`" was
about the outcome it no longer builds.

## The seam, at 6a34cb1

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
                      content. The new write belongs beside it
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
                    again, so the copy names its own addresses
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
B's document:  new changes by this device's peer, stamped now, in one
               commit, so one pass pushes one delta. No new record,
               no checkpoint, no re-seal
B's history:   all of B's own history stays, and the write is its
               newest step. The person's steps on the copy (the edit
               made while this device was behind) stay in A's history.
               They go with A when A is deleted for good; B keeps the
               result, not those steps
concurrent:    an edit to B on another device that has not been pulled
               merges with the write at the next pass, like any two
               edits (ADR-0040). What survives depends on how the body
               is written (open question 1). An edit to A on another
               device after the command lands on A in the trash and
               does not reach B, as in the old client (ADR-0013: a
               remote edit merges under a trash)
open editor:   on B, the write goes through the session, as a list
               command does ("A list command on an open note is an
               undo step", application-api.md). The view log counts it
               as a change the shell did not make, so a keystroke
               computed against the older view rebases or answers
               ViewOutOfDate. On A, the copy is in the trash afterwards
               and any edit to it answers NoteInTrash
pictures:      they follow the content. The copy's pictures move to B
               and come off A in the same write, so no address is ever
               named by two notes (ADR-0014 §4) and no delete is queued
               for a picture that moved. A picture only B had drops off
               B (open question 3). A picture this device could not
               read was left off the copy (D020), so that picture is
               one B has and the copy does not
passes:        commands run one at a time and a pull happens only
               inside a pass, so nothing lands between reading A and
               writing B. Whether the writes to both records share one
               storage transaction, as fork.rs's do, is for
               preparation to settle
```

## What the command answers, and what it raises

```yaml
Done:        B reads as A, and A is in the trash with no pictures
             (under shape S1 below, the notice is gone too)
Refused, nothing written:
  NoSuchNote { note_id }:  either note is not on this device or was
                           deleted for good; the id names which one
  NoteInTrash { note_id }: either note is in the trash (B087: writing
                           into a trashed note is refused). B trashed
                           is the review's copy-alone case (B079);
                           A trashed is its notice-alone case
  Internal:                a record that would not read or write
  NoSuchNotice { copy_id }: only under shape S1
events:
  ViewChanged: for each open view whose cards moved (B's card redrawn,
               A's card gone from the list and in the trash's view)
  NoteChanged { Local }: for B and for A where an editor holds either
               open (application-api.md, "The events")
  StatusChanged: as for any write
  no LabelsChanged: the label entries do not change
```

## Open questions

These change the result or the shape and have no obvious default.

**1. How B's body and title are written.**

| | Option | For | Against |
|---|---|---|---|
| a | Diff: the smallest set of edits from B's lines, marks, headings, checklist attributes and title to A's | Text both versions share keeps its identity: a concurrent remote edit in it merges where it was made, another device's caret and checklist rows stay put, and an open editor rebases only what changed | A diff over the document model, the structure ADR-0027's 2026-08-21 revision declined to diff for the review; the most work |
| b | Clear and rewrite: delete B's whole title and body and insert A's, in one commit | Composed of the Document primitives there are; on this device B reads exactly as A | Every concurrent insert on another device survives as stray text inside or around all-new text. Every checklist row gets a new key, so another device's editor loses its rows and carets. The open editor's view log sees one change the size of the note |

Rejected: importing A's changes or a snapshot of A into B. The changes
do not import (see above), and a snapshot would merge, not replace.

**2. The command's shape.**

| | Shape | For | Against |
|---|---|---|---|
| S1 | One resolution command naming the copy (say `KeepCopyContent { copy_id }`): it reads the notice's note, writes B, takes the pictures off A, trashes A and removes the notice, in one write | The old client's keepMineOf was one transaction. The pictures move in the same write they arrive in, and no half state remains for a killed app or a refused step. The shell sends one command, and `F127`'s Undo is `Restore(copy_id)` | A command shaped by one screen; the notice becomes part of a note write |
| S2 | A general `WriteContentOnto { from_note_id, onto_note_id }`, then the shell sends `Trash(copy)` and `AcknowledgeNotice` | Reads as a primitive; the notice stays device-local and separate | Pictures are either named by two notes until the trash comes (ADR-0014 §4: removing one on either deletes both) or taken off the source, which makes it a move and not a copy. A killed app or a refused step leaves a live copy without pictures beside the rewritten note |

**3. Pictures only B had.** The old client deleted them: the content
is the copy's, pictures included. That follows the reference, but it
also takes the picture D020 describes, the one the copy lacks only
because this device could not read it. The person did not remove that
picture and may not see that the copy lacks it. The alternative keeps
on B the pictures the copy lacks, which is not the old client's
behaviour.

**4. An undo step in B's open editor.** Through the session, the write
is one Ctrl-Z away in an editor open on B, as a list command already
is (the default this task takes). A write outside undo
(`commit_outside_undo`) avoids that, at the cost of a second rule for
writes to an open note.

## Affected tasks

- `F127` depends on this task. The lead adds `F147` to its
  `depends_on` and re-prepares it for option A.
- `D020`: its unreadable picture is the case open question 3 is about.
- **A message change: bindings regenerate, so it runs alone**, in the
  runs-alone core slot, after `B081`, which holds that slot now.

# Goal

A shell can send one command, or a sequence that leaves no half state,
that makes a note read as its copy and puts the copy in the trash, as
the old client's *Keep mine* did. What it does to the note's CRDT
document, its history, its pictures and an open editor is documented,
and so is every answer.

# Acceptance Criteria

- `Command` gains the command in the shape preparation settles (open
  question 2), documented on the variant: what moves (title, body,
  colour, pinned, archived, labels, pictures), what stays the note's
  own (rank, creation, `forked_from`, `copy_cause`), and that the copy
  ends in the trash without pictures, not deleted for good.
- Tests through `dispatch`, each seen red first:
  - a note and its copy with different titles, bodies, a checklist,
    marks, colour, labels and a picture each: after the command the
    note reads as the copy did, except rank and creation, and the copy
    reads as trashed with no pictures
  - the copy's pictures open on the note after the command, and no
    delete is queued for them
  - a missing note or copy is `NoSuchNote` naming it; a trashed note or
    copy is `NoteInTrash` naming it. In each case nothing is written
    and nothing is raised
  - with an editor open on the note: `NoteChanged { Local }` is raised
    for it, `Note` reads the copy's content, and an `Edit` naming the
    view from before the write is rebased or answered `ViewOutOfDate`,
    never applied at stale offsets
  - after a pass, another device reads the note as the copy was, and
    an edit made on that device before the pass merges as open
    question 1 decides
  - `Restore` of the copy brings it back without pictures, and the
    note keeps the content it was given
- `core/doc/architecture/application-api.md` names the command, its
  answers and events, what it does to the note's document and history,
  and where the pictures go.
- The Flutter bindings are regenerated (`doc/toolbox.md`) and the
  collision check prints nothing.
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
- `ADR-0014` §4 (one note per address), `ADR-0013` (the trash that makes
  it undoable), `ADR-0040` (deltas merge)
- `F115`'s plan, row D2, and `F127`'s description: no core command
  writes one note's content onto another
- `B079`, `F139` (`Note.trashed_at`) and `B087` (`NoteInTrash`), which
  the command's refusals build on
- The lines under "The seam", at `6a34cb1`
