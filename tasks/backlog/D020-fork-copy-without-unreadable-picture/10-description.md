# Say that a fork's copy goes without a picture this device cannot read

# Abstract

The trap "A note deleted for good takes nothing from its copy" in
`core/doc/architecture/sync.md` says the copy keeps its text, its
version, its pictures and its history. One case is missing: a picture
the forking device has no bytes for, or no key that opens, is left off
the copy. If the original note is later deleted for good, that picture
is gone, and the copy never had it. The maintainer, 2026-09-23,
accepts this rare case. The trap should say so, in one or two
sentences.

# Context

- `reseal_shared_pictures` in `core/crates/keepclone-sync/src/fork.rs`
  documents three cases in its table; the third is "no bytes here, or
  no key opens: left off the copy. The picture is still on the note
  that stays, so nothing is lost by dropping the entry rather than the
  copy."
- `T056`'s review (its `40-log.md`) re-derived the same: "one with no
  bytes or no key here is left off the copy and stays on the note".
- What neither says: "nothing is lost" holds only while the note that
  stays exists. A later delete forever of that note takes the picture
  with it (its address is named by that note alone), and the copy
  cannot bring it back.
- The trap today (`sync.md`, "A note deleted for good takes nothing
  from its copy") says the copy keeps "its pictures", which reads as
  every picture it showed.

The maintainer accepts the case: it needs a fork (a device behind the
horizon) and a picture whose bytes or key that device lacks, then a
delete forever of the original. No code change and no test are asked
for.

# Goal

The fork trap says that a picture the forking device cannot read is
left off the copy, and that deleting the original for good then loses
it; the rule "a delete forever takes nothing from the copy" stays true
of what the copy holds.

# Acceptance Criteria

- `core/doc/architecture/sync.md`, the trap "A note deleted for good
  takes nothing from its copy", gains one or two sentences naming the
  case and saying it is accepted.
- No change under `core/crates/`.
- `cairn` checks over the doc pass (the trap's `binds:` still resolve).

# Evidence

- `core/crates/keepclone-sync/src/fork.rs`, `reseal_shared_pictures`
  and its doc table
- `core/doc/architecture/sync.md`, "A note deleted for good takes
  nothing from its copy"
- `T056`'s `40-log.md`, the review
- The maintainer's decision of 2026-09-23
