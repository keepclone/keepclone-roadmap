# F153 review, round 1

Tip reviewed: `5f38c737`, base `494b8963` (merge-base with main). The
reviewer did not write the change. Worked in
`{keepclone}/agent2`, detached. The tip and the tree were
left as found.

## Gates, run again at the tip

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean
cargo test --no-fail-fast:                1658 passed, 0 failed, 57 ignored
fvm dart format --set-exit-if-changed .:  0 changed, exit 0
fvm flutter analyze:                      No issues found
fvm flutter test:                         1913 passed
fvm flutter test tool/measure:            5 passed; release library and
  second_device built at the tip; own stack keepclone-f153-review on
  :8154, removed with down -v
bindings: generated twice; md5 of frb_generated.rs and lib/src/rust/**
  equal across the two runs, and git status clean after each, so the
  committed files are what the messages generate. "randomly pick one":
  4 lines, the perl line prints nothing
cairn adr check / cairn arch check:       no findings
```

## Mutations run by the reviewer

Each was reverted with `git checkout` and the tree checked clean.

```yaml
core:
  r1 status count leaves out the "not stored" pictures (status.rs):
     red: a_picture_never_stored_stays_counted_after_the_longest_waits,
          a_picture_not_stored_yet_is_still_counted
  r2 a missing address from the index keeps only its first note
     (blobs.rs:728, or_insert_with in place of or_default().insert):
     SURVIVED, 1101 passed, 0 failed over keepclone-core and
     keepclone-sync (finding 1)
  r3 Sync now's end_picture_waits zeroes a 404's waited_millis
     (transfer.rs:918): red: a_picture_told_not_stored_is_named_with_its_note,
     a_picture_told_not_yet_again_after_the_waits_end_waits_twice_as_long
  r4 a note naming a stalled picture is not taken out of the not-stored
     notes (engine.rs:1047): red:
     a_stall_outranks_not_stored_for_its_picture_and_its_note
mobile:
  rm1 the picture headline before what is owed (sync_words.dart:331):
     red: "what waits to go out is said first", "work owed over missing
     pictures keeps the up arrow", "the section sits after what waits
     to go out…"
  rm2 every card reads the first note's not-stored answer
     (pictures_missing_section.dart:51): red: "a note whose picture the
     server does not hold says who has not uploaded it…"
  rm3 the tile's tap sends no TryPictureAgain (attachment_tile.dart):
     red: "a tap tries that picture again and loads it again…", "a try
     the core refuses leaves the glyph and loads nothing"
```

## The status rules, on paper

```yaml
"Everything is synced" and the check: healthy, idle, queued 0, the
  undelivered flag clear, attachments_not_on_device 0, a last pull.
  The count is every well-formed address a live note names (trashed
  included), no bytes here, less deleted_not_held, less refused_blobs
  (bytes that did not hash, this process). A 404'd address stays in it
  for good (RFC008 a).
"not stored" names a note when: the note names a counted address whose
  wanted_blobs wait has waited_millis > 0 (the last answer was a 404 or
  another 4xx a download reads as one), the address has no stall entry,
  and the note names no counted address that stalled.
a stalled picture: takes its own address out of not_stored and every
  note naming it out of the not-stored notes; the card says "Not
  downloaded yet." and the screen gives the failure lines.
a trashed note: listed in both lists; its card can say the RFC008 words
  though its viewer offers no Delete (R-c, the lead's decision, named
  for the maintainer; mobile sync.md says Delete forever is the way out).
```

The code does this (engine.rs `said_of`, `answered_not_stored`;
blobs.rs `not_on_device`; sync_words.dart `_healthySentence`).

## Fakes

`FakeCoreClient` and `PictureCore` answer `TryPictureAgain` `Done` for
any hash; the real core refuses a string that is not an address. The
shell only sends a hash the status names as stalled, and the core never
stalls a non-address (`download_start` refuses it first), so no test
leans on an answer the core could not give. `PictureCore.tryRefusal`
covers the refused path.

## Against RFC008's answer

```yaml
R1: built as notes on the status (notes_with_pictures_not_stored), the
  addresses kept on the engine's answer only (R-a, lead's decision).
R2: words identical to the RFC's proposal: "Not uploaded by the device
  that added it. If that device is gone, delete the picture in the
  note." A note with a stalled picture keeps "Not downloaded yet." (R-b)
R3: note_pictures_test "a picture the server does not hold is a grey box
  that opens the viewer, whose Delete takes it off the note": passes.
R4: the 404 test is in application_transfer.rs, not application_sync.rs
  (R-e); r1 turns it red. The too-large test is a pin, already true at
  the base.
R5: attachments.md heading "A picture never stored keeps "synced" off
  for good" exists; cairn context on engine.rs names it.
R6: frames f and g under artifacts-d4b0b91b/.
```

No difference from the RFC's words is a finding. The trashed-note case
(R-c) is already put to the maintainer.

## Findings

1. Test gap, per-note list. `core/crates/keepclone-sync/src/blobs.rs:728`
   can keep only the first indexed note naming a missing address and
   every test stays green (r2: 1101 passed, 0 failed). The pin test
   (`core/crates/keepclone-core/tests/attachments.rs:661-694`) names
   `named_twice` once from the index and once from a note read apart,
   never twice from the index. Criterion 3 and plan S3 ("names each note
   naming a missing address once") rest on it. A second indexed note
   naming `named_twice` in the pin test would turn r2 red.
2. `core/crates/keepclone-sync/src/engine.rs:1347-1363`: `notes_naming`
   was inserted between `bring_due_forward`'s doc comment and the
   function. `notes_naming` now carries "Brings a record's due date
   forward…" above its own line, and `bring_due_forward` has no doc.
3. `mobile/lib/notes/pictures/picture_arrivals.dart:15` is 92 characters
   (`awk 'length > 80'`); the project's limit is 80. Nit in the same
   pass: `core/doc/architecture/attachments.md:359` is 116 characters
   for a link that could start a line of its own.

## Docs

- ADR-0032: only `built_note` and its README row changed; named in the
  result for the maintainer (H1). No other ADR changed.
- No added line says "now", "used to" or "no longer" as history (grep
  of the diff, generated files left out).
- No F153 or "not built" leftovers in code or docs; ADR-0032:485 names
  F153 from an earlier commit (`65c55be8`).

## Exit

back: findings 1 to 3 are small and inside the task's files. Every
criterion is otherwise shown; nothing found breaks an ADR or RFC008.

# F153 review, round 2

Tip reviewed: `e5d8095f`, two commits on `5f38c737`
(`git diff 5f38c737..e5d8095f`, 20 files). It fixes the three findings
and adds the lead's fold-in: `Status.trashed_notes_with_pictures_not_stored`
and a sentence of its own for a trashed card (plan row R-f, the lead's
waiver of "the status reads no note it does not read today"). No ADR
changed in this round.

```yaml
- finding: 1, per-note list untested for two indexed notes
  closed:  yes
  by: >
    two_indexed_notes_naming_one_picture_not_stored_are_both_listed
    (keepclone-sync tests/attachments.rs). The round-1 mutation
    (blobs.rs:728, keep the first indexed note only) is now red on it:
    81 passed, 1 failed.
- finding: 2, bring_due_forward's doc on notes_naming
  closed:  yes
  by: engine.rs:1380-1382, the doc is back above bring_due_forward.
- finding: 3, picture_arrivals.dart:15 over 80
  closed:  yes
  by: >
    rewrapped. No added line in the round is over 80 outside tables
    (awk over the diff). The attachments.md:359 nit is gone as well.
```

## Mutations, round 2 (each restored with git checkout)

```yaml
trashed mark, every not-stored note marked (account/attachments.rs:581,
  `|| true`): red, a_trashed_note_whose_picture_was_not_stored_is_marked_until_restored
trashed mark, none marked (`&& false`): red, the same test
shell, the trash sentence chosen when the trashed set is empty
  (sync_words.dart:195): red, 4 tests (sync_words "…the way out; any
  other says not downloaded", sync_screen's trashed-note test and two
  more of the section)
```

## Keystroke guard

`a_steady_keystroke_with_pictures_missing_decodes_no_note_row` now
holds a not-stored note while it types, and asserts that note is listed
as not stored, so `trashed_among` runs on each restate: 0 note rows
decoded, passes.

## Gates at e5d8095f

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean
cargo test --no-fail-fast:                1660 passed, 0 failed, 57 ignored
fvm dart format --set-exit-if-changed .:  223 files, 0 changed
fvm flutter analyze:                      No issues found
fvm flutter test:                         1914 passed
fvm flutter test tool/measure:            5 passed; release library and
  second_device built at the tip; stack keepclone-f153-review on :8154,
  removed with down -v
bindings: generated twice; md5 of the generated files equal across the
  runs and git status clean after each; the perl line prints nothing
cairn adr check / cairn arch check:       no findings
```

## Exit, round 2

accept. R-f and the trashed sentence are the lead's decisions, for the
maintainer at the accept with R-a to R-e and H1.
