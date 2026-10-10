# Result: T055

## Commit

Three commits on the task branch
`test/T055-sync-database-work-delays-keystrokes` in the slot agent2,
rebased onto 4df3e675, tip 7d715283, committed under the lead's
permission. 5a6c2ebb (7fb33ff4 before the rebase) carries the change and
the footer; 7b4854dc (was 368df0d2) and 7d715283 (was f80e8b0e) answer
review rounds 1 and 2:

```text
test(sync): say what a pass's end and a copy's re-seal make a keystroke wait

A keystroke waits for the one step running on the core's thread. The
docs named a second database connection as the fix, which frees no
write and which ADR-0038 rules out, and the figures predated the pass
being cut into steps.

The tick arms now time each record step and take the pass's end apart
with a second connection on the file; the fork arm steps the forking
pass on a file and in memory, with one and four photos and pictures at
the cap. The end of a pass costs a keystroke about 10 ms and the log's
restart 3.4 ms, both left as they are. The re-seal is over 50 ms for
anything above one photo, and is recorded, not changed.

Closes T055
```

368df0d2 answers review round 1:

```text
doc(core): name the probe behind the checkpoint's cost per MiB

The cost of SQLite's own checkpoint per MiB came from one probe by hand
that no toolbox row re-runs, and a second run gave about half; the
docs now say so and give the range. A keystroke that meets the end of
a pass also pays the log's restart, about 13 ms in all, and SQLite's
own checkpoint copies the log rather than emptying it.

Review round 1 of T055.
```

f80e8b0e answers review round 2:

```text
doc(core): give the end of a pass's copying the cost its rate gives

At 3 to 9 ms per MiB, copying at most 4 MiB is 12 to 36 ms; the page
gave 20 to 45 ms without saying it added the 8 ms an empty log's
emptying costs. Two lines are wrapped to the page's width.

Review round 2 of T055.
```

## Summary

Measurement and docs only; no product code changed, as the plan's
Boundaries require.

- `keystroke_over_a_session.rs`: the tick arms time the record pass
  step by step (ending step, longest step, step count). A new arm,
  `what_the_end_of_a_pass_adds_to_a_keystroke`, runs the tick at N = 1,
  20, 100 on a file and N = 20 in memory, and takes the pass's end apart
  with a second connection (`Beside`): the log emptied just before the
  ending step, and one small write right after the pass against the
  same write between ticks, whose difference is the log's restart.
- `attachments.rs`: the fork arm is replaced by
  `a_forked_copys_reseal_holds_the_step_that_applies_its_page`, which
  steps the forking pass by hand on a file and in memory, with one and
  four pictures at 3 MiB and at the cap, each beside 64-byte pictures.
- `storage.md`, `attachments.md`, `toolbox.md`: the figures, the
  decision per piece and its reason, what a keystroke waits for, and why
  a second connection is not the fix.

Decisions per piece (bar: 50 ms, host, release, on a file, median):

| Piece | Own delay to a keystroke's answer | Decision |
| --- | --- | --- |
| Emptying the log at a pass's end | ~8 ms of a 9.2-9.6 ms step, N = 1/20/100 | under; left, documented |
| The log's restart | 3.4 ms, on the first write after the pass | under; left with the next write, documented |
| Both, for the keystroke that waits for the ending step and is then the first write | about 13 ms | under |
| Re-seal, 1 x 3 MiB | 29-36 ms | under |
| Re-seal, 4 x 3 MiB / 1 x cap / 4 x cap | 243-264 / 182-229 / 766-849 ms | over; S1 (a): recorded, split under Follow-up |

## Acceptance Criteria

- **The delay of each piece is known on today's code.** Met.
  `what_the_end_of_a_pass_adds_to_a_keystroke` printed the ending step,
  the log emptied apart and the restart at N = 1, 20 and 100 on a file
  (table in `storage.md`, raw figures in `40-log.md`).
  `a_forked_copys_reseal_holds_the_step_that_applies_its_page` printed
  the re-seal with one and four pictures at 3 MiB and at the cap. Could
  fail: on the base, neither test exists (the base has only the whole
  pass in memory for one capped picture, and no step or restart figure
  for the tick).
- **A piece under 50 ms is left, with its figures and reason where its
  cost is described.** Met. The emptying and the restart: `storage.md`,
  "What a keystroke waits for", paragraphs "A keystroke waits for the
  step…" and "Both stay as they are". One 3 MiB photo: `attachments.md`,
  "The re-seal holds the pull page's transaction". `git diff 6f0ea8a6 --
  core/crates/keepclone-storage core/crates/keepclone-sync/src
  core/bindings` is empty.
- **A piece at or over 50 ms is brought under or goes back with its
  figures.** Met by S1 (a): the re-seal's figures are in
  `attachments.md` and the split is under Follow-up below, for the lead
  to file.
- **`storage.md` and `attachments.md` say what a keystroke waits for
  and no longer name a second connection as the fix.** Met. `grep -n
  "second connection" core/doc/architecture/storage.md
  core/doc/architecture/attachments.md` finds the measurement's own
  side connection and the two paragraphs saying why one is not the fix;
  on the base it finds `storage.md:163` and `attachments.md:1103-1107`
  naming it as the fix.
- **The measurements are re-runnable from `doc/toolbox.md`'s rows.**
  Met. The `attachments` row and the `keystroke_over_a_session` row
  describe the new arms; their commands, run as written, printed the
  figures above. The one by-hand variation (`wal_autocheckpoint = 0`)
  is named as such in `attachments.md` and was never committed.

## Changes

- `core/crates/keepclone-core/tests/keystroke_over_a_session.rs`:
  `Ticks` gains the ending step, longest step and step count;
  `tick_report` prints them; `Beside`, `Apart`,
  `pass_emptied_before_its_end`, `apart_arm`, `apart_report` and the
  ignored test `what_the_end_of_a_pass_adds_to_a_keystroke`.
- `core/crates/keepclone-sync/tests/attachments.rs`:
  `behind_the_horizon` (any laptop, any number of shared pictures)
  under `a_laptop_behind_the_horizon`; `timed_pass_steps`,
  `forking_steps`, `forking_medians` and the ignored test
  `a_forked_copys_reseal_holds_the_step_that_applies_its_page`, which
  replaces `a_forked_copy_reseals_a_capped_picture_inside_the_pulls_transaction`.
- `core/doc/architecture/storage.md`: what a keystroke waits for, the
  end-of-pass and restart figures (about 13 ms for the keystroke that
  pays both), why both stay, how pictures make the emptying grow up to
  SQLite's own threshold (whose `PASSIVE` checkpoint copies the log and
  does not empty it; its cost per MiB named as a by-hand probe's, 3 to
  9 ms across two runs), why a second connection is not the fix;
  `pass.rs` added to the section's trap binds.
- `core/doc/architecture/attachments.md`: the re-seal's figures per
  step, on a file and in memory; the automatic checkpoint's share named
  as the by-hand probe's, with both runs' range; what would lift it and
  why a second connection or a prepare-then-write in one step does not.
- `doc/toolbox.md`: the two rows describe the new arms; "Eleven
  measurements" is twelve.

Folded in: `storage.md` said the freed-page heading was "below" it is
above; `attachments.md`'s link to `doc/toolbox.md` in "The live tests"
pointed one directory short.

## Tests

- `cd core && cargo fmt --check`: clean.
- `cd core && cargo clippy --all-targets -- -D warnings`: clean.
- `cd core && cargo test --no-fail-fast`: 1,777 passed, 0 failed, 59
  ignored (the measurements and guards).
- The two measurement rows, release, at 7fb33ff4, load 4.7-11: the
  pass's ending step 13.4-13.5 ms, the log emptied apart 11.5-11.7 ms,
  the restart 3.4-3.6 ms at N = 1/20/100; in memory the ending step
  1.1-1.2 ms. The re-seal on a file grew the applying step by 27.7 ms
  (1 x 3 MiB), 250 ms (4 x 3 MiB), 191 ms (1 x cap), 850 ms (4 x cap).
  Same decisions as the figures in the docs, which come from the runs at
  load 3-5 logged in `40-log.md`.

No assertion reads a wall clock; the new arms print.

## Documentation

Updated: `storage.md`, `attachments.md`, `toolbox.md`. Left alone:
`sync.md`'s "A pass ends by emptying the write-ahead log" (still true;
it points at `storage.md` for the numbers), ADR-0016 and ADR-0038
(Boundaries).

## Steps the lead's brief took over

- Branch cut from 6f0ea8a6, not `main`, as the brief said.
- No `roady task start` or `roady task review`, and no store commit:
  the lead does the status changes.
- The commit in keepclone is made here, under the lead's permission.

## Follow-up

- **Split a horizon copy's re-seal across steps** (S1 (a); for the lead
  to file). A keystroke typed while a device forks a note with more than
  one photo, or one picture at the cap, is answered 0.2 to 0.85 s late:
  four 3 MiB photos 243-264 ms, one at the cap 182-229 ms, four at the
  cap 766-849 ms (host, file). Proposed: each shared picture opened and
  sealed again in a step of its own before the page applies, the page's
  step then naming the new addresses. It changes the pass's steps
  (`pass.rs`) and gives up the fork's single transaction (ADR-0014 §4,
  ADR-0038 "Every guarantee stands on one transaction"), in `fork.rs`
  where F124 and B212 work. A step per picture is not enough for a
  picture at the cap: sealing one is 65-73 ms in memory, and on a file
  its write crosses SQLite's automatic checkpoint (next item).
- **A step that writes a picture at the cap pays SQLite's automatic
  checkpoint inside it.** A log past 1,000 pages (4 MiB) is copied into
  the database in the commit that crossed it. What that costs comes only
  from a probe by hand (the threshold switched off in `Storage::open`,
  never committed), and two runs disagree by about half: 3 to 9 ms per
  MiB, and about 50 to 90 ms added to the step that writes one picture
  at the cap. A measurement a toolbox row re-runs would settle it. The
  same holds, unmeasured, for a
  picture's download in a transfer pass (`transfer.rs:930`,
  `store_downloaded` in one transaction), which happens far more often
  than a fork; a keystroke typed then waits for it. Worth a measurement
  of its own, then the same 50 ms bar.

## Device check

None required by the plan. The figures are the host's; a phone is
slower, and the end of a pass after ~4 MiB of pictures is the cell
nearest the bar there: derived from the probe's 3 to 9 ms per MiB, 12
to 36 ms of copying on top of the 8 ms the emptying costs anyway, not
measured.

## Noticed

- `core/doc/architecture/account.md` links `doc/toolbox.md` as
  `../../doc/toolbox.md`, one directory short.
