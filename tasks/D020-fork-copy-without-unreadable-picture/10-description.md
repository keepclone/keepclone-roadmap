# Say that a fork's copy goes without a picture this device cannot read

# Abstract

The trap "A note deleted for good takes nothing from its copy" in
`core/doc/architecture/sync.md` says the copy keeps its text, its
version, its pictures and its history. One case is missing: a picture
the forking device has no bytes for, or no key that opens, is left off
the copy. The note that stays is then the only note naming it, so
whatever takes it off that note, a delete forever among them, deletes
it, and the copy never had it. The maintainer, 2026-09-23, accepts this
rare case, with no warning and no code. The pages that say otherwise
should say so.

# Context

- `reseal_shared_pictures` in `core/crates/keepclone-sync/src/fork.rs`
  documents three cases in its table; the third is "no bytes here, or
  no key opens: left off the copy. The picture is still on the note
  that stays, so nothing is lost by dropping the entry rather than the
  copy." `ADR-0014` §4 decides the same and rejects downloading the
  picture inside the flush; its Cost accepted says a copy "goes without
  one this device holds no bytes for".
- `T056`'s review (its `40-log.md`) re-derived the same: "one with no
  bytes or no key here is left off the copy and stays on the note".
- What none of them says: "nothing is lost" holds only while the note
  that stays names the picture. A delete forever of that note queues
  the picture's delete (`ADR-0014` §5; its address is named by that
  note alone), and the copy cannot bring it back.
- The trap says the copy keeps "its pictures", and that "there is
  nothing to count and nothing to warn about";
  `doc/architecture/sync-loop.md` says the copy owns its pictures,
  "every one the note also shows" sealed again. Both read as every
  picture the note showed.
- `F147` (the core's *Keep mine*) may take pictures only the note had
  off it; its open question 3 is this picture. D020's wording names no
  mechanism beyond "whatever takes it off the note that stays", so it
  stays true whichever way `F147` goes.
- The shell says nothing today: the copy review's cards
  (`mobile/lib/sync/copy_review_screen.dart`, `_VersionCard`) draw
  title and body only, and the notice records no count of pictures
  left off. Accepting the case keeps it that way.

The case needs a fork (a device back after more than the horizon,
owing an edit), a picture both notes show whose bytes or key that
device lacks, and then a delete forever of the original.

# Goal

The pages a reader of the fork or of a delete forever consults say that
a picture the forking device cannot read is left off the copy, that the
note that stays is then its only holder, and that losing it when that
note is deleted for good is accepted. The rule "a delete forever takes
nothing from the copy" stays true of what the copy holds.

# Acceptance Criteria

- `core/doc/architecture/sync.md`, the trap "A note deleted for good
  takes nothing from its copy", names the case in one or two sentences
  and says it is accepted, with no warning; its "nothing to count and
  nothing to warn about" is narrowed to what the copy holds. The
  heading and the trap's `binds:` are unchanged.
- `doc/architecture/sync-loop.md` ("The copy is an independent note")
  and `core/doc/architecture/attachments.md` (the table row "no bytes
  here, or no key opens") no longer read as every picture being kept;
  each points at the trap rather than repeating it.
- `ADR-0014`'s Cost accepted line on copies names the loss as accepted
  (maintainer, 2026-09-23); no Revisions entry, no other ADR changes.
- No code change under `core/crates/`. The only edits there are the
  `fork.rs` doc table's third row and the comment in
  `tests/attachments.rs`'s
  `a_copy_is_still_made_when_a_shared_picture_has_no_bytes_here`,
  which say "nothing is lost" and "costs nothing" without the
  condition.
- `cairn adr check` reports no findings, `cairn context` on `fork.rs`
  still lists the trap, and the core's format and lint gate is clean
  over the comment edits.

# Evidence

- `core/crates/keepclone-sync/src/fork.rs`: `reseal_shared_pictures`
  (its doc table, and the `continue` when `resealed` is `None`) and
  `resealed`
- `core/crates/keepclone-sync/tests/attachments.rs`,
  `a_copy_is_still_made_when_a_shared_picture_has_no_bytes_here`
- `core/doc/architecture/sync.md`, "A note deleted for good takes
  nothing from its copy"
- `ADR-0014` §4, §5 and Cost accepted; `ADR-0027`'s 2026-09-23 revision
- `T056`'s `40-log.md`, the review; `F147`'s open question 3
- The maintainer's decision of 2026-09-23: accept, rare
